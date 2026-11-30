import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml = f.read(1112652).decode('latin-1', errors='replace')

for tname in ['exhibitionplayers', 'exhibitionresortplayerextras']:
    m = re.search(rf'<table\s+name="{tname}"[^>]*>(.*?)</table>', xml, re.DOTALL)
    if m:
        print(f"\n=== Table: {tname} ===")
        for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', m.group(1)):
            print(f"  Field: {fm.group(1):25s} ({fm.group(2):4s}) depth={fm.group(4)}")
