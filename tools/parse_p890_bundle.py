cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
start = 198160206 + 856
end = 198160206 + 30382

with open(cas_path, 'rb') as f:
    f.seek(start)
    raw = f.read(end - start)

print(f"Bundle size: {len(raw)} bytes")

# Find all 4-byte headers
import re
for m in re.finditer(rb'EBX|RIFF|DDS |EFIX|\x8c\x06', raw):
    tag = m.group()
    pos = m.start()
    hex_tag = tag.hex()
    ascii_tag = ''.join(chr(b) if 32<=b<127 else '.' for b in tag)
    print(f"  Pos 0x{pos:04X} (+{pos:5d}): {ascii_tag:8s} ({hex_tag})")
