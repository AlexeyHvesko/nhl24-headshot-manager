import os, struct, ctypes, hashlib, pyswizzle
from PIL import Image, ImageFilter
from bc3_encoder import encode_image_to_bc3

src_path = r'C:/Users/aaraa/.gemini/antigravity/brain/12fa012d-0190-440a-a5a3-5ef2586c61d5/.user_uploaded/media_1796012162511_ff2b6367.png'
src = Image.open(src_path).convert('RGBA')
src_w, src_h = src.size

# Keep the exact head scale from (0.47 -> 304px), extend bottom crop so shoulders reach Y=352 cleanly
ref_crop = src.crop((0, 0, src_w, int(src_h * 0.47)))
ref_bbox = ref_crop.getbbox()
scale = 304.0 / (ref_bbox[3] - ref_bbox[1])

paste_y = 24
target_h = 352 - paste_y  # 328px -> reaches exact bottom Y=352
src_bottom = min(src_h, ref_bbox[1] + int(round(target_h / scale)))
cropped = src.crop((ref_bbox[0], ref_bbox[1], ref_bbox[2], src_bottom))
# Trim only horizontal empty margins while preserving full shoulders
hbox = cropped.getbbox()
cropped = cropped.crop((hbox[0], 0, hbox[2], cropped.height))
cw, ch = cropped.size

target_w = min(512, int(round(cw * scale)))
resized = cropped.resize((target_w, target_h), Image.LANCZOS)
rw, rh = resized.size

# Smooth only RGB of the shirt area (below chin/beard) preserving crisp original alpha
face_h = int(rh * 0.74)
shirt_crop = resized.crop((0, face_h, rw, rh))
shirt_alpha = shirt_crop.getchannel('A')
shirt_rgb = shirt_crop.convert('RGB').filter(ImageFilter.GaussianBlur(radius=2.0))
shirt_merged = shirt_rgb.convert('RGBA')
shirt_merged.putalpha(shirt_alpha)
resized.paste(shirt_merged, (0, face_h))

# Clean alpha halo (no bottom/side fade so shoulders meet the white bar cleanly) and quantize RGB
r_pixels = resized.load()
for y in range(rh):
    is_shirt = (y >= face_h)
    step = 32 if is_shirt else 12
    for x in range(rw):
        r, g, b, a = r_pixels[x, y]
        if a < 48:
            r_pixels[x, y] = (0, 0, 0, 0)
        else:
            a = 255 if a > 220 else (a // 32) * 32
            r = (r // step) * step
            g = (g // step) * step
            b = (b // step) * step
            r_pixels[x, y] = (r, g, b, a)

canvas = Image.new('RGBA', (512, 352), (0, 0, 0, 0))
paste_x = int(256 - (rw / 2))
canvas.paste(resized, (paste_x, paste_y), resized)
canvas.save(r'E:\NHL24PC\tools\custom_headshot_512x352.png')
print(f"Saved custom_headshot_512x352.png (person {rw}x{rh} @ ({paste_x},{paste_y}) -> bottom {paste_y+rh})")

linear_bc3 = encode_image_to_bc3(canvas)
assert len(linear_bc3) == 180224
swizzled = bytes(pyswizzle.ps4_swizzle(linear_bc3, (512, 352), (4, 4), 16))
assert len(swizzled) == 180224
assert pyswizzle.ps4_deswizzle(swizzled, (512, 352), (4, 4), 16) == linear_bc3

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p,
    ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p
]
oo.OodleLZ_Decompress.restype = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

SLOT_SZ = 29599
best_payload = None
for lvl in [7, 8, 9]:
    cbuf = ctypes.create_string_buffer(len(swizzled) * 2)
    r = oo.OodleLZ_Compress(8, swizzled, len(swizzled), cbuf, lvl, None, None, None, None, None)
    print(f"Kraken lv{lvl}: {r} bytes (max {SLOT_SZ - 8})")
    if 0 < r <= SLOT_SZ - 8 and (best_payload is None or r < len(best_payload)):
        best_payload = bytes(cbuf[:r])

assert best_payload is not None, "Does not fit in p25291 slot!"
r = len(best_payload)

vbuf = ctypes.create_string_buffer(180224)
vr = oo.OodleLZ_Decompress(best_payload, r, vbuf, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert vr == 180224 and bytes(vbuf[:vr]) == swizzled

hdr = struct.pack('>IBBH', 180224, 0x11, 0x70, r)
new_blk = (hdr + best_payload).ljust(SLOT_SZ, b'\x00')
assert len(new_blk) == SLOT_SZ
new_sha1 = hashlib.sha1(new_blk).hexdigest()

with open(r'E:\NHL24PC\tools\mods\headshot_p25291_texture.bin', 'wb') as f:
    f.write(new_blk)

CAS01 = r'E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
SLOT_OFF = 811101565
with open(CAS01, 'r+b') as f:
    f.seek(SLOT_OFF)
    f.write(new_blk)
    f.flush()
    f.seek(SLOT_OFF)
    assert hashlib.sha1(f.read(SLOT_SZ)).hexdigest() == new_sha1

print(f"SUCCESS! Patched 512x352 p25291 ({r}B payload), SHA-1: {new_sha1}")
