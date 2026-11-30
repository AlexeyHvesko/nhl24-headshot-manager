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

print(f"Original block decompressed size: {len(dec)}")
print(f"Original slot size: 56444 (comp = 56436)")

# Test recompressing original
comp_buf = ctypes.create_string_buffer(uncomp * 2)
# Leviathan = 13 (0x0d or 0x71 is codec byte. In OodleLZ_Compress: 8=Kraken, 13=Leviathan)
# Let's test Kraken (8) level 9 (optimal)
r_kraken = oo.OodleLZ_Compress(8, bytes(dec), uncomp, comp_buf, 9, None, None, None, None, 0)
print(f"Kraken lv9 recompressed size: {r_kraken} (limit {56436}, diff {r_kraken - 56436})")

r_leviathan = oo.OodleLZ_Compress(13, bytes(dec), uncomp, comp_buf, 9, None, None, None, None, 0)
print(f"Leviathan lv9 recompressed size: {r_leviathan} (limit {56436}, diff {r_leviathan - 56436})")
