import re, struct, ctypes
from PIL import Image

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
out_dir = r'E:\NHL24PC\tools\portraits_preview'

def decode_dxt5(data, width, height):
    img = Image.new('RGBA', (width, height))
    pixels = img.load()
    offset = 0
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            if offset + 16 > len(data): break
            a0, a1 = data[offset], data[offset+1]
            a_bits = int.from_bytes(data[offset+2:offset+8], 'little')
            alphas = [a0, a1] + [0]*6
            if a0 > a1:
                for i in range(1, 7): alphas[i+1] = ((7 - i)*a0 + i*a1)//7
            else:
                for i in range(1, 5): alphas[i+1] = ((5 - i)*a0 + i*a1)//5
                alphas[6], alphas[7] = 0, 255
            c0 = struct.unpack('<H', data[offset+8:offset+10])[0]
            c1 = struct.unpack('<H', data[offset+10:offset+12])[0]
            c_bits = struct.unpack('<I', data[offset+12:offset+16])[0]
            def rgb565(c):
                return (((c>>11)&0x1F)*255//31, ((c>>5)&0x3F)*255//63, (c&0x1F)*255//31)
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
                        idx = py*4 + px
                        a = alphas[(a_bits>>(idx*3))&7]
                        r, g, b = colors[(c_bits>>(idx*2))&3]
                        pixels[bx+px, by+py] = (r, g, b, a)
            offset += 16
    return img

with open(cas_path, 'rb') as f:
    f.seek(180 * 1024 * 1024)
    data = f.read(30 * 1024 * 1024)

base_off = 180 * 1024 * 1024
matches = []
for m in re.finditer(rb'ui/textures/common/playerportraits/(p[0-9]+)[^\w/]{1,10}chunkMeta', data):
    pname = m.group(1).decode()
    pos = base_off + m.start()
    matches.append((pname, pos))

cas_file = open(cas_path, 'rb')
for pname, meta_pos in matches:
    cas_file.seek(meta_pos)
    block_raw = cas_file.read(45000)
    
    # Search for CAS header with uncomp == 180224 (0x0002C000 -> \x00\x02\xC0\x00)
    target_hdr = b'\x00\x02\xC0\x00'
    hdr_pos = block_raw.find(target_hdr)
    if hdr_pos == -1:
        print(f"  {pname}: no 180224 texture header found")
        continue
    
    pos_8c06 = hdr_pos + 8
    oodle_header = block_raw[pos_8c06:pos_8c06+6]
    oodle_sz = struct.unpack('>I', b'\x00' + oodle_header[2:5])[0]
    total_payload_len = 6 + oodle_sz
    payload = block_raw[pos_8c06:pos_8c06+total_payload_len]
    
    out = ctypes.create_string_buffer(180224)
    r = oo.OodleLZ_Decompress(payload, len(payload), out, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0:
        decomp = bytes(out[:r])
        img = decode_dxt5(decomp[:65536], 256, 256)
        png_path = f"{out_dir}/{pname}.png"
        img.save(png_path)
        bbox = img.getbbox()
        print(f"  {pname:8s}: SUCCESS! payload={len(payload)}, bbox={bbox}")
    else:
        print(f"  {pname:8s}: Oodle decompress failed!")
