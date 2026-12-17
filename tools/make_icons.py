"""Draw the Hushwater icons (an orb over a wave) as PNG and SVG. Plain Python, no packages.

    python3 tools/make_icons.py
"""
import math
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons")

BG_TOP, BG_BOTTOM = (0x1f, 0x45, 0x48), (0x0f, 0x24, 0x27)
ORB_HI, ORB_LO = (0xd9, 0xef, 0xe5), (0x5f, 0x9e, 0x90)
SAND = (0xec, 0xd3, 0xad)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def wave_y(x):
    # one gentle swell across the icon, in unit coordinates
    return 0.74 + 0.045 * math.sin((x - 0.18) / 0.64 * 2 * math.pi)


def pixel(u, v, px):
    col = mix(BG_TOP, BG_BOTTOM, v)
    # orb
    cx, cy, r = 0.5, 0.42, 0.22
    d = math.hypot(u - cx, v - cy)
    glow = max(0.0, 1 - (d - r) / 0.12) if d > r else 0
    col = mix(col, ORB_HI, 0.18 * glow * glow)
    cover = max(0.0, min(1.0, (r - d) / px + 0.5))
    if cover > 0:
        shade = math.hypot(u - (cx - 0.07), v - (cy - 0.08)) / (r * 1.5)
        col = mix(col, mix(ORB_HI, ORB_LO, shade), cover)
    # wave stroke
    if 0.16 <= u <= 0.84:
        dist = abs(v - wave_y(u))
        cover = max(0.0, min(1.0, (0.022 - dist) / px + 0.5))
        col = mix(col, SAND, cover)
    return col


def png(size, path):
    px = 1.0 / size
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            row.extend(int(round(c)) for c in pixel((x + 0.5) * px, (y + 0.5) * px, px))
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1f4548"/><stop offset="1" stop-color="#0f2427"/></linearGradient>
<radialGradient id="orb" cx="0.34" cy="0.3" r="0.8"><stop offset="0" stop-color="#d9efe5"/><stop offset="1" stop-color="#5f9e90"/></radialGradient>
</defs>
<rect width="100" height="100" rx="22" fill="url(#bg)"/>
<circle cx="50" cy="42" r="22" fill="url(#orb)"/>
<path d="M16 74c11-9 23-9 34 0s23 9 34 0" fill="none" stroke="#ecd3ad" stroke-width="4.4" stroke-linecap="round"/>
</svg>
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    for size in (180, 192, 512):
        png(size, os.path.join(OUT, f"icon-{size}.png"))
    with open(os.path.join(OUT, "icon.svg"), "w") as f:
        f.write(SVG)
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
