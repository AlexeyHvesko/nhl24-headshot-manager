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

for b_idx in [1, 2, 3, 4, 5]:
    op = manifest['chunks'][1]['ops'][b_idx]
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    dec = bytes(out[:r]) if r > 0 else blk[8:8+uncomp]
    
    pos = dec.find(b'Matthews')
    if pos != -1:
        rec_start = pos - 86
        rec = dec[rec_start:rec_start+180]
        fname = rec[60:85].split(b'\x00')[0]
        lname = rec[85:110].split(b'\x00')[0]
        print(f"Auston Matthews in Block {b_idx}: {fname} {lname}")
        print("  0..30:   ", rec[:30].hex())
        print("  135..180:", rec[135:180].hex())
