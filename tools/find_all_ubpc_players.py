import ctypes, struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"
oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

data = open(CAS02, "rb").read()
# Find all Oodle blocks in Chunk 185 (from 3599191) that contain player names like McDavid, Crosby, Ovechkin, Murray
pos = 3599191
while pos + 8 <= len(data):
    unc = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    if 0 < unc <= 0x100000 and codec == 0x70 and flag_hi in (0x10, 0x11) and pos + 8 + comp <= len(data):
        dst = (ctypes.c_ubyte * unc)()
        src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
        if oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0) == unc:
            bdec = bytes(dst)
            for t in [b"McDavid", b"Ovechkin", b"Crosby", b"Murray"]:
                idx = bdec.find(t)
                if idx != -1:
                    print(f"Block @{pos} (unc={unc}, comp={comp}) has {t.decode()} at {idx}")
            pos += 8 + comp
            continue
    pos += 1
