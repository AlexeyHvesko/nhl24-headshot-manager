import struct

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    raw = f.read(102976)

p = 0
block_idx = 0
while p < len(raw):
    hdr = raw[p:p+8]
    if len(hdr) < 8: break
    uncomp = struct.unpack('>I', hdr[:4])[0]
    flags = hdr[4]
    codec = hdr[5]
    comp = struct.unpack('>H', hdr[6:8])[0]
    print(f"Block {block_idx} @ p={p}: uncomp={uncomp}, flags=0x{flags:02x}, codec=0x{codec:02x}, comp={comp}, end={p+8+comp}")
    p += 8 + comp
    block_idx += 1

print(f"Total consumed: {p}/{len(raw)}")
