"""The one-way check levels' stair tiles (user, 2026-12-04: "use a tileset that accurately represents the stair
collisions (same shape)"): one 16 px tile per floor slope code the levels use, filled below the code's own surface
(slope height = offset + x / 1, 2 or 4; the 0x04 bit mirrors it), plus a one-way floor bar and a one-way ceiling
bar. Imports them as the custom tileset "oneway_stairs" (tilesets/oneway_stairs, overwritten) and writes
%TEMP%\\oneway_check\\tiles.json: {code or kind: fg value} for mklevel.py / mkunder.py (tileset slot 2).
Run with the repo venv: .venv\\Scripts\\python.exe -I mktiles.py"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
from hodlib import tilesets  # noqa: E402

WORK = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
os.makedirs(WORK, exist_ok=True)
FILL, EDGE = (150, 104, 60, 255), (236, 200, 120, 255)


def slope_codes():
    out = []
    for n in (1, 2, 4):
        for rise in (False, True):
            for col in range(n):
                i = n - 1 - col if rise else col
                out.append((0x40 if n == 1 else 0x80 | (i << 5) if n == 2 else 0xC0 | (i << 4)) | 1 | (4 if rise else 0))
    return out


def top_of(code, x):
    """The first solid row of a floor slope code at column x (0..15)."""
    div = {0x40: 1, 0x80: 2, 0xC0: 4}[code & 0xC0]
    off = ((code >> 4) & 3) * 4
    xx = 15 - x if code & 4 else x
    return off + xx // div


codes = slope_codes()
names = ["%02x" % c for c in codes] + ["floorbar", "ceilbar"]
img = Image.new("RGBA", (16 * len(names), 16), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for k, c in enumerate(codes):
    for x in range(16):
        t = top_of(c, x)
        d.line([(16 * k + x, t), (16 * k + x, 15)], fill=FILL)
        d.point((16 * k + x, t), fill=EDGE)
k = len(codes)
d.rectangle([16 * k, 0, 16 * k + 15, 2], fill=EDGE)          # one-way floor: a bar on top
d.rectangle([16 * (k + 1), 13, 16 * (k + 1) + 15, 15], fill=EDGE)   # one-way ceiling: a bar on the bottom
buf = io.BytesIO()
img.save(buf, "PNG")
meta = tilesets.import_image("oneway_stairs", buf.getvalue())
ids = meta["cells"]["ids"]
assert len(ids) == len(names), (len(ids), len(names))
tiles = {name: (2 << 24) | ids[i] for i, name in enumerate(names)}   # (slot 2: project tilesets[1])
json.dump(tiles, open(os.path.join(WORK, "tiles.json"), "w"), indent=1)
img.save(os.path.join(WORK, "oneway_stairs.png"))
print(len(names), "tiles;", "ids", ids)
