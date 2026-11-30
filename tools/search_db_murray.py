import ctypes, struct, json, os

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

with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')
cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')

c90 = manifest['chunks'][0]
db_data = bytearray()
for op in c90['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    db_data.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

print(f"Total decompressed DB (Chunk 90): {len(db_data):,} bytes")

# Search for Murray
text = db_data.decode('latin-1', errors='replace')
import re
for kw in ['Murray', 'St. Albert', 'Dallas', '1013131']:
    matches = [m.start() for m in re.finditer(kw, text, re.IGNORECASE)]
    print(f"Keyword '{kw}' matches in DB: {len(matches)}")
    for pos in matches[:5]:
        print(f"  @{pos:7d}: {repr(text[max(0, pos-40):min(len(text), pos+60)])}")
