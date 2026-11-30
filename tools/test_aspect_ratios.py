import pyswizzle, struct
from PIL import Image

with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

def decode_linear_bc3(data, width, height):
    img = Image.new('RGBA', (width, height))
    pix = img.load()
    offset = 0
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            if offset + 16 > len(data): break
            a0, a1 = data[offset], data[offset+1]
            a_bits = int.from_bytes(data[offset+2:offset+8], 'little')
            alphas = [a0, a1] + [0]*6
            if a0 > a1:
                for i in range(1, 7): alphas[i+1] = ((7-i)*a0 + i*a1)//7
            else:
                for i in range(1, 5): alphas[i+1] = ((5-i)*a0 + i*a1)//5
                alphas[6], alphas[7] = 0, 255
            c0 = struct.unpack('<H', data[offset+8:offset+10])[0]
            c1 = struct.unpack('<H', data[offset+10:offset+12])[0]
            c_bits = struct.unpack('<I', data[offset+12:offset+16])[0]
            def rgb565(c): return (((c>>11)&0x1F)*255//31, ((c>>5)&0x3F)*255//63, (c&0x1F)*255//31)
            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            colors = [
                (r0, g0, b0), (r1, g1, b1),
                ((2*r0+r1)//3, (2*g0+r1)//3, (2*b0+b1)//3) if c0>c1 else ((r0+r1)//2, (g0+g1)//2, (b0+b1)//2),
                ((r0+2*r1)//3, (g0+2*g1)//3, (b0+2*b1)//3) if c0>c1 else (0, 0, 0)
            ]
            for py in range(4):
                for px in range(4):
                    if bx+px < width and by+py < height:
                        idx = py * 4 + px
                        a = alphas[(a_bits >> (idx*3)) & 7]
                        r, g, b = colors[(c_bits >> (idx*2)) & 3]
                        pix[bx+px, by+py] = (r, g, b, a)
            offset += 16
    return img

# Test 512x256
lin_512x256 = pyswizzle.ps4_deswizzle(raw[:131072], (512, 256), (4, 4), 16)
img_512x256 = decode_linear_bc3(lin_512x256, 512, 256)
img_512x256.save(r'E:/NHL24PC/tools/pyswizzle_512x256.png')

# Test 256x512
lin_256x512 = pyswizzle.ps4_deswizzle(raw[:131072], (256, 512), (4, 4), 16)
img_256x512 = decode_linear_bc3(lin_256x512, 256, 512)
img_256x512.save(r'E:/NHL24PC/tools/pyswizzle_256x512.png')

print("Saved 512x256 and 256x512!")
