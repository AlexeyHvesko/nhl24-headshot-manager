cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
offset = 198160206

with open(cas_path, 'rb') as f:
    f.seek(max(0, offset - 200))
    data = f.read(2000)

pos = data.find(b'playerportraits')
print(f"Match within read window: {pos}")
snippet = data[max(0, pos-200):min(len(data), pos+1000)]
for i in range(0, len(snippet), 32):
    chunk = snippet[i:i+32]
    ascii_repr = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
    print(f"+0x{i:03X}: {ascii_repr}")
