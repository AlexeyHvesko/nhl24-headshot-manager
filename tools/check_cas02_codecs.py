with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas', 'rb') as f:
    f.seek(198000000)
    data = f.read(500000)

import struct
codecs = {}
p = 0
while p + 8 <= len(data):
    if data[p:p+4] == b'\x00\x02\xc0\x00': # 180224 uncomp (headshot size)
        flags = data[p+4]
        codec = data[p+5]
        comp = struct.unpack('>H', data[p+6:p+8])[0]
        codecs[codec] = codecs.get(codec, 0) + 1
        p += 8 + comp
    else:
        p += 1

print("Headshot texture codecs around 198MB in cas_01.cas:")
for c, cnt in codecs.items():
    print(f"  Codec 0x{c:02x}: {cnt} blocks")
