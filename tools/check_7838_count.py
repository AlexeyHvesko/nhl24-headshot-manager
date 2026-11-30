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
    data = f.read(120000)

dec = bytearray()
pos = 0
for b in range(2):
    unc = int.from_bytes(data[pos:pos+4], "big")
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    dst = (ctypes.c_ubyte * unc)()
    src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
    oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
    dec.extend(bytes(dst))
    pos += 8 + comp

base = 209030 % 180
cnt = 0
cnt_7838 = 0
for off in range(base, len(dec) - 180, 180):
    rec = dec[off:off+180]
    if 65 <= rec[61] <= 122:
        cnt += 1
        v14 = struct.unpack_from("<H", rec, 14)[0]
        if v14 == 7838:
            cnt_7838 += 1
print(f"Total records in Block 0+1: {cnt}, +14 == 7838: {cnt_7838}")

for target in [b"McDavid", b"Ovechkin", b"Poirier", b"Murray"]:
    idx = 0
    while True:
        idx = dec.find(target, idx)
        if idx == -1:
            break
        k = (idx - base) // 180
        off = base + k * 180
        rec = dec[off:off+180]
        fname = rec[61:91].split(b'\x00', 1)[0].decode('latin1', 'replace')
        lname = rec[91:121].split(b'\x00', 1)[0].decode('latin1', 'replace')
        v12 = struct.unpack_from("<H", rec, 12)[0]
        v14 = struct.unpack_from("<H", rec, 14)[0]
        v24 = struct.unpack_from("<H", rec, 24)[0]
        v26 = struct.unpack_from("<H", rec, 26)[0]
        print(f"{fname} {lname} (off={off}): +12={v12}, +14={v14}, +24={v24}, +26={v26}")
        idx += len(target)
