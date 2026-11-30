import ctypes, re, struct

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

xml_all = (dec_blk(3678800) + dec_blk(3692121) + dec_blk(3704007)).decode("latin1", "replace")
for tname in ["stockleagues", "exhibitionrostertable"]:
    m = re.search(rf'<table\s+name="{tname}"\s+shortname="([^"]+)"[^>]*>(.*?)</table>', xml_all, re.DOTALL)
    if m:
        print(f"=== {tname} ({m.group(1)}) ===")
        for fn, sn, ft, dp in re.findall(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', m.group(2)):
            print(f"  {fn:25s} ({sn}) {ft} depth={dp}")
