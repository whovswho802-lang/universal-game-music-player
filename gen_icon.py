#!/usr/bin/env python3
"""Generate a unique purple app icon (PNG + ICO) with pure Python stdlib. Stremio-inspired, not copied."""
import zlib, struct

SIZE = 256
# Stremio-inspired purple palette but unique
PURPLE = (123, 91, 245)   # #7B5BF5
DARK = (26, 26, 36)       # #1a1a24
WHITE = (244, 244, 248)

def make_png(path, size=SIZE):
    img = bytearray()
    cx = cy = size / 2
    for y in range(size):
        img.append(0)  # filter byte
        for x in range(size):
            # rounded-square-ish background; simple: full square purple
            r, g, b = PURPLE
            # white "play" triangle pointing right (unique music/play hybrid)
            # triangle in center
            ax = size * 0.34; ay = size * 0.30
            bx = size * 0.34; by = size * 0.70
            px = size * 0.70; py = size * 0.50
            if in_triangle(x + 0.5, y + 0.5, ax, ay, bx, by, px, py):
                r, g, b = WHITE
            img += bytes([r, g, b])

    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(img), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f: f.write(png)
    print("wrote", path)

def in_triangle(px, py, ax, ay, bx, by, cx, cy):
    def sign(p1x, p1y, p2x, p2y, p3x, p3y):
        return (p1x - p3x) * (p2y - p3y) - (p2x - p3x) * (p1y - p3y)
    d1 = sign(px, py, ax, ay, bx, by)
    d2 = sign(px, py, bx, by, cx, cy)
    d3 = sign(px, py, cx, cy, ax, ay)
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (has_neg and has_pos)

if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    make_png(os.path.join(here, "app-icon.png"))
    # also write app.ico (PNG-in-ICO for Windows Vista+)
    png_path = os.path.join(here, "app-icon.png")
    with open(png_path, "rb") as f: png = f.read()
    # ICONDIR + ICONDIRENTRY wrapping PNG
    ico = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22) + png
    with open(os.path.join(here, "app.ico"), "wb") as f: f.write(ico)
    print("wrote app.ico")