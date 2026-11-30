import hashlib

cas_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas'
new_block_path = r'E:\NHL24PC\tools\custom_headshot_compressed.bin'

with open(cas_path, 'rb') as f:
    f.seek(198161207)
    orig_bytes = f.read(28926)

with open(new_block_path, 'rb') as f:
    new_bytes = f.read()

sha1_orig = hashlib.sha1(orig_bytes).hexdigest()
sha1_new = hashlib.sha1(new_bytes).hexdigest()

print(f"SLOT_OFFSET: 198161207")
print(f"SLOT_SIZE:   28926")
print(f"SHA-1 Orig:  {sha1_orig}")
print(f"SHA-1 New:   {sha1_new}")
print(f"New block size matches 28926: {len(new_bytes) == 28926}")
