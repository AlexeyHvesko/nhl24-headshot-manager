import struct, re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    data = f.read(2000000)

db_magic = data.find(b'DB\x00\x08')
print(f"DB magic found at: {db_magic}")

# Let's also parse the XML to map 4-char shortnames to table names
xml_text = data[:db_magic].decode('latin-1', errors='replace')
table_map = {}
for m in re.finditer(r'<table\s+name="([^"]+)"\s+shortname="([^"]+)"', xml_text):
    table_map[m.group(2)] = m.group(1)

print(f"Found {len(table_map)} tables in schema.")
if 'exhibitionplayerbiotable' in table_map.values():
    # Find shortname for exhibitionplayerbiotable
    for k, v in table_map.items():
        if v == 'exhibitionplayerbiotable':
            print(f"exhibitionplayerbiotable shortname: {k}")

# Parse DB table directory
# Header at db_magic:
# 4B magic "DB\x00\x08"
# 4B unknown
# 4B total DB size?
# 4B unknown
# 2B num_tables?
f = data[db_magic:]
header = f[:32]
print("DB header:", header.hex(' '))
num_tables = struct.unpack('<I', f[16:20])[0]
print(f"num_tables: {num_tables}")

# Let's inspect directory entries
p = 20
for i in range(num_tables):
    shortname = f[p:p+4].decode('latin-1', errors='replace')
    t_offset, t_records, t_rec_size = struct.unpack('<III', f[p+4:p+16])
    t_name = table_map.get(shortname, 'UNKNOWN')
    print(f"Table {i:2d} [{shortname}] ({t_name}): offset={t_offset} (abs={db_magic+t_offset}), records={t_records}, rec_size={t_rec_size}")
    p += 16
