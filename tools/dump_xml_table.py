import re

with open('E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    xml = f.read(1112652).decode('latin-1', errors='replace')

m = re.search(r'(<table\s+name="exhibitionplayerbiotable"[^>]*>.*?</table>)', xml, re.DOTALL)
if m:
    with open('E:/NHL24PC/tools/bio_table_schema.xml', 'w', encoding='utf-8') as out:
        out.write(m.group(1))
    print(f"Saved schema ({len(m.group(1))} chars) to E:/NHL24PC/tools/bio_table_schema.xml")
    # Print the table tag attributes
    tbl_tag = re.search(r'<table\s+name="exhibitionplayerbiotable"[^>]*>', xml).group(0)
    print("Table tag:", tbl_tag)
