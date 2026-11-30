import json, struct, ctypes, zlib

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
c1_orig_off = m['chunks'][1]['src_offset']
c1_orig_sz  = m['chunks'][1]['src_size']
cas01.seek(c1_orig_off)
raw_orig = cas01.read(c1_orig_sz)

def decomp_stream(raw):
    out_buf = bytearray()
    p = 0
    while p < len(raw):
        u, fl, codec, c16 = struct.unpack('>IBBH', raw[p:p+8])
        if fl == 0x00:
            out_buf.extend(raw[p+8 : p+8+u])
            p += 8 + u
        else:
            c = ((codec & 0x0F) << 16) | c16
            out = ctypes.create_string_buffer(u)
            r = oo.OodleLZ_Decompress(raw[p+8:p+8+c], c, out, u, 1, 0, 0, None, 0, None, None, None, 0, 3)
            assert r == u, f"Failed at p={p}: r={r}, u={u}"
            out_buf.extend(bytes(out[:r]))
            p += 8 + c
    return bytes(out_buf)

orig_db = decomp_stream(raw_orig)

cas02 = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas', 'rb')
cas02.seek(3599191)
raw_mod = cas02.read(2398407)
mod_db = decomp_stream(raw_mod)

print(f"orig_db len = {len(orig_db)}, mod_db len = {len(mod_db)}")

# Compare DB headers and ubPc headers
ubpc_off = 4616284
ubpc_end = 7011748
print("\nubPc header orig (48B):", orig_db[ubpc_off:ubpc_off+48].hex(' '))
print("ubPc header mod  (48B):", mod_db[ubpc_off:ubpc_off+48].hex(' '))

# Count differing bytes in ubPc
diffs = sum(1 for a, b in zip(orig_db[ubpc_off:ubpc_end], mod_db[ubpc_off:ubpc_end]) if a != b)
print(f"\nDiffering bytes inside ubPc (orig vs rus_blr): {diffs}")

# Check ALL 119 tables: which ones differ and did their first 4 bytes (crc_0) change?
db_magic = orig_db.find(b'DB\x00\x08')
num_tbl = struct.unpack('<I', orig_db[db_magic+16 : db_magic+20])[0]
dir_end = db_magic + 24 + num_tbl * 8

tables = []
for i in range(num_tbl):
    sn = orig_db[db_magic+24+i*8 : db_magic+24+i*8+4].decode('latin-1', errors='replace')
    rel = struct.unpack('<I', orig_db[db_magic+24+i*8+4 : db_magic+24+i*8+8])[0]
    tables.append((rel, sn))
tables.sort()

print("\nTables modified by rus_blr_eu160_v5:")
for i in range(len(tables)):
    rel, sn = tables[i]
    start = dir_end + rel
    end = dir_end + tables[i+1][0] if i+1 < len(tables) else len(orig_db)
    o_slice = orig_db[start:end]
    m_slice = mod_db[start:end]
    if o_slice != m_slice:
        o_crc0 = struct.unpack('<I', o_slice[:4])[0]
        m_crc0 = struct.unpack('<I', m_slice[:4])[0]
        print(f"  Table [{sn}] ({start}..{end}, {end-start}B): orig_crc0=0x{o_crc0:08x}, mod_crc0=0x{m_crc0:08x}, crc_changed={o_crc0 != m_crc0}")
