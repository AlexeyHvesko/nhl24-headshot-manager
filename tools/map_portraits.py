import json, struct, ctypes

cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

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

full_decomp = bytearray()
for op in manifest['chunks'][1]['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    full_decomp.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

p_ids = [1011, 12142, 12148, 12167, 12169, 12170, 12178, 12185, 12190, 127, 
         1606, 19387, 19479, 21126, 218, 243, 26090, 26091, 26092, 26093, 
         26210, 26222, 346, 384, 451, 4542, 8089, 8228, 890]

print("Looking up the 29 portrait IDs in player database...")
found_map = {}
for pid in p_ids:
    target_le = struct.pack('<H', pid)
    # Search for this portrait id in full_decomp
    idx = 0
    while True:
        pos = full_decomp.find(target_le, idx)
        if pos == -1: break
        # Check if this looks like a player record (e.g. valid ascii name before it)
        # In the 64-byte record: name was at pos - 0x32 (approx)
        for offset_before in [0x32, 0x3A, 0x1E, 0x40]:
            candidate_name = full_decomp[pos-offset_before : pos-offset_before+25].rstrip(b'\x00')
            if candidate_name.isalpha() and len(candidate_name) >= 3:
                found_map[pid] = (candidate_name.decode('latin-1'), pos)
                break
        if pid in found_map: break
        idx = pos + 1

for pid in p_ids:
    if pid in found_map:
        name, pos = found_map[pid]
        print(f"  p{pid:5d} -> {name:20s} (@ offset {pos})")
    else:
        print(f"  p{pid:5d} -> (unmatched)")
