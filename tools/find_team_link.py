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

b_teams = dec_blk(5299539) + dec_blk(5338079)
# Print all valid teams with their index and league/id bytes
start = 241958 % 944
for off in range(start, len(b_teams) - 944, 944):
    name = b_teams[off:off+32].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    abbr = b_teams[off+32:off+48].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    if name and abbr and abbr.isupper() and all(32 <= ord(c) < 127 for c in name):
        idx = off // 944
        if idx in (252, 253, 256, 257, 261, 262) or "Texas" in name:
            print(f"Team idx={idx:3d}: {name:25s} ({abbr}) | -16..0: {b_teams[off-16:off].hex(' ')}")
