with open(r'E:\NHL24PC\game-UPDATE\Patch\Gen4b\superbundlelayout\nhl_installpackage_00\cas_01.cas', 'rb') as f:
    f.seek(113070525)
    blk = f.read(56444)

hdr = blk[:8]
payload = blk[8:]
print("Original payload len:", len(payload))
print("First 16 bytes:", payload[:16].hex())
print("Last 32 bytes:", payload[-32:].hex())

# Let's inspect where the Oodle payload actually ends in the original
# In Oodle header: 8c 06 [3 bytes size]
sz = (payload[2] << 16) | (payload[3] << 8) | payload[4]
print(f"Oodle internal stream size: {sz}")
print(f"Remaining bytes after internal stream: {len(payload) - 2 - sz}")
if len(payload) - 2 - sz > 0:
    print("Trailing bytes:", payload[2+sz:].hex())
