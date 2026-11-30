import struct

dmp_path = r'E:\NHL24PC\user\log\crash_1796043379.dmp'

with open(dmp_path, 'rb') as f:
    hdr = f.read(32)
    sig, ver, num_streams, stream_dir_rva = struct.unpack('<IIII', hdr[:16])
    
    f.seek(stream_dir_rva)
    streams = []
    for _ in range(num_streams):
        st_type, data_sz, rva = struct.unpack('<III', f.read(12))
        streams.append((st_type, data_sz, rva))
    
    # 9 = MemoryListStream
    # 25 = Memory64ListStream
    for st_type, data_sz, rva in streams:
        if st_type == 25: # Memory64ListStream
            f.seek(rva)
            num_ranges, base_rva = struct.unpack('<QQ', f.read(16))
            print(f"Memory64 ranges: {num_ranges}, base_rva={hex(base_rva)}")
            curr_rva = base_rva
            found_rip = None
            found_rsp = None
            for _ in range(num_ranges):
                vaddr, size = struct.unpack('<QQ', f.read(16))
                if vaddr <= 0xb9860d8 < vaddr + size:
                    found_rip = (vaddr, size, curr_rva)
                if vaddr <= 0x7ef6f34d0 < vaddr + size:
                    found_rsp = (vaddr, size, curr_rva)
                curr_rva += size
            print("Found RIP in dump memory:", found_rip)
            print("Found RSP in dump memory:", found_rsp)
            
            if found_rip:
                vaddr, size, rva_data = found_rip
                off_in_range = 0xb9860d8 - vaddr
                f.seek(rva_data + max(0, off_in_range - 32))
                code = f.read(64)
                print("Code around RIP:")
                print(code.hex(' '))
            
            if found_rsp:
                vaddr, size, rva_data = found_rsp
                off_in_range = 0x7ef6f34d0 - vaddr
                f.seek(rva_data + off_in_range)
                stack_bytes = f.read(128)
                print("Stack words (call stack):")
                for i in range(0, len(stack_bytes), 8):
                    word = struct.unpack('<Q', stack_bytes[i:i+8])[0]
                    print(f"  +0x{i:02x}: {hex(word)}")
