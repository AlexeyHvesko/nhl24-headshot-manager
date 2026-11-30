import json

with open('E:/NHL24PC/tools/mods/rus_blr_eu160_v5.json') as f:
    manifest = json.load(f)

c1 = manifest['chunks'][1]
chunk_base = int(c1['toc_new'][8:16], 16) # 0x0036EB57 = 3599191
print(f"Chunk 185 base in cas_02.cas: {chunk_base}")

cur_pos = chunk_base
for i, op in enumerate(c1['ops']):
    print(f"Op {i:2d} ({op[0]}): starts at cas_02+{cur_pos}, size={op[2]} (source: {'dat' if op[0]=='d' else 'cas_01'}+{op[1]})")
    if i == 5:
        op5_cas02_offset = cur_pos
    cur_pos += op[2]

print(f"\nOp 5 in cas_02.cas is at offset: {op5_cas02_offset}, size: {c1['ops'][5][2]}")
print(f"Op 5 in cas_01.cas is at offset: {c1['ops'][5][1]}, size: {c1['ops'][5][2]}")
