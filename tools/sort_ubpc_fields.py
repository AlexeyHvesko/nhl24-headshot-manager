import sys, struct, re
sys.path.append(r'E:\NHL24PC\tools')
from compare_db_headers import decomp_chunk185

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml = f.read(1112652).decode('latin-1', errors='replace')

m = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml, re.DOTALL)
fmap = {}
for fm in re.finditer(r'<field\s+name="([^"]+)"\s+shortname="([^"]+)"\s+type="([^"]+)"\s+depth="([^"]+)"', m.group(1)):
    fmap[fm.group(2)] = (fm.group(1), fm.group(3), int(fm.group(4)))

db = decomp_chunk185(use_mod=True)
ubpc_off = 4616284
num_fields = struct.unpack('<I', db[ubpc_off+28:ubpc_off+32])[0]

entries = []
p = ubpc_off + 48
for i in range(num_fields):
    sn = db[p:p+4].decode('latin-1', errors='replace')
    depth, ftype, val = struct.unpack('<III', db[p+4:p+16])
    name = fmap.get(sn, ('?', '?', 0))[0]
    entries.append((val, sn, name, depth, ftype))
    p += 16

entries.sort()
print("ubPc fields sorted by header value:")
for val, sn, name, depth, ftype in entries:
    if name in ('game_id', 'artid', 'hasportrait', 'headtexture', 'headid', 'team', 'jersey', 'birthplace', 'firstname', 'lastname', 'nickname') or val < 200 or val > 1300:
        print(f"  val={val:4d} (0x{val:03x}) | {sn} | {name:25s} | depth={depth:3d} | ftype={ftype}")
