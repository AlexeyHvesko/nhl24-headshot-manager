import struct, ctypes, hashlib

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64
]

# 1. Restore cas_01.cas roster block to original
with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    orig_blk0 = f.read()
assert len(orig_blk0) == 56444

cas01_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas'
with open(cas01_path, 'r+b') as f:
    f.seek(113070525)
    f.write(orig_blk0)
print("1. Restored cas_01.cas @ 113070525 to original.")

# 2. Build exact Kraken block (no zero padding!)
uncomp = 262144
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(orig_blk0[8:], len(orig_blk0)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == uncomp
dec = bytearray(out[:r])

rec_start = 209030
assert dec[rec_start+14] == 0x9e and dec[rec_start+15] == 0x1e
dec[rec_start+14] = 0x7a
dec[rec_start+15] = 0x03

comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 8, None, None, None, None, 0)
print(f"2. Kraken lv8 exact size: {r_k} bytes (original slot was 56436, diff = {r_k - 56436})")

hdr = struct.pack('>IBBH', uncomp, 0x11, 0x70, r_k)
exact_blk0 = hdr + bytes(comp_buf[:r_k])

# 3. Rebuild cas_02.cas without padding
cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
# Let's read original cas_02 up to 4379969, then exact_blk0, then original cas_02 after 4379969 + 56444
# Wait: current cas_02 might already have size 5997598. Let's check!
with open(cas02_path, 'rb') as f:
    cas02_data = f.read()

print(f"3. Current cas_02 size: {len(cas02_data)}")
assert len(cas02_data) == 5997598, f"Unexpected cas_02 size: {len(cas02_data)}"

new_cas02 = cas02_data[:4379969] + exact_blk0 + cas02_data[4379969 + 56444:]
diff_bytes = len(cas02_data) - len(new_cas02)
print(f"   New cas_02 size: {len(new_cas02)} (diff = -{diff_bytes} bytes)")

# Verify Chunk 1 in new_cas02 decompresses completely!
chunk1_off = 3599191
chunk1_new_size = 2398407 - diff_bytes
chunk1_data = new_cas02[chunk1_off:]
assert len(chunk1_data) == chunk1_new_size

p = 0
blk_cnt = 0
while p < len(chunk1_data):
    u, fl, codec, c16 = struct.unpack('>IBBH', chunk1_data[p:p+8])
    if fl == 0x00:
        p += 8 + u
    else:
        c = ((codec & 0x0F) << 16) | c16
        out_v = ctypes.create_string_buffer(u)
        rv = oo.OodleLZ_Decompress(chunk1_data[p+8:p+8+c], c, out_v, u, 1, 0, 0, None, 0, None, None, None, 0, 3)
        assert rv == u, f"Decompression failed at blk {blk_cnt} (p={p}): rv={rv}, expected={u}"
        p += 8 + c
    blk_cnt += 1
print(f"   Verified ALL {blk_cnt} blocks of Chunk 1 in new_cas02 ({p}/{len(chunk1_data)} bytes)! 0 errors!")

with open(cas02_path, 'wb') as f:
    f.write(new_cas02)

# 4. Update globals.toc Chunk 1 size at offset 7408 + 8 = 7416
toc_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\globals.toc'
with open(toc_path, 'r+b') as f:
    f.seek(7408)
    entry = f.read(12)
    print(f"4. Current globals.toc @ 7408: {entry.hex()}")
    assert entry[:8] == bytes.fromhex('000100020036eb57'), f"Unexpected TOC entry: {entry.hex()}"
    new_entry = entry[:8] + struct.pack('>I', chunk1_new_size)
    f.seek(7408)
    f.write(new_entry)
    print(f"   Updated globals.toc @ 7408: {new_entry.hex()}")

print("\nDONE! Zero-padding completely eliminated.")
