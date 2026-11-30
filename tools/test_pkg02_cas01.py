import os, struct, ctypes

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
print(f"Scanning first 50 blocks of {cas_path}...")

with open(cas_path, 'rb') as f:
    p = 0
    blk = 0
    while blk < 50:
        hdr = f.read(8)
        if len(hdr) < 8: break
        uncomp = struct.unpack('>I', hdr[:4])[0]
        flags = hdr[4]
        codec = hdr[5]
        comp = struct.unpack('>H', hdr[6:8])[0]
        
        # Check Oodle 24-bit size
        peek = f.read(6)
        if len(peek) < 6: break
        if peek[:2] == b'\x8c\x06':
            oodle_sz = struct.unpack('>I', b'\x00' + peek[2:5])[0]
            payload = peek + f.read(oodle_sz)
        else:
            payload = peek + f.read(comp - 6 if comp > 6 else 0)
        
        out = ctypes.create_string_buffer(uncomp)
        r = oo.OodleLZ_Decompress(payload, len(payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
        data = bytes(out[:r]) if r > 0 else b''
        
        # Check if texture
        is_dds = data[:4] == b'DDS '
        has_fb_tex = b'ui/textures' in data or b'playerportraits' in data
        
        if blk < 10 or is_dds or has_fb_tex:
            print(f"Blk {blk:3d} @ 0x{p:08X}: uncomp={uncomp}, r={r}, DDS={is_dds}, fb_tex={has_fb_tex}")
            if has_fb_tex:
                print(f"   Matches: {[s for s in data.split(b'\x00') if b'playerportraits' in s][:3]}")
        p += 8 + len(payload)
        blk += 1
