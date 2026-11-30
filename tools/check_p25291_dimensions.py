import struct, pyswizzle
from PIL import Image

raw = open(r"E:\NHL24PC\tools\p25291_orig_decomp.bin", "rb").read()
print("Total len:", len(raw))

# Check where non-zero alpha/color blocks exist in raw
nonzero_chunks = []
for off in range(0, len(raw), 1024):
    blk = raw[off:off+1024]
    if any(b != 0 for b in blk):
        nonzero_chunks.append(off)
print("Nonzero 1KB offsets:", nonzero_chunks[0], "..", nonzero_chunks[-1], "count:", len(nonzero_chunks))
# Find gaps in nonzero_chunks
gaps = []
for i in range(1, len(nonzero_chunks)):
    if nonzero_chunks[i] - nonzero_chunks[i-1] > 1024:
        gaps.append((nonzero_chunks[i-1]+1024, nonzero_chunks[i]))
print("Zero gaps >= 1KB:", gaps[:10])

# Also decode using pyswizzle.ps4_unswizzle (let's check dir(pyswizzle) first)
print("pyswizzle attrs:", [a for a in dir(pyswizzle) if not a.startswith("_")])
