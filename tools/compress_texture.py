"""
compress_texture.py — подбирает Oodle-блок для custom_headshot_swizzled.bin,
который точно влезет в оригинальный слот p890 (28784 байта payload).
Пробует разные кодеки и уровни; при неудаче — двухблочный вариант.
"""
import ctypes, struct

TOOLS = r'E:/NHL24PC/tools'
OO_DLL = TOOLS + '/oo2core_9_win64.dll'
SRC_PATH = TOOLS + '/custom_headshot_swizzled.bin'
OUT_PATH = TOOLS + '/custom_headshot_compressed.bin'

ORIG_UNCOMP = 180224      # байт распакованной текстуры
ORIG_COMP   = 28784       # payload оригинального p890 блока

oo = ctypes.CDLL(OO_DLL)
oo.OodleLZ_Compress.restype  = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p,
    ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p
]
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(SRC_PATH, 'rb') as f:
    src = f.read()
assert len(src) == ORIG_UNCOMP, f"src size mismatch: {len(src)}"

dst_buf = ctypes.create_string_buffer(len(src) + 65536)

# Format codes (OodleLZ_Compress format param)
# 8=Kraken(0x70), 9=Mermaid(0x67), 11=Selkie(0x62), 13=Leviathan(0x71)
codecs_fmt = [
    ('Kraken',    8,  0x70),
    ('Leviathan', 13, 0x71),
    ('Mermaid',   9,  0x67),
    ('Selkie',    11, 0x62),
]
levels = [7, 8, 9, 10]

best = None  # (payload_bytes, header_bytes) if fits

print(f"Target: payload <= {ORIG_COMP} bytes  (total block = 8 + {ORIG_COMP} = {8+ORIG_COMP})")
print()

for codec_name, fmt_id, codec_byte in codecs_fmt:
    for level in levels:
        r = oo.OodleLZ_Compress(fmt_id, src, len(src), dst_buf, level,
                                 None, None, None, None, None)
        if r <= 0:
            print(f"  {codec_name} lv{level}: FAILED")
            continue

        payload = bytes(dst_buf[:r])
        ok = r <= ORIG_COMP
        # Build the 8-byte Frostbite block header:
        # 4B uncomp (BE) | 1B flags=0x11 | 1B codec | 2B comp_sz (BE)
        header = struct.pack('>IBH', ORIG_UNCOMP, 0x11, codec_byte) + \
                 struct.pack('>H', r)  # <-- this gives 10 bytes; need exactly 8
        # Correct format: bytes 0-3 = uncomp, byte 4 = flags, byte 5 = codec, bytes 6-7 = comp
        header = (struct.pack('>I', ORIG_UNCOMP) +
                  bytes([0x11, codec_byte]) +
                  struct.pack('>H', r))

        # Verify round-trip
        verify_buf = ctypes.create_string_buffer(ORIG_UNCOMP)
        dec_r = oo.OodleLZ_Decompress(payload, r, verify_buf, ORIG_UNCOMP,
                                       1, 0, 0, None, 0, None, None, None, 0, 3)
        verified = dec_r == ORIG_UNCOMP and bytes(verify_buf[:dec_r]) == src

        flag = "✓ FITS" if ok else "✗ over"
        print(f"  {codec_name} lv{level}: payload={r:6d}B  ({r-ORIG_COMP:+d})  {flag}"
              f"  roundtrip={'OK' if verified else 'FAIL'}")

        if ok and best is None:
            best = (payload, header)
        if ok and best is not None and r < len(best[0]):
            best = (payload, header)

print()

if best is None:
    # === 두 블록 fallback: split 90112 + 90112 bytes ===
    print("Single-block doesn't fit. Trying 2-block split (Kraken lv7)...")
    half = ORIG_UNCOMP // 2
    results = []
    for chunk in [src[:half], src[half:]]:
        r2 = oo.OodleLZ_Compress(8, chunk, len(chunk), dst_buf, 7,
                                  None, None, None, None, None)
        payload2 = bytes(dst_buf[:r2])
        hdr2 = (struct.pack('>I', len(chunk)) +
                bytes([0x11, 0x70]) +
                struct.pack('>H', r2))
        results.append((hdr2, payload2))

    total = sum(len(h)+len(p) for h, p in results)
    print(f"  2-block total: {total}B  vs slot {ORIG_COMP+8}B  {'✓ FITS' if total <= ORIG_COMP+8 else '✗ over'}")

    if total <= ORIG_COMP + 8:
        combined = b''.join(h + p for h, p in results)
        # Pad to exact slot size
        combined = combined.ljust(ORIG_COMP + 8, b'\x00')
        with open(OUT_PATH, 'wb') as f:
            f.write(combined)
        print(f"Saved {OUT_PATH} (2-block, padded to {ORIG_COMP+8}B)")
    else:
        print("ERROR: 2-block split also doesn't fit. Need different strategy.")
else:
    payload, header = best
    block = header + payload
    # Pad to exact original slot (8 header + ORIG_COMP payload)
    total_slot = 8 + ORIG_COMP
    if len(block) < total_slot:
        block = block + b'\x00' * (total_slot - len(block))
    with open(OUT_PATH, 'wb') as f:
        f.write(block)
    print(f"Best single-block saved to {OUT_PATH}")
    print(f"  Size: {len(block)}B  (slot={total_slot}B)")
    print(f"  Codec byte in header: 0x{block[5]:02X}")
    print(f"  Payload size in header: {struct.unpack('>H', block[6:8])[0]}")
