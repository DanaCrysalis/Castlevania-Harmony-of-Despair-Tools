"""The test level for the status-infliction game check (spec "Statuses inflicted", owed S1-S4): test_level_bosses
emptied to one floor (row 46, feet y 735) with ONE penned zombie (melee only: no projectile enemies in tests, user
2026-12-04) and no gimmicks. Writes status_level.json and layout.json to %TEMP%\\status_check.
  cols 7-11  the pen (walls 2 cells tall), zombie E at x 152
  x 248      player start (walks left to x 215 and whips E over the pen wall, as gate_check's E2)"""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "status_check")
os.makedirs(WORK, exist_ok=True)
F = 46   # floor row (solid)

p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
wall_fg = bytes(fg[0:4])
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
for y in range(H):
    for x in range(W):
        i = y * W + x
        hit[2 * i + 1] = 1   # (one room)
        if 1 <= y < F and 1 <= x < W - 1:
            hit[2 * i] = 0
            fg[4 * i:4 * i + 4] = empty_fg


def put(x, y, code=0x03):
    i = y * W + x
    hit[2 * i] = code
    fg[4 * i:4 * i + 4] = wall_fg if code else empty_fg


for col in (7, 11):   # pen walls, 2 cells tall
    for r in (F - 2, F - 1):
        put(col, r)

zombie = {"x": 2840, "y": 735, "name": "zombi", "flags": 0, "params": "0000000000000000"}   # (zz_test_mb_mb5's zombie)
EX = 9 * 16 + 8
e = copy.deepcopy(zombie)
e["x"] = (EX << 1) | (zombie["x"] & 1)
e["y"] = (zombie["y"] & ~0x3FFF) | 735
pl = [[(248 << 1) | 1, 735]] + [[((560 + 24 * i) << 1) | 1, 735] for i in range(5)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = [copy.deepcopy(e)], [], [], pl
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00"], name="zz_test_status", title="Status infliction test", id="zzteststatus1", format=9,
         collision_ext=False, collision_shapes=[], former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "status_level.json"), "w", encoding="utf-8"))
json.dump({"enemy": EX, "start": 248}, open(os.path.join(WORK, "layout.json"), "w"))
print("written", WORK)
