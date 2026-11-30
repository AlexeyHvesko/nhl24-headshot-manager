import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    text = f.read(1112652).decode('latin-1')

m = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', text, re.DOTALL)
tbl_content = m.group(1)

fields = []
for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', tbl_content):
    fields.append({
        'name': fm.group(1),
        'shortname': fm.group(2),
        'type': fm.group(3),
        'depth': int(fm.group(4))
    })

total_bits = 0
for i, f in enumerate(fields):
    print(f"{i:2d}: bit {total_bits:4d}..{total_bits+f['depth']:4d} ({f['depth']:3d}b) | {f['name']:25s} | {f['type']:18s} | {f['shortname']}")
    total_bits += f['depth']

print(f"\nTotal bits: {total_bits} = {total_bits/8:.1f} bytes")
