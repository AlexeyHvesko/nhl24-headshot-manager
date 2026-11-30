from PIL import Image

im = Image.open(r'E:/NHL24PC/tools/pyswizzle_512x256.png')
print(f"Bergeron image size: {im.size}")
bbox = im.getbbox()
print(f"Bergeron bbox: {bbox}")

# Find center of mass / face bounds
# Top of hair: bbox[1]
# Bottom of neck: bbox[3]
# Left/Right: bbox[0], bbox[2]
print(f"Face width: {bbox[2] - bbox[0]}, height: {bbox[3] - bbox[1]}")
print(f"Center X: {(bbox[0] + bbox[2]) / 2}, Top Y: {bbox[1]}")
