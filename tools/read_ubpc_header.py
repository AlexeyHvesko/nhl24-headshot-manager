import ctypes
import struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"

data = open(CAS02, "rb").read()
for tag in [b"ubPc", b"lOnr", b"SvcL", b"pPaD", b"CbNl", b"wBIz"]:
    idx = data.find(tag)
    print(f"RAW {tag.decode()}: {idx}")

# Also check decompressed blocks before 4379969 if any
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

pos = 3599191
while pos + 8 <= 4379969:
    unc = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    if 0 < unc <= 0x100000 and codec == 0x70 and flag_hi in (0x10, 0x11) and pos + 8 + comp <= len(data):
        dst = (ctypes.c_ubyte * unc)()
        src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
        res = oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
        if res == unc:
            bdec = bytes(dst)
            for tag in [b"ubPc", b"lOnr", b"SvcL", b"pPaD", b"CbNl", b"wBIz"]:
                i = bdec.find(tag)
                if i != -1:
                    print(f"BLK @{pos} {tag.decode()} at {i}")
                    if tag == b"lOnr":
                        print("  lOnr ctx:", bdec[max(0,i-16):i+32].hex(" "))
            pos += 8 + comp
            continue
    pos += 1
