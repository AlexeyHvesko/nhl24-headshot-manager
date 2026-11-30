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
pos = 3715386
unc = int.from_bytes(data[pos:pos+4], "big")
comp = int.from_bytes(data[pos+6:pos+8], "big")
dst = (ctypes.c_ubyte * unc)()
src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
bdec = bytes(dst)

# Find start of ubPc field descriptors around 210400..212000
# Each entry is 16 bytes: 4B name, 4B depth_bits, 4B type, 4B bit_offset
# Let's scan backwards from 210460 (pPaD)
start = 210460
while start >= 16 and bdec[start-16:start-12].isalpha():
    start -= 16
print(f"Table fields start around {start}:")
fields = []
p = start
while p + 16 <= len(bdec):
    name_b = bdec[p:p+4]
    if not all(65 <= c <= 122 or 48 <= c <= 57 for c in name_b):
        break
    depth, ftype, bit_off = struct.unpack_from("<III", bdec, p + 4)
    fields.append((name_b.decode(), depth, ftype, bit_off))
    p += 16

fields.sort(key=lambda x: x[3])
for name, depth, ftype, bit_off in fields:
    byte_off = bit_off // 8
    rem_bit = bit_off % 8
    print(f"  {name} | bit={bit_off:4d} (byte +{byte_off:3d}.{rem_bit}) | depth={depth:3d} | type={ftype}")
