import struct

# In Crosby, Ovechkin, McDavid, Murray 1, Murray 2:
# We know:
# game_id is 16 bits
# rookie is 1 bit
# active is 1 bit
# retainedsalarytrades is 2 bits
# playercomp is 16 bits
# haircolorcode is 4 bits
# franchisestartage is 8 bits
# nhlgamesplayedtwoseasonsago is 7 bits
# nhlgamesplayedcareer is 12 bits
# juniorleague is 6 bits
# swagger is 2 bits
# yearufa is 8 bits
# playoffbeardstart is 3 bits
# expansiondraftstatus is 3 bits
# eyebrowcolorcode is 4 bits
# eyebrowid is 7 bits
# juniorteam is 10 bits
# personalitysubtype is 3 bits
# artid is 16 bits
# ...

# Total bits before artid = 16+1+1+2+16+4+8+7+12+6+2+8+3+3+4+7+10+3 = 113 bits!
# artid is 16 bits (bit 113..129)
# Total bits before hasportrait = 113 + 16 (artid) + 1 + 3 + 8 + 1 + 4 + 16 (headtexture) + 2 + 1 + 10 + 11 = 186 bits!
# hasportrait is 1 bit (bit 186..187)

# Let's test reading bits 113..129 and bit 186 from rec[:30] using:
# 1. Big-Endian bit stream: byte 0 MSB first (bit 0 = byte 0 bit 7)
# 2. Big-Endian bit stream: byte 0 LSB first (bit 0 = byte 0 bit 0)
# 3. Little-Endian 16-bit word stream
# 4. Little-Endian 32-bit dword stream

records = {
    'Murray 1': bytes.fromhex("030060002400002c000060eadc0245040000000060ea0000dc0266190000"),
    'Murray 2': bytes.fromhex("0200100000000000000069eacb629e1e0000000069ea0000cb62b2650000"),
    'Crosby':   bytes.fromhex("0980c5ac284f000400003a043a04ee07260c00003a0400003a04250c0000"),
    'Ovechkin': bytes.fromhex("0740a32d0000000000003b043b04c1202d0c00003b0400003b042c0c0000"),
    'McDavid':  bytes.fromhex("0200e00000013200000081268126821c9829000081260000812697290000"),
}

for mode in ['BE_msb_first', 'BE_lsb_first']:
    print(f"\n=== Mode: {mode} ===")
    for name, b in records.items():
        if mode == 'BE_msb_first':
            bits = ''.join(f'{byte:08b}' for byte in b)
        else:
            bits = ''.join(f'{byte:08b}'[::-1] for byte in b)
        
        artid_str = bits[113:129]
        artid_val = int(artid_str, 2)
        hasp_val = int(bits[186], 2)
        print(f"  {name:10s}: artid={artid_val:5d} (0x{artid_val:04x}) | hasportrait={hasp_val}")
