import os
import glob

ROOTS = [r"E:\NHL24PC\game", r"E:\NHL24PC\game-UPDATE"]
NEEDLES = [b"p890", b"p7838", b"playerportraits"]

for root in ROOTS:
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith((".toc", ".sb")):
                p = os.path.join(dirpath, fn)
                data = open(p, "rb").read()
                for n in NEEDLES:
                    cnt = data.count(n)
                    if cnt:
                        idx = data.find(n)
                        ctx = data[max(0, idx-32):idx+48]
                        txt = "".join(chr(b) if 32 <= b < 127 else "." for b in ctx)
                        print(f"{p} | {n.decode()} x{cnt} | sample: {txt}")
