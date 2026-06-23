from PIL import Image

for i in ["01","02","03","04","05","06","07","08","Test"]:
    img = Image.open(f"Item{i}.bmp")
    pixels = list(img.getdata())
    
    # Try LSB of each pixel (already tried, but print per-image)
    bits = [p & 1 for p in pixels]
    chars = []
    for j in range(0, min(len(bits)-7, 200*8), 8):
        byte = int("".join(str(b) for b in bits[j:j+8]), 2)
        chars.append(chr(byte) if 32 <= byte <= 126 else '.')
    print(f"Item{i} LSB: {''.join(chars[:50])}")
    
    # Try raw pixel values as ASCII
    raw = "".join(chr(p) if 32 <= p <= 126 else '.' for p in pixels[:100])
    print(f"Item{i} RAW: {raw[:50]}")
    
    # Try pixel value differences between consecutive pixels
    diffs = [abs(pixels[k+1] - pixels[k]) for k in range(min(100, len(pixels)-1))]
    print(f"Item{i} DIFF: {diffs[:20]}")
    print()