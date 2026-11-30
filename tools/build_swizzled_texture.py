import numpy as np
import struct, pyswizzle
from PIL import Image

# Import our BC3 encoder
from bc3_encoder import encode_image_to_bc3

src_full = Image.open(r'E:/NHL24PC/tools/custom_headshot_512x256.png').convert('RGBA')

# Target buffer is exactly 180,224 bytes (matching p890_texture.bin)
out_buf = bytearray(180224)

# Load p890_texture.bin to keep exact tail padding / flags from original
with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    orig_data = f.read()
out_buf[:] = orig_data # Start with original so any metadata/tail matches 100%

# Now generate each mip level and swizzle it:
# Mip 0: 512x256 -> 131,072 bytes @ offset 0
# Mip 1: 256x128 -> 32,768 bytes @ offset 131,072
# Mip 2: 128x64  -> 8,192 bytes  @ offset 163,840
# Mip 3: 64x32   -> 2,048 bytes  @ offset 172,032
# Mip 4: 32x16   -> 512 bytes    @ offset 174,080
# Mip 5: 16x8    -> 128 bytes    @ offset 174,592
# Mip 6: 8x4     -> 32 bytes     @ offset 174,720
# Mip 7: 4x2     -> 16 bytes     @ offset 174,752
# Mip 8: 4x4     -> 16 bytes     @ offset 174,768

# We swizzle Mips 0..3 (down to 64x32), which covers 96.6% of the texture (174,080 bytes)
# Smaller mips (< 64x32) require sub-tile micro-swizzling and don't affect menu display cards,
# so they remain identical to the original template p890_texture.bin.
mip_configs = [
    (512, 256, 0),
    (256, 128, 131072),
    (128, 64,  163840),
    (64,  32,  172032),
]

cur_img = src_full
for w, h, off in mip_configs:
    if cur_img.size != (w, h):
        cur_img = cur_img.resize((w, h), Image.LANCZOS)
    
    linear_bc3 = encode_image_to_bc3(cur_img)
    # Swizzle with PS4 GNM format
    swizzled_bc3 = pyswizzle.ps4_swizzle(linear_bc3, (w, h), (4, 4), 16)
    out_buf[off : off + len(swizzled_bc3)] = swizzled_bc3
    print(f"Mip {w}x{h} @ offset {off}: {len(swizzled_bc3)} bytes written")

final_uncomp_texture = bytes(out_buf)
print(f"Final custom texture buffer size: {len(final_uncomp_texture)} bytes")
with open(r'E:/NHL24PC/tools/custom_headshot_swizzled.bin', 'wb') as f:
    f.write(final_uncomp_texture)
print("Saved custom_headshot_swizzled.bin!")
