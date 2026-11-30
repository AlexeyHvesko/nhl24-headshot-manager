import struct
from PIL import Image

# Read decompressed DXT5 data
with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

# Size of mip0 for 512x512 BC3 is (512/4)*(512/4)*16 = 131,072 bytes
# If 256x256, (256/4)*(256/4)*16 = 65,536 bytes
# Let's check total size: 180,224 bytes
# 180,224 = 65,536 (mip0) + ?? Wait!
# 131,072 (512x512) + 32,768 (256x256) + 8,192 (128x128) + 2,048 (64x64) + 512 + 128 + 32 + 16 + 16 = 174,784!
# Wait! Let's decode mip0 as 512x512 DXT5!

def decode_dxt5(data, width, height):
    img = Image.new('RGBA', (width, height))
    pixels = img.load()
    
    offset = 0
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            if offset + 16 > len(data): break
            # Alpha: 8 bytes
            a0 = data[offset]
            a1 = data[offset+1]
            a_bits = int.from_bytes(data[offset+2:offset+8], 'little')
            
            # 8 alpha values
            alphas = [0] * 8
            alphas[0] = a0
            alphas[1] = a1
            if a0 > a1:
                for i in range(1, 7):
                    alphas[i+1] = ((7 - i) * a0 + i * a1) // 7
            else:
                for i in range(1, 5):
                    alphas[i+1] = ((5 - i) * a0 + i * a1) // 5
                alphas[6] = 0
                alphas[7] = 255
            
            # Color: 8 bytes
            c0 = struct.unpack('<H', data[offset+8:offset+10])[0]
            c1 = struct.unpack('<H', data[offset+10:offset+12])[0]
            c_bits = struct.unpack('<I', data[offset+12:offset+16])[0]
            
            # Decode RGB565
            def rgb565(c):
                r = ((c >> 11) & 0x1F) * 255 // 31
                g = ((c >> 5) & 0x3F) * 255 // 63
                b = (c & 0x1F) * 255 // 31
                return (r, g, b)
            
            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            
            colors = [
                (r0, g0, b0),
                (r1, g1, b1),
                ((2*r0 + r1)//3, (2*g0 + r1)//3, (2*b0 + b1)//3) if c0 > c1 else ((r0 + r1)//2, (g0 + g1)//2, (b0 + b1)//2),
                ((r0 + 2*r1)//3, (g0 + 2*g1)//3, (b0 + 2*b1)//3) if c0 > c1 else (0, 0, 0)
            ]
            
            for py in range(4):
                for px in range(4):
                    if bx + px < width and by + py < height:
                        idx = py * 4 + px
                        a_idx = (a_bits >> (idx * 3)) & 0x07
                        alpha = alphas[a_idx]
                        c_idx = (c_bits >> (idx * 2)) & 0x03
                        r, g, b = colors[c_idx]
                        pixels[bx + px, by + py] = (r, g, b, alpha)
            offset += 16
    return img

print("Decoding mip0 as 512x512...")
img512 = decode_dxt5(raw[:131072], 512, 512)
img512.save(r'E:/NHL24PC/tools/p890_512.png')
print("Saved 512x512 to E:/NHL24PC/tools/p890_512.png!")

print("Decoding mip0 as 256x256 (in case resolution is 256x256)...")
img256 = decode_dxt5(raw[:65536], 256, 256)
img256.save(r'E:/NHL24PC/tools/p890_256.png')
print("Saved 256x256 to E:/NHL24PC/tools/p890_256.png!")
