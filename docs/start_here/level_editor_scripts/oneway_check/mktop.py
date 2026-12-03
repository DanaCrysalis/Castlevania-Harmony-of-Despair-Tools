"""(mktop.py: made from mkunder.py) Third level: 45° stairs onto solid ground and "^" peaks, each as
player-only, stock-code one-way and stock filled (as the base stages build stairs: the reference). The user,
2026-12-04: a landing pose for a frame at the top of 45° stairs. ow_run.py with OW_STEPS=top.
Second level of the one-way check (2026-12-04, after the user: "you never test walking/jumping through them from
the other side"): each stair kind as "\\  /" on the floor row, so walking right meets the falling flight from behind
(under its high end) and walking left meets the rising one from behind, plus jumps up through each flight's high end
from below. Writes ow_level.json and layout.json into %TEMP%\\oneway_check (ow_run.py with OW_STEPS=under)."""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
os.makedirs(WORK, exist_ok=True)
ELEF = "0269e513-dc78-5ec0-896b-21ec5404af07"
ALLOC = list(range(0x11, 0x20)) + [0x10]
PLAIN = os.environ.get("OW_PLAIN") == "1"   # (release review 2026-12-04, MAJOR 3: a 0.7.0-style level, no collision
# options and no collision mod; the player-only pieces become stock-code one-way pieces too, so its stage has no table)

p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
wall_fg = bytes(fg[0:4])
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
F = 46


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


def put(x, y, code=None, shape=None):
    i = y * W + x
    if shape:
        k = (room_of(x), shape)
        if k not in codes:
            used = {c for (r, _), c in codes.items() if r == k[0]}
            codes[k] = next(c for c in ALLOC if c not in used)
            table.append({"room": k[0], "code": codes[k], "mod": ELEF, "shape": shape})
        code = codes[k]
    hit[2 * i] = code
    t = tile_of(code, shape)
    fg[4 * i:4 * i + 4] = t.to_bytes(4, "little") if t else wall_fg if code else empty_fg


def slope2(n, col, rise):
    i = n - 1 - col if rise else col
    return (0x40 if n == 1 else 0x80 | (i << 5) if n == 2 else 0xC0 | (i << 4)) | 1 | (4 if rise else 0)


def piece(x, row, n, c, rise, player):
    code = slope2(n, c, rise)
    put(x, row, **({"shape": "player-only-%02x" % code} if player and not PLAIN else {"code": code}))


def valley(x0, n, gap, player):
    """'\\' (high end left, top piece row F-4) then `gap` cells, then '/' (high end right). Returns the column
    ranges of both flights."""
    for k in range(4):
        for c in range(n):
            piece(x0 + k * n + c, F - 4 + k, n, c, False, player)
    x1 = x0 + 4 * n + gap
    for k in range(4):
        for c in range(n):
            piece(x1 + k * n + c, F - 1 - k, n, c, True, player)
    return [x0, x0 + 4 * n - 1], [x1, x1 + 4 * n - 1]


def rise(x0, kind):   # 4 pieces, lowest on row F-1; kind: "po", "code" or "filled" (0x03 under each piece)
    for k in range(4):
        piece(x0 + k, F - 1 - k, 1, 0, True, kind == "po")
        if kind == "filled":
            for r in range(F - k, F):
                put(x0 + k, r, code=0x03)


def fall(x0, kind):  # 4 pieces, highest (row F-4) at x0
    for k in range(4):
        piece(x0 + k, F - 4 + k, 1, 0, False, kind == "po")
        if kind == "filled":
            for r in range(F - 3 + k, F):
                put(x0 + k, r, code=0x03)


def plateau(x0, n):   # solid ground at the stairs' top height (rows F-4 .. F-1)
    for x in range(x0, x0 + n):
        for r in range(F - 4, F):
            put(x, r, code=0x03)


L = {}
for name, x0, kind in (("po_ground", 20, "po"), ("code_ground", 56, "code"), ("filled_ground", 84, "filled")):
    rise(x0, kind), plateau(x0 + 4, 4), fall(x0 + 8, kind)
    L[name] = [x0, x0 + 11]
for name, x0, kind in (("po_peak", 40, "po"), ("filled_peak", 104, "filled"), ("code_peak", 124, "code")):
    rise(x0, kind), fall(x0 + 4, kind)
    L[name] = [x0, x0 + 7]
pl = [[((40 + 24 * i) << 1) | 1, 735] for i in range(6)]
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = [], [], [], copy.deepcopy(pl)
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00", "custom:oneway_stairs"], name="zz_test_oneway", title="One-way collision test",
         id="zztestoneway1", format=9, collision_ext=not PLAIN,
         oneway_stairs=not PLAIN, collision_shapes=table, former_names=[], custom_enemies=[])
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "ow_level.json"), "w", encoding="utf-8"))
json.dump({"layout": L, "table": table}, open(os.path.join(WORK, "layout.json"), "w"), indent=1)
print("codes per room:", {r: sum(1 for t in table if t["room"] == r) for r in (1, 2, 3)}, L)
