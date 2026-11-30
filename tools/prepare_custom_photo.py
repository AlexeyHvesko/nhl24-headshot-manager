from PIL import Image

src_path = r'C:/Users/aaraa/.gemini/antigravity/brain/12fa012d-0190-440a-a5a3-5ef2586c61d5/.user_uploaded/media_1796012162511_ff2b6367.png'
out_path = r'E:/NHL24PC/tools/custom_headshot_512x256.png'

src = Image.open(src_path).convert('RGBA')
src_w, src_h = src.size
print(f"Source photo size: {src_w}x{src_h}")

# The user has arms crossed. We only want head, neck, and collar/shoulders down to chest
# Let's crop from top down to upper chest (cut below collarbone/top of shirt)
# Head spans roughly top 45% of the image
crop_bottom = int(src_h * 0.52)
cropped = src.crop((0, 0, src_w, crop_bottom))

# Get bounding box of the cropped person
bbox = cropped.getbbox()
cropped = cropped.crop(bbox)
cw, ch = cropped.size
print(f"Cropped person size: {cw}x{ch}")

# We want the target height to be ~221 pixels (matching Bergeron: Y=35 to Y=256)
target_h = 221
scale = target_h / ch
target_w = int(cw * scale)

resized = cropped.resize((target_w, target_h), Image.LANCZOS)
rw, rh = resized.size
print(f"Resized person: {rw}x{rh}")

# Soft fade on the bottom 15 pixels so shoulders blend smoothly into card bottom
fade_height = 20
r_pixels = resized.load()
for y in range(rh - fade_height, rh):
    factor = (rh - 1 - y) / fade_height
    for x in range(rw):
        r, g, b, a = r_pixels[x, y]
        r_pixels[x, y] = (r, g, b, int(a * factor))

# Create 512x256 canvas
canvas = Image.new('RGBA', (512, 256), (0, 0, 0, 0))

# Center at X = 256, Top at Y = 35
paste_x = int(256 - (rw / 2))
paste_y = 35

canvas.paste(resized, (paste_x, paste_y), resized)
canvas.save(out_path)
print(f"Saved custom headshot to {out_path}!")
