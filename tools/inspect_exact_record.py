import ctypes, struct, json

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

# Matt Murray's record start:
# Since Matt is at 1519811, let's find the record start (it's 180 bytes long)
# The string "St. Albert" is at offset 1519780 approx
# Let's verify where the record boundary is:
rec_start = 1519811 - 100 # roughly
# Since stride is 180, let's find the exact modulus
# Look at Connor Ford at 1519631, Matt Murray at 1519811
# Distance = 180.
# Let's inspect 180 bytes ending right before the next record
# The next record starts 180 bytes after Matt Murray!
# Let's inspect from (1519811 - 60) for 180 bytes
rec = full_decomp[1519811 - 60 : 1519811 - 60 + 180]
print("180 bytes starting at (1519811 - 60):")
for i in range(0, len(rec), 16):
    h = ' '.join(f'{b:02X}' for b in rec[i:i+16])
    a = ''.join(chr(b) if 32<=b<127 else '.' for b in rec[i:i+16])
    print(f"  +0x{i:02X} (+{i:3d}): {h:48s} | {a}")
