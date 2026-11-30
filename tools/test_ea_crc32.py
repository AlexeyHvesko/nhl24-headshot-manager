import sys, struct
sys.path.append(r'E:\NHL24PC\tools')
from compare_ubpc_orig_vs_mod import orig_db, mod_db

# Build MSB-first CRC32 table with poly 0x04C11DB7
table = []
for i in range(256):
    c = i << 24
    for _ in range(8):
        if c & 0x80000000:
            c = ((c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
        else:
            c = (c << 1) & 0xFFFFFFFF
    table.append(c)

def ea_crc32(data, init=0xFFFFFFFF):
    c = init
    for b in data:
        c = ((c << 8) ^ table[((c >> 24) ^ b) & 0xFF]) & 0xFFFFFFFF
    return c

db_off = orig_db.find(b'DB\x00\x08')
db_hdr_20 = orig_db[db_off : db_off+20]
db_crc_exp = struct.unpack('<I', orig_db[db_off+20 : db_off+24])[0]
print(f"DB header 20B CRC: calc=0x{ea_crc32(db_hdr_20):08x}, expected=0x{db_crc_exp:08x}")

# Note: 0x67a0b90 reset crc to 0xffffffff, then read 119*8 bytes directory, then at 0x67a0cb9 checked!
# Wait: in ubPc, let's check crc_0, crc_20, crc_36!
ubpc = orig_db[4616284 : 7011748]
c0, _, _, _, _, c20, _, nf, _, c36 = struct.unpack('<IIIIIIIIII', ubpc[:40])
print(f"ubPc: c0=0x{c0:08x}, c20=0x{c20:08x}, c36=0x{c36:08x}")
print(f"  ubPc[4:1472]:  0x{ea_crc32(ubpc[4:1472]):08x}")
print(f"  ubPc[1472:]:   0x{ea_crc32(ubpc[1472:]):08x}")
print(f"  ubPc[4:]:      0x{ea_crc32(ubpc[4:]):08x}")
print(f"  ubPc[48:1472]: 0x{ea_crc32(ubpc[48:1472]):08x}")

# Check kVlL
kvl = orig_db[1113628 : 1405204]
k_exp = struct.unpack('<I', kvl[:4])[0]
print(f"kVlL: expected=0x{k_exp:08x}, calc(kvl[4:])=0x{ea_crc32(kvl[4:]):08x}")

# Check fMVl orig vs mod
fmvl_o = orig_db[7011748 : 7312372]
fmvl_m = mod_db[7011748 : 7312372]
print(f"fMVl orig: exp=0x{struct.unpack('<I', fmvl_o[:4])[0]:08x}, calc=0x{ea_crc32(fmvl_o[4:]):08x}")
print(f"fMVl mod : exp=0x{struct.unpack('<I', fmvl_m[:4])[0]:08x}, calc=0x{ea_crc32(fmvl_m[4:]):08x}")
