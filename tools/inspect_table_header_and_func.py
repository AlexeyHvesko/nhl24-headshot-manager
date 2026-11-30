import sys, struct, ctypes, json, zlib
sys.path.append(r'E:\NHL24PC\tools')
from compare_db_headers import decomp_chunk185

mod_db = decomp_chunk185(use_mod=True)

# Directory: ubPc is at abs 4616284
# Let's inspect bytes around 4616284, and also table 0 (1113628) and table 1 (1405204)
for name, off in [('kVlL (0)', 1113628), ('NXqo (1)', 1405204), ('KdqM (2)', 1783180), ('ubPc (7)', 4616284)]:
    print(f"=== {name} @ {off} ===")
    print("  -32..0 :", mod_db[off-32:off].hex(' '))
    print("  0..+64 :", mod_db[off:off+64].hex(' '))
    # Check if there is a 4-byte or 8-byte header before records
    # Note: ubPc records are 180 bytes each. Let's check where first record starts relative to 4616284!
    # We found Murray St. Albert at 5976229 (birthplace at rec+30 -> rec_start = 5976199)
    # Wait: 5976199 - 4616284 = 1359915! 1359915 % 180 = ?

diff_from_tbl = (5976229 - 30) - 4616284
print(f"\nMurray rec_start (5976199) - ubPc_off (4616284) = {diff_from_tbl}, mod 180 = {diff_from_tbl % 180}")
# Wait! Let's check what 4616284 + (diff_from_tbl % 180) looks like:
rem = diff_from_tbl % 180
print(f"First record of ubPc @ 4616284 + {rem} = {4616284 + rem}:")
rec0 = mod_db[4616284 + rem : 4616284 + rem + 180]
print("  birthplace:", rec0[30:60])
print("  firstname :", rec0[60:85])
print("  lastname  :", rec0[85:110])
