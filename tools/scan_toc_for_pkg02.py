import struct

# Check if contentsb.toc or contentlaunchsb.toc have chunk tables
for toc_path in [r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\contentsb.toc',
                r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\contentlaunchsb.toc']:
    with open(toc_path, 'rb') as f:
        data = f.read(200000)
    print(f"\nScanning {toc_path}...")
    # Search for offset 198160206 (0x0BCFADAE) in BE or LE
    target_be = struct.pack('>I', 198160206)
    target_le = struct.pack('<I', 198160206)
    # Search within 10000 bytes of target
    found = False
    for p in range(0, len(data) - 4, 4):
        val = struct.unpack('>I', data[p:p+4])[0]
        if abs(val - 198160206) < 100000:
            print(f"  Found near-match @ 0x{p:06X}: val={val} (diff={val - 198160206})")
            found = True
            break
    if not found:
        print("  No chunk offset match in first 200KB")
