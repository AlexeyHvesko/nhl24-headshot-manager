import os, struct, ctypes, hashlib

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Compress.restype  = ctypes.c_int64
oo.OodleLZ_Compress.argtypes = [
    ctypes.c_int, ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p,
    ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p
]
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

CAS_PATH = r'E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
SLOT_OFF = 804747691
SLOT_SZ  = 30309
BAK_DIR  = r'E:\NHL24PC\user\mods_backup\headshot'
BAK_FILE = os.path.join(BAK_DIR, 'p26034_orig_block.bin')

# 1. Backup original slot
os.makedirs(BAK_DIR, exist_ok=True)
with open(CAS_PATH, 'rb') as f:
    f.seek(SLOT_OFF)
    orig_blk = f.read(SLOT_SZ)
assert len(orig_blk) == SLOT_SZ
assert orig_blk[:4] == b'\x00\x02\xc0\x00', f"Unexpected header: {orig_blk[:8].hex()}"

if not os.path.exists(BAK_FILE):
    with open(BAK_FILE, 'wb') as f:
        f.write(orig_blk)
    print(f"Backed up original p26034 ({SLOT_SZ}B, SHA-1: {hashlib.sha1(orig_blk).hexdigest()}) to {BAK_FILE}")
else:
    print(f"Backup already exists: {BAK_FILE}")

# 2. Load custom swizzled texture and compress with Kraken lv7 (0x70)
with open(r'E:\NHL24PC\tools\custom_headshot_swizzled.bin', 'rb') as f:
    src = f.read()
assert len(src) == 180224

cbuf = ctypes.create_string_buffer(len(src) * 2)
r = oo.OodleLZ_Compress(8, src, len(src), cbuf, 7, None, None, None, None, None)
assert r > 0 and (8 + r) <= SLOT_SZ, f"Compression failed or too big: r={r}"
payload = bytes(cbuf[:r])

# Verify roundtrip decompression
vbuf = ctypes.create_string_buffer(180224)
vr = oo.OodleLZ_Decompress(payload, r, vbuf, 180224, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert vr == 180224 and bytes(vbuf[:vr]) == src, "Roundtrip verification failed!"

# Build block: 8B Frostbite header (exact payload len) + payload + zero pad to SLOT_SZ
hdr = struct.pack('>IBBH', 180224, 0x11, 0x70, r)
new_blk = (hdr + payload).ljust(SLOT_SZ, b'\x00')
assert len(new_blk) == SLOT_SZ

new_sha1 = hashlib.sha1(new_blk).hexdigest()
with open(r'E:\NHL24PC\tools\mods\headshot_p26034_texture.bin', 'wb') as f:
    f.write(new_blk)

# 3. Write to game\Data\...\cas_01.cas and verify
with open(CAS_PATH, 'r+b') as f:
    f.seek(SLOT_OFF)
    f.write(new_blk)
    f.flush()
    f.seek(SLOT_OFF)
    verify_blk = f.read(SLOT_SZ)

assert hashlib.sha1(verify_blk).hexdigest() == new_sha1, "Write verification failed!"
print(f"SUCCESS! Patched p26034 @ {SLOT_OFF} ({SLOT_SZ}B, Kraken lv7={r}B), SHA-1: {new_sha1}")
