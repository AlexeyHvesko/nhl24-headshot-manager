import ctypes, struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"
oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.restype = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

data = open(CAS02, "rb").read()
pos = 3599191
blocks = []
while pos + 8 <= len(data):
    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", data[pos:pos+8])
    if 0 < unc <= 0x100000 and (codec & 0xF0) == 0x70 and flag_hi in (0x10, 0x11):
        comp = ((codec & 0x0F) << 16) | c16
        if 0 < comp <= len(data) - pos - 8:
            out = ctypes.create_string_buffer(unc)
            res = oo.OodleLZ_Decompress(data[pos+8:pos+8+comp], comp, out, unc, 1, 0, 0, None, 0, None, None, None, 0, 3)
            if res == unc:
                bdec = bytes(out[:unc])
                for needle in [b"Texas Stars", b"Dallas Stars", b"Edmonton Oilers", b"National Hockey League"]:
                    idx = bdec.find(needle)
                    if idx != -1:
                        ctx = "".join(chr(b) if 32 <= b < 127 else "." for b in bdec[max(0,idx-32):idx+48])
                        print(f"Block @{pos} (unc={unc}) has {needle.decode()} at {idx}: {ctx}")
                pos += 8 + comp
                continue
    pos += 1
