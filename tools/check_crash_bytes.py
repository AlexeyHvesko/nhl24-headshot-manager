with open(r'E:\NHL24PC\game-UPDATE\eboot.bin', 'rb') as f:
    f.seek(0x67a7c00)
    code = f.read(0x300)

for i in range(0, len(code), 32):
    print(f"{0x67a7c00+i:07x}: {code[i:i+32].hex(' ')}")
