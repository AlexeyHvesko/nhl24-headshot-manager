def get_bit(data, bit_idx):
    byte_idx = bit_idx // 8
    bit_in_byte = 7 - (bit_idx % 8)
    return (data[byte_idx] >> bit_in_byte) & 1

def set_bit(data_ba, bit_idx, val):
    byte_idx = bit_idx // 8
    bit_in_byte = 7 - (bit_idx % 8)
    if val:
        data_ba[byte_idx] |= (1 << bit_in_byte)
    else:
        data_ba[byte_idx] &= ~(1 << bit_in_byte)

def set_bits(data_ba, start_bit, num_bits, val):
    for i in range(num_bits):
        b = (val >> (num_bits - 1 - i)) & 1
        set_bit(data_ba, start_bit + i, b)

# Original 30 bytes of Matt Murray (DAL)
orig_30 = bytes.fromhex("0200100000000000000069eacb629e1e0000000069ea0000cb62b2650000")
mod_30 = bytearray(orig_30)

# Set artid = 890 at bit 113 (16 bits)
set_bits(mod_30, 113, 16, 890)

# Set hasportrait = 1 at bit 186 (1 bit)
set_bits(mod_30, 186, 1, 1)

print("Original 30 bytes:", orig_30.hex())
print("Modified 30 bytes:", mod_30.hex())

# Verify reading back
bit_str = ''.join(f'{b:08b}' for b in mod_30)
artid_read = int(bit_str[113:113+16], 2)
hasp_read = int(bit_str[186], 2)

print(f"\nVerification:")
print(f"artid read back:       {artid_read} (expected 890)")
print(f"hasportrait read back: {hasp_read} (expected 1)")

# Print exact byte differences
diffs = []
for i in range(30):
    if orig_30[i] != mod_30[i]:
        diffs.append((i, orig_30[i], mod_30[i]))
        print(f"Byte {i:2d} (0x{i:02x}): orig=0x{orig_30[i]:02x} ({orig_30[i]:08b}) -> new=0x{mod_30[i]:02x} ({mod_30[i]:08b})")
