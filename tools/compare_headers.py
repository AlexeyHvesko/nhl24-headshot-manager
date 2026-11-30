import struct

crosby_0_30 = bytes.fromhex("0980c5ac284f000400003a043a04ee07260c00003a0400003a04250c0000")
ovechkin_0_30 = bytes.fromhex("0740a32d0000000000003b043b04c1202d0c00003b0400003b042c0c0000")
mcdavid_0_30 = bytes.fromhex("0200e00000013200000081268126821c9829000081260000812697290000")
murray1_0_30 = bytes.fromhex("0380433f16593a040000a31ea31e9e1e08230000a31e0000a31e07230000")
murray2_0_30 = bytes.fromhex("0200100000000000000069eacb629e1e0000000069ea0000cb62b2650000")

# Let's inspect the binary representation of bytes 0..10
for name, b in [('Crosby', crosby_0_30), ('Ovechkin', ovechkin_0_30), ('McDavid', mcdavid_0_30), ('Murray 1', murray1_0_30), ('Murray 2', murray2_0_30)]:
    bit_str = ''.join(f'{byte:08b}' for byte in b[:10])
    print(f"{name:10s} hex: {b[:10].hex()} | bits: {bit_str[:32]} {bit_str[32:64]}")
