import sys, struct
sys.path.append(r'E:\NHL24PC\tools')
from compare_ubpc_orig_vs_mod import orig_db, mod_db

ubpc_off = 4616284
ubpc_end = 7011748

print("18 differing bytes in ubPc (orig vs rus_blr):")
for p in range(ubpc_off, ubpc_end):
    if orig_db[p] != mod_db[p]:
        # find which record (base = 4616284 + 1472 = 4617756? Wait let's find exact offset!)
        print(f"  abs={p} (rel={p-ubpc_off}): orig=0x{orig_db[p]:02x} -> mod=0x{mod_db[p]:02x}")

# Also check if there is a CRC32 of ubPc anywhere in Chunk 185 or DB header!
import zlib
# Let's check zlib.crc32 of ubPc or Op 5 block 0
# Wait: what is the offset of Op 5 Block 0 inside mod_db?
pos_murray = mod_db.find(b'St. Albert')
# Earlier we found Murray St. Albert at 5976229 -> rec_start = 5976199.
# In Block 0 alone, rec_start = 209030.
# So Block 0 starts at: 5976199 - 209030 = 5767169!
blk0_start = 5976199 - 209030
print(f"\nOp 5 Block 0 in mod_db: {blk0_start} .. {blk0_start + 262144}")
print(f"Check bytes at 5976199+14..16: {mod_db[5976199+14:5976199+16].hex(' ')}")
