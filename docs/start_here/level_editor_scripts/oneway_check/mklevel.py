"""The one test level for the one-way collision master game check (2026-12-03): test_level_bosses (floor row 46, 176
cells wide) with every stair kind, one-way walls, a one-way ceiling, a one-way floor (2026-12-04) and three axe-armor pens. Writes ow_level.json next
to this file and layout.json (what the runner and the analysis expect)."""
import base64
import copy
import json
import os
import sys

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.environ.get("TEMP", HERE), "oneway_check")   # (generated level, layout and run data)
os.makedirs(WORK, exist_ok=True)
ELEF = "0269e513-dc78-5ec0-896b-21ec5404af07"
ALLOC = list(range(0x11, 0x20)) + [0x10]

p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
wall_fg = bytes(fg[0:4])
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
F = 46   # floor row (solid), feet y 735


def room_of(x):
    return 1 if x < 16 else 2 if x < 120 else 3


for y in range(H):
    for x in range(W):
        i = y * W + x
        hit[2 * i + 1] = room_of(x)
        if 1 <= y < F and 1 <= x < W - 1:
            hit[2 * i] = 0
            fg[4 * i:4 * i + 4] = empty_fg

table, codes = [], {}
TILES = json.load(open(os.path.join(WORK, "tiles.json")))   # (mktiles.py: stair tiles in their collision shape)


def tile_of(code, shape):
    if shape and shape.startswith("player-only-"):
        return TILES[shape[-2:]]
    if shape in ("oneway-floor", "oneway-ceiling"):
        return TILES["floorbar" if shape == "oneway-floor" else "ceilbar"]
    if not shape and code and "%02x" % code in TILES:
        return TILES["%02x" % code]
    return None


def shape_code(room, shape):
    k = (room, shape)
    if k not in codes:
        used = {c for (r, _), c in codes.items() if r == room}
        c = next(c for c in ALLOC if c not in used)
        codes[k] = c
        table.append({"room": room, "code": c, "mod": ELEF, "shape": shape})
    return codes[k]


def put(x, y, code=None, shape=None):
    i = y * W + x
    if shape:
        code = shape_code(room_of(x), shape)
    hit[2 * i] = code
    t = tile_of(code, shape)
    fg[4 * i:4 * i + 4] = t.to_bytes(4, "little") if t else wall_fg if code else empty_fg


def slope2(n, col, rise):   # (editor.js slopeCode, floor, dry)
    i = n - 1 - col if rise else col
    return (0x40 if n == 1 else 0x80 | (i << 5) if n == 2 else 0xC0 | (i << 4)) | 1 | (4 if rise else 0)


def flight(x0, n, steps, top_row_base, player):
    """A flight rising `steps` rows from row top_row_base (the row of its lowest piece), then falling back; pieces of
    n cells. Returns the cell range."""
    x = x0
    for k in range(steps):   # rising
        for c in range(n):
            code = slope2(n, c, True)
            put(x + c, top_row_base - k, **({"shape": "player-only-%02x" % code} if player else {"code": code}))
        x += n
    for k in range(steps):   # falling
        for c in range(n):
            code = slope2(n, c, False)
            put(x + c, top_row_base - steps + 1 + k, **({"shape": "player-only-%02x" % code} if player else {"code": code}))
        x += n
    return (x0, x - 1)


L = {}
L["stock45"] = flight(6, 1, 4, F - 1, False)          # cols 6-13, peak at x 160 px, top y 672
L["po45"] = flight(20, 1, 4, F - 1, True)             # cols 20-27, peak x 384
L["po2"] = flight(32, 2, 4, F - 1, True)              # cols 32-47, peak x 640
L["po4"] = flight(52, 4, 4, F - 1, True)              # cols 52-83, peak x 1088
# pens (rows 30-36): floor row 36 solid, walls; a flight on the pen floor; axe armors
PF = 36


def pen(x0, x1, fx, player):
    for x in range(x0, x1 + 1):
        put(x, PF, code=0x03)
    for y in range(PF - 6, PF):
        put(x0, y, code=0x03)
        put(x1, y, code=0x03)
    return flight(fx, 1, 4, PF - 1, player)


L["pen_po"] = (86, 101, pen(86, 101, 90, True))       # player-only flight cols 90-97, peak x 1504
L["pen_eu"] = (120, 135, pen(120, 135, 124, False))   # enemies-use flight cols 124-131, peak x 2048
L["pen_stock"] = (103, 118, pen(103, 118, 107, False))  # (2nd re-run) control: stock flight cols 107-114 over
for k in range(4):                                    #  0x03 fill, as the base stages build stairs: does the
    for r in range(PF - k, PF):                       #  axe armor climb stock stairs at all?
        put(107 + k, r, code=0x03)
    for r in range(PF - 3 + k, PF):
        put(111 + k, r, code=0x03)
for r in range(F - 3, F):                             # (re-run: columns of 3, as owed 244 describes)
    put(142, r, shape="oneway-wall-left")             # stops bodies going left
    put(150, r, shape="oneway-wall-right")            # stops bodies going right
for k in range(7):                                    # stock stairs up to row 39 (cols 156-162), solid under them
    put(156 + k, F - 1 - k, code=0x45)                # (re-run: as the stock stages build them, so the ceiling's
    for r in range(F - k, F):                         #  fall-through-from-above check does not hang on the stair fix)
        put(156 + k, r, code=0x03)
for x in range(163, 169):                             # one-way ceiling, row 40
    put(x, 40, shape="oneway-ceiling")
for x in range(171, 175):                             # (2nd re-run) one-way floor, row 43 (col 169 stays open)
    put(x, 43, shape="oneway-floor")

# enemies: axe armors (copied from suite_ch1), two per pen: one on the pen floor, one on the flight's peak
src = json.load(open(os.path.join(REPO, "projects", "suite_ch1.json"), encoding="utf-8"))
axe = next(e for e in src["normal"]["enemies"] if e["name"] == "axe_am")


def enemy(px, feet_y):
    e = copy.deepcopy(axe)
    e["x"] = (px << 1) | (axe["x"] & 1)
    e["y"] = (axe["y"] & ~0x3FFF) | feet_y
    return e


en = [enemy(99 * 16 + 8, PF * 16 - 1), enemy(94 * 16, 32 * 16 - 1),
      enemy(133 * 16 + 8, PF * 16 - 1), enemy(128 * 16, 32 * 16 - 1),
      enemy(116 * 16 + 8, PF * 16 - 1), enemy(111 * 16, 32 * 16 - 1)]   # (the control pen)
pl = [[((40 + 24 * i) << 1) | 1, 735] for i in range(6)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = copy.deepcopy(en), [], [], pl
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00", "custom:oneway_stairs"], name="zz_test_oneway", title="One-way collision test",
         id="zztestoneway1", format=9, collision_ext=True,
         oneway_stairs=True, collision_shapes=table, former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "ow_level.json"), "w", encoding="utf-8"))
json.dump({"layout": L, "table": table}, open(os.path.join(WORK, "layout.json"), "w"), indent=1)
print("rooms codes:", {r: sum(1 for t in table if t["room"] == r) for r in (1, 2, 3)}, "shapes", len(table))
print(L)
