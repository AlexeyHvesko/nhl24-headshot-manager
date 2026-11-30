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

with open(CAS02, "rb") as f:
    f.seek(4379969)
    data = f.read(60000)

unc = int.from_bytes(data[0:4], "big")
comp = int.from_bytes(data[6:8], "big")
dst = (ctypes.c_ubyte * unc)()
src = (ctypes.c_ubyte * comp).from_buffer_copy(data[8:8+comp])
oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
dec = bytes(dst)

rec = dec[209030:209030+180]
print("Matt Murray (209030) 180 bytes:")
for i in range(0, 180, 16):
    chunk = rec[i:i+16]
    hex_s = " ".join(f"{b:02x}" for b in chunk)
    asc_s = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
    print(f"  +{i:3d} (0x{i:02x}): {hex_s:<48} {asc_s}")

# Check all uint16 values in rec
print("\nInteresting uint16_le in rec:")
for i in range(0, 179, 2):
    v = struct.unpack_from("<H", rec, i)[0]
    if v != 0 and (i < 30 or i >= 120):
        print(f"  +{i:3d}: {v} (0x{v:04x})")
