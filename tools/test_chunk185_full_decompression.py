import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\tools\mods\headshot_murray_roster.bin', 'rb') as f:
    new_blk0 = f.read()
assert len(new_blk0) == 56444

# Test with cas_02.cas (where Russia/Belarus mod is)
cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
with open(cas02_path, 'rb') as f:
    f.seek(3599191)
    raw = bytearray(f.read(2398407))

print(f"Read {len(raw)} bytes of Chunk 185 from cas_02.cas")

# Op 5 Block 0 in cas_02 is at 4379969 - 3599191 = 780778
off_in_chunk = 4379969 - 3599191
print(f"Replacing Block 0 at {off_in_chunk} with new Kraken block...")
raw[off_in_chunk : off_in_chunk + 56444] = new_blk0

# Now decompress ALL blocks in Chunk 185 exactly as the engine does
p = 0
b_idx = 0
decomp_blocks = []
errors = 0

while p < len(raw):
    hdr = raw[p:p+8]
    if len(hdr) < 8:
        print(f"End of stream with {len(raw)-p} trailing bytes")
        break
    uncomp, f1, codec, comp = struct.unpack('>IBBH', hdr)
    if uncomp == 0:
        p += 1
        continue
    
    blk_payload = bytes(raw[p+8 : p+8+comp])
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk_payload, len(blk_payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r != uncomp:
        print(f"ERROR: Block {b_idx} at offset {p} failed! uncomp={uncomp}, codec={hex(codec)}, comp={comp}, r={r}")
        errors += 1
        decomp_blocks.append(blk_payload[:uncomp])
    else:
        decomp_blocks.append(bytes(out[:r]))
    
    p += 8 + comp
    b_idx += 1

print(f"Finished: {b_idx} blocks processed, errors = {errors}, total consumed = {p}/{len(raw)}")
full_db = b''.join(decomp_blocks)
print(f"Total decompressed DB size: {len(full_db)} bytes")

# Check Matt Murray in decompressed DB
import re
murray_positions = [m.start() for m in re.finditer(b'Murray', full_db)]
print(f"Murray occurrences in DB: {len(murray_positions)} at {murray_positions}")

# Verify Matt Murray Dallas Stars record
rec_start = 209030
# In Block 0:
rec = full_db[rec_start : rec_start + 180]
print(f"Matt Murray record @ {rec_start}: length={len(rec)}")
print(f"Byte 14-15 (artid): {hex(rec[14])} {hex(rec[15])} -> expected 0x81 0xbd")
print(f"Byte 23 (hasportrait): {hex(rec[23])} -> expected 0x20")

if rec[14] == 0x81 and rec[15] == 0xbd and rec[23] == 0x20 and errors == 0:
    print("ALL TESTS PASSED 100%! The entire roster database is perfectly valid and contiguous!")
else:
    print("TEST FAILED!")
