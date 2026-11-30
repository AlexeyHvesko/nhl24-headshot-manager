import os, struct, ctypes, hashlib

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Compress.restype = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p,
    ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p
]
oo.OodleLZ_Decompress.restype = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

# 1. Restore cas_02.cas Block 0 and ubPc CRC to original clean rus_blr state
CAS02 = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
ORIG_BLK0 = r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin'
with open(ORIG_BLK0, 'rb') as f:
    orig_blk0 = f.read()
assert len(orig_blk0) == 56444

with open(CAS02, 'r+b') as f:
    f.seek(4379969)
    f.write(orig_blk0)
    f.seek(4678957)
    f.write(struct.pack('<I', 0xe0e6d1d0))
    f.flush()
    f.seek(4379969)
    assert hashlib.sha1(f.read(56444)).hexdigest() == hashlib.sha1(orig_blk0).hexdigest()
    f.seek(4678957)
    assert struct.unpack('<I', f.read(4))[0] == 0xe0e6d1d0
print("Restored cas_02.cas Block 0 & ubPc CRC (0xe0e6d1d0) cleanly.")

# 2. Backup and patch p25291 in game\Data\...\nhl_installpackage_02\cas_01.cas
CAS01 = r'E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
SLOT_OFF = 811101565
SLOT_SZ  = 8 + 29591  # 29599 bytes
BAK_FILE = r'E:\NHL24PC\user\mods_backup\headshot\p25291_orig_block.bin'

with open(CAS01, 'rb') as f:
    f.seek(SLOT_OFF)
    orig_p = f.read(SLOT_SZ)
assert len(orig_p) == SLOT_SZ
assert orig_p[:8] == bytes.fromhex('0002c00011707397'), f"Unexpected p25291 header: {orig_p[:8].hex()}"

if not os.path.exists(BAK_FILE):
    with open(BAK_FILE, 'wb') as f:
        f.write(orig_p)
    print(f"Backed up original p25291 ({SLOT_SZ}B, SHA-1: {hashlib.sha1(orig_p).hexdigest()})")
else:
    print(f"Backup already exists: {BAK_FILE}")

with open(r'E:\NHL24PC\tools\custom_headshot_swizzled.bin', 'rb') as f:
    src = f.read()
assert len(src) == 180224

cbuf = ctypes.create_string_buffer(len(src) * 2)
r = oo.OodleLZ_Compress(8, src, len(src), cbuf, 7, None, None, None, None, None)
assert r > 0 and (8 + r) <= SLOT_SZ, f"Compression failed or too big: r={r}"
payload = bytes(cbuf[:r])

vbuf = ctypes.create_string_buffer(180224)
vr = oo.OodleLZ_Decompress(payload, r, vbuf, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert vr == 180224 and bytes(vbuf[:vr]) == src, "Roundtrip failed!"

hdr = struct.pack('>IBBH', 180224, 0x11, 0x70, r)
new_blk = (hdr + payload).ljust(SLOT_SZ, b'\x00')
assert len(new_blk) == SLOT_SZ
new_sha1 = hashlib.sha1(new_blk).hexdigest()

with open(r'E:\NHL24PC\tools\mods\headshot_p25291_texture.bin', 'wb') as f:
    f.write(new_blk)

with open(CAS01, 'r+b') as f:
    f.seek(SLOT_OFF)
    f.write(new_blk)
    f.flush()
    f.seek(SLOT_OFF)
    assert hashlib.sha1(f.read(SLOT_SZ)).hexdigest() == new_sha1

print(f"SUCCESS! Patched p25291 @ {SLOT_OFF} ({SLOT_SZ}B, Kraken lv7={r}B), SHA-1: {new_sha1}")
