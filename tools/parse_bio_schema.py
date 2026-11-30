"""
Parse exhibitionplayerbiotable XML schema from chunk185_orig.bin
to find bit offsets of 'artid' and 'hasportrait' fields.
"""
import re

with open(r'E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    data = f.read()

start = data.find(b'exhibitionplayerbiotable')
xml_end = data.find(b'</table>', start)
if xml_end == -1:
    xml_end = data.find(b'</fields>', start)
xml_data = data[start:xml_end+100]

fields = re.findall(
    rb'<field name="([^"]+)"[^>]+shortname="([^"]+)"[^>]+type="([^"]+)"[^>]+depth="(\d+)"',
    xml_data
)

bit_offset = 0
found = {}

for name, sname, ftype, depth in fields:
    name_s = name.decode()
    depth_i = int(depth)
    if name_s in ('artid', 'hasportrait', 'game_id'):
        print(f'  bit {bit_offset:5d}: [{depth_i:3d}b] {name_s} ({sname.decode()})')
        found[name_s] = (bit_offset, depth_i)
    bit_offset += depth_i

print(f'\nTotal record size: {bit_offset} bits = {(bit_offset+7)//8} bytes')
print(f'artid field:       bit_offset={found.get("artid")}')
print(f'hasportrait field: bit_offset={found.get("hasportrait")}')
