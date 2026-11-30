import os, struct, re

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'

print("Scanning for portrait paths in nhl_installpackage_02/cas_01.cas...")
portraits = set()

with open(cas_path, 'rb') as f:
    f.seek(180 * 1024 * 1024)
    data = f.read(30 * 1024 * 1024)

# Regex for playerportraits/p[0-9]+
matches = re.findall(rb'playerportraits/(p[0-9]+)', data)
print(f"Total portrait matches found: {len(matches)}")
unique_portraits = sorted(list(set(m.decode() for m in matches)))
print(f"Unique portraits: {len(unique_portraits)}")
print("First 20 portraits:", unique_portraits[:20])
print("Last 20 portraits:", unique_portraits[-20:])
