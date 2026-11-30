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

op2 = manifest['chunks'][1]['ops'][2]
src = dat_f if op2[0] == 'd' else cas_f
src.seek(op2[1])
blk = src.read(op2[2])
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec2 = bytes(out[:r])
pos = dec2.find(b'McDavid')
rec_start = pos - 86
rec = dec2[rec_start:rec_start+180]

print("McDavid 180 bytes:")
for i in range(0, 180, 20):
    row = rec[i:i+20]
    print(f"{i:3d}..{i+len(row):3d}: {' '.join(f'{b:02x}' for b in row)} | {''.join(chr(b) if 32<=b<127 else '.' for b in row)}")

# Check Crosby (jersey 87 = 0x57)
pos_c = dec2.find(b'Crosby') # if in block 2, or from block 1
print("\nWhere is 97 (0x61) in McDavid?")
for i, b in enumerate(rec):
    if b == 97:
        print(f"  Byte {i}: 0x61 = 97")
