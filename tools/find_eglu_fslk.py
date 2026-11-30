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
# Search for table directory in Chunk 185 header (around 3599191..3749546) or raw
for tag in [b"fsLK", b"kOtt", b"eGlu", b"ubPc"]:
    i = data.find(tag, 3599191)
    print(f"RAW {tag.decode()}: {i}")

# Also check uncompressed tail/header blocks for fsLK (TXT_LEAGUE or National Hockey League)
pos = 3599191
while pos + 8 <= len(data):
    unc, flag_hi, codec, c16 = struct.unpack(">IBBH", data[pos:pos+8])
    if 0 < unc <= 0x100000 and (codec & 0xF0) == 0x70 and flag_hi in (0x10, 0x11):
        comp = ((codec & 0x0F) << 16) | c16
        if 0 < comp <= len(data) - pos - 8:
            out = ctypes.create_string_buffer(unc)
            if oo.OodleLZ_Decompress(data[pos+8:pos+8+comp], comp, out, unc, 1, 0, 0, None, 0, None, None, None, 0, 3) == unc:
                bdec = bytes(out[:unc])
                for s in [b"TXT_LEAGUE_NHL", b"fsLK", b"eGlu"]:
                    idx = bdec.find(s)
                    if idx != -1:
                        print(f"BLK @{pos}: {s.decode()} at {idx}")
                pos += 8 + comp
                continue
    pos += 1
