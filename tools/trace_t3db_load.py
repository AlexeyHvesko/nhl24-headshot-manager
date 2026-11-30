import struct

with open(r'E:\NHL24PC\game-UPDATE\eboot.bin', 'rb') as f:
    data = f.read()

# Dump all CALL targets (0xE8) and LEA strings in 0x67a09f0..0x67a1200
print("Calls in 0x67a09f0..0x67a1200:")
for p in range(0x67a09f0, 0x67a1200):
    if data[p] == 0xe8:
        disp = struct.unpack('<i', data[p+1:p+5])[0]
        tgt = p + 5 + disp
        if 0x4160 <= tgt < 0xa289ea4:
            print(f"  0x{p:07x}: call 0x{tgt:07x}")
    elif data[p] in (0x48, 0x4c) and data[p+1] == 0x8d and (data[p+2] & 0xC7) == 0x05:
        disp = struct.unpack('<i', data[p+3:p+7])[0]
        t = p + 7 + disp
        if 0 < t < len(data) - 64:
            s = data[t:t+64]
            asc = []
            for b in s:
                if b == 0: break
                if 32 <= b < 127: asc.append(chr(b))
                else: asc = []; break
            if len(asc) >= 4:
                print(f"  0x{p:07x}: str '{''.join(asc)}'")
