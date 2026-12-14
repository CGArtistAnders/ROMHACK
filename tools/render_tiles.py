"""render_tiles.py - render SNES 4bpp (or 2bpp) tile data from a ROM to a PNG preview.

Usage: python tools/render_tiles.py ROM OUT.png [--offset 0x300000] [--size 0x4000]
                                    [--cols 16] [--scale 3] [--bpp 4] [--grid]
Tiles are 8x8, planar SNES format (4bpp = 32 bytes/tile, 2bpp = 16 bytes/tile).
Grayscale output (palette index * 17); --grid draws tile boundaries and
hex tile numbers are omitted for simplicity: tile N is at offset + N*bytes_per_tile.
"""
import argparse
from PIL import Image, ImageOps

ap = argparse.ArgumentParser()
ap.add_argument("rom"); ap.add_argument("out")
ap.add_argument("--offset", type=lambda x: int(x, 0), default=0x300000)
ap.add_argument("--size", type=lambda x: int(x, 0), default=0x4000)
ap.add_argument("--cols", type=int, default=16)
ap.add_argument("--scale", type=int, default=3)
ap.add_argument("--bpp", type=int, choices=(2, 4), default=4)
ap.add_argument("--grid", action="store_true")
a = ap.parse_args()

d = open(a.rom, "rb").read()
tb = 8 * a.bpp
n = a.size // tb
rows = (n + a.cols - 1) // a.cols
img = Image.new("L", (a.cols * 8, rows * 8))
px = img.load()
for t in range(n):
    o = a.offset + t * tb
    for y in range(8):
        planes = [d[o + y * 2], d[o + y * 2 + 1]]
        if a.bpp == 4:
            planes += [d[o + 16 + y * 2], d[o + 16 + y * 2 + 1]]
        for x in range(8):
            s = 7 - x
            c = sum(((p >> s) & 1) << i for i, p in enumerate(planes))
            px[(t % a.cols) * 8 + x, (t // a.cols) * 8 + y] = c * (255 // ((1 << a.bpp) - 1))
img = ImageOps.autocontrast(img)  # NES-style data often only uses indices 0-3
img = img.resize((img.width * a.scale, img.height * a.scale), Image.NEAREST)
if a.grid:
    g = a.scale * 8
    for x in range(0, img.width, g):
        for y in range(img.height): img.putpixel((x, y), 90)
    for y in range(0, img.height, g):
        for x in range(img.width): img.putpixel((x, y), 90)
img.save(a.out)
print(f"{n} tiles, {img.size[0]}x{img.size[1]} -> {a.out}")
