with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_02\cas_01.cas', 'rb') as f:
    f.seek(198000000)
    data = f.read(2000000)

import re
matches = re.findall(rb'playerportraits/p(\d+)', data)
print(f"Found {len(matches)} player portraits in window around p890:")
unique_p = sorted(set(int(m.decode()) for m in matches))
print(unique_p[:30])
