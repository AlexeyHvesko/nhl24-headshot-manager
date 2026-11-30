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

# Search for 890 (0x037A in uint16, LE = 7A 03, BE = 03 7A) in player records
# Let's find any player record containing 0x037A or 0x7A03
target_le = b'\x7a\x03'
target_be = b'\x03\x7a'

print("Searching for artid 890 (LE 7A 03, BE 03 7A)...")
for pos in range(0, len(full_decomp) - 180, 180):
    rec = full_decomp[pos:pos+180]
    if target_le in rec or target_be in rec:
        fname = rec[0x3C:0x55].rstrip(b'\x00').decode('latin-1', errors='replace')
        lname = rec[0x55:0x6E].rstrip(b'\x00').decode('latin-1', errors='replace')
        if fname and lname:
            print(f"  Player @ {pos}: {fname} {lname}")
