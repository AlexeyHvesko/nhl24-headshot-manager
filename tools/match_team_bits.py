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

# Find Remi Poirier gid in ubPc (4379969+4436413)
b_ubpc = dec_blk(4379969) + dec_blk(4436413)
idx = 0
poirier_gid = None
while True:
    idx = b_ubpc.find(b"Poirier\x00", idx)
    if idx == -1: break
    rec = b_ubpc[idx-86:idx-86+180]
    fn = rec[61:86].split(b"\x00",1)[0].decode("latin1","replace")
    gid = struct.unpack_from("<H", rec, 26)[0]
    print(f"Poirier: {fn} -> gid={gid}")
    if "Remi" in fn or "Rémi" in fn:
        poirier_gid = gid
    idx += 8

# Compare Block 5427744 records for Matt Murray (26034) and Remi Poirier (poirier_gid)
b542 = dec_blk(5427744)
def find_gid(b, gid):
    pat = struct.pack("<I", gid)
    p = b.find(pat)
    return b[p:p+40] if p != -1 else None

r_m = find_gid(b542, 26034)
r_p = find_gid(b542, poirier_gid) if poirier_gid else None
print("\n5427744 Murray :", r_m.hex(" ") if r_m else None)
print("5427744 Poirier:", r_p.hex(" ") if r_p else None)
