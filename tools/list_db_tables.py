import struct, re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    f.seek(1112652)
    db = f.read(5000000)

xml_text = ""
with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml_text = f.read(1112652).decode('latin-1', errors='replace')

table_map = {}
for m in re.finditer(r'<table\s+name="([^"]+)"\s+shortname="([^"]+)"', xml_text):
    table_map[m.group(2)] = m.group(1)

num_tables = struct.unpack('<I', db[16:20])[0]
print(f"num_tables: {num_tables}")

entries = []
p = 20
for i in range(num_tables):
    sname = db[p:p+4].decode('latin-1', errors='replace')
    off = struct.unpack('<I', db[p+4:p+8])[0]
    tname = table_map.get(sname, 'UNKNOWN')
    entries.append((off, sname, tname))
    p += 8

entries.sort()
print("\nSorted DB tables by offset:")
for off, sname, tname in entries:
    print(f"  Offset 0x{off:08x} ({off:8d}, abs {1112652+off:8d}): [{sname}] {tname}")
