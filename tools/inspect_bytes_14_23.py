crosby_0_30 = bytes.fromhex("0980c5ac284f000400003a043a04ee07260c00003a0400003a04250c0000")
ovechkin_0_30 = bytes.fromhex("0740a32d0000000000003b043b04c1202d0c00003b0400003b042c0c0000")
mcdavid_0_30 = bytes.fromhex("0200e00000013200000081268126821c9829000081260000812697290000")
murray1_0_30 = bytes.fromhex("0380433f16593a040000a31ea31e9e1e08230000a31e0000a31e07230000")
murray2_0_30 = bytes.fromhex("0200100000000000000069eacb629e1e0000000069ea0000cb62b2650000")

for name, b in [('Crosby', crosby_0_30), ('Ovechkin', ovechkin_0_30), ('McDavid', mcdavid_0_30), ('Murray 1', murray1_0_30), ('Murray 2', murray2_0_30)]:
    print(f"\n=== {name} ===")
    print("  Bytes 10..18 (around byte 14):", b[10:18].hex())
    print("  Bytes 18..26 (around byte 23):", b[18:26].hex())
    print("  Full 0..30:", b.hex())
