import ctypes, struct, json

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')
cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')

full_decomp = bytearray()
for op in manifest['chunks'][1]['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    full_decomp.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

# Let's inspect records around Connor McDavid, Sidney Crosby, Alex Ovechkin
import re
stars = ['McDavid', 'Crosby', 'Ovechkin', 'Robertson', 'Pavelski', 'Hintz', 'Seguin']
for s in stars:
    m = re.search(s.encode(), full_decomp)
    if m:
        pos = m.start()
        # Find exact Matt/first name offset relative to last name
        # Last name starts at rec_start + 0x55 (85)
        rec_start = pos - 85
        rec = full_decomp[rec_start:rec_start+180]
        fname = rec[0x3C:0x55].rstrip(b'\x00').decode('latin-1', errors='replace')
        lname = rec[0x55:0x6E].rstrip(b'\x00').decode('latin-1', errors='replace')
        city = rec[0x1E:0x3C].rstrip(b'\x00').decode('latin-1', errors='replace')
        print(f"\n=== Player: {fname} {lname} (from {city}) @ {rec_start} ===")
        print("  0x00-0x1E:", ' '.join(f'{b:02X}' for b in rec[:30]))
        print("  0x6E-0x90:", ' '.join(f'{b:02X}' for b in rec[0x6E:0x90]))
        print("  0x90-0xB4:", ' '.join(f'{b:02X}' for b in rec[0x90:0xB4]))
