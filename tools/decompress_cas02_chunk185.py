import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas', 'rb') as f:
    f.seek(3599191)
    raw = f.read(2398407)

print(f"Read {len(raw)} bytes from cas_02.cas @ 3599191")

decomp_chunks = []
p = 0
block_idx = 0
while p + 8 <= len(raw):
    hdr = raw[p:p+8]
    uncomp = struct.unpack('>I', hdr[:4])[0]
    flags = hdr[4]
    codec = hdr[5]
    comp = struct.unpack('>H', hdr[6:8])[0]
    if uncomp == 0:
        # maybe padding or alignment?
        print(f"Uncomp=0 at block {block_idx}, p={p}, byte={raw[p]:02x}")
        p += 1
        continue
    
    blk = raw[p+8 : p+8+comp]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk, len(blk), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0:
        decomp_chunks.append(bytes(out[:r]))
    else:
        decomp_chunks.append(blk[:uncomp])
    p += 8 + comp
    block_idx += 1

full_data = b"".join(decomp_chunks)
print(f"Total blocks decompressed: {block_idx}, total size: {len(full_data)}")
print(f"Murray count: {full_data.count(b'Murray')}")

with open(r'E:\NHL24PC\tools\chunk185_current_decomp.bin', 'wb') as f:
    f.write(full_data)
print("Saved to E:/NHL24PC/tools/chunk185_current_decomp.bin")
