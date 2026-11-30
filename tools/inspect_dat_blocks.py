import json, struct

with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f:
    m = json.load(f)
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb') as f:
    dat = f.read()

for ch_idx, ch in enumerate(m['chunks']):
    print(f"=== Chunk {ch_idx} ===")
    for op_idx, op in enumerate(ch['ops']):
        if op[0] == 'd':
            off, ln = op[1], op[2]
            blk = dat[off : off+ln]
            p = 0
            b = 0
            while p < len(blk):
                uncomp, fl, codec, comp = struct.unpack('>IBBH', blk[p:p+8])
                tail = blk[p+8+comp-8 : p+8+comp]
                head = blk[p+8 : p+16]
                print(f"  Op {op_idx:2d} blk {b}: uncomp={uncomp}, fl={hex(fl)}, codec={hex(codec)}, comp={comp:5d} | head={head.hex()} | tail={tail.hex()}")
                p += 8 + comp
                b += 1
                if b > 3: break
