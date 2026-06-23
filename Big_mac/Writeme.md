# B1g_Mac — picoCTF 2019 Forensics Writeup

**Points:** 500 | **Category:** Forensics

---

## The Challenge

We're given a zip file containing:
- A folder called `test/` with 18 BMP images (9 originals + 9 "Copy" versions)
- A `main.exe` Windows executable

---

## My Initial Assumptions

Looking at the files, a few things immediately stood out:

- Every image had a "Copy" version — this felt intentional, like the copies were modified versions of the originals
- The images were **8-bit BMP files** (256 color palette) — a classic format for steganography challenges
- There was a `main.exe` — likely the tool that hid the flag
- `ItemTest.bmp` broke the numbering pattern which felt suspicious

My first instinct was that the flag was hidden **inside the image data** — either in the color palette or the pixel LSBs.

---

## What I Tried

![comparing](cmp-1.png)

### 1. Running the exe
```bash
strings main.exe | grep "flag"
# Output: flag.txt, "No flag found, please make sure this is run on the server" thought didnt matter cuz there was no server this time.
```
The exe needed a `flag.txt` to run and was a Windows binary — couldn't run it on Linux. Marked it as the encoder and moved on.

### 2. Comparing originals vs copies
```bash
cmp -l Item01.bmp "Item01 - Copy.bmp"
# No output — files are identical!
```
Ran this for all pairs. **Every original and copy was byte-for-byte identical.** So the copies weren't modified versions — they were just duplicates.

### 3. Checking file sizes
All 18 files were the exact same size. Nothing hidden via appended data.

### 4. Binwalk
```bash
binwalk Item01.bmp
# Just a standard BMP header, nothing embedded
```

### 5. Palette analysis
8-bit BMPs have a 256-color palette — a common hiding spot. I wrote a Python script to extract and compare palettes across all images:

```python
from PIL import Image

files = ["01","02","03","04","05","06","07","08","Test"]
palettes = {}

for i in files:
    img = Image.open(f"Item{i}.bmp")
    palettes[i] = img.getpalette()

for i in files[1:]:
    diffs = [(j, palettes["01"][j], palettes[i][j]) 
             for j in range(768) if palettes["01"][j] != palettes[i][j]]
    print(f"Item{i}: {len(diffs)} differences")
```

**All palettes were identical** — just the standard Windows system palette.

### 6. LSB steganography
Tried extracting the least significant bits from pixel data across all images, looking for `picoCTF{`:

```python
from PIL import Image

for i in ["01","02","03","04","05","06","07","08","Test"]:
    img = Image.open(f"Item{i}.bmp")
    pixels = list(img.getdata())
    
    for lsb_bits in [1, 2, 3]:
        bits = []
        for p in pixels:
            for bit in range(lsb_bits-1, -1, -1):
                bits.append((p >> bit) & 1)
        
        text = ""
        for j in range(0, len(bits)-7, 8):
            byte = int("".join(str(b) for b in bits[j:j+8]), 2)
            text += chr(byte) if 32 <= byte <= 126 else '.'
        
        if 'pico' in text.lower():
            print(f"FOUND in Item{i} LSB{lsb_bits}")
        else:
            print(f"Item{i} LSB{lsb_bits}: not found")
```

**Nothing.** Just dots.

At this point I had ruled out palette manipulation, LSB steganography, embedded files, and byte differences between pairs. I was stuck.

---


## What I Missed — Reading the Writeup

After hitting a wall I read an existing writeup and had a facepalm moment.

**The flag wasn't hidden in the image data at all.**

The challenge name **B1g_Mac** is a hint — **MAC stands for Modification, Access, Creation** — the three Windows file timestamps.

The exe used Windows API calls `GetFileTime` and `SetFileTime` to encode 2 characters of the flag into the **nanosecond-precision** component of each file's modification timestamp. NTFS stores file times as 100-nanosecond intervals since January 1, 1601 — way more precision than what tools like `exiftool` or `stat` show you.

That's why all my image analysis came up empty, the flag was never in the pixels at all.

### The actual solution

The binary contains a hidden `_decode` function that is **never called** during normal execution. Using a debugger (x32dbg on Windows):

1. Set a breakpoint at `0x00401bda` (right after `_folderName` is initialized)
2. When the breakpoint hits, redirect execution to `_decode` at `0x00401afe`
3. The decode function reads the timestamps back and reconstructs the flag


## Key Lessons

- **Always check file timestamps** — not just seconds, but nanosecond precision
- **Challenge names are hints** — B1g_Mac → MAC times
- **Look for uncalled functions** in binaries — the decode function was sitting right there
- Ruling things out systematically (palette, LSB, file diffs) is still valuable methodology even when you don't find the answer

---

