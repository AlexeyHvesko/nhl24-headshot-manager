import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\user\mods_backup\headshot\roster_block_orig.bin', 'rb') as f:
    blk = f.read(56444)
uncomp = struct.unpack('>I', blk[:4])[0]
out = ctypes.create_string_buffer(uncomp)
r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
dec = bytes(out[:r])

# Scan 180-byte records in this block
count = 0
for i in range(0, min(len(dec), 262144) - 180, 180):
    rec = dec[i:i+180]
    fname = rec[60:85].strip().decode('latin-1', errors='replace')
    lname = rec[85:110].strip().decode('latin-1', errors='replace')
    bplace = rec[30:60].strip().decode('latin-1', errors='replace')
    fn_clean = fname.replace(' ', '')
    ln_clean = lname.replace(' ', '')
    if fn_clean.isalpha() and ln_clean.isalpha() and len(fn_clean) >= 2 and len(ln_clean) >= 2:
        print(f"Record @ {i:6d}: {fname:12s} {lname:15s} ({bplace})")
        print(f"  rec[:30]:   {rec[:30].hex(' ')}")
        count += 1
        if count >= 10 and i >= 208000:
            break
