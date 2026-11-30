import ctypes, os, re, struct, time

t0 = time.time()
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"
oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

# 1. Read ubPc player records from cas_02.cas (starting at 4379969)
CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
with open(CAS02, "rb") as f:
    f.seek(4379969)
    data = f.read(4482945 - 4379969)

dec = bytearray()
pos = 0
while pos + 8 <= len(data):
    unc = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    if unc == 0 or codec != 0x70:
        break
    dst = (ctypes.c_ubyte * unc)()
    src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
    res = oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
    if res != unc:
        break
    dec.extend(bytes(dst))
    pos += 8 + comp

# Also read uncompressed tail at 4482945 up to 4678957 (fMVl)
with open(CAS02, "rb") as f:
    f.seek(4482945 + 8)
    tail_data = f.read(4678957 - (4482945 + 8))
dec.extend(tail_data)

# Parse 180-byte records from dec
base = 209030 % 180
players = []
for off in range(base, len(dec) - 180, 180):
    rec = dec[off:off+180]
    fname = rec[61:91].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    lname = rec[91:121].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    if not lname or not any(c.isalpha() for c in lname):
        continue
    bplace = rec[31:61].split(b"\x00", 1)[0].decode("latin1", "replace").strip()
    pid = struct.unpack_from("<H", rec, 12)[0]
    gid = struct.unpack_from("<H", rec, 26)[0]
    players.append((pid, fname, lname, bplace, gid))

print(f"Parsed {len(players)} players from ubPc in {time.time()-t0:.2f}s")

# 2. Scan portrait bundles in nhl_installpackage_02 (UPDATE first, then Data)
t1 = time.time()
portraits = {}  # pid -> (cas_path, block_off, slot_sz)
pat = re.compile(rb"playerportraits/p(\d+)\x00")
roots = [
    r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02",
    r"E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02",
]
for root in roots:
    if not os.path.exists(root): continue
    for fn in sorted(os.listdir(root)):
        if not fn.endswith(".cas"): continue
        fp = os.path.join(root, fn)
        with open(fp, "rb") as f:
            buf = f.read()
        for m in pat.finditer(buf):
            pid = int(m.group(1))
            if pid in portraits:
                continue  # UPDATE overrides Data
            # Search for 00 02 c0 00 within next 2048 bytes
            win_start = m.end()
            win = buf[win_start:win_start+2048]
            rel = win.find(b"\x00\x02\xc0\x00")
            if rel != -1:
                blk_off = win_start + rel
                unc, flag_hi, codec, c16 = struct.unpack(">IBBH", buf[blk_off:blk_off+8])
                comp = ((codec & 0x0F) << 16) | c16
                if 1000 < comp < 180224:
                    portraits[pid] = (fp, blk_off, 8 + comp)

print(f"Indexed {len(portraits)} portraits in {time.time()-t1:.2f}s")
matched = sum(1 for p in players if p[0] in portraits)
print(f"Matched players with 512x352 portrait slot: {matched} / {len(players)}")
print("Sample matched:", [p for p in players if p[0] in portraits][:5])
