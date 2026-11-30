import json, struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f:
    m = json.load(f)
cas01 = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
dat = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')

pos_uncomp = 0
dst_off = 3599191 # Chunk 1 start in cas_02.cas

for op_idx, op in enumerate(m['chunks'][1]['ops']):
    src = dat if op[0] == 'd' else cas01
    src.seek(op[1])
    raw = src.read(op[2])
    
    p = 0
    b_idx = 0
    while p < len(raw):
        u, fl, codec, c16 = struct.unpack('>IBBH', raw[p:p+8])
        blk_len = 8 + u if fl == 0x00 else 8 + (((codec & 0x0F) << 16) | c16)
        
        if pos_uncomp <= 7011748 < pos_uncomp + u:
            rel_in_blk = 7011748 - pos_uncomp
            print(f"FOUND 7011748 (ubPc CRC)!")
            print(f"  Op {op_idx} ({op[0]} @ {op[1]}, len {op[2]}), sub-block {b_idx}")
            print(f"  cas_02 offset of sub-block = {dst_off + p}, size = {blk_len} (comp_bytes={blk_len-8}, fl={hex(fl)}, codec={hex(codec)})")
            if op[0] == 'c':
                print(f"  cas_01 offset of sub-block = {op[1] + p}")
            print(f"  Offset inside decompressed sub-block = {rel_in_blk} .. {rel_in_blk+4}")
            
            # Decompress this block and verify bytes at rel_in_blk
            if fl != 0x00:
                out = ctypes.create_string_buffer(u)
                r = oo.OodleLZ_Decompress(raw[p+8:p+blk_len], blk_len-8, out, u, 1, 0, 0, None, 0, None, None, None, 0, 3)
                assert r == u
                print(f"  Current 4 bytes at {rel_in_blk}: {bytes(out[rel_in_blk:rel_in_blk+4]).hex(' ')}")
        
        pos_uncomp += u
        p += blk_len
        b_idx += 1
    dst_off += op[2]
