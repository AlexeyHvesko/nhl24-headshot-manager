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
dec = bytearray()
pos = 4379969
for _ in range(2):
    unc = int.from_bytes(data[pos:pos+4], "big")
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    dst = (ctypes.c_ubyte * unc)()
    src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
    oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
    dec.extend(bytes(dst))
    pos += 8 + comp

base = 209030 % 180
for name in [b"McDavid", b"Ovechkin", b"Crosby", b"Matthews", b"Poirier", b"Matx", b"Matt"]:
    idx = 0
    while True:
        idx = dec.find(name, idx)
        if idx == -1: break
        k = (idx - base) // 180
        off = base + k * 180
        rec = dec[off:off+180]
        fname = rec[61:91].split(b'\x00', 1)[0].decode('latin1', 'replace')
        lname = rec[91:121].split(b'\x00', 1)[0].decode('latin1', 'replace')
        v10, v12, v14 = struct.unpack_from("<HHH", rec, 10)
        v24, v26 = struct.unpack_from("<HH", rec, 24)
        print(f"{fname:12s} {lname:12s} @ {off:6d}: +10={v10:5d} +12={v12:5d} +14={v14:5d} +24={v24:5d} +26={v26:5d} | +143={rec[143]:02x} +178={rec[178]:02x}")
        idx += len(name)
