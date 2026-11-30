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

pos = 0
dec = bytearray()
for b in range(20):
    if pos + 8 > len(data):
        break
    unc_size = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp_size = int.from_bytes(data[pos+6:pos+8], "big")
    print(f"Block {b} @ {4379969+pos}: unc={unc_size}, flag={flag_hi:02x}, codec={codec:02x}, comp={comp_size}")
    if codec == 0x70:
        comp_data = data[pos+8:pos+8+comp_size]
        dst = (ctypes.c_ubyte * unc_size)()
        src = (ctypes.c_ubyte * len(comp_data)).from_buffer_copy(comp_data)
        res = oo.OodleLZ_Decompress(src, len(comp_data), dst, unc_size, 0, 0, 0, None, 0, None, None, None, 0, 0)
        if res != unc_size:
            print(f"  Decompress mismatch: {res} != {unc_size}")
            break
        dec.extend(bytes(dst))
        pos += 8 + comp_size
        # check padding zeros after block 0?
        while pos < len(data) and data[pos:pos+1] == b'\x00' and pos + 8 <= len(data) and int.from_bytes(data[pos:pos+4], "big") == 0:
            # wait, uncompressed block starts with unc_size; if 0 it's padding
            pos += 1
    elif codec == 0x00 and flag_hi == 0x00:
        dec.extend(data[pos+8:pos+8+unc_size])
        pos += 8 + unc_size
        break
    else:
        print("  Stopping.")
        break

print(f"Total decompressed from 4379969: {len(dec)} bytes")

# Search all 'Murray'
idx = 0
while True:
    idx = dec.find(b"Murray", idx)
    if idx == -1:
        break
    # In ubPc, LastName starts at +82? Let's print surrounding 180 bytes
    start = max(0, idx - 80)
    rec = dec[start:start+180]
    txt = "".join(chr(b) if 32 <= b < 127 else "." for b in rec)
    print(f"\nFound 'Murray' at dec offset {idx}:")
    print(f"  ASCII: {txt}")
    # Check uint16 around idx-60 .. idx-40
    # Wait: earlier 209030 + 14 = 209044. Where is 'Murray' relative to 209030?
    print(f"  Bytes [idx-80 : idx-40]: {dec[idx-80:idx-40].hex(' ')}")
    print(f"  Bytes [idx-40 : idx]:    {dec[idx-40:idx].hex(' ')}")
    idx += 6
