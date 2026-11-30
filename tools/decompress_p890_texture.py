import ctypes, struct

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_int
]

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
# Offset in CAS = 198160206 + 856 + 153 = 198161215
offset = 198160206 + 856 + 153

with open(cas_path, 'rb') as f:
    f.seek(offset - 8) # Check if there is an 8-byte header before 8c 06
    hdr8 = f.read(8)
    f.seek(offset)
    payload = f.read(25573)

print("8 bytes before 8C 06:", ' '.join(f'{b:02X}' for b in hdr8))
print("Payload start (8C 06 ...):", ' '.join(f'{b:02X}' for b in payload[:16]))

# Try decompressing with 262144 or 65536
out = ctypes.create_string_buffer(262144)
for sz in [65536, 87380, 131072, 262144]:
    r = oo.OodleLZ_Decompress(payload, len(payload), out, sz, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0:
        print(f"SUCCESS with uncomp={sz}! Decompressed {r} bytes!")
        data = bytes(out[:r])
        print("Decompressed first 32 bytes:", ' '.join(f'{b:02X}' for b in data[:32]))
        # Save as bin
        with open(r'E:\NHL24PC\tools\p890_decomp.bin', 'wb') as df:
            df.write(data)
        break
    else:
        print(f"Failed with uncomp={sz}: r={r}")
