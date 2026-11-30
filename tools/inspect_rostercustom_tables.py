import struct

p = r"E:\NHL24PC\user\mods_backup\saved_rosters\RosterCustom0_20261130\DATA"
data = open(p, "rb").read()

# Print 80 bytes before ubPc (at 415) and around Murray (806807)
print("Around ubPc (350..460):")
print(data[350:460].hex(" "))
print("ASCII:", "".join(chr(b) if 32 <= b < 127 else "." for b in data[350:460]))

# Look at Murray at 806807
m = 806807
# Check surrounding 180 bytes (like ubPc: LastName at +91? Let's check!)
start = m - 91
# Wait: in ubPc earlier, Murray was at +86 from rec start? Let's print m-100 .. m+80
print("\nAround Murray (806807):")
rec = data[m-90:m+90]
for i in range(0, len(rec), 16):
    ch = rec[i:i+16]
    print(f"  {i-90:+4d}: {' '.join(f'{b:02x}' for b in ch):<48} {''.join(chr(b) if 32 <= b < 127 else '.' for b in ch)}")

# Search for 'customplayer' or 'created' or 4-char table tags in header 200..600
print("\nHeader 100..600 ASCII:")
print("".join(chr(b) if 32 <= b < 127 else "." for b in data[100:600]))
