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

rec_start = 209030
dec[rec_start+14] = 0x81
dec[rec_start+15] = 0xbd
dec[rec_start+23] = 0x20

comp_buf = ctypes.create_string_buffer(uncomp * 2)
# Kraken level 8 (compressor 8)
r_k = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 8, None, None, None, None, 0)
k_stream = bytes(comp_buf[:r_k])
print(f"Kraken lv8 size: {r_k}")

# Test A: Decompress exact k_stream (length 56419)
out_a = ctypes.create_string_buffer(uncomp)
r_a = oo.OodleLZ_Decompress(k_stream, len(k_stream), out_a, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
print(f"Test A (exact {len(k_stream)}B): decompressed {r_a} bytes, matches={bytes(out_a[:r_a]) == dec}")

# Test B: Pad k_stream with 17 zeros to 56436, and decompress with compLen = 56436
padded_zeros = k_stream + b'\x00' * (56436 - len(k_stream))
out_b = ctypes.create_string_buffer(uncomp)
r_b = oo.OodleLZ_Decompress(padded_zeros, len(padded_zeros), out_b, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
print(f"Test B (padded with zeros to 56436B): decompressed {r_b} bytes, matches={bytes(out_b[:r_b]) == dec}")

# Test C: What if fuzzSafe = 0 or 1, checkThreadPhase = 0?
for fuzz in [0, 1]:
    for check in [0, 1, 2, 3]:
        out_c = ctypes.create_string_buffer(uncomp)
        r_c = oo.OodleLZ_Decompress(padded_zeros, len(padded_zeros), out_c, uncomp, fuzz, 0, 0, None, 0, None, None, None, 0, check)
        print(f"Test C (fuzz={fuzz}, check={check}): decompressed {r_c} bytes, matches={bytes(out_c[:r_c]) == dec}")
