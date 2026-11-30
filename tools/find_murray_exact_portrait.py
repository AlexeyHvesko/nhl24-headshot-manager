import re, struct, json, ctypes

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

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')
full_decomp = bytearray()
for op in manifest['chunks'][1]['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    full_decomp.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

print("Searching for Murray in second half of Chunk 185 (around 3,000,000 - 3,900,000)...")
for m in re.finditer(b'Murray\x00', full_decomp[3000000:]):
    pos = 3000000 + m.start()
    # The record starts at pos - 0x21 (33 bytes before Murray)
    rec_start = pos - 0x21
    rec = full_decomp[rec_start:rec_start+64]
    fname = rec[0x08:0x21].rstrip(b'\x00').decode('latin-1', errors='replace')
    lname = rec[0x21:0x3A].rstrip(b'\x00').decode('latin-1', errors='replace')
    pid = struct.unpack('<H', rec[0x3A:0x3C])[0]
    player_id = struct.unpack('<I', rec[0x00:0x04])[0]
    print(f"  @{rec_start:7d} (0x{rec_start:06X}): {fname} {lname} -> PlayerID={player_id}, PortraitID={pid} (p{pid})")
