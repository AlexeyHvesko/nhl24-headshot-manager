import struct

with open(r'E:\NHL24PC\game-UPDATE\eboot.bin', 'rb') as f:
    data = f.read()

# Search for DB magic 0x08004244 ('DB\x00\x08' LE = 0x08004244) or 'DB' in code 0x6700000..0x6850000
for name, pat in [('DB_magic_08004244', bytes.fromhex('44420008')), ('DB_magic_rev', bytes.fromhex('08004244')), ('2bytes_DB', b'DB')]:
    p = 0x6700000
    hits = []
    while True:
        p = data.find(pat, p, 0x6850000)
        if p == -1: break
        hits.append(hex(p))
        p += 1
    if len(hits) < 20:
        print(name, hits)
    else:
        print(name, f"{len(hits)} hits")

# Also check if there is a 0x04c11db7 or Murmur/FNV constant (0x811c9dc5, 0x01000193, 0x5bd1e995, 0xcc9e2d51) anywhere near T3db
for name, val in [('FNV_offset', 0x811c9dc5), ('FNV_prime', 0x01000193), ('Murmur2', 0x5bd1e995), ('Murmur3', 0xcc9e2d51), ('Adler', 65521)]:
    pat = struct.pack('<I', val)
    p = 0x6700000
    hits = []
    while True:
        p = data.find(pat, p, 0x6850000)
        if p == -1: break
        hits.append(hex(p))
        p += 1
    if hits:
        print(name, hits)
