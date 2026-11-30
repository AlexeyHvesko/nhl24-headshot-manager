import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

# Load original chunk 185 decompressed data or Op 5
with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    blk = f.read(56444)
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

known_artids = [127, 218, 243, 346, 384, 451, 890, 1011, 1606, 4542, 8089, 8228, 12142]

base = 50
num_recs = (len(dec) - base) // 180
print(f"Scanning {num_recs} records in Block 0...")

for artid in known_artids:
    artid_le = struct.pack('<H', artid)
    artid_be = struct.pack('>H', artid)
    for k in range(num_recs):
        p = base + k * 180
        rec = dec[p : p + 180]
        # Check integer parts: 0..30 and 135..180
        int_parts = rec[:30] + rec[135:180]
        if artid_le in int_parts or artid_be in int_parts:
            fname = rec[60:85].strip().decode('latin-1', errors='replace')
            lname = rec[85:110].strip().decode('latin-1', errors='replace')
            pos_le = rec.find(artid_le)
            pos_be = rec.find(artid_be)
            print(f"artid {artid:5d}: Player '{fname} {lname}' (Rec {k} @ {p}) -> pos_le={pos_le}, pos_be={pos_be}")
