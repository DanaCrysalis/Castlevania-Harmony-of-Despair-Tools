"""Can an axe armor walk up stairs at all? (the user, 2026-12-04: "make sure these enemies can even go up normal
slopes, does their AI allow it?"). mkclimb.py filled|code|po: one setup per launch.
- floor row 46; a 45° "^" flight on the floor, cols 46-53, peak 4 rows up: filled = stock 45° over 0x03 fill (the
  base game's build), code = stock-code one-way (enemies use them), po = player-only (enemies should walk through);
- one axe armor on the floor at col 57 (x 920). The player stands on the floor at x 680, 240 px away, at the armor's
  own level (2026-12-04 first try: the player 64 px higher on a plateau never woke it). It wakes at 256 px and walks
  to about 96 px from the player, so it has to cross the flight.
mkclimb.py <kind> [enemy name from suite_ch1, default ya_skl] [column, default 56]. OW_STEPS=climb in ow_run.py. Needs mktiles.py's tiles.json."""
import base64
import copy
import json
import os
import sys

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
ELEF = "0269e513-dc78-5ec0-896b-21ec5404af07"
KIND = sys.argv[1]
WHO = sys.argv[2] if len(sys.argv) > 2 else "ya_skl"   # (the user: a melee walker; axe armors stand off to throw)
AT = int(sys.argv[3]) if len(sys.argv) > 3 else 56    # (its column, behind the flight)
assert KIND in ("filled", "code", "po")
TILES = json.load(open(os.path.join(WORK, "tiles.json")))
p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json"), encoding="utf-8"))
W, H = p["width"], p["height"]
hit = bytearray(base64.b64decode(p["hit"]))
fg = bytearray(base64.b64decode(p["fg"]))
wall_fg = bytes(fg[0:4])
empty_fg = bytes(fg[4 * (2 * W + 2):4 * (2 * W + 2) + 4])
F = 46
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


N = int(os.environ.get("CLIMB_N", "4"))   # (steps up; the peak is N rows over the floor)
for k in range(N):   # the test flight, a "^" on the floor: rising cols 50-N..49, falling cols 50..49+N
    put(50 - N + k, F - 1 - k, 0x45, po=KIND == "po")
    put(50 + k, F - N + k, 0x41, po=KIND == "po")
    if KIND == "filled":
        for r in range(F - k, F):
            put(50 - N + k, r, 0x03)
        for r in range(F - N + 1 + k, F):
            put(50 + k, r, 0x03)
seen = set()
table = [t for t in table if not (t["shape"] in seen or seen.add(t["shape"]))]
src = json.load(open(os.path.join(REPO, "projects", "zz_test_mb_mb5.json" if WHO == "zombi" else "suite_ch1.json"),
                     encoding="utf-8"))   # (zombi: a plain walker; the user: axe armors and skeletons throw, the
                                          #  Minotaur jumps over)
axe = copy.deepcopy(next((e for e in src["normal"]["enemies"] if e["name"] == WHO), src["normal"]["enemies"][0]))
axe["x"] = ((AT * 16 + 8) << 1) | (axe["x"] & 1)
axe["y"] = (axe["y"] & ~0x3FFF) | (F * 16 - 1)
pl = [[((40 + 24 * i) << 1) | 1, 735] for i in range(6)]
CUSTOM = []
if WHO == "pacer":   # (the user: patrol paths. An Enemy Maker clone (EM22 normal's own code) whose script only paces
    em = json.load(open(os.path.join(REPO, "projects", "zz_test_em22_normal.json"), encoding="utf-8"))   # 96 px about
    ce = copy.deepcopy(em["custom_enemies"][0])                                                         # its home)
    # (its own paces 96 px about home until a player is within 160 px: keep the player farther; a changed script
    #  needs its compiled build again, which these checks never do)
    ce["sounds"] = []
    CUSTOM = [ce]
    axe = copy.deepcopy(em["normal"]["enemies"][0])
    axe["x"] = ((AT * 16 + 8) << 1) | (axe["x"] & 1)
    axe["y"] = (axe["y"] & ~0x3FFF) | (F * 16 - 1)
if WHO == "walker":   # (the coordinator, 2026-12-04: an Enemy Maker base-game copy of the axe armor whose script only
    # walks: forward, turning 24 px right of its home and WALK_RANGE (240) px left of it, whatever the player does.
    # The proxy's engine runs the script; the game's own enemy step (sub_82243EA8) moves the body over the floor and
    # the stairs. No compiled code.)
    script = ("state start:\n    face left\n    goto walk\n"
              "state walk:\n    move forward SPEED\n    if dx(home) < -24:\n        face left\n"
              "    if dx(home) > RANGE:\n        face right\n")   # (dx(home): home's x minus its own)
    script = script.replace("SPEED", os.environ.get("WALK_SPEED", "1.0")).replace(
        "RANGE", os.environ.get("WALK_RANGE", "240"))
    CUSTOM = [{"id": "owalk", "base": "axe_am", "name": "Stair walker", "desc": "one-way stairs check", "bestiary": False,
               "ai": {"mode": "replace", "level": "script", "script": script}}]
    axe = {"x": (AT * 16) << 1, "y": F * 16 - 1, "name": "@owalk", "flags": 0, "params": "0000000000000000"}
for m in ("normal", "hard"):
    p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = [copy.deepcopy(axe)], [], [], copy.deepcopy(pl)
p["hit"] = base64.b64encode(bytes(hit)).decode()
p["fg"] = base64.b64encode(bytes(fg)).decode()
p.update(tilesets=["stage00_00", "custom:oneway_stairs"], name="zz_test_oneway", title="One-way collision test",
         id="zztestoneway1", format=9, collision_ext=True, oneway_stairs=True, collision_shapes=table,
         former_names=[], custom_enemies=CUSTOM)
for k in ("package", "chapter", "stage"):
    p.pop(k, None)
json.dump(p, open(os.path.join(WORK, "ow_level.json"), "w", encoding="utf-8"))
json.dump({"layout": {"climb_" + KIND: [46, 57]}, "table": table}, open(os.path.join(WORK, "layout.json"), "w"))
print(KIND, "shapes", table)
