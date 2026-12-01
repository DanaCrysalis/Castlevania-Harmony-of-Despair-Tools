"""projects/zz_test_collshapes.json: Chapter 1 (suite_ch1) with Extended collision blocks on the start floor, for the
in-game tests 227-229 (and Hard strength). Floor row 147, empty rows 143-146 over x 17..57 and 64..82."""
import base64
import copy
import json
import uuid

import numpy as np

ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
p = json.load(open(ROOT + r"\projects\suite_ch1.json", encoding="utf-8"))
W, H = p["width"], p["height"]
hit = np.frombuffer(base64.b64decode(p["hit"]), "<u2").reshape(H, W).copy()
F = 147   # floor row (solid 0x03)
PLACE = [
    # (x, y, code): 227 each block on the floor, the top quarters also raised (jump into them from below)
    (28, F - 1, 0x11), (31, F - 1, 0x12), (34, F - 1, 0x15), (37, F - 1, 0x16), (40, F - 1, 0x13), (43, F - 1, 0x14),
    (46, F - 4, 0x13), (49, F - 4, 0x14),
    # 228: a slope rising to the right onto a left half, and a right half onto a slope falling to the right
    (52, F - 1, 0x45), (53, F - 1, 0x11), (55, F - 1, 0x12), (56, F - 1, 0x41),
    # 229: a right half on the floor and a top quarter one cell up, across a zombie's patrol
    (70, F - 1, 0x12), (75, F - 2, 0x13),
]
for x, y, c in PLACE:
    assert (hit[y, x] & 0xFF) == 0, (x, y, hit[y, x])
    hit[y, x] = (hit[y, x] & 0xFF00) | c
p["hit"] = base64.b64encode(hit.tobytes()).decode()

# enemies: none near the test floor except one skeleton (a copy of one of the stage's own)
def near(e):
    ex, ey = (e["x"] >> 1) // 16, (e["y"] & 0x3FFF) // 16
    return 10 <= ex <= 90 and 135 <= ey <= 150
zomb = next(e for e in p["normal"]["enemies"] if e["name"] == "ya_skl")
zx, zy = (zomb["x"] >> 1), zomb["y"] & 0x3FFF
fz = next(y for y in range(zy // 16, H) if (hit[y, (zx // 16)] & 0xFF) in (1, 3))
off = zy - fz * 16   # (the zombie's y against its own floor)
mine = copy.deepcopy(zomb)
mine["x"] = ((66 * 16 + 8) << 1) | (zomb["x"] & 1)
mine["y"] = (zomb["y"] & ~0x3FFF) | (F * 16 + off)
for mode in ("normal", "hard"):
    pl = p[mode]
    pl["enemies"] = [e for e in pl["enemies"] if not near(e)] + [copy.deepcopy(mine)]
    pl["spawners"] = [s for s in pl["spawners"] if not (10 <= s["x1"] // 16 <= 90 and 135 <= (s["y1"] & 0x3FFF) // 16 <= 150)]

p.update(name="zz_test_collshapes", title="Collision shapes test", id=uuid.uuid4().hex[:12], collision_ext=True, format=8,
         former_names=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(ROOT + r"\projects\zz_test_collshapes.json", "w", encoding="utf-8"))
print("zombie at cell", 66, F - 1, "y offset", off, "| hard strength", p["hard"].get("player_floats"), "| blocks", len(PLACE))
