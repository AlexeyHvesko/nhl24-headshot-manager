import os, struct, ctypes, hashlib

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\tools\p26034_orig_decomp.bin', 'rb') as f:
    orig_dec = f.read()
orig_dec_sha1 = hashlib.sha1(orig_dec).hexdigest()
print(f"Target orig_dec SHA-1: {orig_dec_sha1}")

with open(r'E:\NHL24PC\user\mods_backup\headshot\p26034_orig_block.bin', 'rb') as f:
    orig_blk_sig = f.read(32)

# 1. Fast binary search for orig_blk_sig across all .cas files in game-UPDATE
upd_dir = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout'
for r, d, files in os.walk(upd_dir):
    for fn in files:
        if fn.endswith('.cas'):
            fp = os.path.join(r, fn)
            with open(fp, 'rb') as h:
                data = h.read()
            pos = data.find(orig_blk_sig)
            if pos != -1:
                print(f"EXACT COMPRESSED BLOCK MATCH in {fp} @ {pos}!")
            
            # Also scan all 180224 blocks (00 02 c0 00 11 70) in nhl_installpackage_02!
            if 'nhl_installpackage_02' in fp:
                print(f"Scanning all 180224 blocks in {fp}...")
                idx = 0
                cnt = 0
                while True:
                    idx = data.find(b'\x00\x02\xc0\x00\x11', idx)
                    if idx == -1: break
                    u, fl, cod, c16 = struct.unpack('>IBBH', data[idx:idx+8])
                    comp = ((cod & 0x0F) << 16) | c16
                    if 1000 < comp < 180224 and idx + 8 + comp <= len(data):
                        out = ctypes.create_string_buffer(180224)
                        res = oo.OodleLZ_Decompress(data[idx+8:idx+8+comp], comp, out, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
                        if res == 180224:
                            cnt += 1
                            if bytes(out[:180224]) == orig_dec:
                                print(f"  DECOMPRESSED EXACT MATCH in {fp} @ {idx}, comp={comp}!")
                    idx += 1
                print(f"  Checked {cnt} 180224-byte blocks in {fp}")
