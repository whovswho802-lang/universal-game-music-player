#!/usr/bin/env python3
"""Generate NEXUS AUDIO icon: rounded square, black/purple, white play triangle + audio waves. Pure stdlib."""
import zlib, struct, os, math

def make_png(size, path):
    px = bytearray()
    cx = cy = size / 2
    # rounded square background + violet outer glow
    for y in range(size):
        px.append(0)
        for x in range(size):
            nx = (x + 0.5) / size; ny = (y + 0.5) / size
            # gradient deep black -> purple
            r = int(9 + nx * 20); g = int(9 + ny * 8); b = int(16 + (nx + ny) * 24)
            # rounded square mask
            m = 0.06
            inside = (m <= nx <= 1 - m) and (m <= ny <= 1 - m)
            # corner rounding
            if inside:
                corner = 0.16
                for ccx, ccy in [(m, m), (1 - m, m), (m, 1 - m), (1 - m, 1 - m)]:
                    if (nx - ccx) ** 2 + (ny - ccy) ** 2 < corner ** 2 and ((nx < 0.5) == (ccx < 0.5)) and ((ny < 0.5) == (ccy < 0.5)):
                        inside = False
            if not inside:
                r, g, b = 0, 0, 0
                px += bytes([r, g, b]); continue
            # white geometric play triangle (with audio-wave notch hints)
            ax, ay = 0.36, 0.30; bx, by = 0.36, 0.70; tx, ty = 0.72, 0.50
            def sg(p1x,p1y,p2x,p2y,p3x,p3y): return (p1x-p3x)*(p2y-p3y)-(p2x-p3x)*(p1y-p3y)
            d1=sg(nx,ny,ax,ay,bx,by); d2=sg(nx,ny,bx,by,tx,ty); d3=sg(nx,ny,tx,ty,ax,ay)
            in_tri = not ((d1<0 or d2<0 or d3<0) and (d1>0 or d2>0 or d3>0))
            if in_tri:
                r, g, b = 244, 244, 248
            # three small audio-wave lines on the right, lavender
            for i, wy in enumerate([0.42, 0.50, 0.58]):
                wx = 0.80 + i * 0.045
                if abs(nx - wx) < 0.008 and abs(ny - wy) < (0.05 - i * 0.01):
                    r, g, b = 196, 181, 253
            px += bytes([r, g, b])
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(bytes(px), 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f: f.write(png)

def make_ico(png_paths, ico_path):
    # multi-resolution ICO (PNG-in-ICO, Vista+)
    count = len(png_paths)
    entries = []; data = b""
    offset = 6 + 16 * count
    for p in png_paths:
        with open(p, "rb") as f: png = f.read()
        w = struct.unpack(">I", png[16:20])[0]; h = struct.unpack(">I", png[20:24])[0]
        entries.append(struct.pack("<BBBBHHII", 0 if w >= 256 else w, 0 if h >= 256 else h, 0, 0, 1, 32, len(png), offset))
        data += png; offset += len(png)
    with open(ico_path, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, count) + b"".join(entries) + data)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(here, "assets"), exist_ok=True)
    sizes = [256, 128, 64, 48, 32, 16]
    # main 1024 app-icon
    make_png(1024, os.path.join(here, "app-icon.png"))
    tmp = []
    for s in sizes:
        p = os.path.join(here, "assets", "icon_%d.png" % s); make_png(s, p); tmp.append(p)
    make_ico(tmp, os.path.join(here, "app.ico"))
    print("NEXUS AUDIO icon: app-icon.png (1024) + multi-res app.ico + assets/")