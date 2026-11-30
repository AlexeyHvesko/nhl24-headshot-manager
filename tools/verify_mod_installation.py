import hashlib, struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

# 1. Check texture
tex_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
with open(tex_path, 'rb') as f:
    f.seek(198161207)
    tex_bytes = f.read(28926)
tex_sha1 = hashlib.sha1(tex_bytes).hexdigest()
print(f"1. Texture slot SHA-1: {tex_sha1}")
assert tex_sha1 == '0e2892aae5a53c88be077c00e9db2283d2342dc8', "Texture hash mismatch!"

# 2. Check roster cas_01
ros01_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas'
with open(ros01_path, 'rb') as f:
    f.seek(113070525)
    ros01_bytes = f.read(56444)
ros01_sha1 = hashlib.sha1(ros01_bytes).hexdigest()
print(f"2. Roster cas_01 slot SHA-1: {ros01_sha1}")
assert ros01_sha1 == '5f0c9278dda30ed35772f1709d2c328f3adc60f8', "Roster cas_01 hash mismatch!"

# 3. Check roster cas_02
ros02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'
with open(ros02_path, 'rb') as f:
    f.seek(4379969)
    ros02_bytes = f.read(56444)
ros02_sha1 = hashlib.sha1(ros02_bytes).hexdigest()
print(f"3. Roster cas_02 slot SHA-1: {ros02_sha1}")
assert ros02_sha1 == '5f0c9278dda30ed35772f1709d2c328f3adc60f8', "Roster cas_02 hash mismatch!"

# 4. Decompress roster from cas_02
uncomp_ros = struct.unpack('>I', ros02_bytes[:4])[0]
comp_ros = struct.unpack('>H', ros02_bytes[6:8])[0]
out_ros = ctypes.create_string_buffer(uncomp_ros)
r_ros = oo.OodleLZ_Decompress(ros02_bytes[8:8+comp_ros], comp_ros, out_ros, uncomp_ros, 1, 0, 0, None, 0, None, None, None, 0, 3)
assert r_ros == 262144, f"Roster decompression returned {r_ros}"

rec_start = 209030
rec = out_ros[rec_start : rec_start + 180]
artid = struct.unpack('<H', rec[14:16])[0]
print(f"   Matt Murray @ {rec_start}: artid = {artid} (bytes {rec[14:16].hex(' ')})")
print(f"   Bytes 16..30: {rec[16:30].hex(' ')}")
assert artid == 890, f"Expected artid=890, got {artid}"
assert rec[23] == 0x00, f"Expected byte 23=0, got {rec[23]}"

print("\nALL VERIFICATIONS PASSED 100%! Ready to launch.")
