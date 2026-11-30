import struct, ctypes

oo = ctypes.CDLL(r'E:\NHL24PC\tools\oo2core_9_win64.dll')
oo.OodleLZ_Decompress.restype  = ctypes.c_int64
oo.OodleLZ_Decompress.argtypes = [
    ctypes.c_char_p, ctypes.c_int64, ctypes.c_char_p, ctypes.c_int64,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int64,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int
]

cas_path = r'E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
name_off = 804746692

with open(cas_path, 'rb') as f:
    f.seek(name_off - 256)
    buf = f.read(65536)

# Look for uncompressed size 180224 (00 02 c0 00) after name_off (256 in buf)
p_tex = buf.find(b'\x00\x02\xc0\x00', 256)
print(f"Found 00 02 c0 00 at +{p_tex - 256} from name_off (abs {name_off + p_tex - 256})")

if p_tex != -1:
    abs_tex = name_off + p_tex - 256
    hdr = buf[p_tex : p_tex+8]
    uncomp, fl, codec, c16 = struct.unpack('>IBBH', hdr)
    comp = ((codec & 0x0F) << 16) | c16
    print(f"Header: {hdr.hex(' ')} -> uncomp={uncomp}, fl={hex(fl)}, codec={hex(codec)}, comp={comp}, total_slot={8+comp}")
    
    payload = buf[p_tex+8 : p_tex+8+comp]
    out = ctypes.create_string_buffer(uncomp)
    r = oo.OodleLZ_Decompress(payload, comp, out, uncomp, 1, 0, 0, None, 0, None, None, None, 0, 3)
    print(f"Decompressed p26034: {r} bytes")
    
    # Check what follows the block
    after = buf[p_tex+8+comp : p_tex+8+comp+32]
    print(f"After block: {after.hex(' ')}")
    
    # Save decompressed p26034 to verify it's Matt Murray!
    with open(r'E:\NHL24PC\tools\p26034_orig_decomp.bin', 'wb') as out_f:
        out_f.write(bytes(out[:r]))
    # Also save original compressed block for backup
    with open(r'E:\NHL24PC\tools\p26034_orig_block.bin', 'wb') as out_f:
        out_f.write(buf[p_tex : p_tex+8+comp])
    print("Saved p26034_orig_decomp.bin and p26034_orig_block.bin")
