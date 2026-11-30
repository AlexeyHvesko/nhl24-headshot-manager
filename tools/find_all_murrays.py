import struct, json, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f:
    manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

op_blocks = []
decomp_blocks = []

for i, op in enumerate(manifest['chunks'][1]['ops']):
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    dec = bytes(out[:r]) if r > 0 else blk[8:8+uncomp]
    decomp_blocks.append(dec)
    op_blocks.append((i, op[0], op[1], op[2], len(dec)))

full_decomp = b"".join(decomp_blocks)
print(f"full_decomp len: {len(full_decomp)}")

# Let's find all occurrences of b'Murray' and examine the record boundaries
pos = 0
while True:
    pos = full_decomp.find(b'Murray', pos)
    if pos == -1:
        break
    # Which block did this come from?
    block_idx = pos // 262144
    rel_in_block = pos % 262144
    ctx = full_decomp[max(0, pos-60) : pos+60]
    print(f"Murray @ {pos} (block {block_idx}, rel {rel_in_block}): {ctx}")
    pos += 1
