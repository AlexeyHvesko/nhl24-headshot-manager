import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml = f.read(1112652).decode('latin-1', errors='replace')

table_names = re.findall(r'<table\s+name="([^"]+)"', xml)
print(f"Total tables: {len(table_names)}")
for t in sorted(table_names):
    if any(k in t.lower() for k in ['port', 'art', 'head', 'face', 'pic', 'tex', 'bio', 'play', 'vis']):
        print(f"  {t}")
