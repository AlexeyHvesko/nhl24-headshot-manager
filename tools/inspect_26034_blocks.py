import ctypes
import struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"

oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

data = open(CAS02, "rb").read()
for blk_off, hit in [(4764288, 4580), (5168408, 118734), (5427744, 116804), (5962896, 107818)]:
    unc = int.from_bytes(data[blk_off:blk_off+4], "big")
    comp = int.from_bytes(data[blk_off+6:blk_off+8], "big")
    dst = (ctypes.c_ubyte * unc)()
    src = (ctypes.c_ubyte * comp).from_buffer_copy(data[blk_off+8:blk_off+8+comp])
    oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
    bdec = bytes(dst)
    # Find nearest table header before blk_off in cas_02 or just print context around hit
    s = max(0, hit - 40)
    e = min(len(bdec), hit + 80)
    ctx = bdec[s:e]
    print(f"=== Block @{blk_off} hit={hit} ===")
    print("  hex:", ctx.hex(" "))
    # check if 7838 (9e 1e) is nearby
    if b"\x9e\x1e" in bdec[max(0, hit-200):min(len(bdec), hit+200)]:
        print("  !!! FOUND 9e 1e (7838) NEARBY !!!")
