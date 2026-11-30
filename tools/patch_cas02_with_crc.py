import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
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

# Build EA CRC32 table (poly 0x04C11DB7, MSB-first)
table = []
for i in range(256):
    c = i << 24
    for _ in range(8):
        c = (((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF) if (c & 0x80000000) else ((c << 1) & 0xFFFFFFFF)
    table.append(c)

# 1. Read original Block 0
with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    orig_blk0 = f.read()

out = ctypes.create_string_buffer(262144)
r = oo.OodleLZ_Decompress(orig_blk0[8:], len(orig_blk0)-8, out, 262144, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r == 262144
dec = bytearray(out[:r])

# Patch Matt Murray artid = 890 (0x037a -> 7a 03)
assert dec[209030+14] == 0x9e and dec[209030+15] == 0x1e
diff_14 = 0x9e ^ 0x7a
diff_15 = 0x1e ^ 0x03
dec[209030+14] = 0x7a
dec[209030+15] = 0x03

# 2. Compress patched Block 0 with Kraken lv8
cbuf = ctypes.create_string_buffer(262144 * 2)
rk = oo.OodleLZ_Compress(8, bytes(dec), 262144, cbuf, 8, None, None, None, None, 0)
assert rk <= 56436
new_blk0 = struct.pack('>IBBH', 262144, 0x11, 0x70, 56436) + bytes(cbuf[:rk]) + b'\x00' * (56436 - rk)
assert len(new_blk0) == 56444

# 3. Compute delta CRC from 5976212 (exact offset of 9e 1e in mod_db) to 7011748!
# 5976212: diff_14, 5976213: diff_15, remaining zeros: 7011748 - 5976214 = 1035534 bytes
c_delta = 0
c_delta = ((c_delta << 8) ^ table[((c_delta >> 24) ^ diff_14) & 0xFF]) & 0xFFFFFFFF
c_delta = ((c_delta << 8) ^ table[((c_delta >> 24) ^ diff_15) & 0xFF]) & 0xFFFFFFFF
for _ in range(7011748 - 5976214):
    c_delta = ((c_delta << 8) ^ table[(c_delta >> 24) & 0xFF]) & 0xFFFFFFFF

cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
with open(cas02_path, 'r+b') as f:
    # Verify existing CRC in Op 6 (offset 4482945 + 8 + 196004 = 4678957)
    f.seek(4678957)
    old_crc_bytes = f.read(4)
    old_crc = struct.unpack('<I', old_crc_bytes)[0]
    print(f"Current ubPc CRC in cas_02 @ 4678957: 0x{old_crc:08x}")
    orig_mod_crc = 0xe0e6d1d0
    new_crc = orig_mod_crc ^ c_delta
    print(f"Delta CRC: 0x{c_delta:08x}")
    print(f"New ubPc CRC: 0x{new_crc:08x}")
    
    # Write Block 0
    f.seek(4379969)
    f.write(new_blk0)
    
    # Write New CRC
    f.seek(4678957)
    f.write(struct.pack('<I', new_crc))

print("SUCCESS! Patched Block 0 (artid=890) AND updated ubPc CRC in cas_02.cas!")
