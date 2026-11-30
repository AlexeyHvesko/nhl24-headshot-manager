import ctypes
import os
import struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"

oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

# 1. Check savedata folders
savedata_root = r"E:\NHL24PC\user\home\1000\savedata"
for dp, dn, fn in os.walk(savedata_root):
    for f in fn:
        p = os.path.join(dp, f)
        print("Savedata file:", p, os.path.getsize(p))

# 2. Check globals.toc in game and game-UPDATE
for toc in [
    r"E:\NHL24PC\game\Data\Gen4b\globals.toc",
    r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\globals.toc",
]:
    if os.path.exists(toc):
        d = open(toc, "rb").read()
        print(f"TOC {toc} size={len(d)}")
        for off in [6268, 7408]:
            if off + 12 <= len(d):
                print(f"  @{off}: {d[off:off+12].hex(' ')}")

# 3. Search all 41 blocks in cas_02 for 26034 (b2 65 00 00)
data = open(CAS02, "rb").read()
pos = 3599191
while pos + 8 <= len(data):
    unc = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    if 0 < unc <= 0x100000 and codec == 0x70 and flag_hi in (0x10, 0x11) and pos + 8 + comp <= len(data):
        dst = (ctypes.c_ubyte * unc)()
        src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
        res = oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
        if res == unc:
            bdec = bytes(dst)
            for needle_name, needle in [("26034_u32", b"\xb2\x65\x00\x00"), ("25291_u32", b"\xcb\x62\x00\x00")]:
                idx = 0
                hits = []
                while True:
                    idx = bdec.find(needle, idx)
                    if idx == -1:
                        break
                    hits.append(idx)
                    idx += 4
                if hits:
                    print(f"Block @{pos} (unc={unc}): {needle_name} hits={hits[:10]} (total {len(hits)})")
            pos += 8 + comp
            continue
    pos += 1
