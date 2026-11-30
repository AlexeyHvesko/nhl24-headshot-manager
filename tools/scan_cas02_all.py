import ctypes
import os

CAS02 = r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"

oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

data = open(CAS02, "rb").read()
print("cas_02 size:", len(data))

# Check raw occurrences of b"Murray" in uncompressed parts of cas_02
idx = 0
while True:
    idx = data.find(b"Murray", idx)
    if idx == -1:
        break
    ctx = data[max(0, idx-60):idx+40]
    txt = "".join(chr(b) if 32 <= b < 127 else "." for b in ctx)
    print(f"RAW Murray at {idx}: {txt}")
    idx += 6

# Also scan for all Oodle 0x70 blocks across cas_02 from 3599191
pos = 3599191
all_dec = bytearray()
blocks_found = 0
while pos + 8 <= len(data):
    unc = int.from_bytes(data[pos:pos+4], "big")
    flag_hi = data[pos+4]
    codec = data[pos+5]
    comp = int.from_bytes(data[pos+6:pos+8], "big")
    if 0 < unc <= 0x100000 and codec == 0x70 and flag_hi in (0x10, 0x11) and pos + 8 + comp <= len(data):
        dst = (ctypes.c_ubyte * unc)()
        src = (ctypes.c_ubyte * comp).from_buffer_copy(data[pos+8:pos+8+comp])
        res = oo.OodleLZ_Decompress(src, comp, dst, unc, 0, 0, 0, None, 0, None, None, None, 0, 0)
        if res == unc:
            bdec = bytes(dst)
            blocks_found += 1
            m_idx = 0
            while True:
                m_idx = bdec.find(b"Murray", m_idx)
                if m_idx == -1:
                    break
                ctx = bdec[max(0, m_idx-70):m_idx+30]
                txt = "".join(chr(b) if 32 <= b < 127 else "." for b in ctx)
                print(f"OODLE Block @{pos} +dec:{m_idx}: {txt}")
                m_idx += 6
            pos += 8 + comp
            continue
    pos += 1

print("Total valid Oodle blocks found from 3599191:", blocks_found)
