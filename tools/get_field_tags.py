with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    text = f.read(1112652).decode('latin-1')

import re
for name in ['artid', 'hasportrait', 'game_id', 'headid', 'team']:
    for m in re.finditer(rf'<field[^>]+name="{name}"[^>]*>', text):
        print(m.group(0))
