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
dec = bytes(out[:r])

# Test 1: Leviathan lv9 with zero padding to 56436
comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_lev = oo.OodleLZ_Compress(13, dec, uncomp, comp_buf, 9, None, None, None, None, 0)
lev_payload = bytes(comp_buf[:r_lev])
padded_payload = lev_payload + b'\x00' * (56436 - len(lev_payload))

out_test = ctypes.create_string_buffer(uncomp)
# Decompress with exact padded length
r_decomp = oo.OodleLZ_Decompress(padded_payload, len(padded_payload), out_test, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
print(f"Leviathan padded to 56436 -> decompress result: {r_decomp} (expected {uncomp})")
print("Matches original exactly:", bytes(out_test[:r_decomp]) == dec)

# Test 2: Kraken lv8 or lv7 to see if we get exact 56436 or <= 56436
for lvl in [5, 6, 7, 8, 9]:
    r_k = oo.OodleLZ_Compress(8, dec, uncomp, comp_buf, lvl, None, None, None, None, 0)
    print(f"Kraken lv{lvl}: size = {r_k}")
