import struct, ctypes, json, zlib

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

def decomp_chunk185(use_mod=False):
    cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
    with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
    dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')
    
    out_buf = bytearray()
    # Decompress Op 0..5 to get XML + DB header
    for i, op in enumerate(manifest['chunks'][1]['ops']):
        if use_mod and op[0] == 'd':
            src = dat_f
            src.seek(op[1])
            blk = src.read(op[2])
        else:
            # Wait: for orig, we only care about where DB header is (in Op 4 or 5? No, DB magic is at 1112652 = Block 4!)
            src = dat_f if (use_mod and op[0] == 'd') else cas_f
            if not use_mod and op[0] == 'd':
                # skip for now, we already have chunk185_orig.bin!
                return None
            src.seek(op[1])
            blk = src.read(op[2])
            
        p = 0
        while p < len(blk):
            uncomp, fl, codec, comp16 = struct.unpack('>IBBH', blk[p:p+8])
            if fl == 0x00:
                out_buf.extend(blk[p+8 : p+8+uncomp])
                p += 8 + uncomp
            else:
                comp = ((codec & 0x0F) << 16) | comp16
                out = ctypes.create_string_buffer(uncomp)
                r = oo.OodleLZ_Decompress(blk[p+8:p+8+comp], comp, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
                assert r == uncomp, f"Op {i} failed: r={r}, uncomp={uncomp}"
                out_buf.extend(bytes(out[:r]))
                p += 8 + comp
    return bytes(out_buf)

with open(r'E:\NHL24PC\tools\chunk185_orig.bin', 'rb') as f:
    orig_db = f.read()

mod_db = decomp_chunk185(use_mod=True)
print(f"Orig len: {len(orig_db)}, Mod len: {len(mod_db)}")

p_orig = orig_db.find(b'DB\x00\x08')
p_mod  = mod_db.find(b'DB\x00\x08')
print(f"DB magic: orig={p_orig}, mod={p_mod}")
print("Orig DB hdr (32B):", orig_db[p_orig:p_orig+32].hex(' '))
print("Mod  DB hdr (32B):", mod_db[p_mod:p_mod+32].hex(' '))

# Also check if DB header has a CRC of something
hdr_crc_orig = struct.unpack('<I', orig_db[p_orig+20:p_orig+24])[0]
hdr_crc_mod  = struct.unpack('<I', mod_db[p_mod+20:p_mod+24])[0]
print(f"Bytes +20..+24: orig={hex(hdr_crc_orig)}, mod={hex(hdr_crc_mod)}")
