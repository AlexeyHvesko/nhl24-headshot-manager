import ctypes, struct
from PIL import Image

CAS01 = r"E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas"
OODLE = r"E:\NHL24PC\tools\oo2core_9_win64.dll"
oo = ctypes.CDLL(OODLE)
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int
]
oo.OodleLZ_Decompress.restype = ctypes.c_size_t

with open(CAS01, "rb") as f:
    f.seek(811100704)
    chunk = f.read(65536)

# Find 180224 block header: 00 02 c0 00
rel = chunk.find(b"\x00\x02\xc0\x00")
print("180224 block rel offset:", rel, "abs:", 811100704 + rel)
hdr = chunk[rel:rel+8]
unc, flag_hi, codec, c16 = struct.unpack(">IBBH", hdr)
comp = ((codec & 0x0F) << 16) | c16
print(f"Header: {hdr.hex(' ')}, unc={unc}, flag={flag_hi:02x}, codec={codec:02x}, comp={comp}")

# Find next bundle/chunkMeta after rel+8+comp to know exact available slot size
next_p = chunk.find(b"playerportraits/p", rel + 8)
print("Next portrait string rel:", next_p, "gap after comp:", (next_p - (rel + 8 + comp)) if next_p != -1 else -1)

comp_data = chunk[rel+8:rel+8+comp]
dst = (ctypes.c_ubyte * unc)()
src = (ctypes.c_ubyte * comp).from_buffer_copy(comp_data)
res = oo.OodleLZ_Decompress(src, comp, dst, unc, 1, 0, 0, None, 0, None, None, None, 0, 3)
print("Decompress result:", res)
raw = bytes(dst[:res])
open(r"E:\NHL24PC\tools\p25291_orig_decomp.bin", "wb").write(raw)
open(r"E:\NHL24PC\tools\p25291_orig_block.bin", "wb").write(chunk[rel:rel+8+comp])

# Quick BC3 decode using existing decode_p26034_full logic or simple linear/deswizzle check
# Let's check decode_p26034_full.py or just import it!
