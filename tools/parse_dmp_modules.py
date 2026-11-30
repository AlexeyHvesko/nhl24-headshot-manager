import struct

with open('E:/NHL24PC/user/log/crash_1796041852.dmp', 'rb') as f:
    data = f.read()

sig, ver, num_streams, stream_rva = struct.unpack('<IIII', data[:16])
for i in range(num_streams):
    s_type, s_size, s_rva = struct.unpack('<III', data[stream_rva + i*12 : stream_rva + (i+1)*12])
    if s_type == 4: # MINIDUMP_MODULE_LIST_STREAM
        num_modules = struct.unpack('<I', data[s_rva:s_rva+4])[0]
        # In 64-bit minidump, MINIDUMP_MODULE is 108 bytes:
        # BaseOfImage (8), SizeOfImage (4), CheckSum (4), TimeDateStamp (4), ModuleNameRva (4), VS_FIXEDFILEINFO (52), CvRecord (8), MiscRecord (8), Reserved0 (8), Reserved1 (8)
        # Total = 8 + 4 + 4 + 4 + 4 + 52 + 8 + 8 + 8 + 8 = 108 bytes!
        for m in range(num_modules):
            entry_off = s_rva + 4 + m * 108
            base = struct.unpack('<Q', data[entry_off:entry_off+8])[0]
            size = struct.unpack('<I', data[entry_off+8:entry_off+12])[0]
            name_rva = struct.unpack('<I', data[entry_off+20:entry_off+24])[0]
            name_len = struct.unpack('<I', data[name_rva:name_rva+4])[0]
            name = data[name_rva+4 : name_rva+4+name_len].decode('utf-16le', errors='replace').rstrip('\x00')
            if base <= 0xba260d8 < base + size:
                print(f"MATCH: {name} (base=0x{base:x}, size=0x{size:x}, offset=0x{0xba260d8 - base:x})")
