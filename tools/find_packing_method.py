import struct, ctypes, json, re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml_data = f.read(1112652)

xml_text = xml_data.decode('latin-1', errors='replace')
m = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml_text, re.DOTALL)
tbl_content = m.group(1)

fields = []
for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', tbl_content):
    fields.append({
        'name': fm.group(1),
        'shortname': fm.group(2),
        'type': fm.group(3),
        'depth': int(fm.group(4))
    })

int_fields = [f for f in fields if f['type'] == 'FIELDTYPE_INTEGER']

# Decompress McDavid from Op 2
oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

op2 = manifest['chunks'][1]['ops'][2]
src = dat_f if op2[0] == 'd' else cas_f
src.seek(op2[1])
blk = src.read(op2[2])
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec2 = bytes(out[:r])
pos = dec2.find(b'McDavid')
rec_start = pos - 86
rec = dec2[rec_start:rec_start+180]

int_bytes = rec[:0x1E] + rec[0x87:0xB4]

# Method 1: standard MSB-first bitstream
# Method 2: standard LSB-first bitstream
# Method 3: 32-bit LE dwords (MSB first within each dword or LSB first within each dword)
# Method 4: 16-bit LE words
# Method 5: 32-bit BE dwords

def unpack_stream(bits):
    vals = {}
    p = 0
    for f in int_fields:
        d = f['depth']
        if p + d <= len(bits):
            v = int(bits[p:p+d], 2)
            vals[f['name']] = v
            p += d
    return vals

# 1. MSB-first bytes
b1 = ''.join(f'{b:08b}' for b in int_bytes)
v1 = unpack_stream(b1)

# 2. LSB-first bytes
b2 = ''.join(f'{b:08b}'[::-1] for b in int_bytes)
v2 = unpack_stream(b2)

# 3. 32-bit LE dwords (LSB-first bits)
# pad to 4-byte multiple
padded = int_bytes + b'\x00' * ((4 - len(int_bytes) % 4) % 4)
dwords = struct.unpack(f'<{len(padded)//4}I', padded)
b3 = ''.join(f'{d:032b}' for d in dwords)
v3 = unpack_stream(b3)

b4 = ''.join(f'{d:032b}'[::-1] for d in dwords)
v4 = unpack_stream(b4)

for name, v in [("MSB bytes", v1), ("LSB bytes", v2), ("32-bit LE MSB", v3), ("32-bit LE LSB", v4)]:
    print(f"\n=== {name} ===")
    for k in ['jersey', 'weight', 'height', 'artid', 'hasportrait', 'headtexture', 'headid', 'team']:
        print(f"  {k:15s} = {v.get(k)}")
