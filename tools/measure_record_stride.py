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

full_decomp = bytearray()
for op in manifest['chunks'][1]['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    full_decomp.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

# Find consecutive records around Matt Murray #2 (offset 1519811)
# Search for names around pos2:
pos2 = 1519811
import re
# Find all occurrences of names (ASCII words with capital letter and trailing nulls)
names = []
for m in re.finditer(b'([A-Z][a-z]{2,15})\x00{5,}', full_decomp[pos2-1000:pos2+1000]):
    names.append((pos2 - 1000 + m.start(), m.group(1).decode()))

print(f"Names around Matt Murray #2:")
for off, n in names:
    print(f"  @{off:7d} (+{off - pos2:4d}): {n}")
