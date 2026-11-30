import struct
from PIL import Image

with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

# For 64x64 blocks (256x256 pixels):
# 12 bits: block index i (0..4095).
# We want to find which bit of i maps to which bit of bx (0..5) and by (0..5).
# In AMD GCN (PlayStation 4):
# For 16-byte blocks (BC3/BC7):
# micro-tile is 4x4 pixels = 1 block.
# Tile mode 2D:
# Pipe interleave: bits of X and Y:
# Standard GCN equations for 1D_THIN / 2D_THIN with 8 pipes, 16 banks:
# Let's test standard GCN swizzle:

def gcn_coords(i):
    # GCN 2D_THIN 16bpp (or 16B block):
    # x0 = bit 0, y0 = bit 1, x1 = bit 2, y1 = bit 3...
    # Bank/Pipe bits:
    # bit 0: x0
    # bit 1: y0
    # bit 2: x1
    # bit 3: y1
    # bit 4: x2
    # bit 5: y2
    # bit 6: x3 ^ y0 ...
    pass

# Let's inspect test_macro8x8.png:
# In test_macro8x8, each 32x32 pixel block is continuous!
# The only issue is the order of the 8x8 macro-tiles (8 columns, 8 rows = 64 macro-tiles)!
# Let's test different orderings of the 64 macro tiles:
# There are only 64 macro tiles (index 0..63 = 6 bits: b0..b5 of macro_idx).
# Which bits map to mtx (3 bits) and mty (3 bits)?
import itertools

def decode_bc3_block(blk):
    a0, a1 = blk[0], blk[1]
    a_bits = int.from_bytes(blk[2:8], 'little')
    alphas = [a0, a1] + [0]*6
    if a0 > a1:
        for i in range(1, 7): alphas[i+1] = ((7-i)*a0 + i*a1)//7
    else:
        for i in range(1, 5): alphas[i+1] = ((5-i)*a0 + i*a1)//5
        alphas[6], alphas[7] = 0, 255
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

# Pre-decode all 4096 blocks
all_decoded = [decode_bc3_block(raw[i*16:(i+1)*16]) for i in range(4096)]

# Test macro-tile bit permutations:
# 6 bits of macro tile index: m0, m1, m2, m3, m4, m5
# Try all permutations of 6 bits -> 3 for X, 3 for Y
permutations = [
    # (x_bits, y_bits)
    ([0, 1, 2], [3, 4, 5]), # standard row-major
    ([3, 4, 5], [0, 1, 2]), # col-major
    ([0, 2, 4], [1, 3, 5]), # interleaved
    ([1, 3, 5], [0, 2, 4]), # interleaved swapped
    ([0, 1, 3], [2, 4, 5]),
    ([0, 3, 4], [1, 2, 5]),
]

for idx, (xb, yb) in enumerate(permutations):
    img = Image.new('RGBA', (256, 256))
    pix = img.load()
    for i in range(4096):
        macro_idx = i // 64
        inner_idx = i % 64
        
        # Macro coords
        mtx = 0
        for b_pos, b_src in enumerate(xb):
            mtx |= ((macro_idx >> b_src) & 1) << b_pos
        mty = 0
        for b_pos, b_src in enumerate(yb):
            mty |= ((macro_idx >> b_src) & 1) << b_pos
            
        # Inner morton
        ix = (inner_idx & 1) | ((inner_idx >> 1) & 2) | ((inner_idx >> 2) & 4)
        iy = ((inner_idx >> 1) & 1) | ((inner_idx >> 2) & 2) | ((inner_idx >> 3) & 4)
        
        bx = mtx * 8 + ix
        by = mty * 8 + iy
        decoded = all_decoded[i]
        for py in range(4):
            for px in range(4):
                pix[bx*4 + px, by*4 + py] = decoded[py][px]
    img.save(f'E:/NHL24PC/tools/perm_{idx}.png')

print("Saved all 6 permutations!")
