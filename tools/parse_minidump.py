import struct

dmp_path = r'E:\NHL24PC\user\log\crash_1796043379.dmp'

with open(dmp_path, 'rb') as f:
    hdr = f.read(32)
    sig, ver, num_streams, stream_dir_rva = struct.unpack('<IIII', hdr[:16])
    print(f"Minidump: sig={hex(sig)}, streams={num_streams}, dir_rva={hex(stream_dir_rva)}")
    
    f.seek(stream_dir_rva)
    streams = []
    for _ in range(num_streams):
        st_type, data_sz, rva = struct.unpack('<III', f.read(12))
        streams.append((st_type, data_sz, rva))
    
    ex_addr = 0
    for st_type, data_sz, rva in streams:
        if st_type == 6: # ExceptionStream
            f.seek(rva)
            tid, _ = struct.unpack('<II', f.read(8))
            code, flags, rec, ex_addr = struct.unpack('<IIQQ', f.read(24))
            num_params = struct.unpack('<I', f.read(4))[0]
            params = [struct.unpack('<Q', f.read(8))[0] for _ in range(num_params)]
            print(f"Exception: Thread {tid}, Code {hex(code)}, Addr {hex(ex_addr)}")
            print(f"Exception params: {[hex(p) for p in params]}")
            
    for st_type, data_sz, rva in streams:
        if st_type == 4: # ModuleListStream
            f.seek(rva)
            num_mods = struct.unpack('<I', f.read(4))[0]
            print(f"Modules ({num_mods}):")
            for _ in range(num_mods):
                mod_data = f.read(108) # sizeof(MINIDUMP_MODULE) is 108
                base, size, chk, ts, name_rva = struct.unpack('<QIIII', mod_data[:24])
                curr = f.tell()
                f.seek(name_rva)
                name_len = struct.unpack('<I', f.read(4))[0]
                name = f.read(name_len).decode('utf-16le', errors='ignore')
                f.seek(curr)
                if ex_addr >= base and ex_addr < base + size:
                    print(f"  CRASH IN MODULE: {name} base={hex(base)} size={hex(size)} (offset {hex(ex_addr - base)})")
                elif any(k in name.lower() for k in ['nhl', 'shad']):
                    print(f"  {name} base={hex(base)} size={hex(size)}")
