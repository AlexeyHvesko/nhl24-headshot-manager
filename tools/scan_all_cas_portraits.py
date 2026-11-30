import os, glob, re

cas_files = glob.glob(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\*\*.cas')

all_portraits = {}

for cas in sorted(cas_files):
    name = f"{os.path.basename(os.path.dirname(cas))}/{os.path.basename(cas)}"
    with open(cas, 'rb') as f:
        data = f.read()
    matches = re.findall(rb'playerportraits/(p[0-9]+)', data)
    if matches:
        unique = sorted(list(set(m.decode() for m in matches)))
        all_portraits[name] = unique
        print(f"{name}: {len(matches)} matches, {len(unique)} unique portraits")

print("\n=== Summary of all portraits per package ===")
for pkg, plist in all_portraits.items():
    print(f"  {pkg} ({len(plist)} portraits): {plist[:10]}...")
