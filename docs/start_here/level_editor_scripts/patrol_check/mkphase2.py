"""The enemy patrol paths phase-2 game check (ENEMY_PATROL_PATHS.md §8, owed 289-294): three levels on mklevel.py's
floor (row 46, feet y 735, the player at x 248), each written to %TEMP%\\patrol_check with its layout:
  copies_level.json   Yorick (succ, owed 291); Enemy Maker Skeleton copies: an `extend` AI that chases once the player
                      is near and hands back with `move path` (293), a `replace` AI with `move path` (phase 2), a
                      `replace` AI without it (294: it stands as its AI says), and a Zombie copy (a base-game class with
                      no hook row) whose `replace` AI says `move path`
  flyers_level.json   Ghost, Harpy, Ectoplasm, Peeping Eye on a box loop (289), and the DLC Crow, Medusa Head, Ketsugan
                      and R. Phantom Bat (290)
  bosses_level.json   Glasya Labolas, the Succubus placed with "No disguise", and Gaibon with its path level with the
                      player (292)
  py -3.12 -I mkphase2.py"""
import base64
import copy
import json
import os

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
WORK = os.path.join(os.environ["TEMP"], "patrol_check")
os.makedirs(WORK, exist_ok=True)
F = 46   # floor row (solid)
FEET = 735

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


def path(pid, pts, mode="pingpong", speed=60, pause=0.5):
    return {"id": pid, "points": pts, "mode": mode, "speed": speed, "pause": pause, "resume": True}


def ai(mode, script):
    return {"mode": mode, "level": "script", "script": script}


CHASE_BACK = ("state calm:\n    if distance(player) < 220:\n        goto chase\n"
              "state chase:\n    move toward player 1.5\n    if distance(player) > 500:\n        goto back\n"
              "state back:\n    move path\n    if distance(player) < 220:\n        goto chase\n")
REP_PATH = ("state calm:\n    move path\n    if distance(player) < 200:\n        goto chase\n"
            "state chase:\n    move toward player 1.5\n    if distance(player) > 450:\n        goto calm\n")
LEVELS = {
    "copies": {
        "paths": [path(1, [[700, FEET], [950, FEET]]), path(2, [[1100, FEET], [1350, FEET]]),
                  path(3, [[1500, FEET], [1750, FEET]]), path(4, [[1900, FEET], [2150, FEET]]),
                  path(5, [[2300, FEET], [2500, FEET]])],
        "enemies": {"succ": ("succ", 800, FEET, 1, 0), "ext": ("@pext", 1200, FEET, 2, 0),
                    "rep": ("@prep", 1600, FEET, 3, 0), "zom": ("@pzom", 2000, FEET, 4, 0),
                    "rnp": ("@prnp", 2400, FEET, 5, 0)},
        "custom": [
            {"id": "pext", "base": "ya_skl", "name": "Path extend", "desc": "patrol check", "bestiary": False,
             "ai": ai("extend", CHASE_BACK)},
            {"id": "prep", "base": "ya_skl", "name": "Path replace", "desc": "patrol check", "bestiary": False,
             "ai": ai("replace", REP_PATH)},
            {"id": "pzom", "base": "zombi", "name": "Path zombie", "desc": "patrol check", "bestiary": False,
             "ai": ai("replace", "state a:\n    move path\n")},
            {"id": "prnp", "base": "ya_skl", "name": "No path AI", "desc": "patrol check", "bestiary": False,
             "ai": ai("replace", "state a:\n    move stop\n")}],
    },
    "flyers": {
        "paths": [path(1, [[600, 560], [900, 560]], speed=80, pause=0.3),
                  path(2, [[1000, 520], [1300, 520]], speed=80, pause=0.3),
                  path(3, [[1400, 600], [1650, 600]], speed=70, pause=0.3),
                  path(4, [[1800, 560], [2050, 560], [2050, 640], [1800, 640]], mode="loop", speed=80, pause=0),
                  path(5, [[2150, 520], [2400, 520]], speed=80, pause=0.3),
                  path(6, [[2450, 600], [2700, 600]], speed=70, pause=0.3),
                  path(7, [[1150, 380], [1450, 380]], speed=60, pause=0.3),
                  path(8, [[1950, 380], [2250, 380]], speed=60, pause=0.3)],
        "enemies": {"fu_he": ("fu_he", 700, 560, 1, 0), "harpy": ("harpy", 1100, 520, 2, 0),
                    "sf_bor": ("sf_bor", 1500, 600, 3, 0), "eye": ("eye", 1900, 560, 4, 0),
                    "crow": ("DLL_FCcrow", 2200, 520, 5, 0), "medu": ("DLL_FCmeduhead", 2500, 600, 6, 0),
                    "kets": ("DLL_FuKetsugan", 1300, 380, 7, 0), "bigbat": ("DLL_FCbigbat", 2100, 380, 8, 0)},
        "custom": [],
    },
    "bosses": {
        "paths": [path(1, [[800, FEET], [1150, FEET]], speed=50, pause=0.5),
                  path(2, [[1550, FEET], [1900, FEET]], speed=50, pause=0.5),
                  path(3, [[2250, 690], [2550, 690]], speed=60, pause=0.3)],
        "enemies": {"grasha": ("grasha", 950, FEET, 1, 0), "sakyu": ("sakyu", 1700, FEET, 2, 1),
                    "gaibon": ("DLL_PSgaibon", 2400, 690, 3, 0)},
        "custom": [],
    },
}


def enemy(name, px, py, pid, flags):
    e = {"x": px << 1, "y": py, "name": name, "flags": flags, "params": "0000000000000000"}
    if pid is not None:
        e["path"] = pid
    return e


for lv, d in LEVELS.items():
    p = copy.deepcopy(base)
    en = [enemy(n, x, y, pid, fl) for n, x, y, pid, fl in d["enemies"].values()]
    pl = [[(248 << 1) | 1, FEET]] + [[((300 + 24 * i) << 1) | 1, FEET] for i in range(5)]
    for m in ("normal", "hard"):
        p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = copy.deepcopy(en), [], [], pl
        p[m]["paths"] = copy.deepcopy(d["paths"]) if m == "normal" else []
    p["hard"]["enemies"] = []   # (Hard with no enemies plays Normal's layer)
    p["hit"] = base64.b64encode(bytes(hit)).decode()
    p["fg"] = base64.b64encode(bytes(fg)).decode()
    p.update(tilesets=["stage00_00"], name="zz_test_patrol_" + lv, title="Enemy patrol path test (%s)" % lv,
             id="zztestpatrol" + lv, format=10, collision_ext=True, collision_shapes=[], former_names=[],
             custom_enemies=d["custom"])
    for k in ("package", "chapter", "stage"):
        p.pop(k, None)
    json.dump(p, open(os.path.join(WORK, lv + "_level.json"), "w", encoding="utf-8"))
    json.dump({"enemies": {k: [v[0], v[1], v[2]] for k, v in d["enemies"].items()}, "paths": d["paths"]},
              open(os.path.join(WORK, lv + "_layout.json"), "w"))
print("wrote", WORK)
