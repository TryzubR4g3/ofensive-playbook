# Piet / npiet Image Steganography

Used on: **bsidesgtdevelpy**

A `.png` you found on the box (or downloaded from the web) is **not** a normal photo — it's a [Piet](http://www.dangermouse.net/esoteric/piet.html) program. Piet is an esoteric programming language whose source code is an image; pixel colours are the opcodes. Run the image through a Piet interpreter (`npiet`) and it executes — usually printing the secret you want.

When a recon image looks like Mondrian (blocks of saturated primary / secondary colours, 20×20 grid), assume Piet first.

## When to Use

- The image is a blocky grid of saturated primary and secondary colours.
- `file` command reports it as a valid PNG/GIF/BMP but it has no photographic content.
- `exiftool`, `strings`, and `binwalk` find no readable strings or embedded files.

## Prerequisites
- The candidate image (PNG/GIF/BMP). On bsidesgtdevelpy it was `credentials.png` left in the user's home.
- `npiet` interpreter (or the in-browser version).
- Knowing the visual signature: cell-grid, 20-ish primary colours (red/yellow/green/cyan/blue/magenta in light + normal + dark), no photographic content.

## How It Works

The Piet interpreter walks the image starting at the top-left, reads pixel colour transitions as instructions, and produces stdout. Programs commonly:
- print a literal string (`getcredentials.png` -> "c00ffe123!" on bsidesgtdevelpy)
- ask for input and print a transformation (less common in CTFs)

`npiet` prints the program's stdout to your terminal -- that's the loot.

## Steps

### 1. Recognise the format
<!-- cmd: linux -->
```bash
file credentials.png
# PNG image data, 80 x 80, 8-bit/color RGBA, non-interlaced
exiftool credentials.png       # nothing weird in metadata
strings credentials.png        # no readable strings
```

If `file` says PNG/GIF/BMP and the image is a clean blocky grid of saturated colours -- it's probably Piet.

### 2. Run it through `npiet`
<!-- cmd: linux -->
```bash
sudo apt install npiet 2>/dev/null || \
  curl -fsSL https://www.bertnase.de/npiet/npiet-1.3f.tar.gz -o npiet.tgz \
  && tar xzf npiet.tgz && cd npiet-1.3f && ./configure && make
./npiet credentials.png
# c00ffe123!
```
Used on: **bsidesgtdevelpy**

The output is the user's password.

If the program loops on input, feed it a newline:
<!-- cmd: linux -->
```bash
echo "" | ./npiet credentials.png
```

### 3. Web fallback (no install)

If you can't install `npiet`:
- <https://www.bertnase.de/npiet/npiet-execute.php>
- <https://piet.netlify.app/>

Upload the PNG, run, copy the output.

### 4. Cash the loot

The output is usually a password. On bsidesgtdevelpy: `c00ffe123!` -> `ssh king@$TARGET`. On other CTFs the program prints a flag, a hint, or a path to the next stage.

## Variants

| Symptom | What to try |
|---------|-------------|
| Image is a blocky grid but `npiet` says "stalled" | trace mode: `./npiet -t credentials.png` -- shows position + opcode for every step |
| `npiet` prints garbage | wrong codel size -- `./npiet -cs 5 credentials.png` (try 1..20) |
| Image is *not* Piet but visually weird | try Brainfuck-image, ASCII pixel art (one row = one byte), QR fragments |
| File is a PNG but `file` reports `data` | corrupted magic bytes -- fix with `printf '\x89PNG' | dd of=img bs=1 count=4 conv=notrunc` and re-run; see [steganography-image-loot.md](steganography-image-loot.md) |
| Looks like noise, not a grid | not Piet -- pivot to `steghide` / `zsteg` / `binwalk` |

## How to Find It

- Image files under unusual names in user homes (`credentials.png`, `flag.bmp`, `hint.gif`).
- Mondrian-like images on a CTF box (saturated red/yellow/blue blocks, low resolution).
- `file <image>` says PNG/GIF/BMP, `strings` is empty, `exiftool` has no useful tags, `binwalk` finds nothing -- last resort is "is this Piet"

## Defensive Note

- This isn't really a security primitive (it's a CTF puzzle). The lesson is: **review what files you ship**. A "decoration" PNG containing a password in any encoding -- Piet, EXIF, LSB, base64 in metadata -- is a leak.

## Related
- [steganography-image-loot.md](steganography-image-loot.md) -- general image-stego playbook (`steghide`, `exiftool`, magic-byte repair)
- [exiftool](../../tools/web/exiftool.md), [strings](../../tools/reversing/strings.md) -- first-pass triage
- [stegseek](https://github.com/RickdeJager/stegseek) (external) -- for `steghide` brute-force after Piet rules out
- npiet upstream: <http://www.bertnase.de/npiet/>


