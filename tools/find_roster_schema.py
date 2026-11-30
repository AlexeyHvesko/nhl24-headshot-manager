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

# 1. Check XML in early blocks (3678800, 3692121, 3704007) for teamid / leagueid tables
for pos in [3678800, 3692121, 3704007]:
    b = dec_blk(pos)
    txt = b.decode("latin1", "replace")
    for m_name in ["teamid", "leagueid", "exhibitionteams", "exhibitionplayers", "roster"]:
        i = txt.find(m_name)
        if i != -1:
            print(f"XML @{pos} has '{m_name}' at {i}: {txt[max(0,i-40):i+120].replace(chr(10),' ')}")

# 2. Check Block 5427744 around 116804 (26034 = Matt Murray)
b542 = dec_blk(5427744)
print("\nBlock 5427744 around 116804 (40B stride):")
for k in range(-2, 3):
    off = 116804 + k * 40
    gid = struct.unpack_from("<I", b542, off)[0]
    print(f"  k={k:+d} gid={gid:5d}: {b542[off:off+40].hex(' ')}")
