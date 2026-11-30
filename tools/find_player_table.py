import re

with open(r'E:\NHL24PC\tools\find_player_schema.py') as f:
    pass

import ctypes, struct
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

for m in re.finditer(r'<table[^>]+name="([^"]+)"[^>]*>(?:(?!</table>).)*?hasportrait(?:(?!</table>).)*?</table>', xml_text, re.DOTALL):
    print("Table name:", m.group(1))
    print(m.group(0))

print("=== All tables related to player/bio/roster ===")
for m in re.finditer(r'<table name="([^"]+)" shortname="([^"]+)"', xml_text):
    tname, sname = m.group(1), m.group(2)
    if any(k in tname for k in ['player', 'bio', 'roster', 'skater', 'goalie']):
        print(f"{tname:35s} shortname={sname}")
