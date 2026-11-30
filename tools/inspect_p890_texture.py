cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
start = 198160206 + 856
end = 198160206 + 30382
length = end - start

with open(cas_path, 'rb') as f:
    f.seek(start)
    raw = f.read(length)

print(f"p890 texture block size: {len(raw)} bytes (start=0x{start:08X})")
print("First 32 bytes:")
print(' '.join(f'{b:02X}' for b in raw[:32]))
print("Last 32 bytes:")
print(' '.join(f'{b:02X}' for b in raw[-32:]))

# Look for Oodle magic 8C 06 or block header
import struct
uncomp = struct.unpack('>I', raw[:4])[0]
codec = raw[5]
print(f"Header: uncomp={uncomp}, codec=0x{codec:02X}")
if raw[8:10] == b'\x8c\x06':
    oodle_sz = struct.unpack('>I', b'\x00' + raw[10:13])[0]
    print(f"Oodle header found! oodle_sz={oodle_sz}")
