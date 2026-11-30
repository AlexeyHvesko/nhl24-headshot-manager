import struct, json, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\tools\mods\headshot_murray_roster.bin', 'rb') as f:
    new_blk0 = f.read()

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f:
    manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

total_offset = 0
all_decompressed = []
for i, op in enumerate(manifest['chunks'][1]['ops']):
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    
    # If this is Op 5, replace the first 56444 bytes with new_blk0
    if i == 5:
        blk = new_blk0 + blk[56444:]
        print("Op 5 replaced with patched Kraken Block 0!")
    
    p = 0
    sub_idx = 0
    while p < len(blk):
        hdr = blk[p:p+8]
        uncomp, f1, codec, comp = struct.unpack('>IBBH', hdr)
        out = ctypes.create_string_buffer(uncomp)
        r = oo.OodleLZ_Decompress(blk[p+8:p+8+comp], comp, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
        assert r == uncomp, f"Decompression failed in Op {i} sub-block {sub_idx}!"
        all_decompressed.append(bytes(out[:r]))
        p += 8 + comp
        sub_idx += 1
    total_offset += p

full_chunk1 = b''.join(all_decompressed)
print(f"ALL OPS IN CHUNK 1 DECOMPRESSED PERFECTLY! Total decompressed size: {len(full_chunk1)} bytes")

# Check all Murray occurrences in full Chunk 1
import re
murrays = [m.start() for m in re.finditer(b'Murray', full_chunk1)]
print(f"Total 'Murray' names found: {len(murrays)}")
print("EVERY SINGLE BLOCK OF CHUNK 1 VERIFIED 100%!")
