import struct
from PIL import Image

with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

# 256x256 image = 64x64 blocks of 16 bytes
# Let's test standard Morton swizzle on 64x64 blocks
# and 8x8 macro-tiles on 64x64 blocks

def decode_bc3_block(blk):
    # Alpha
    a0, a1 = blk[0], blk[1]
    a_bits = int.from_bytes(blk[2:8], 'little')
    alphas = [a0, a1] + [0]*6
    if a0 > a1:
        for i in range(1, 7): alphas[i+1] = ((7-i)*a0 + i*a1)//7
    else:
        for i in range(1, 5): alphas[i+1] = ((5-i)*a0 + i*a1)//5
        alphas[6], alphas[7] = 0, 255
    # Color
    c0 = struct.unpack('<H', blk[8:10])[0]
    c1 = struct.unpack('<H', blk[10:12])[0]
    c_bits = struct.unpack('<I', blk[12:16])[0]
    def rgb565(c): return (((c>>11)&0x1F)*255//31, ((c>>5)&0x3F)*255//63, (c&0x1F)*255//31)
    r0, g0, b0 = rgb565(c0)
    r1, g1, b1 = rgb565(c1)
    colors = [
        (r0, g0, b0), (r1, g1, b1),
        ((2*r0+r1)//3, (2*g0+r1)//3, (2*b0+b1)//3) if c0>c1 else ((r0+r1)//2, (g0+g1)//2, (b0+b1)//2),
        ((r0+2*r1)//3, (g0+2*g1)//3, (b0+2*b1)//3) if c0>c1 else (0, 0, 0)
    ]
    pixels = []
    for py in range(4):
        row = []
        for px in range(4):
            idx = py * 4 + px
            a = alphas[(a_bits >> (idx*3)) & 7]
            r, g, b = colors[(c_bits >> (idx*2)) & 3]
            row.append((r, g, b, a))
        pixels.append(row)
    return pixels

# Test several tiling schemes:
# Scheme 1: Pure Morton on 64x64 blocks
img1 = Image.new('RGBA', (256, 256))
pix1 = img1.load()
for i in range(64 * 64):
    blk = raw[i*16:(i+1)*16]
    decoded = decode_bc3_block(blk)
    # Morton
    bx, by = 0, 0
    for b in range(6):
        bx |= ((i >> (2*b)) & 1) << b
        by |= ((i >> (2*b + 1)) & 1) << b
    for py in range(4):
        for px in range(4):
            pix1[bx*4 + px, by*4 + py] = decoded[py][px]

img1.save(r'E:/NHL24PC/tools/test_morton.png')
print("Saved test_morton.png!")

# Scheme 2: 8x8 Macro-tile with Morton inside
img2 = Image.new('RGBA', (256, 256))
pix2 = img2.load()
for i in range(64 * 64):
    blk = raw[i*16:(i+1)*16]
    decoded = decode_bc3_block(blk)
    macro_tile_idx = i // 64
    inner_idx = i % 64
    # Macro tile pos in grid of 8x8 macro tiles
    mtx = macro_tile_idx % 8
    mty = macro_tile_idx // 8
    # Inner morton
    ix, iy = 0, 0
    for b in range(3):
        ix |= ((inner_idx >> (2*b)) & 1) << b
        iy |= ((inner_idx >> (2*b + 1)) & 1) << b
    bx = mtx * 8 + ix
    by = mty * 8 + iy
    for py in range(4):
        for px in range(4):
            pix2[bx*4 + px, by*4 + py] = decoded[py][px]

img2.save(r'E:/NHL24PC\tools\test_macro8x8.png')
print("Saved test_macro8x8.png!")
