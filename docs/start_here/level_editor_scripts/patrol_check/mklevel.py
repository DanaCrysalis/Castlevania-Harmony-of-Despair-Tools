"""The test level for the enemy patrol paths game check (ENEMY_PATROL_PATHS.md, owed items "enemy patrol paths"):
test_level_bosses emptied to one floor (row 46, feet y 735), the player at x 248, and on paths (Normal; Hard plays
Normal's) the stock Skeleton, Axe Knight, Minotaur (miniboss), Peeping Eye, Imp and Witch (flyers), and two Enemy
Maker copies (a data-only Skeleton, an Axe Knight with a gravity setting); a Skeleton at 1250 has NO path (the vanilla
control). See PATHS and EN for the spots. Writes
patrol_level.json and layout.json to %TEMP%\\patrol_check.
  py -3.12 -I mklevel.py"""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "patrol_check")
os.makedirs(WORK, exist_ok=True)
F = 46   # floor row (solid)
FEET = 735

p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
for y in range(H):
    for x in range(W):
        i = y * W + x
        hit[2 * i + 1] = 1   # (one room)
        if 1 <= y < F and 1 <= x < W - 1:
            hit[2 * i] = 0
            fg[4 * i:4 * i + 4] = empty_fg


def enemy(name, px, py=FEET, path=None, facing=0):
    e = {"x": (px << 1) | facing, "y": py, "name": name, "flags": 0, "params": "0000000000000000"}
    if path is not None:
        e["path"] = path
    return e


PATHS = [
    {"id": 1, "points": [[700, FEET], [950, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5, "resume": True},
    {"id": 2, "points": [[1300, FEET], [1550, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5, "resume": True},
    {"id": 3, "points": [[1700, FEET], [1900, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5, "resume": True},
    {"id": 4, "points": [[2050, FEET], [2300, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5, "resume": True},
    {"id": 5, "points": [[2400, 560], [2650, 560], [2650, 640], [2400, 640]], "mode": "loop", "speed": 80, "pause": 0,
     "resume": True},
    {"id": 6, "points": [[600, 540], [900, 540], [900, 620]], "mode": "loop", "speed": 80, "pause": 0, "resume": True},
    {"id": 7, "points": [[1600, 500], [1950, 500]], "mode": "pingpong", "speed": 80, "pause": 0.3, "resume": True},
    {"id": 8, "points": [[1000, FEET], [1200, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5, "resume": True},
    {"id": 9, "points": [[500, 665], [800, 665]], "mode": "pingpong", "speed": 70, "pause": 0.3, "resume": True},
    {"id": 10, "points": [[2550, 430], [2750, 430]], "mode": "pingpong", "speed": 50, "pause": 0.5, "resume": True},
]
# (stock: Skeleton, Axe Knight, the miniboss Minotaur, the flyers Peeping Eye, Imp, Witch; Enemy Maker copies: a
#  data-only Skeleton copy (the class's own vtable) and an Axe Knight copy with a gravity setting (the copied vtable);
#  a Skeleton with no path is the control)
EN = {"skel": ("ya_skl", 800, FEET, 1), "axe": ("axe_am", 1400, FEET, 2), "pskl": ("@pskl", 1800, FEET, 3),
      "mino": ("minoHD", 2150, FEET, 4), "eye": ("eye", 2500, 560, 5), "imp": ("imp", 700, 540, 6),
      "majo": ("majo", 1700, 500, 7), "paxe": ("@paxe", 1100, FEET, 8), "bat": ("DLL_FCbat", 650, 665, 9),
      "gaibon": ("DLL_PSgaibon", 2650, 430, 10), "ctrl": ("ya_skl", 1250, FEET, None)}
CUSTOM = [{"id": "pskl", "base": "ya_skl", "name": "Patrol skeleton", "desc": "patrol path check", "bestiary": False},
          {"id": "paxe", "base": "axe_am", "name": "Patrol axe", "desc": "patrol path check", "bestiary": False,
           "gravity": 1.25}]
en = [enemy(n, x, y, pid) for n, x, y, pid in EN.values()]
pl = [[(248 << 1) | 1, FEET]] + [[((300 + 24 * i) << 1) | 1, FEET] for i in range(5)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = copy.deepcopy(en), [], [], pl
    p[m]["paths"] = copy.deepcopy(PATHS) if m == "normal" else []
p["hard"]["enemies"] = []   # (Hard with no enemies plays Normal's layer)
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00"], name="zz_test_patrol", title="Enemy patrol path test", id="zztestpatrol1", format=10,
         collision_ext=True, collision_shapes=[], former_names=[], custom_enemies=CUSTOM)
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "patrol_level.json"), "w", encoding="utf-8"))
json.dump({"enemies": {k: [v[0], v[1], v[2]] for k, v in EN.items()}, "paths": PATHS},
          open(os.path.join(WORK, "layout.json"), "w"))
print("wrote", WORK)
