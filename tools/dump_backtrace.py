import struct

dmp_path = r'E:\NHL24PC\user\log\crash_1796052680.dmp'
# From shad_log.txt:
# rip = 0xb9760d8 -> file_off 0x67a7e58 -> base delta = 0xb9760d8 - 0x67a7e58 = 0x51ce280
# rsp = 0x7ef8d34d0
BASE_DELTA = 0xb9760d8 - 0x67a7e58
RSP = 0x7ef8d34d0

with open(dmp_path, 'rb') as f:
    sig, ver, num_streams, stream_dir_rva = struct.unpack('<IIII', f.read(16))
    f.seek(stream_dir_rva)
    streams = [struct.unpack('<III', f.read(12)) for _ in range(num_streams)]
    
    for st_type, data_sz, rva in streams:
        if st_type == 5: # MemoryListStream
            f.seek(rva)
            n = struct.unpack('<I', f.read(4))[0]
            for _ in range(n):
                vaddr = struct.unpack('<Q', f.read(8))[0]
                sz, drva = struct.unpack('<II', f.read(8))
                if vaddr <= RSP < vaddr + sz:
                    off = RSP - vaddr
                    f.seek(drva + off)
                    stack_data = f.read(min(2048, sz - off))
                    print(f"Found RSP stack ({len(stack_data)} bytes). Scanning for return addresses in eboot:")
                    for i in range(0, len(stack_data), 8):
                        val = struct.unpack('<Q', stack_data[i:i+8])[0]
                        # eboot code range in memory: ~0x51d0000 .. ~0xf450000
                        eboot_off = val - BASE_DELTA
                        if 0x4160 <= eboot_off < 0xa289ea4:
                            print(f"  rsp+0x{i:03x}: {hex(val)} -> eboot+0x{eboot_off:07x}")
