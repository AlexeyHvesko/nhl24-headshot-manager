import struct
from PIL import Image

with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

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

all_decoded = [decode_bc3_block(raw[i*16:(i+1)*16]) for i in range(4096)]

for mode in [0, 1]:
    img = Image.new('RGBA', (256, 256))
    pix = img.load()
    for i in range(4096):
        macro_idx = i // 64
        inner_idx = i % 64
        
        mty = macro_idx // 8
        col = macro_idx % 8
        if mode == 0:
            mtx = col ^ (4 if (mty % 2 == 1) else 0)
        else:
            mtx = col ^ (4 if (mty % 2 == 0) else 0)
        
        ix = (inner_idx & 1) | ((inner_idx >> 1) & 2) | ((inner_idx >> 2) & 4)
        iy = ((inner_idx >> 1) & 1) | ((inner_idx >> 2) & 2) | ((inner_idx >> 3) & 4)
        
        bx = mtx * 8 + ix
        by = mty * 8 + iy
        
        decoded = all_decoded[i]
        for py in range(4):
            for px in range(4):
                pix[bx*4 + px, by*4 + py] = decoded[py][px]
    img.save(f'E:/NHL24PC/tools/portrait_aligned_{mode}.png')

print("Saved aligned 0 and 1!")
