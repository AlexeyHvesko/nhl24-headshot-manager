import re, struct

# Load exhibitionplayerbiotable schema from find_player_table.py output
with open(r'E:\NHL24PC\tools\find_exhibition_bio.py') as f:
    pass

import ctypes
oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
cas_f.seek(112323145)

xml_data = bytearray()
for b in range(6):
    hdr = cas_f.read(8)
    uncomp = struct.unpack('>I', hdr[:4])[0]
    comp = struct.unpack('>H', hdr[6:8])[0]
    payload = cas_f.read(comp)
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(payload, len(payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0: xml_data.extend(bytes(out[:r]))

xml_text = xml_data.decode('latin-1', errors='replace')
m = re.search(r'<table name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml_text, re.DOTALL)
fields = []
if m:
    for fm in re.finditer(r'<field name="([^"]+)" shortname="([^"]+)" type="([^"]+)" depth="([^"]+)"', m.group(1)):
        fields.append({
            'name': fm.group(1),
            'shortname': fm.group(2),
            'type': fm.group(3),
            'depth': int(fm.group(4))
        })

print(f"Total fields in exhibitionplayerbiotable: {len(fields)}")
int_fields = [f for f in fields if f['type'] == 'FIELDTYPE_INTEGER']
str_fields = [f for f in fields if f['type'] == 'FIELDTYPE_STRING']
print(f"Integer fields: {len(int_fields)}, total bits = {sum(f['depth'] for f in int_fields)} ({sum(f['depth'] for f in int_fields)/8:.1f} bytes)")
print(f"String fields: {len(str_fields)}")
for sf in str_fields:
    print(f"  String: {sf['name']:20s} depth={sf['depth']}")

print("\nKey fields of interest:")
for f in fields:
    if any(k in f['name'] for k in ['portrait', 'artid', 'head', 'team', 'game_id', 'jersey']):
        print(f"  {f['name']:25s} type={f['type']:18s} depth={f['depth']:3d} shortname={f['shortname']}")
