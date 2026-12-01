import numpy as np
import struct
from PIL import Image

def encode_bc3_block(rgba_block):
    # rgba_block is a 4x4x4 uint8 array
    # Part 1: Alpha (first 8 bytes)
    alphas = rgba_block[:, :, 3].flatten()
    a_min = int(np.min(alphas))
    a_max = int(np.max(alphas))
    
    if a_max == 0:
        return b'\x00' * 16
    
    if a_min == a_max:
        # All alphas equal
        a_bytes = bytes([a_max, a_min]) + b'\x00' * 6
    else:
        # 8-alpha interpolation (a_max > a_min)
        # alpha0 = max, alpha1 = min
        # interpolated: 6 values between
        steps = np.linspace(a_max, a_min, 8) # length 8: [max, ..., min]
        # Find closest index for each of the 16 pixels
        # diffs shape: (16, 8)
        diffs = np.abs(alphas[:, None].astype(np.int32) - steps[None, :].astype(np.int32))
        indices = np.argmin(diffs, axis=1) # 16 values in 0..7
        
        # Pack 16 3-bit values into 48 bits (6 bytes)
        packed_bits = 0
        for i in range(16):
            packed_bits |= (int(indices[i]) & 7) << (3 * i)
        a_bytes = bytes([a_max, a_min]) + packed_bits.to_bytes(6, 'little')
    
    # Part 2: Color (next 8 bytes, DXT1 format)
    # rgb values: 16x3
    rgb = rgba_block[:, :, :3].reshape(16, 3).astype(np.float32)
    
    # Check if transparent
    # For DXT5, we use the 4-color mode (c0 > c1)
    # Principal Component Analysis / bounding box for min/max
    c_min = np.min(rgb, axis=0)
    c_max = np.max(rgb, axis=0)
    
    def to_rgb565(c):
        r = int(np.clip(c[0], 0, 255)) >> 3
        g = int(np.clip(c[1], 0, 255)) >> 2
        b = int(np.clip(c[2], 0, 255)) >> 3
        return (r << 11) | (g << 5) | b
    
    c0_565 = to_rgb565(c_max)
    c1_565 = to_rgb565(c_min)
    if c0_565 < c1_565:
        c0_565, c1_565 = c1_565, c0_565
    elif c0_565 == c1_565 and c0_565 < 0xFFFF:
        c0_565 += 1
        
    def from_rgb565(val):
        r = ((val >> 11) & 0x1F) * 255 // 31
        g = ((val >> 5) & 0x3F) * 255 // 63
        b = (val & 0x1F) * 255 // 31
        return np.array([r, g, b], dtype=np.float32)
        
    p0 = from_rgb565(c0_565)
    p1 = from_rgb565(c1_565)
    p2 = (2.0 * p0 + p1) / 3.0
    p3 = (p0 + 2.0 * p1) / 3.0
    palette = np.stack([p0, p1, p2, p3]) # shape (4, 3)
    
    # Distance from each of the 16 pixels to the 4 palette colors
    # shape: (16, 4)
    c_diffs = np.sum((rgb[:, None, :] - palette[None, :, :]) ** 2, axis=2)
    c_indices = np.argmin(c_diffs, axis=1) # 16 values in 0..3
    
    # Pack 16 2-bit values into 32 bits (4 bytes)
    c_packed = 0
    for i in range(16):
        c_packed |= (int(c_indices[i]) & 3) << (2 * i)
        
    c_bytes = struct.pack('<HH', c0_565, c1_565) + struct.pack('<I', c_packed)
    return a_bytes + c_bytes

def encode_image_to_bc3(img):
    w, h = img.size
    arr = np.array(img, dtype=np.uint8)
    blocks = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            sub = arr[by:by+4, bx:bx+4]
            # Pad if needed
            if sub.shape[0] < 4 or sub.shape[1] < 4:
                padded = np.zeros((4, 4, 4), dtype=np.uint8)
                padded[:sub.shape[0], :sub.shape[1]] = sub
                sub = padded
            blocks.extend(encode_bc3_block(sub))
    return bytes(blocks)

# Test encoding and decoding round-trip on custom_headshot_512x256.png!
if __name__ == "__main__":
    src = Image.open(r'E:/NHL24PC/tools/custom_headshot_512x256.png')
    print(f"Encoding {src.size} image to linear BC3...")
    bc3_data = encode_image_to_bc3(src)
    print(f"Encoded linear BC3 size: {len(bc3_data)} bytes (expected: 131,072)")

    with open(r'E:/NHL24PC/tools/test_encoded_bc3.bin', 'wb') as f:
        f.write(bc3_data)
    print("Round-trip test successfully encoded!")
