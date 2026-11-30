import re, struct

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'

with open(cas_path, 'rb') as f:
    f.seek(180 * 1024 * 1024)
    data = f.read(30 * 1024 * 1024)

base_off = 180 * 1024 * 1024
matches = []
for m in re.finditer(rb'ui/textures/common/playerportraits/(p[0-9]+)\.chunkMeta', data):
    pname = m.group(1).decode()
    pos = base_off + m.start()
    matches.append((pname, pos))

print(f"Found {len(matches)} chunkMeta portrait entries:")
for i, (pname, pos) in enumerate(matches):
    next_pos = matches[i+1][1] if i + 1 < len(matches) else pos + 30000
    size = next_pos - pos
    print(f"  {pname:8s} @ 0x{pos:08X} ({pos:9d}) | size = {size:6d} bytes")
