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
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

rec_exact = dec[209030:209030+180]
fname = rec_exact[60:85].rstrip(b'\x00').decode('latin-1')
lname = rec_exact[85:110].rstrip(b'\x00').decode('latin-1')
bplace = rec_exact[30:60].rstrip(b'\x00').decode('latin-1')

print(f"Exact Player: {fname} {lname} ({bplace})")

int_bytes = rec_exact[:30] + rec_exact[135:180]
bit_str = ''.join(f'{b:08b}' for b in int_bytes)

vals = {}
pos = 0
for f in int_fields:
    d = f['depth']
    vals[f['name']] = int(bit_str[pos:pos+d], 2)
    pos += d

print("\nExact fields for Matt Murray #2 (DAL):")
for k in ['game_id', 'artid', 'hasportrait', 'headtexture', 'headid', 'team', 'jersey', 'weight', 'height', 'position']:
    print(f"  {k:15s} = {vals.get(k)}")
