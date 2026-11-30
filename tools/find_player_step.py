import struct, ctypes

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

matt_pos = 209091 # 'Matt' at 209091
# Let's check records before and after by searching for names or step size
# Let's find step between player records
# We know Carter Kowalyk was before Matt Murray:
carter_pos = dec.find(b'Carter')
print(f"Carter Kowalyk at {carter_pos}")
print(f"Matt Murray at {matt_pos}")
print(f"Distance: {matt_pos - carter_pos}")

# Let's find the next player name after Matt Murray
for i in range(matt_pos + 60, matt_pos + 400):
    # Check if ascii string of letters of length >= 3
    s = dec[i:i+20].split(b'\x00')[0]
    if len(s) >= 4 and s.isalpha() and s[0:1].isupper() and s[1:].islower():
        print(f"Potential name at {i}: {s.decode('latin-1')}, dist from Matt: {i - matt_pos}")

