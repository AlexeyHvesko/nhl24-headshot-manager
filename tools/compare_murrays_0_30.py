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

# Decompress Op 2 (Murray 1)
op2 = manifest['chunks'][1]['ops'][2]
src = dat_f if op2[0] == 'd' else cas_f
src.seek(op2[1])
blk = src.read(op2[2])
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec2 = bytes(out[:r])
pos1 = dec2.find(b'Thunder Bay') - 31 # rec_start
rec1 = dec2[pos1:pos1+180]

# Decompress Op 5 (Murray 2)
op5 = manifest['chunks'][1]['ops'][5]
src = dat_f if op5[0] == 'd' else cas_f
src.seek(op5[1])
blk = src.read(op5[2])
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec5 = bytes(out[:r])
pos2 = 209030
rec2 = dec5[pos2:pos2+180]

print("=== Murray 1 (TOR) 0..30 ===")
print("Hex:", rec1[:30].hex())
print("=== Murray 2 (DAL) 0..30 ===")
print("Hex:", rec2[:30].hex())

print("\nByte-by-byte comparison of bytes 0..30:")
for i in range(30):
    b1 = rec1[i]
    b2 = rec2[i]
    diff = "DIFF" if b1 != b2 else "    "
    print(f"Byte {i:2d}: M1=0x{b1:02x} ({b1:08b}) | M2=0x{b2:02x} ({b2:08b}) | {diff}")
