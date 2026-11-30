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

# Let's inspect the sections in Chunk 185
# Find all table markers or 4-letter shortnames in Chunk 185
print(f"Chunk 185 total size: {len(full_decomp):,} bytes")

# Earlier we saw in Chunk 185:
# ubPc was exhibitionplayerbiotable
# KdqM was customplayerbiotable
# BGwe was playernames
pos_ubPc = full_decomp.find(b'ubPc')
pos_KdqM = full_decomp.find(b'KdqM')
pos_BGwe = full_decomp.find(b'BGwe')

print(f"Shortname ubPc (exhibitionplayerbiotable): {pos_ubPc}")
print(f"Shortname KdqM (customplayerbiotable): {pos_KdqM}")
print(f"Shortname BGwe (playernames): {pos_BGwe}")

# Let's find what comes immediately before the first player record in that block
pos2 = 1519811
# Look backwards from pos2 to find preceding table header or record length
print("\nScanning backwards from Matt Murray #2 (1519811):")
for step in range(100, 3000, 100):
    sub = full_decomp[pos2-step:pos2-step+50]
    # Check if there are ASCII strings or table identifiers
    asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in sub)
    if any(k in asc for k in ['table', 'Short', 'ubPc', 'KdqM', 'Name', 'ID', 'Team']):
        print(f"  -step {step} (@{pos2-step}): {asc}")
