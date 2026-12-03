"""The test level for the enemy-switch group / switched mirror game check (ENEMY_GATES.md §5, owed 265-270):
test_level_bosses emptied to one floor (row 46, feet y 735), three zombie pens (melee only: no projectile enemies in tests, user 2026-12-04) and the gimmicks. Writes gate_level.json
and layout.json to %TEMP%\\gate_check.
  cols  3- 7  pen A, E1 (group 1)      cols 7-11  pen B, E2 (group 1)   (walls 2 cells tall, shared wall col 7)
  x 248      player start
  x 296      SWON warpMirror M (one way, to x 648), linked under the group switch
  x 352      bossDoor D1 (floor), linked under the group switch (send on, group 1)
  cols 44-48 pen C, E3, with a plain enemySwitch on it (send on) and bossDoor D2 at x 840 under it"""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "gate_check")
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


for col in (3, 7, 11, 44, 48):   # pen walls, 2 cells tall
    for r in (F - 2, F - 1):
        put(col, r)

axe = {"x": 2840, "y": 735, "name": "zombi", "flags": 0, "params": "0000000000000000"}   # (zz_test_mb_mb5's zombie)


def enemy(px, gates=None):
    e = copy.deepcopy(axe)
    e["x"] = (px << 1) | (axe["x"] & 1)
    e["y"] = (axe["y"] & ~0x3FFF) | 735
    if gates:
        e["gates"] = gates
    return e


def hexw(*w):
    return "".join("%08x" % (v & 0xFFFFFFFF) for v in w)


MID = "00" * 10
E = {"E1": 5 * 16 + 8, "E2": 9 * 16 + 8, "E3": 46 * 16 + 8}
en = [enemy(E["E1"], [1]), enemy(E["E2"], [1]), enemy(E["E3"])]
gim = [
    {"name": "enemySwitch", "x": 400, "y": 700, "params": hexw(1, 0x45470001), "mid": MID, "flags": 0},   # group 1, send on
    {"name": "+bossDoor", "x": 352, "y": 735, "params": hexw(0, 0x3F800000), "mid": MID, "flags": 0},
    {"name": "+warpMirror", "x": 296, "y": 735, "params": hexw(648, 735, 1, 0x53574F4E), "mid": MID, "flags": 0},
    {"name": "enemySwitch", "x": E["E3"], "y": 735, "params": hexw(1), "mid": MID, "flags": 0},   # plain: nearest enemy
    {"name": "+bossDoor", "x": 840, "y": 735, "params": hexw(0, 0x3F800000), "mid": MID, "flags": 0},
]
pl = [[(248 << 1) | 1, 735]] + [[((560 + 24 * i) << 1) | 1, 735] for i in range(5)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = copy.deepcopy(en), [], copy.deepcopy(gim), pl
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00"], name="zz_test_gates", title="Enemy switch group test", id="zztestgates1", format=9,
         collision_ext=True, collision_shapes=[], former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "gate_level.json"), "w", encoding="utf-8"))
json.dump({"enemies": E, "mirror": 296, "partner": 648, "door1": 352, "door2": 840}, open(os.path.join(WORK, "layout.json"), "w"))
print("written", WORK)
