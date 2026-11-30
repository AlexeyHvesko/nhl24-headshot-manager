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

with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == uncomp
dec = bytearray(out[:r])

# Matt Murray (DAL) is at 209030
# Change ONLY bytes 14..16 from 0x9e, 0x1e (7838) to 0x7a, 0x03 (890)
rec_start = 209030
assert dec[rec_start+14] == 0x9e and dec[rec_start+15] == 0x1e, "Unexpected original bytes!"

dec[rec_start+14] = 0x7a
dec[rec_start+15] = 0x03

# Compress with Kraken lv8
comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 8, None, None, None, None, 0)
assert r_k <= 56436, f"Compressed size {r_k} exceeds 56436!"

hdr = struct.pack('>IBBH', 262144, 0x11, 0x70, 56436)
payload = bytes(comp_buf[:r_k]) + b'\x00' * (56436 - r_k)
full_block = hdr + payload
assert len(full_block) == 56444

# Verify decompression
out_test = ctypes.create_string_buffer(uncomp)
r_test = oo.OodleLZ_Decompress(full_block[8:], len(full_block)-8, out_test, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r_test == uncomp
assert bytes(out_test[:r_test]) == dec
print("Decompression test PASSED 100%!")

# Save to tools\mods\headshot_murray_roster.bin
save_path = r'E:\NHL24PC\tools\mods\headshot_murray_roster.bin'
with open(save_path, 'wb') as f:
    f.write(full_block)

sha1_val = hashlib.sha1(full_block).hexdigest()
print(f"Saved {save_path}, SHA-1: {sha1_val}")
