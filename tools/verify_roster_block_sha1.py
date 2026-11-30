import hashlib, os

cas01_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas'
cas02_path = r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_02.cas'

with open(cas01_path, 'rb') as f:
    f.seek(113070525)
    b01 = f.read(56444)

sha1_cas01 = hashlib.sha1(b01).hexdigest()
print(f"cas_01.cas @ 113070525 (56444B) SHA-1: {sha1_cas01}")

if os.path.exists(cas02_path):
    with open(cas02_path, 'rb') as f:
        f.seek(4379969)
        b02 = f.read(56444)
    sha1_cas02 = hashlib.sha1(b02).hexdigest()
    print(f"cas_02.cas @ 4379969   (56444B) SHA-1: {sha1_cas02}")
    print(f"Identical in cas_01 and cas_02: {b01 == b02}")
