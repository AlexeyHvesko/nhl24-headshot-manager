import sys, struct
sys.path.append(r'E:\NHL24PC\tools')
from compare_ubpc_orig_vs_mod import orig_db

ubpc_off = 4616284
# Print from +1440 to +1900 in 16-byte chunks
print("ubPc around data_start (+1472):")
for rel in range(1440, 1920, 16):
    chunk = orig_db[ubpc_off+rel : ubpc_off+rel+16]
    asc = ''.join(chr(b) if 32<=b<127 else '.' for b in chunk)
    print(f"  +{rel:4d}: {chunk.hex(' '):48s} | {asc}")
