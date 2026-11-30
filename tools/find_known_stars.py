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

# Search across all 15 blocks for McDavid and Crosby
for b_idx, op in enumerate(manifest['chunks'][1]['ops']):
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    dec = bytes(out[:r]) if r > 0 else blk[8:8+uncomp]
    
    for target in [b'McDavid', b'Crosby', b'Ovechkin', b'Bergeron']:
        pos = dec.find(target)
        if pos != -1:
            # Lastname is at +85 from rec start!
            rec_start = pos - 85 - 1 # because of the leading 0x00
            if dec[rec_start+86:rec_start+86+len(target)] == target:
                rec = dec[rec_start:rec_start+180]
                fname = rec[60:85].split(b'\x00')[0]
                lname = rec[85:110].split(b'\x00')[0]
                bplace = rec[30:60].split(b'\x00')[0]
                print(f"Block {b_idx} (op {op[0]} @ {op[1]}), pos {pos}: {fname} {lname} from {bplace}")
                print(f"  0..30:   {rec[:30].hex()}")
                print(f"  135..180:{rec[135:180].hex()}")
