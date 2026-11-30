import struct
cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
# The EBX header for p890 is right before the texture chunk
offset = 198160206

with open(cas_path, 'rb') as f:
    f.seek(offset)
    data = f.read(1500)

# Search for dimensions (256, 512, format etc.)
# In Frostbite Texture2D header:
# width (uint16), height (uint16), depth (uint16), sliceCount (uint16)
for i in range(len(data) - 4):
    w, h = struct.unpack('<HH', data[i:i+4])
    if (w, h) in [(256, 256), (512, 512), (256, 512), (512, 256)]:
        print(f"Match (w={w}, h={h}) at offset +{i} (0x{offset+i:08X})")
