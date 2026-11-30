import struct, re, json, ctypes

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

# Get XML schema
cas_f = open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb')
cas_f.seek(112323145)
xml_data = bytearray()
for b in range(6):
    hdr = cas_f.read(8)
    uncomp = struct.unpack('>I', hdr[:4])[0]
    comp = struct.unpack('>H', hdr[6:8])[0]
    payload = cas_f.read(comp)
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(payload, len(payload), out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    if r > 0: xml_data.extend(bytes(out[:r]))

xml_text = xml_data.decode('latin-1', errors='replace')
m = re.search(r'<table name="exhibitionplayerbiotable"[^>]*>(.*?)</table>', xml_text, re.DOTALL)
fields = []
for fm in re.finditer(r'<field name="([^"]+)" shortname="([^"]+)" type="([^"]+)" depth="([^"]+)"', m.group(1)):
    fields.append({
        'name': fm.group(1),
        'shortname': fm.group(2),
        'type': fm.group(3),
        'depth': int(fm.group(4))
    })

int_fields = [f for f in fields if f['type'] == 'FIELDTYPE_INTEGER']

# Assemble Chunk 185
with open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.json') as f: manifest = json.load(f)
dat_f = open(r'E:\NHL24PC\tools\mods\rus_blr_eu160_v5.dat', 'rb')
full_decomp = bytearray()
for op in manifest['chunks'][1]['ops']:
    src = dat_f if op[0] == 'd' else cas_f
    src.seek(op[1])
    blk = src.read(op[2])
    uncomp = struct.unpack('>I', blk[:4])[0]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(blk[8:], len(blk)-8, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    full_decomp.extend(bytes(out[:r]) if r > 0 else blk[8:8+uncomp])

# Let's unpack bits for Connor McDavid, Sidney Crosby, Matt Murray #1, Matt Murray #2
def unpack_player_ints(rec_bytes):
    # String fields are:
    # 0x1E-0x3C: birthplace (30 bytes)
    # 0x3C-0x55: firstname (25 bytes)
    # 0x55-0x6E: lastname (25 bytes)
    # 0x6E-0x87: nickname (25 bytes)
    # The integer bytes are:
    # 0x00-0x1E: 30 bytes
    # 0x87-0xB4: 45 bytes (total = 75 bytes)
    int_bytes = rec_bytes[:0x1E] + rec_bytes[0x87:0xB4]
    
    # Read bit by bit (MSB first or LSB first)
    # Let's test MSB first
    total_bits = len(int_bytes) * 8
    bit_str = ''.join(f'{b:08b}' for b in int_bytes)
    
    vals = {}
    bit_pos = 0
    for f in int_fields:
        d = f['depth']
        if bit_pos + d <= total_bits:
            val = int(bit_str[bit_pos:bit_pos+d], 2)
            vals[f['name']] = val
            bit_pos += d
        else:
            break
    return vals

for name, pos in [("Connor McDavid", 706035), ("Sidney Crosby", 496515), 
                  ("Matt Murray #1 (TOR)", 636435), ("Matt Murray #2 (DAL)", 1519811)]:
    rec = full_decomp[pos-85:pos-85+180]
    fname = rec[0x3C:0x55].rstrip(b'\x00').decode('latin-1')
    lname = rec[0x55:0x6E].rstrip(b'\x00').decode('latin-1')
    v = unpack_player_ints(rec)
    print(f"\n=== {fname} {lname} ({name}) ===")
    for k in ['game_id', 'hasportrait', 'artid', 'jersey', 'team', 'headid', 'headtexture', 'weight', 'height']:
        if k in v:
            print(f"  {k:15s} = {v[k]}")
