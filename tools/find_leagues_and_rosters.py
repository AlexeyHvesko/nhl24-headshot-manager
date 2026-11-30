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
def dec_blk(pos):
    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", data[pos:pos+8])
    comp = ((codec & 0x0F) << 16) | c16
    out = ctypes.create_string_buffer(unc)
    oo.OodleLZ_Decompress(data[pos+8:pos+8+comp], comp, out, unc, 1, 0, 0, None, 0, None, None, None, 0, 3)
    return bytes(out[:unc])

# Search for "National Hockey League" or "American Hockey League" in Chunk 185
pos = 3599191
while pos + 8 <= len(data):
    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", data[pos:pos+8])
    if 0 < unc <= 0x100000 and (codec & 0xF0) == 0x70 and flag_hi in (0x10, 0x11):
        comp = ((codec & 0x0F) << 16) | c16
        if 0 < comp <= len(data) - pos - 8:
            out = ctypes.create_string_buffer(unc)
            if oo.OodleLZ_Decompress(data[pos+8:pos+8+comp], comp, out, unc, 1, 0, 0, None, 0, None, None, None, 0, 3) == unc:
                bdec = bytes(out[:unc])
                for s in [b"American Hockey League", b"Ontario Hockey League", b"ECHL\x00", b"SHL\x00", b"Liiga\x00"]:
                    idx = bdec.find(s)
                    if idx != -1:
                        print(f"Block @{pos}: found {s} at {idx}")
                pos += 8 + comp
                continue
    pos += 1
