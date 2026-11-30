import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64
]

table = []
for i in range(256):
    c = i << 24
    for _ in range(8):
        c = (((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF) if (c & 0x80000000) else ((c << 1) & 0xFFFFFFFF)
    table.append(c)

with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    orig_blk0 = f.read()

out = ctypes.create_string_buffer(262144)
r = oo.OodleLZ_Decompress(orig_blk0[8:], len(orig_blk0)-8, out, 262144, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == 262144
dec = bytearray(out[:r])

# Verify positions
assert dec[209030+14] == 0x9e and dec[209030+15] == 0x1e
assert dec[209030+61:209030+65] == b'Matt'

# Patch artid = 890 AND Matt -> Matx
dec[209030+14] = 0x7a
dec[209030+15] = 0x03
dec[209030+64] = ord('x')

cbuf = ctypes.create_string_buffer(262144 * 2)
rk = oo.OodleLZ_Compress(8, bytes(dec), 262144, cbuf, 8, None, None, None, None, 0)
assert rk <= 56436, f"rk={rk}"
new_blk0 = struct.pack('>IBBH', 262144, 0x11, 0x70, 56436) + bytes(cbuf[:rk]) + b'\x00' * (56436 - rk)

# Compute delta CRC:
# offset 209044 (5976212): diff_14
# offset 209045 (5976213): diff_15
# offset 209094 (5976262): diff_64 = ord('t') ^ ord('x')
# end offset: 7011748
c_delta = 0
def step(byte_val):
    global c_delta
    c_delta = ((c_delta << 8) ^ table[((c_delta >> 24) ^ byte_val) & 0xFF]) & 0xFFFFFFFF

step(0x9e ^ 0x7a)
step(0x1e ^ 0x03)
for _ in range(5976262 - 5976214):
    step(0)
step(ord('t') ^ ord('x'))
for _ in range(7011748 - 5976263):
    step(0)

new_crc = 0xe0e6d1d0 ^ c_delta
cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
with open(cas02_path, 'r+b') as f:
    f.seek(4379969)
    f.write(new_blk0)
    f.seek(4678957)
    f.write(struct.pack('<I', new_crc))

print(f"Patched Matx + artid=890! rk={rk}, new_crc=0x{new_crc:08x}")
