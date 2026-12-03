"""The patrol paths tables check (release review MAJOR 2, ENEMY_PATROL_PATHS.md §9): one level with 70 linked paths
(more than the old 64 for a whole start), 70 Skeletons on mklevel.py's floor (row 46, feet y 735, the player at x 248),
each on its own short back-and-forth path; no Hard layer, so Hard plays Normal's and its rows are
shared (one `path` row each, no `:n` / `:h`). Written to %TEMP%\\patrol_check\\cap_level.json with its layout. Run it
on Normal and on Hard: PATROL_LEVEL=cap [PATROL_DIFF=hard] patrol_run.py <port>; every Skeleton should go back and
forth (x changes) while the player stands at the left.
  py -3.12 -I mkcap.py"""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "patrol_check")
os.makedirs(WORK, exist_ok=True)
F, FEET, N = 46, 735, 70

base = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = base["width"], base["height"]
hit = bytearray(base64.b64decode(base["hit"]))
fg = bytearray(base64.b64decode(base["fg"]))
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
for y in range(H):
    for x in range(W):
        i = y * W + x
        hit[2 * i + 1] = 1   # (one room)
        if 1 <= y < F and 1 <= x < W - 1:
            hit[2 * i] = 0
            fg[4 * i:4 * i + 4] = empty_fg

xs = [620 + 30 * i for i in range(N)]   # (620 .. 2690: all over 160 px from the player, out of a Skeleton's wake)
paths = [{"id": i + 1, "points": [[x - 12, FEET], [x + 12, FEET]], "mode": "pingpong", "speed": 30, "pause": 0.2,
          "resume": True} for i, x in enumerate(xs)]
enemies = [{"x": x << 1, "y": FEET, "name": "ya_skl", "flags": 0, "params": "0000000000000000", "path": i + 1}
           for i, x in enumerate(xs)]
p = copy.deepcopy(base)
pl = [[(248 << 1) | 1, FEET]] + [[((300 + 24 * i) << 1) | 1, FEET] for i in range(5)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = copy.deepcopy(enemies), [], [], pl
    p[m]["paths"] = copy.deepcopy(paths) if m == "normal" else []
p.pop("hard")   # (no Hard layer: the build plays Normal's placements on Hard, build_package's `placed.get("hard") or
# normal`; an empty Hard layer would be a Hard with no enemies)
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00"], name="zz_test_patrol_cap", title="Enemy patrol path test (70 paths)",
         id="zztestpatrolcap", format=10, collision_ext=True, collision_shapes=[], former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "cap_level.json"), "w", encoding="utf-8"))
json.dump({"enemies": {"s%02d" % i: ["ya_skl", x, FEET] for i, x in enumerate(xs)}, "paths": paths},
          open(os.path.join(WORK, "cap_layout.json"), "w", encoding="utf-8"))
print("wrote", WORK)
