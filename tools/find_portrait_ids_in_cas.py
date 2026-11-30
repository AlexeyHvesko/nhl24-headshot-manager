import os, re

TARGETS = {b"7838", b"25291", b"26034", b"890"}
ROOTS = [
    r"E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02",
    r"E:\NHL24PC\game\Data\Gen4b\superbundlelayout\nhl_installpackage_02",
]

for root in ROOTS:
    if not os.path.exists(root): continue
    for fn in sorted(os.listdir(root)):
        if not fn.endswith(".cas"): continue
        fp = os.path.join(root, fn)
        sz = os.path.getsize(fp)
        print(f"Scanning {fp} ({sz/1e6:.1f} MB)...")
        with open(fp, "rb") as f:
            data = f.read()
        for t in TARGETS:
            pat = b"playerportraits/p" + t + b"\x00"
            idx = 0
            while True:
                idx = data.find(pat, idx)
                if idx == -1: break
                print(f"  FOUND {pat[:-1].decode()} @ {idx} (0x{idx:08X})")
                idx += len(pat)
        # Also check if any playerportraits/p exists
        cnt = data.count(b"playerportraits/p")
        if cnt:
            print(f"  Total 'playerportraits/p' strings: {cnt}")
