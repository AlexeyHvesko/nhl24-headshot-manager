import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

hdr = blk[:8]
payload = blk[8:]
print("Original Header:", hdr.hex(' '))
print("Payload length:", len(payload))
print("First 16 bytes of payload:", payload[:16].hex(' '))
print("Last 16 bytes of payload:", payload[-16:].hex(' '))

# Now let's see what happens if we decompress with exact length:
uncomp = struct.unpack('>I', hdr[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(payload, len(payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
print(f"Decompressed orig: {r} bytes")

# What if we pass only 56419 bytes of original payload? Does it fail?
r_cut = oo.OodleLZ_Decompress(payload[:56419], 56419, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
print(f"Decompressed cut orig (56419 bytes): {r_cut}")
