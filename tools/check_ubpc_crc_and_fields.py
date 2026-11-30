import sys, struct, zlib
sys.path.append(r'E:\NHL24PC\tools')
from compare_db_headers import decomp_chunk185

mod_db = decomp_chunk185(use_mod=True)
ubpc_off = 4616284
next_off = 7011748 # fMVl
tbl = mod_db[ubpc_off : next_off]

print(f"ubPc total len: {len(tbl)}")
crc_0, unk4, rec_sz, unk12, unk16, crc_20, unk24, num_fields, unk32, crc_36 = struct.unpack('<IIIIIIIIII', tbl[:40])
print(f"crc_0  = 0x{crc_0:08x}")
print(f"rec_sz = {rec_sz}, unk12 = {unk12} (0x{unk12:x}), num_fields = {num_fields}")
print(f"crc_20 = 0x{crc_20:08x}, unk24 = 0x{unk24:08x}, crc_36 = 0x{crc_36:08x}")

# Parse the 89 fields! Each field descriptor is 16 bytes starting at offset 48!
# Wait: at offset 48: 'uGEA' (4B), depth (4B), flags/type (4B), bit_offset (4B)
p = 48
print("\nFields in ubPc (looking for lOnr=artid, SvcL=hasportrait, wBIz=game_id):")
for i in range(num_fields):
    fname = tbl[p:p+4].decode('latin-1', errors='replace')
    depth, ftype, bit_off = struct.unpack('<III', tbl[p+4:p+16])
    if fname in ('lOnr', 'SvcL', 'wBIz', 'HdeP', 'QbMR', 'MFzJ', 'cXHn', 'dXSB', 'sVRt'):
        print(f"  Field {i:2d}: {fname} | depth={depth:3d} | type={ftype} | bit_off={bit_off:4d} (byte {bit_off//8:3d}, bit {bit_off%8})")
    p += 16

data_start = p
print(f"\nField descriptors end at +{data_start} (abs {ubpc_off + data_start})")
# Wait: what is at tbl[data_start : data_start+32]?
print("At data_start:", tbl[data_start:data_start+32].hex(' '))

# Test CRC32 of various ranges against crc_0, crc_20, crc_36
# Also check table 0 (kVlL) @ 1113628..1405204
kvl_off = 1113628
kvl = mod_db[kvl_off : 1405204]
k_crc0 = struct.unpack('<I', kvl[:4])[0]
k_nf = struct.unpack('<I', kvl[28:32])[0]
k_end = 48 + k_nf * 16
print(f"\nkVlL: len={len(kvl)}, crc_0=0x{k_crc0:08x}, nf={k_nf}, hdr_end={k_end}")
print("  crc32(kvl[4:])      =", hex(zlib.crc32(kvl[4:]) & 0xffffffff))
print("  crc32(kvl[k_end:])  =", hex(zlib.crc32(kvl[k_end:]) & 0xffffffff))
print("  crc32(kvl[4:k_end]) =", hex(zlib.crc32(kvl[4:k_end]) & 0xffffffff))
print("  crc32(kvl[48:k_end])=", hex(zlib.crc32(kvl[48:k_end]) & 0xffffffff))
