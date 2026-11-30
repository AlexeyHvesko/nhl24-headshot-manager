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

# Compare #1 (Thunder Bay - has portrait!) and #2 (St. Albert)
pos1 = 636435
pos2 = 1519811

print("=== Comparing Matt Murray #1 vs #2 ===")
rec1 = full_decomp[pos1-100:pos1+150]
rec2 = full_decomp[pos2-100:pos2+150]

print("Matt #1 (Thunder Bay - NHL Star, HAS PORTRAIT):")
for i in range(0, len(rec1), 16):
    print(f"  +0x{i:02X}: {' '.join(f'{b:02X}' for b in rec1[i:i+16]):48s} | {''.join(chr(b) if 32<=b<127 else '.' for b in rec1[i:i+16])}")

print("\nMatt #2 (St. Albert - Dallas Stars backup):")
for i in range(0, len(rec2), 16):
    print(f"  +0x{i:02X}: {' '.join(f'{b:02X}' for b in rec2[i:i+16]):48s} | {''.join(chr(b) if 32<=b<127 else '.' for b in rec2[i:i+16])}")
