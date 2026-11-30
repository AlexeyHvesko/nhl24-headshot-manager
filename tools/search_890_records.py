import struct, ctypes, json

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

# Decompress Op 1 (which has player records) and Op 2, 3, 4, 5
for b_idx in [1, 2, 3, 4, 5]:
    op = manifest['chunks'][1]['ops'][b_idx]
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    dec = bytes(out[:r]) if r > 0 else blk[8:8+uncomp]
    
    # Check for 890 (0x037A)
    # Could be big-endian (03 7a) or little-endian (7a 03) or bit-aligned
    for i in range(len(dec) - 1):
        if dec[i:i+2] in (b'\x03\x7a', b'\x7a\x03'):
            # Check if this falls inside a player record by looking for nearby strings
            rec_start = (i // 180) * 180
            # Check if there's an ascii name at rec_start+60 or rec_start+85
            s = dec[i-30:i+30]
            # print matching position
            # Only print if within 0..30 of a record
            rel_in_rec = i % 180
            if rel_in_rec < 30:
                print(f"Block {b_idx}, pos {i} (rel_in_rec {rel_in_rec}): byte={dec[i:i+2].hex()}, context={dec[max(0,i-10):i+15].hex()}")
