import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml_data = f.read(1112652)

xml_text = xml_data.decode('latin-1', errors='replace')
for m in re.finditer(r'<table\s+name="([^"]+)"([^>]*)>', xml_text):
    tname = m.group(1)
    attrs = m.group(2)
    if 'player' in tname or 'bio' in tname or 'roster' in tname:
        print(f"Table: {tname} | {attrs}")
