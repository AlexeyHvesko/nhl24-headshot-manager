import ctypes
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

with open(CAS02, "rb") as f:
    f.seek(4379969)
    data = f.read(5997598 - 4379969)

# Decompress Block 0 and Block 1
dec = bytearray()
pos = 0
for b in range(2):
    unc_size = int.from_bytes(data[pos:pos+4], "big")
    comp_size = int.from_bytes(data[pos+6:pos+8], "big")
    comp_data = data[pos+8:pos+8+comp_size]
    dst = (ctypes.c_ubyte * unc_size)()
    src = (ctypes.c_ubyte * len(comp_data)).from_buffer_copy(comp_data)
    oo.OodleLZ_Decompress(src, len(comp_data), dst, unc_size, 0, 0, 0, None, 0, None, None, None, 0, 0)
    dec.extend(bytes(dst))
    pos += 8 + comp_size

# Find record stride around Matt Murray (idx=209116 -> rec_start ~ 209030)
# Let's check neighbors of 209030 at 180-byte intervals
for k in range(-2, 3):
    off = 209030 + k * 180
    rec = dec[off:off+180]
    u16_14 = struct.unpack_from("<H", rec, 14)[0]
    u16_12 = struct.unpack_from("<H", rec, 12)[0]
    u32_16 = struct.unpack_from("<I", rec, 16)[0]
    u32_20 = struct.unpack_from("<I", rec, 20)[0]
    u32_24 = struct.unpack_from("<I", rec, 24)[0]
    fname = rec[55:85].split(b'\x00', 1)[0].decode('latin1', 'replace')
    lname = rec[85:115].split(b'\x00', 1)[0].decode('latin1', 'replace')
    print(f"k={k:+d} off={off}: {fname} {lname} | +12={u16_12} +14={u16_14} +16={u32_16} +20={u32_20} +24={u32_24}")

# Count how many records in dec[0:300000] (stride 180 from 209030 % 180) have +14 == 7838 (0x1e9e)
base = 209030 % 180
cnt_total = 0
cnt_7838 = 0
vals_14 = set()
for off in range(base, len(dec) - 180, 180):
    rec = dec[off:off+180]
    # check if looks like a player record (ascii letter at 55)
    if 65 <= rec[55] <= 122:
        cnt_total += 1
        v = struct.unpack_from("<H", rec, 14)[0]
        vals_14.add(v)
        if v == 7838:
            cnt_7838 += 1
print(f"\nRecords checked: {cnt_total}, +14 == 7838: {cnt_7838}, unique +14 values: {len(vals_14)}")

# Find Poirier and McDavid
for name in [b"Poirier", b"McDavid", b"Ovechkin"]:
    i = dec.find(name)
    if i != -1:
        # align to base + k*180
        k = (i - base) // 180
        off = base + k * 180
        rec = dec[off:off+180]
        fname = rec[55:85].split(b'\x00', 1)[0].decode('latin1', 'replace')
        lname = rec[85:115].split(b'\x00', 1)[0].decode('latin1', 'replace')
        print(f"\n{fname} {lname} (off={off}):")
        print("  0..55 :", rec[0:55].hex(' '))
        print("  115..180:", rec[115:180].hex(' '))
