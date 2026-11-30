import struct, ctypes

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

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytearray(out[:r])

# Apply patch to Murray's record @ 209030
# Byte 14: 0x9e -> 0x81
# Byte 15: 0x1e -> 0xbd
# Byte 23: 0x00 -> 0x20
rec_start = 209030
assert dec[rec_start+14] == 0x9e, f"Byte 14 expected 0x9e, got {dec[rec_start+14]:02x}"
assert dec[rec_start+15] == 0x1e, f"Byte 15 expected 0x1e, got {dec[rec_start+15]:02x}"
assert dec[rec_start+23] == 0x00, f"Byte 23 expected 0x00, got {dec[rec_start+23]:02x}"

dec[rec_start+14] = 0x81
dec[rec_start+15] = 0xbd
dec[rec_start+23] = 0x20

print("Patch applied to decompressed buffer.")

# Compress with Leviathan lv9
comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_lev = oo.OodleLZ_Compress(13, bytes(dec), uncomp, comp_buf, 9, None, None, None, None, 0)
print(f"Patched block Leviathan lv9 size: {r_lev} (slot limit {56436}, margin {56436 - r_lev} bytes)")

# Test round-trip
payload = bytes(comp_buf[:r_lev]) + b'\x00' * (56436 - r_lev)
out_test = ctypes.create_string_buffer(uncomp)
r_dec = oo.OodleLZ_Decompress(payload, len(payload), out_test, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r_dec == uncomp, f"Decompress failed: {r_dec}"
assert bytes(out_test[:r_dec]) == bytes(dec), "Decompressed buffer mismatch!"
print("Round-trip test: 100% SUCCESS!")
