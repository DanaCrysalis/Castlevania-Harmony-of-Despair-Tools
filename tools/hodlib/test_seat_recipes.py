"""Selftest of the seat-aware recipes (character slots S3, CHARACTER_SLOTS_DESIGN §8): def-clone's "seat" param,
nathan-menu-art's output names and modpackage's one-seat-per-package rule.

  .venv/Scripts/python.exe -I tools/hodlib/test_seat_recipes.py

Synthetic files only; no game needed.
"""
import hashlib
import os
import struct
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
from hodlib import modpackage, nathan_menu_art as nm, recipes, resrecipes  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def raises(fn, exc, what, contains=""):
    try:
        fn()
    except exc as e:
        check(contains.lower() in str(e).lower(), "%s (%s)" % (what, e))
        return
    check(False, what + ": did not raise")


def simon():
    d = bytearray(164)
    struct.pack_into(">IIIII", d, 0, 1, 10, 0x3C060000, 0x3C070000, 0x3C080000)
    d[0x6C:0x7C] = b"Simon".ljust(16, b"\0")
    d[0x7C:0x8C] = b"simon/p_simon".ljust(16, b"\0")
    return bytes(d)


def params(sha, seat=None, extra_set=(), with_seat_fields=True):
    sets = ([[0x04, "u32", 12], [0x6C, "ascii:16", "Test12"]] if with_seat_fields else []) + \
        [[0x7C, "ascii:16", "nathan/p_nathan"]] + list(extra_set)
    p = {"from": "dlc:15/data/player/player_simon.def", "from_sha256": sha, "size": 164,
         "check": [[0x04, "u32", 10], [0x6C, "ascii:16", "Simon"]], "set": sets, "text_ids": [0x08],
         "cut": 0x8C}
    if seat is not None:
        p["seat"] = seat
    return p


def main():
    R = recipes.RecipeError
    src = simon()
    sha = hashlib.sha256(src).hexdigest()
    read = lambda rel: src if rel == "dlc:15/data/player/player_simon.def" else None  # noqa: E731

    # ---- def-clone
    old = recipes.run("def-clone", recipes.parse("def-clone", params(sha)), read, pkg=17)
    s12 = recipes.run("def-clone", recipes.parse("def-clone", params(sha, 12, with_seat_fields=False)), read, pkg=17)
    check(s12 == old, "def-clone seat 12 = the explicit +0x04 = 12 / Test12 fields, byte for byte (Nathan unchanged)")
    for seat in (13, 14, 15):
        out = recipes.run("def-clone", recipes.parse("def-clone", params(sha, seat, with_seat_fields=False)), read, pkg=17)
        check(struct.unpack_from(">I", out, 4)[0] == seat and out[0x6C:0x7C] == b"Test%d" % seat + b"\0" * 10 and
              [k for k in range(len(out)) if out[k] != old[k]] ==
              [k for k in (0x07, 0x6C + 5) if out[k] != old[k]] and out[0x7C:0x8C].startswith(b"nathan/p_nathan"),
              "def-clone seat %d: +0x04 = %d, +0x6C = Test%d, nothing else differs from seat 12" % (seat, seat, seat))
    for bad in (11, 16, 0, "12x", True, 12.0):
        raises(lambda b=bad: recipes.parse("def-clone", params(sha, b, with_seat_fields=False)), R,
               "def-clone seat %r is refused" % (bad,), "seat")
    raises(lambda: recipes.parse("def-clone", params(sha, 13)), R, "seat with a set of +0x04/+0x6C is refused",
           "overlaps")
    raises(lambda: recipes.parse("def-clone", dict(params(sha, 13, with_seat_fields=False), size=0x70)), R,
           "seat in a record too short for the name is refused", "")
    only = {"from": "dlc:15/data/player/player_simon.def", "size": 164, "seat": 14}
    check(recipes.run("def-clone", recipes.parse("def-clone", only), read, pkg=17)[0x6C:0x72] == b"Test14",
          "seat alone is a change (def-clone needs nothing else)")

    # ---- menu art names
    check(nm.output_name("chara_SEL") == "data/menu/chara_SEL11.dds" and nm.SLOT == 11 and nm.SEAT == 12,
          "menu art names default to Nathan's seat 12: 11")
    check([nm.output_name("ui_face", s) for s in (12, 13, 14, 15)] ==
          ["data/menu/ui_face%02d.dds" % n for n in (11, 12, 13, 14)], "menu art NN = seat - 1")
    raises(lambda: nm.output_name("ui_face", 16), nm.NathanMenuArtError, "seat 16 (Axe Armor) has no menu art", "seat")
    base = {"files": {"nathan_menu_art.png": "files/x.png"}}
    p12 = resrecipes.parse("nathan-menu-art", base)
    p14 = resrecipes.parse("nathan-menu-art", dict(base, seat=14))
    check(p12 == base and p14 == dict(base, seat=14), "nathan-menu-art params: seat is optional, kept when given")
    check(resrecipes.output("nathan-menu-art", p12, "ui_face11.dds") == ("package", "data/menu/ui_face11.dds") and
          resrecipes.output("nathan-menu-art", p14, "ui_face13.dds") == ("package", "data/menu/ui_face13.dds"),
          "nathan-menu-art outputs follow the seat")
    raises(lambda: resrecipes.output("nathan-menu-art", p14, "ui_face11.dds"), resrecipes.RecipeError,
           "seat 14 does not make the seat 12 name", "does not make")
    raises(lambda: resrecipes.parse("nathan-menu-art", dict(base, seat=16)), resrecipes.RecipeError, "seat 16 refused",
           "seat")
    check(resrecipes._base_key("nathan-menu-art", p12, None, {"nathan_menu_art.png": b"x"}) !=
          resrecipes._base_key("nathan-menu-art", p14, None, {"nathan_menu_art.png": b"x"}),
          "the build cache key holds the seat")

    seen = []
    real = nm.build

    def fake(portrait, reference, base_faces, crops=None, seat=12, **kw):   # (reference_slot and later keywords)
        seen.append(seat)
        return {nm.output_name(n, seat): b"dds" for n in nm.NAMES}, {}
    nm.build = fake
    try:
        rd = lambda path: b"x"  # noqa: E731
        o14 = resrecipes.made("nathan-menu-art", p14, None, rd, None, files={"files/x.png": b"png"})[0]
        o12 = resrecipes.made("nathan-menu-art", p12, None, rd, None, files={"files/x.png": b"png"})[0]
    finally:
        nm.build = real
    check(seen == [14, 12] and sorted(o14) == ["chara_SEL13.dds", "g_face13.dds", "ui_chara13.dds", "ui_face13.dds"] and
          sorted(o12) == ["chara_SEL11.dds", "g_face11.dds", "ui_chara11.dds", "ui_face11.dds"],
          "a run for seat 14 builds menu art 13, seat 12 builds 11 (two runs, not one cached)")

    # ---- modpackage: one package, one seat
    names = {"files/x.png"}

    def blk(seat_def, seat_art):
        return [{"id": "c", "title": "C", "built_package": 17, "make": {
            "data/player/player_test%d.def" % seat_def: {"kind": "def-clone", "params": params(sha, seat_def, with_seat_fields=False)},
            "data/menu/": {"kind": "nathan-menu-art", "params": dict(base, seat=seat_art)}}}]
    spec = modpackage.parse(blk(13, 13), names)[0]
    check(spec["seat"] == 13, "modpackage.parse: the package's seat is its recipes' seat")
    raises(lambda: modpackage.parse(blk(13, 14), names), modpackage.ModPackageError,
           "recipes naming two seats in one package are refused", "different character seats")
    mixed = blk(13, 13)
    mixed[0]["make"]["data/menu/"]["params"] = base
    raises(lambda: modpackage.parse(mixed, names), modpackage.ModPackageError,
           "a menu-art recipe without the seat beside a def-clone with one is refused", "all name the seat")
    check(modpackage.parse([{"id": "c", "title": "C", "built_package": 17, "make": {
        "data/menu/": {"kind": "nathan-menu-art", "params": base}}}], names)[0]["seat"] is None,
          "a package without a seat param has seat None")
    print()
    print("%d failed" % len(FAILS) if FAILS else "all passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
