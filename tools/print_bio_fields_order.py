import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml_data = f.read(1112652)

xml_text = xml_data.decode('latin-1', errors='replace')
m = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml_text, re.DOTALL)
tbl_content = m.group(1)

fields = []
for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', tbl_content):
    fields.append((fm.group(1), fm.group(2), fm.group(3), int(fm.group(4))))

print(f"Total fields: {len(fields)}")
for idx, (name, sname, ftype, depth) in enumerate(fields):
    print(f"{idx:2d}: {name:20s} ({sname:4s}) type={ftype:18s} depth={depth}")
