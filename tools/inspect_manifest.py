import json

with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f:
    m = json.load(f)

print('Chunks in manifest:', len(m['chunks']))
for idx, ch in enumerate(m['chunks']):
    print(f"Chunk {idx}: guid={ch.get('guid')}, ops={len(ch.get('ops', []))}")

ops = m['chunks'][1]['ops']
print('Ops around Op 5 in chunk 1:')
for i in range(max(0, 5-2), min(len(ops), 5+4)):
    print(f"  Op {i}: {ops[i]}")
