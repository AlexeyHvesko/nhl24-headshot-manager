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

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    orig_op5 = f.read(102976)

# Create patched op5: new_blk0 + blocks 1, 2, 3 from cas_01
patched_op5 = new_blk0 + orig_op5[56444:]
assert len(patched_op5) == 102976

print(f"Patched Op 5 length: {len(patched_op5)}")

# Parse and decompress all 4 blocks of Op 5
p = 0
b_idx = 0
decomp_chunks = []
while p < len(patched_op5):
    hdr = patched_op5[p:p+8]
    uncomp, f1, codec, comp = struct.unpack('>IBBH', hdr)
    blk_payload = patched_op5[p+8 : p+8+comp]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk_payload, len(blk_payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    print(f"Block {b_idx}: uncomp={uncomp}, codec={hex(codec)}, comp={comp}, decomp_r={r}")
    assert r == uncomp, f"Decompression failed for block {b_idx}"
    decomp_chunks.append(bytes(out[:r]))
    p += 8 + comp
    b_idx += 1

full_op5 = b''.join(decomp_chunks)
print(f"Op 5 successfully decompressed! Total size = {len(full_op5)} bytes")

# Check Matt Murray in decompressed Op 5
rec_start = 209030
rec = full_op5[rec_start : rec_start + 180]
print(f"Matt Murray record @ {rec_start}:")
print(f"  artid bytes: {hex(rec[14])} {hex(rec[15])} (expected 0x81 0xbd)")
print(f"  hasportrait: {hex(rec[23])} (expected 0x20)")
assert rec[14] == 0x81 and rec[15] == 0xbd and rec[23] == 0x20
print("SUCCESS: Standalone Op 5 verification PASSED 100%!")
