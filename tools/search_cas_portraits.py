import os, glob

cas_files = glob.glob(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\*\*.cas')
print(f"Found {len(cas_files)} CAS files to scan")

target = b'playerportraits'

for cas in sorted(cas_files):
    size_mb = os.path.getsize(cas) / (1024*1024)
    print(f"Scanning {os.path.basename(os.path.dirname(cas))}/{os.path.basename(cas)} ({size_mb:.1f} MB)...", flush=True)
    with open(cas, 'rb') as f:
        # Read in 8MB chunks with overlap
        chunk_size = 8 * 1024 * 1024
        overlap = 64
        prev = b''
        offset = 0
        found = False
        while True:
            cur = f.read(chunk_size)
            if not cur: break
            buf = prev + cur
            pos = buf.find(target)
            if pos != -1:
                print(f"  FOUND {target.decode()} in {cas} at approx offset {offset + pos - len(prev)}!")
                found = True
                break
            prev = cur[-overlap:]
            offset += len(cur)
        if not found:
            pass
