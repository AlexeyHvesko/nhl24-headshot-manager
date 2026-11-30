import struct, ctypes, re

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(102976)

uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

pos = 209116 # where 'Murray' is
st_pos = dec.find(b'St. Albert', pos - 150)
matt_pos = dec.find(b'Matt', pos - 100)
print(f"St. Albert at: {st_pos}")
print(f"Matt at:       {matt_pos}")
print(f"Murray at:     {pos}")
print(f"Distance Matt - St. Albert: {matt_pos - st_pos}")
print(f"Distance Murray - Matt:     {pos - matt_pos}")
