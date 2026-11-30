# Analyze tiling pattern of p890 decompressed bytes
with open(r'E:/NHL24PC/tools/p890_texture.bin', 'rb') as f:
    raw = f.read()

# For 256x256, there are 64x64 = 4096 BC3 blocks of 16 bytes each
# In PS4 GNM, BC3 blocks are tiled in 8x8 macro-tiles (each macro-tile is 8x8 blocks = 32x32 pixels = 1024 bytes)
# Let's write the Morton (Z-order) unswizzle:
def morton_unswizzle(block_idx, width_blocks, height_blocks):
    # Standard Morton bit interleave
    # x = 0, y = 0
    # bit 0 of x is bit 0 of index, bit 0 of y is bit 1 of index...
    # PS4 GNM Bank/Pipe tiling:
    # Micro-tile: 1 block (4x4 pixels)
    # Macro-tile: 8x8 blocks (32x32 pixels)
    pass
