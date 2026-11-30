cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
offset = 198160206

with open(cas_path, 'rb') as f:
    f.seek(offset)
    data = f.read(50000)

# Search for chunks or texture data
print(f"Data length: {len(data)}")
# Look for DDS magic or BC3/BC7 data or chunk headers
import re
for m in re.finditer(rb'chunkMeta|\.chunk|RIFF|DDS |EBX|EFIX', data):
    tag = m.group()
    pos = m.start()
    print(f"Tag {tag.decode('latin-1', errors='replace'):15s} @ +{pos:5d} (0x{offset+pos:08X})")
