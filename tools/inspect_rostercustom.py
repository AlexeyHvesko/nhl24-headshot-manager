import os

p = r"E:\NHL24PC\user\mods_backup\saved_rosters\RosterCustom0_20261130\DATA"
data = open(p, "rb").read()
print("Size:", len(data))
print("First 64 bytes:", data[:64].hex(" "))
print("ASCII first 64:", "".join(chr(b) if 32 <= b < 127 else "." for b in data[:64]))
for tag in [b"Murray", b"T3DB", b"ubPc", b"fMVl", b"McDavid"]:
    idx = data.find(tag)
    print(f"Find {tag}: {idx}")
