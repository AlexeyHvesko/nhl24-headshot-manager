import re, struct, ctypes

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

# Decompress Op 5 from cas_01.cas
oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(102976)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

rec_start = 209031 # Matt Murray (DAL)
rec = dec[rec_start:rec_start+180]
int_bytes = rec[:0x1E] + rec[0x87:0xB4]

def test_bits(msb=True):
    if msb:
        bit_str = ''.join(f'{b:08b}' for b in int_bytes)
    else:
        bit_str = ''.join(f'{b:08b}'[::-1] for b in int_bytes)
    
    vals = {}
    pos = 0
    for f in int_fields:
        d = f['depth']
        val = int(bit_str[pos:pos+d], 2)
        vals[f['name']] = val
        pos += d
    return vals

msb_vals = test_bits(msb=True)
print("MSB-first parsing for Matt Murray (DAL):")
for k in ['game_id', 'artid', 'hasportrait', 'jersey', 'team', 'headid', 'weight', 'height', 'position']:
    print(f"  {k:15s} = {msb_vals.get(k)}")

lsb_vals = test_bits(msb=False)
print("\nLSB-first parsing for Matt Murray (DAL):")
for k in ['game_id', 'artid', 'hasportrait', 'jersey', 'team', 'headid', 'weight', 'height', 'position']:
    print(f"  {k:15s} = {lsb_vals.get(k)}")
