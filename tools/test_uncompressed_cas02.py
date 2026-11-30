import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    orig_blk0 = f.read()

uncomp = 262144
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(orig_blk0[8:], len(orig_blk0)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == uncomp
dec = bytearray(out[:r])

rec_start = 209030
assert dec[rec_start+14] == 0x9e and dec[rec_start+15] == 0x1e
dec[rec_start+14] = 0x7a
dec[rec_start+15] = 0x03

# Uncompressed Frostbite CAS block header (same as Op 6 in rus_blr_eu160_v5.dat):
# 00 04 00 00 (262144) | 00 (flags=uncompressed) | 74 (or 70?) | 00 00
# Let's match Op 6 byte-for-byte: 00 04 00 00 00 74 00 00
raw_hdr = bytes.fromhex('0004000000740000')
uncomp_blk0 = raw_hdr + bytes(dec)
assert len(uncomp_blk0) == 262152

cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
with open(cas02_path, 'rb') as f:
    cas02 = f.read()

# Find current Block 0 size at 4379969
cur_u, cur_fl, cur_cod, cur_c16 = struct.unpack('>IBBH', cas02[4379969 : 4379969+8])
cur_blk0_len = 8 + cur_u if cur_fl == 0 else 8 + (((cur_cod & 0x0F) << 16) | cur_c16)
print(f"Current Block 0 in cas_02 len: {cur_blk0_len}")

new_cas02 = cas02[:4379969] + uncomp_blk0 + cas02[4379969 + cur_blk0_len:]
chunk1_off = 3599191
chunk1_new_size = len(new_cas02) - chunk1_off
print(f"New cas_02 size: {len(new_cas02)}, Chunk 1 size: {chunk1_new_size} (0x{chunk1_new_size:08x})")

# Verify all blocks in Chunk 1
chunk1_data = new_cas02[chunk1_off:]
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
        assert rv == u, f"Failed at blk {blk_cnt}"
        p += 8 + c
    blk_cnt += 1
print(f"Verified ALL {blk_cnt} blocks in Chunk 1 ({p}/{len(chunk1_data)} bytes)! 0 errors!")

with open(cas02_path, 'wb') as f:
    f.write(new_cas02)

toc_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\globals.toc'
with open(toc_path, 'r+b') as f:
    f.seek(7408)
    entry = f.read(12)
    new_entry = entry[:8] + struct.pack('>I', chunk1_new_size)
    f.seek(7408)
    f.write(new_entry)
    print(f"Updated globals.toc @ 7408: {new_entry.hex()}")
