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

b1 = dec_blk(5299539)
b2 = dec_blk(5338079)

for name, blk, off in [("Dallas Stars", b1, 241958), ("Edmonton Oilers", b1, 242902), ("Texas Stars", b2, 4830)]:
    print(f"=== {name} ===")
    print("  -32..0 :", blk[off-32:off].hex(" "))
    print("  +32..80:", blk[off+32:off+80].hex(" "))
    # check uint16/uint32 before name
    for d in [-32, -28, -24, -20, -16, -12, -8, -4]:
        u16 = struct.unpack_from("<H", blk, off + d)[0]
        print(f"    {d:+3d}: u16={u16} (0x{u16:04x})")
