import ctypes
import glob
import os
import struct

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"
SWIZZLED = r"E:\NHL24PC\tools\custom_headshot_swizzled.bin"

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
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t
]
oo.OodleLZ_Compress.restype = ctypes.c_size_t

def decompress_chunk(data):
    out = bytearray()
    pos = 0
    while pos + 8 <= len(data):
        unc_size, hdr_magic, comp_size = struct.unpack(">IHH", data[pos:pos+8])
        # Frostbite chunked block header: unc_size (4B BE), flags/codec (2B), comp_size (2B BE)
        # Wait: let's inspect exact 8-byte header
        break
    return out

with open(CAS02, "rb") as f:
    f.seek(3599191)
    chunk185 = f.read(2398407)

print("Chunk 185 len:", len(chunk185))
# Decompress all Frostbite blocks in chunk185
pos = 0
decompressed = bytearray()
block_idx = 0
while pos < len(chunk185):
    if pos + 8 > len(chunk185):
        break
    unc_size = int.from_bytes(chunk185[pos:pos+4], "big")
    flag_hi = chunk185[pos+4]
    codec = chunk185[pos+5]
    comp_size = int.from_bytes(chunk185[pos+6:pos+8], "big")
    if unc_size == 0 or unc_size > 0x100000:
        print(f"Stop at pos={pos}, header={chunk185[pos:pos+8].hex()}")
        break
    if codec == 0x00 and flag_hi == 0x00:
        # uncompressed block
        decompressed.extend(chunk185[pos+8:pos+8+unc_size])
        pos += 8 + unc_size
    elif codec in (0x70, 0x71):
        comp_data = chunk185[pos+8:pos+8+comp_size]
        dst = (ctypes.c_ubyte * unc_size)()
        src = (ctypes.c_ubyte * len(comp_data)).from_buffer_copy(comp_data)
        res = oo.OodleLZ_Decompress(src, len(comp_data), dst, unc_size, 0, 0, 0, None, 0, None, None, None, 0, 0)
        if res != unc_size:
            print(f"Block {block_idx} decompress mismatch: {res} != {unc_size}")
            break
        decompressed.extend(bytes(dst))
        pos += 8 + comp_size
    else:
        # fallback raw?
        print(f"Unknown codec {codec:02x} flag {flag_hi:02x} at pos={pos}")
        break
    block_idx += 1

print(f"Decompressed {block_idx} blocks, total {len(decompressed)} bytes")

# Search all 'Murray'
idx = 0
while True:
    idx = decompressed.find(b"Murray", idx)
    if idx == -1:
        break
    ctx_start = max(0, idx - 80)
    ctx_end = min(len(decompressed), idx + 60)
    snippet = decompressed[ctx_start:ctx_end]
    # printable ASCII
    txt = "".join(chr(b) if 32 <= b < 127 else "." for b in snippet)
    print(f"Murray at {idx}: {txt}")
    # Print bytes around idx-60..idx-40
    rec_start = idx - 60
    print(f"  raw[{idx-60}:{idx-30}]: {decompressed[idx-60:idx-30].hex(' ')}")
    idx += 6

# Check Kraken compression of custom_headshot_swizzled.bin
if os.path.exists(SWIZZLED):
    raw_tex = open(SWIZZLED, "rb").read()
    print(f"\nSwizzled size: {len(raw_tex)}")
    for lvl in [6, 7, 8, 9]:
        dst = (ctypes.c_ubyte * (len(raw_tex) + 65536))()
        src = (ctypes.c_ubyte * len(raw_tex)).from_buffer_copy(raw_tex)
        # OodleLZ_Compress(compressor=8 (Kraken), rawBuf, rawLen, compBuf, level, ...)
        clen = oo.OodleLZ_Compress(8, src, len(raw_tex), dst, lvl, None, None, None, None, 0)
        print(f"  Kraken lvl {lvl}: {clen} bytes (p890 slot limit ~28784)")
