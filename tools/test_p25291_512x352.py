import struct, pyswizzle
from PIL import Image

raw = open(r"E:\NHL24PC\tools\p25291_orig_decomp.bin", "rb").read()

def decode_bc3_linear(buf, w, h):
    bw, bh = w // 4, h // 4
    img = Image.new("RGBA", (w, h))
    pix = img.load()
    for by in range(bh):
        for bx in range(bw):
            idx = (by * bw + bx) * 16
            blk = buf[idx:idx+16]
            a0, a1 = blk[0], blk[1]
            a_bits = int.from_bytes(blk[2:8], "little")
            alphas = [a0, a1] + [0]*6
            if a0 > a1:
                for i in range(1, 7): alphas[i+1] = ((7-i)*a0 + i*a1)//7
            else:
                for i in range(1, 5): alphas[i+1] = ((5-i)*a0 + i*a1)//5
                alphas[6], alphas[7] = 0, 255
            c0, c1, c_bits = struct.unpack("<HHI", blk[8:16])
            def rgb565(c): return (((c>>11)&0x1F)*255//31, ((c>>5)&0x3F)*255//63, (c&0x1F)*255//31)
            r0, g0, b0 = rgb565(c0)
            r1, g1, b1 = rgb565(c1)
            colors = [
                (r0, g0, b0), (r1, g1, b1),
                ((2*r0+r1)//3, (2*g0+g1)//3, (2*b0+b1)//3) if c0>c1 else ((r0+r1)//2, (g0+g1)//2, (b0+b1)//2),
                ((r0+2*r1)//3, (g0+2*g1)//3, (b0+2*b1)//3) if c0>c1 else (0, 0, 0)
            ]
            for py in range(4):
                for px in range(4):
                    pi = py * 4 + px
                    a = alphas[(a_bits >> (pi*3)) & 7]
                    r, g, b = colors[(c_bits >> (pi*2)) & 3]
                    pix[bx*4 + px, by*4 + py] = (r, g, b, a)
    return img

# Try (512, 352) directly and (512, 512) padded with zeros!
lin_352 = pyswizzle.ps4_deswizzle(raw, (512, 352), (4, 4), 16)
img_352 = decode_bc3_linear(lin_352, 512, 352)
img_352.save(r"E:\NHL24PC\tools\p25291_test_512x352.png")

padded_512 = raw + b"\x00" * (262144 - len(raw))
lin_512 = pyswizzle.ps4_deswizzle(padded_512, (512, 512), (4, 4), 16)
img_512 = decode_bc3_linear(lin_512, 512, 512)
img_512.save(r"E:\NHL24PC\tools\p25291_test_512x512.png")
print("Saved 512x352 and 512x512!")
