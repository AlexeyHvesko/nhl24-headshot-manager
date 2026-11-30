with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    text = f.read(1112652).decode('latin-1')

import re
for m in re.finditer(r'<table[^>]+name="([^"]+)"[^>]*>(?:(?!</table>).)*?hasportrait(?:(?!</table>).)*?</table>', text, re.DOTALL):
    print("Table with hasportrait:", m.group(1))
