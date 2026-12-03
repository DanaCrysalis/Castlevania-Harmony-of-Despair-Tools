"""The stairs level of the enemy patrol paths game check (the user, 2026-12-04: "test patrol paths on the stairs with
stock enemies too"): one floor (row 46, feet y 735) with three 45-degree "^" flights 4 rows high, the one-way kit's
tiles (oneway_check/mktiles.py: tiles.json and the custom tileset oneway_stairs):
  flight A, cols 36-43: stock filled stairs (45-degree codes over 0x03 fill)      -> walk up and over
  flight B, cols 71-78: one-way stairs, enemies use (stock codes, nothing below)   -> walk up and over
  flight C, cols 106-113: one-way stairs, player only (shape table codes 0x11/0x12) -> walk through at floor level
A Skeleton and an Axe Knight on each flight, each on its own there-and-back path from 10 columns before the flight's
middle to 8 after it (the Skeleton starts at the left end, the Axe Knight at the right). The player starts at x 40-160
(far left) and later walks up to each flight (they should leave their path and fight as usual).
Writes stairs_level.json and stairs_layout.json to %TEMP%\\patrol_check.   py -3.12 -I mkstairs.py"""
import base64
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "patrol_check")
os.makedirs(WORK, exist_ok=True)
TILES = json.load(open(os.path.join(os.environ["TEMP"], "oneway_check", "tiles.json")))
ELEF = "0269e513-dc78-5ec0-896b-21ec5404af07"   # (Enhanced Level Editor Features: the player-only shapes' mod)
F, FEET, N = 46, 735, 4
p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
wall_fg = bytes(fg[0:4])
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
for y in range(H):
    for x in range(W):
        i = y * W + x
        hit[2 * i + 1] = 1 if x < 16 else 2 if x < 120 else 3
        if 1 <= y < F and 1 <= x < W - 1:
            hit[2 * i] = 0
            fg[4 * i:4 * i + 4] = empty_fg
table = []


def put(x, y, code, po=False):
    i = y * W + x
    t = TILES.get("%02x" % code)
    if po:
        pc = 0x11 if code == 0x41 else 0x12
        table.append({"room": 2, "code": pc, "mod": ELEF, "shape": "player-only-%02x" % code})
        code = pc
    hit[2 * i] = code
    fg[4 * i:4 * i + 4] = t.to_bytes(4, "little") if t else wall_fg if code else empty_fg


FLIGHTS = {"filled": 40, "code": 75, "po": 110}   # (the flight's middle column: rising mid-4..mid-1, falling mid..mid+3)
for kind, mid in FLIGHTS.items():
    for k in range(N):
        put(mid - N + k, F - 1 - k, 0x45, po=kind == "po")
        put(mid + k, F - N + k, 0x41, po=kind == "po")
        if kind == "filled":
            for r in range(F - k, F):
                put(mid - N + k, r, 0x03)
            for r in range(F - N + 1 + k, F):
                put(mid + k, r, 0x03)
seen = set()
table = [t for t in table if not (t["shape"] in seen or seen.add(t["shape"]))]

paths, en, layout, pid = [], [], {}, 0
for kind, mid in FLIGHTS.items():
    lo, hi = (mid - 10) * 16, (mid + 8) * 16
    for who, start in (("ya_skl", lo + 16), ("axe_am", hi - 16)):
        pid += 1
        paths.append({"id": pid, "points": [[lo, FEET], [hi, FEET]], "mode": "pingpong", "speed": 60, "pause": 0.5,
                      "resume": True})
        en.append({"x": start << 1, "y": FEET, "name": who, "flags": 0, "params": "0000000000000000", "path": pid})
        layout["%s_%s" % (kind, who)] = {"start": start, "path": [lo, hi], "flight": [(mid - N) * 16, (mid + N) * 16],
                                         "peak_feet": FEET - 16 * N}
pl = [[((40 + 24 * i) << 1) | 1, FEET] for i in range(6)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = list(en), [], [], pl
    p[m]["paths"] = list(paths) if m == "normal" else []
p["hard"]["enemies"] = []
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00", "custom:oneway_stairs"], name="zz_test_patrol_stairs", title="Patrol paths on stairs",
         id="zztestpatrolst1", format=10, collision_ext=True, oneway_stairs=True, collision_shapes=table,
         former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "stairs_level.json"), "w", encoding="utf-8"))
json.dump({"layout": layout, "table": table, "flights": FLIGHTS}, open(os.path.join(WORK, "stairs_layout.json"), "w"),
          indent=1)
print("wrote", WORK, "shapes", table)
