import re, struct, ctypes, json

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml = f.read(1112652).decode('latin-1', errors='replace')

tmap = {}
for m in re.finditer(r'<table\s+name="([^"]+)"\s+shortname="([^"]+)"', xml):
    tmap[m.group(2)] = m.group(1)

for s in ('kVlL', 'NXqo', 'KdqM', 'yrDg', 'GezY', 'xmja', 'dSvy', 'ubPc'):
    print(f"{s} -> {tmap.get(s)}")

# Now check offsets in mod_db
from compare_db_headers import decomp_chunk185
mod_db = decomp_chunk185(use_mod=True)
db_off = mod_db.find(b'DB\x00\x08')
print(f"\nDB magic at {db_off}, total len={len(mod_db)}")

# Parse directory properly: 24 bytes header before first entry!
# Wait: 4B magic + 4B unk + 4B size + 4B unk + 4B num_tables + 4B unk(crc?) = 24 bytes!
num_tbl = struct.unpack('<I', mod_db[db_off+16 : db_off+20])[0]
p = db_off + 24
print(f"Directory starts at +{p - db_off}, num_tbl={num_tbl}")
# Note: table offsets are relative to something (after directory!)
dir_end = p + num_tbl * 8
print(f"Directory ends at +{dir_end - db_off} (abs {dir_end})")

for i in range(10):
    sn = mod_db[p+i*8 : p+i*8+4].decode('latin-1', errors='replace')
    off = struct.unpack('<I', mod_db[p+i*8+4 : p+i*8+8])[0]
    abs_off = dir_end + off
    print(f"  [{i:2d}] {sn} ({tmap.get(sn,'?'):30s}): rel={off:8d} (0x{off:06x}), abs={abs_off}")
