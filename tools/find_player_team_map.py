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

# Print league names if present in Chunk 185
b_teams = dec_blk(5299539) + dec_blk(5338079)
# Walk teams at stride 944 from Dallas Stars (241958)
start = 241958 % 944
teams_sample = []
for off in range(start, len(b_teams) - 944, 944):
    name = b_teams[off:off+32].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    abbr = b_teams[off+32:off+48].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    if name and abbr and abbr.isupper():
        tid_b = b_teams[off+77:off+85]
        teams_sample.append((off // 944, name, abbr, tid_b.hex(" ")))
print(f"Found {len(teams_sample)} teams in 5299539+5338079:")
for t in teams_sample[:10]:
    print(" ", t)
for t in teams_sample:
    if t[1] in ("Dallas Stars", "Texas Stars", "Edmonton Oilers"):
        print("  TARGET:", t)
