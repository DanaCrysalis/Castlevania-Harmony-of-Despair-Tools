"""A custom tileset "collision_shapes": one 16x16 tile per Extended collision block, solid colour over the block's part
(transparent elsewhere), each tile's physics its block's code; then paint them over the blocks in
projects/zz_test_collshapes.json (fg layer)."""
import base64
import io
import json
import sys

import numpy as np
from PIL import Image

ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, ROOT + r"\tools")
from hodlib import tilesets  # noqa: E402

NAME = "collision_shapes"
SHAPES = [   # (code, x0, y0, x1, y1, colour)
    (0x11, 0, 0, 8, 16, (230, 60, 60)), (0x12, 8, 0, 16, 16, (240, 140, 40)),
    (0x13, 0, 0, 8, 8, (60, 160, 240)), (0x14, 8, 0, 16, 8, (80, 220, 120)),
    (0x15, 0, 8, 8, 16, (200, 80, 230)), (0x16, 8, 8, 16, 16, (240, 220, 60)),
]
img = np.zeros((16, 16 * len(SHAPES), 4), np.uint8)
for k, (_c, x0, y0, x1, y1, col) in enumerate(SHAPES):
    img[y0:y1, 16 * k + x0:16 * k + x1] = (*col, 255)
    img[y0:y1, 16 * k + x0] = img[y0:y1, 16 * k + x1 - 1] = (255, 255, 255, 255)   # (a white edge on the sides)
    img[y0, 16 * k + x0:16 * k + x1] = img[y1 - 1, 16 * k + x0:16 * k + x1] = (255, 255, 255, 255)
buf = io.BytesIO()
Image.fromarray(img).save(buf, "PNG")
meta = tilesets.import_image(NAME, buf.getvalue(), physics="empty", kind="both")
ids = meta["cells"]["ids"]   # (tile id of each picture cell, left to right)
phys = list(meta["collision"])
tile_of = {}
for k, (code, *_r) in enumerate(SHAPES):
    phys[ids[k]] = code
    tile_of[code] = ids[k]
tilesets.save_physics(NAME, phys)
print("tileset", NAME, "tiles", meta["tiles"], "tile of code", {hex(c): t for c, t in tile_of.items()})

# paint them over the level's blocks
p = json.load(open(ROOT + r"\projects\zz_test_collshapes.json", encoding="utf-8"))
key = "custom:" + NAME
if key not in p["tilesets"]:
    p["tilesets"].append(key)
slot = p["tilesets"].index(key) + 1
W, H = p["width"], p["height"]
hit = np.frombuffer(base64.b64decode(p["hit"]), "<u2").reshape(H, W)
fg = np.frombuffer(base64.b64decode(p["fg"]), "<u4").reshape(H, W).copy()
n = 0
for y in range(H):
    for x in range(W):
        c = int(hit[y, x]) & 0xFF
        if c in tile_of:
            fg[y, x] = (slot << 24) | tile_of[c]
            n += 1
p["fg"] = base64.b64encode(fg.tobytes()).decode()
json.dump(p, open(ROOT + r"\projects\zz_test_collshapes.json", "w", encoding="utf-8"))
print("painted", n, "cells with tileset slot", slot)
