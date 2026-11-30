import ctypes, struct
from PIL import Image

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
offset = 198160206 + 856 + 153

with open(cas_path, 'rb') as f:
    f.seek(offset)
    raw = f.read(28918)

uncomp = 180224
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(raw, len(raw), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
data = bytes(out[:r])

print(f"Decompressed: {len(data)} bytes")
with open(r'E:/NHL24PC/tools/p890_texture.bin', 'wb') as f:
    f.write(data)

# Let's inspect the first 128 bytes of the decompressed texture
print("First 64 bytes of decompressed texture data:")
print(' '.join(f'{b:02X}' for b in data[:64]))
ascii_repr = ''.join(chr(b) if 32<=b<127 else '.' for b in data[:64])
print("ASCII:", ascii_repr)
