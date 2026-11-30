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

# Check team_id in Block 5299539+5338079: look at -14..-10 before team name!
b_teams = dec_blk(5299539) + dec_blk(5338079)
# Dallas Stars was at 241958, Texas Stars at 262144 + 4830 = 266974
for name, off in [("Dallas Stars", 241958), ("Edmonton Oilers", 242902), ("Texas Stars", 262144 + 4830)]:
    # Check uint16/uint32 in -20..0
    print(f"{name:16s} -16..0: {b_teams[off-16:off].hex(' ')}")

# Check ubPc bytes 135..180 for Matt Murray (gid=26034) vs Remi Poirier (gid=?)
b_ubpc = dec_blk(4379969) + dec_blk(4436413)
m_off = b_ubpc.find(b"St. Albert\x00" + b"\x00"*19 + b"Matt\x00") - 31
p_off = b_ubpc.find(b"Remi\x00") - 61
if p_off < 0:
    p_off = b_ubpc.find(b"Poirier\x00") - 86
print("\nMurray  135..180:", b_ubpc[m_off+135:m_off+180].hex(" "))
print("Poirier 135..180:", b_ubpc[p_off+135:p_off+180].hex(" "))
