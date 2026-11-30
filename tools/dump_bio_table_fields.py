import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml_data = f.read(1112652)

xml_text = xml_data.decode('latin-1', errors='replace')
m = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml_text, re.DOTALL)
tbl_content = m.group(1)

fields = []
for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', tbl_content):
    fields.append({
        'name': fm.group(1),
        'shortname': fm.group(2),
        'type': fm.group(3),
        'depth': int(fm.group(4))
    })

print(f"Total fields in exhibitionplayerbiotable: {len(fields)}")
int_fields = [f for f in fields if f['type'] == 'FIELDTYPE_INTEGER']
str_fields = [f for f in fields if f['type'] == 'FIELDTYPE_STRING']
print(f"String fields ({len(str_fields)}):")
for sf in str_fields:
    print(f"  {sf['name']:20s} depth={sf['depth']}")

print(f"\nInteger fields ({len(int_fields)}): total bits = {sum(f['depth'] for f in int_fields)} bits = {sum(f['depth'] for f in int_fields)/8:.1f} bytes")

for f in fields:
    if f['name'] in ['game_id', 'artid', 'hasportrait', 'team', 'jersey', 'headid', 'headtexture', 'draftteam']:
        print(f"  Field: {f['name']:15s} type={f['type']:20s} depth={f['depth']:3d} shortname={f['shortname']}")
