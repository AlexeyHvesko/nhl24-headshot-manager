import os, struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\tools\p26034_orig_decomp.bin', 'rb') as f:
    orig_dec = f.read()

# Search ALL .cas in game-UPDATE for any 180224-byte block matching orig_dec
upd_dir = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout'
for r, d, files in os.walk(upd_dir):
    for fn in files:
        if fn.endswith('.cas'):
            fp = os.path.join(r, fn)
            with open(fp, 'rb') as h:
                data = h.read()
            idx = 0
            while True:
                idx = data.find(b'\x00\x02\xc0\x00\x11', idx)
                if idx == -1: break
                u, fl, cod, c16 = struct.unpack('>IBBH', data[idx:idx+8])
                comp = ((cod & 0x0F) << 16) | c16
                if 1000 < comp < 180224 and idx + 8 + comp <= len(data):
                    out = ctypes.create_string_buffer(180224)
                    res = oo.OodleLZ_Decompress(data[idx+8:idx+8+comp], comp, out, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
                    if res == 180224 and bytes(out[:180224]) == orig_dec:
                        print(f"MATCH IN GAME-UPDATE: {fp} @ {idx}, comp={comp}!")
                idx += 1
print("Done scanning game-UPDATE.")
