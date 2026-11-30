import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    blk = f.read(56444)
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

base = 50
num_recs = (len(dec) - base) // 180

# Check bytes 14..16 for all records
print("Players with non-zero artid (bytes 14..16) in Block 0:")
for k in range(num_recs):
    p = base + k * 180
    rec = dec[p : p + 180]
    artid = struct.unpack('<H', rec[14:16])[0]
    # Check if artid is in our portraits list or interesting
    if artid in [890, 1011, 12142, 12148, 12167, 12169, 12170, 12178, 12185, 12190, 19387, 19479, 21126, 26090, 26091, 26092, 26093, 26210, 26222]:
        fname = rec[60:85].strip().decode('latin-1', errors='replace')
        lname = rec[85:110].strip().decode('latin-1', errors='replace')
        print(f"Rec {k:4d} @ {p}: {fname:15s} {lname:15s} -> artid={artid:5d} (0x{artid:04x})")
        print(f"   rec[:30]: {rec[:30].hex(' ')}")
