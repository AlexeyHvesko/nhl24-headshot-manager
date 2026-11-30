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

# Read original Block 0 from cas_01.cas
with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
assert uncomp == 262144
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == uncomp, f"Decompression failed: {r}"
dec = bytearray(out[:r])

# Patch Matt Murray: offset 209030
# Byte 14: 0x81, Byte 15: 0xbd (artid = 890)
# Byte 23: 0x20 (hasportrait = 1)
rec_start = 209030
dec[rec_start+14] = 0x81
dec[rec_start+15] = 0xbd
dec[rec_start+23] = 0x20

# Compress with Kraken (codec 8), level 8
comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 8, None, None, None, None, 0)
print(f"Kraken lv8 payload size: {r_k} bytes (target slot: 56436 bytes, padding needed: {56436 - r_k})")
assert r_k <= 56436, f"Payload {r_k} exceeds slot 56436!"

# Construct exact 56444-byte block:
# Header: 4 bytes uncomp (262144), 1 byte flags (0x11), 1 byte codec (0x70 = Kraken), 2 bytes comp (56436)
hdr = struct.pack('>IBBH', 262144, 0x11, 0x70, 56436)
payload = bytes(comp_buf[:r_k]) + b'\x00' * (56436 - r_k)
full_block = hdr + payload
assert len(full_block) == 56444, f"Block size is {len(full_block)}, expected 56444"

# Verify decompression of full_block
out_verify = ctypes.create_string_buffer(uncomp)
r_verify = oo.OodleLZ_Decompress(full_block[8:], len(full_block)-8, out_verify, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r_verify == uncomp, f"Verification failed: {r_verify}"
assert bytes(out_verify[:r_verify]) == dec, "Verification byte mismatch!"
print("Decompression verification PASSED! Decoded buffer exactly matches patched data.")

# Save to tools\mods\headshot_murray_roster.bin
save_path = r'E:\NHL24PC\tools\mods\headshot_murray_roster.bin'
with open(save_path, 'wb') as f:
    f.write(full_block)

sha1_new = hashlib.sha1(full_block).hexdigest()
print(f"Saved {len(full_block)} bytes to {save_path}")
print(f"NEW ROSTER BLOCK SHA-1: {sha1_new}")
