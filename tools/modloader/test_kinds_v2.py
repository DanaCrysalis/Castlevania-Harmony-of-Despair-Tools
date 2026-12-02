"""Offline test: collision_shapes v2, free heights (plan COMPILED_MODS_TO_LUA_PLAN.md K10; COLLISION_SHAPES.md §7):
the quantised column profiles and the 4-row rule, v1 bodies unchanged, the v2 vector file, "kinds 2" in
collision_shapes.txt only when a v2 body is used, and the start's refusal on a proxy without hodkinds 2. No game is
started.

  .venv/Scripts/python.exe -I tools/modloader/test_kinds_v2.py
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

from hodlib import kinds  # noqa: E402

ok = fails = 0


def check(cond, what):
    global ok, fails
    if cond:
        ok += 1
    else:
        fails += 1
        print("FAIL:", what)


def refused(fn, what, needle=None):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        check(needle is None or needle in str(e), "%s: message %r lacks %r" % (what, str(e), needle))
        return str(e)
    check(False, "not refused: " + what)
    return None


P = kinds.parse_collision_shapes


def one(rects, kind="solid", **kw):
    return P([dict({"id": "s", "kind": kind, "rects": rects}, **kw)])[0]


# ---------------------------------------------------------------- quantised profiles, the 4-row rule
for x in range(16):   # (v1 bodies: the quantised profile is the exact one, so v1 tables can't change)
    for m in kinds.v1_bodies():
        if kinds.quantised_profile(m, x) != kinds.column_profile(m, x):
            check(False, "v1 body column %d: quantised %s, exact %s" % (x, kinds.quantised_profile(m, x),
                                                                       kinds.column_profile(m, x)))
check(all(kinds.body_version(m) == 1 for m in kinds.v1_bodies()), "the 14 v1 bodies are version 1")
s = one([[0, 4, 16, 16]])
check(s["version"] == 2 and s["profiles"] == "F" * 16, "a floor at row 4: v2, seen as full (4 rows off)")
s = one([[0, 5, 16, 16]])
check(s["version"] == 2 and s["profiles"] == "B" * 16, "a floor at row 5: v2, seen as the bottom half (3 rows off)")
s = one([[0, 0, 16, 12]])
check(s["profiles"] == "F" * 16, "a hanging body down to row 11: seen as full")
s = one([[0, 2, 16, 6]])
check(s["profiles"] == "T" * 16, "a floating 4-row ledge (rows 2-5): seen as the top half")
s = one([[0, 0, 16, 4], [0, 12, 16, 16]])
check(s["profiles"] == "F" * 16, "two runs in a column (rows 0-3, 12-15): seen as full")
s = one([[0, 6, 8, 16]], water=True)
check(s["profiles"] == "B" * 8 + "E" * 8 and s["water"], "a free-height left part with water")
check(kinds.shape_tables(s)["standin"][5 * 16] == 0x08 and kinds.shape_tables(s)["standin"][6 * 16] == 0x3B and
      kinds.shape_tables(s)["standin"][8 * 16] == 0x3B and kinds.shape_tables(s)["standin"][8 * 16 + 8] == 0x08,
      "its stand-ins: water above the top (0x08), the B column's 0x3B from the top (row 6), water beside")
t = kinds.shape_tables(one([[0, 6, 16, 16]]))
check(t["top"][6 * 16] == 6 and t["bottom"][6 * 16] == 16 and t["mode"][5 * 16] == 0 and t["mode"][6 * 16] == 1,
      "the probes' run tables keep the real top (row 6)")
check(t["standin"][5 * 16] == 0x00 and t["standin"][6 * 16] == 0x33 and t["standin"][8 * 16] == 0x33,
      "the stand-ins: air above the top, the B column's 0x33 from the top (K10-G2: the ground check needs it there)")
t = kinds.shape_tables(one([[0, 4, 16, 16]]))
check(t["standin"][3 * 16] == 0x00 and t["standin"][4 * 16] == 0x03,
      "a row-4 floor (seen F): air above the top, 0x03 from it (no ground at rows 0-3)")
refused(lambda: one([[0, 0, 16, 3]]), "a 3-row top ledge (no half counts)", "v2")
refused(lambda: one([[0, 13, 16, 16]]), "a 3-row floor at the bottom", "v2")
refused(lambda: one([[0, 6, 16, 10]]), "rows 6-9 (2 rows in each half)", "v2")
check(one([[0, 0, 16, 2], [0, 6, 16, 16]])["profiles"] == "F" * 16, "rows 0-1, a 4-row gap, rows 6-15: seen as full")
refused(lambda: one([[0, 0, 16, 2], [0, 10, 16, 16]]), "rows 0-1 seven rows above the next run", "v2")
check(one([[0, 1, 16, 16]], kind="hazard-platform")["profiles"] == "F" * 16,
      "hazard-platform from row 1: seen as full (allowed)")
refused(lambda: one([[0, 6, 16, 16]], kind="hazard-platform"), "hazard-platform seen as the bottom half", "row 0")
check(one([[0, 4, 8, 16], [8, 6, 16, 16]])["profiles"] == "F" * 8 + "B" * 8, "a step at column 8 (F, then B)")
refused(lambda: one([[0, 4, 4, 16], [4, 6, 16, 16]]), "halves changing inside columns 0-7", "column 8")
check(one([[0, 5, 4, 16], [4, 6, 16, 16]])["profiles"] == "B" * 16, "free heights inside a group, the same halves")

# ---------------------------------------------------------------- the v2 vector file
with open(kinds.VECTORS_V2, encoding="ascii") as f:
    vec2 = json.load(f)["vectors"]
check(vec2 == kinds.vectors_v2(), "tests/collision_shape_vectors_v2.json is kinds.vectors_v2() (python -m hodlib.kinds "
      "vectors)")
check(len(kinds.v2_bodies()) >= 30 and all(kinds.body_version(m) == 2 for m in kinds.v2_bodies()) and len(vec2) > 100,
      "v2 vectors: %d bodies, %d rows" % (len(kinds.v2_bodies()), len(vec2)))
with open(kinds.VECTORS, encoding="ascii") as f:
    check(json.load(f)["vectors"] == kinds.vectors(), "the v1 vector file is unchanged")

# ---------------------------------------------------------------- the kind file's header, the start's refusal
U = "33333333-3333-5333-8333-333333333333"
k1 = kinds.parse_block({"collision_shapes": [{"id": "half", "kind": "solid", "rects": [[0, 0, 8, 16]]}]})
k2 = kinds.parse_block({"collision_shapes": [{"id": "half", "kind": "solid", "rects": [[0, 0, 8, 16]]},
                                             {"id": "floor5", "kind": "solid", "rects": [[0, 5, 16, 16]]}]})


def tables(k, shape_ids):
    merged = kinds.merge([("free", U, "Free Heights", k)])
    st = kinds.check_stage_table([{"room": 1, "code": 0x11 + i, "mod": U, "shape": sid}
                                  for i, sid in enumerate(shape_ids)])
    return merged, kinds.stage_tables([{"title": "Lvl", "stages": ["stage33_00"], "table": st, "needs": ["free"]}],
                                      merged)


m, t = tables(k2, ["half"])
check(kinds.files_text(m, t)["collision_shapes.txt"].startswith("kinds 1\n"),
      "a mod with a v2 shape, a level using only its v1 shape: kinds 1 (old proxies run it)")
m, t = tables(k2, ["half", "floor5"])
txt = kinds.files_text(m, t)["collision_shapes.txt"]
check(txt.startswith("kinds 2\n") and " floor5 solid 0 " + "0000" * 5 + "ffff" * 11 + "\n" in txt,
      "a level using the v2 shape: kinds 2, its real mask\n" + txt)

from modloader import modloader as ml  # noqa: E402

plan = {"mods": [("free", U, "Free Heights", k2)], "feats": {"kinds": "HOD_KINDS"}, "notes": []}
pk = {"kind": "mod", "name": "HoDMod_33", "title": "Lvl", "stages": [{"stage": "stage33_00"}],
      "mod": {"needs_hodmods": ["free"],
              "collision_shapes": [{"room": 1, "code": 0x11, "mod": U, "shape": "floor5"}]}}
pk1 = dict(pk, mod=dict(pk["mod"], collision_shapes=[{"room": 1, "code": 0x11, "mod": U, "shape": "half"}]))
ml_gd = ml.game_data_dir
ml.game_data_dir = lambda cfg: ""
try:
    refused(lambda: ml._kinds_tables({"exe": None}, copy.deepcopy(plan), [pk], lambda f: f == "kinds"),
            "a v2 level on a proxy with hodkinds 1 only", "free heights")
    out = ml._kinds_tables({"exe": None}, copy.deepcopy(plan), [pk1], lambda f: f == "kinds")
    check(out["texts"]["collision_shapes.txt"].startswith("kinds 1\n"), "the same mod, a v1-only level: started")
    out = ml._kinds_tables({"exe": None}, copy.deepcopy(plan), [pk], lambda f: f in ("kinds", "kinds2"))
    check(out["texts"]["collision_shapes.txt"].startswith("kinds 2\n"), "a v2 level on a hodkinds 2 proxy: started")
finally:
    ml.game_data_dir = ml_gd
check(kinds.PROXY_MARK2 == b"hodkinds 2", "the v2 proxy mark")

# ---------------------------------------------------------------- cell_height shapes (WASM_LOADTIME_COMPILE.md §17)
PURE = [{"id": "ramp", "script": "s", "export": "ramp", "kind": "cell_height"},
        {"id": "dmg", "script": "s", "export": "dmg", "kind": "damage_formula"}]
k3 = kinds.parse_block({"pure": PURE, "collision_shapes": [
    {"id": "half", "kind": "solid", "rects": [[0, 0, 8, 16]]},
    {"id": "made", "name": "Made", "kind": "platform", "water": True, "height": "ramp"}]})
s3 = k3["collision_shapes"][1]
check(s3["mask"] is None and s3["pure"] == "ramp" and s3["version"] == 3 and s3["water"] and
      k3["collision_shapes"][0]["pure"] is None, "a height shape parses: no mask, its pure id, version 3")
for bad, needle in (({"id": "x", "kind": "solid", "height": "dmg"}, "kind cell_height"),
                    ({"id": "x", "kind": "solid", "height": "nosuch"}, "kind cell_height"),
                    ({"id": "x", "kind": "solid", "height": 3}, "kind cell_height"),
                    ({"id": "x", "kind": "solid", "height": "ramp", "rects": [[0, 0, 8, 16]]}, "one of them"),
                    ({"id": "x", "kind": "hazard", "water": True, "height": "ramp"}, "water only")):
    refused(lambda: kinds.parse_block({"pure": PURE, "collision_shapes": [bad]}), "height %r" % bad, needle)
refused(lambda: kinds.parse_block({"collision_shapes": [{"id": "x", "kind": "solid", "height": "ramp"}]}),
        "height without the block's pure list", "kind cell_height")
m, t = tables(k3, ["half"])
check(kinds.files_text(m, t)["collision_shapes.txt"].startswith("kinds 1\n"), "a level not using it: kinds 1")
m, t = tables(k3, ["half", "made"])
txt = kinds.files_text(m, t)["collision_shapes.txt"]
check(txt.startswith("kinds 3\n") and "shape 2 free made platform 1 pure:ramp\n" in txt,
      "a level using it: kinds 3, pure:<id> in the mask field\n" + txt)
cat = kinds.catalogue([("free", U, "Free Heights", {"pure": PURE, "collision_shapes": [
    {"id": "made", "kind": "solid", "height": "ramp"}]})])
check(len(cat) == 1 and cat[0]["shapes"][0]["pure"] == "ramp", "the editor's catalogue keeps a height shape")
plan3 = dict(plan, mods=[("free", U, "Free Heights", k3)])
pk3 = dict(pk, mod=dict(pk["mod"], collision_shapes=[{"room": 1, "code": 0x11, "mod": U, "shape": "made"}]))
ml.game_data_dir = lambda cfg: ""
try:
    refused(lambda: ml._kinds_tables({"exe": None}, copy.deepcopy(plan3), [pk3], lambda f: f in ("kinds", "kinds2")),
            "a cell_height level on a proxy without hodkinds 3", "cell_height function")
    out = ml._kinds_tables({"exe": None}, copy.deepcopy(plan3), [pk3], lambda f: f in ("kinds", "kinds2", "kinds3"))
    check(out["texts"]["collision_shapes.txt"].startswith("kinds 3\n"), "a cell_height level on a hodkinds 3 proxy")
finally:
    ml.game_data_dir = ml_gd
check(kinds.PROXY_MARK3 == b"hodkinds 3", "the cell_height proxy mark")

print("%d passed, %d failed" % (ok, fails))
sys.exit(1 if fails else 0)
