import struct

with open(r'E:\NHL24PC\game-UPDATE\eboot.bin', 'rb') as f:
    data = f.read()

def scan_rip_strings(start_off, end_off):
    print(f"Scanning strings referenced in {hex(start_off)}..{hex(end_off)}:")
    for p in range(start_off, end_off - 7):
        if data[p] in (0x48, 0x4c) and data[p+1] == 0x8d:
            modrm = data[p+2]
            if (modrm & 0xC7) == 0x05:
                disp = struct.unpack('<i', data[p+3:p+7])[0]
                target_off = p + 7 + disp
                if 0 < target_off < len(data) - 64:
                    s = data[target_off : target_off+80]
                    asc = []
                    for b in s:
                        if b == 0: break
                        if 32 <= b < 127: asc.append(chr(b))
                        else:
                            asc = []
                            break
                    if len(asc) >= 4:
                        print(f"  @{hex(p)}: '{''.join(asc)}'")

scan_rip_strings(0x6780000, 0x67c0000)
