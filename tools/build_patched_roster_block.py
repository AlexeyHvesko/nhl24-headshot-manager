import struct, ctypes, hashlib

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

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytearray(out[:r])

rec_start = 209030
dec[rec_start+14] = 0x81
dec[rec_start+15] = 0xbd
dec[rec_start+23] = 0x20

comp_buf = ctypes.create_string_buffer(uncomp * 2)
r_lev = oo.OodleLZ_Compress(13, bytes(dec), uncomp, comp_buf, 9, None, None, None, None, 0)

# Build full 56444-byte block
# Header: 4 bytes uncomp (262144), 1 byte flags (0x11), 1 byte codec (0x71 Leviathan), 2 bytes comp (56436)
hdr = struct.pack('>IBBH', 262144, 0x11, 0x71, 56436)
payload = bytes(comp_buf[:r_lev]) + b'\x00' * (56436 - r_lev)
full_block = hdr + payload
assert len(full_block) == 56444

save_path = r'E:\NHL24PC\tools\murray_roster_block_compressed.bin'
with open(save_path, 'wb') as f:
    f.write(full_block)

sha1_new_roster = hashlib.sha1(full_block).hexdigest()
print(f"Saved {len(full_block)} bytes to {save_path}")
print(f"Patched roster block SHA-1: {sha1_new_roster}")
