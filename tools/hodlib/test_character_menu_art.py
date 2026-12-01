"""Checks for the generic resource recipe kind character-menu-art (audit A4; resrecipes.py, nathan_menu_art.build).

  py -3 tools/hodlib/test_character_menu_art.py
Params checks always; with the game (recomps/wrexxial/game, read only) and Dana's portrait (work/cvhdmods_dl, as
test_nathan_menu_art): nathan-menu-art is character-menu-art with Simon's reference byte for byte, and another
reference (the base game's Jonathan, slot 0) makes four textures with the shared frame rule.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from hodlib import gamepaths, hodmod, resrecipes as rr  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
GAME = os.path.join(REPO, "recomps", "wrexxial", "game")
EXE = os.path.join(GAME, "harmonyrecomp.exe")
CONTENT = os.path.join(GAME, "user", "0000000000000000", gamepaths.TITLE_ID, "00000002")
PORTRAIT = os.path.join(REPO, "work", "cvhdmods_dl", "x", "CVHDmods-main", "mods", "nathan", "art", "menu",
                        "nathan_menu_art.png")
FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def refused(p, part, what):
    try:
        rr.parse("character-menu-art", p)
    except rr.RecipeError as e:
        check(part in str(e), "%s (%s)" % (what, str(e)[:100]))
        return
    check(False, what + " (not refused)")


GOOD = {"files": {"portrait.png": "files/me/portrait.png"}, "reference": "dlc:15", "slot": 9, "seat": 13}


def params():
    print("-- params")
    p = rr.parse("character-menu-art", dict(GOOD, crops={"select": [0, 0, 1, 1], "panel": [0.1, 0.1, 0.5, 0.4],
                                                          "face": [0.2, 0.2, 0.4, 0.4]}))
    check(p["seat"] == 13 and p["reference"] == "dlc:15" and p["crops"]["panel"] == [0.1, 0.1, 0.5, 0.4],
          "parsed: seat, reference, crops")
    check(rr.capability("character-menu-art") == "packages" and rr.is_game("character-menu-art") and
          rr.package_folders("character-menu-art") == ("data/menu/",) and
          rr.carried("character-menu-art", p) == {"portrait.png": "files/me/portrait.png"},
          "capability packages, game files only, data/menu/, the portrait carried")
    check(rr.output("character-menu-art", p, "ui_face12.dds") == ("package", "data/menu/ui_face12.dds"),
          "outputs named for the seat (NN = seat - 1)")
    try:
        rr.output("character-menu-art", p, "ui_face11.dds")
        check(False, "another seat's name is not an output")
    except rr.RecipeError:
        check(True, "another seat's name is not an output")
    refused({k: v for k, v in GOOD.items() if k != "seat"}, "seat", "no seat: no default (Nathan's 12 was one)")
    refused(dict(GOOD, seat=16), "seat", "seat 16")
    refused(dict(GOOD, reference="dlc:99"), "reference", "a package that is not an official DLC")
    refused(dict(GOOD, reference="../menu"), "reference", "a reference that is not dlc:NN or base")
    refused(dict(GOOD, files={"portrait.png": "files/../x.png"}), "files", "a portrait path with ..")
    refused(dict(GOOD, crops={"select": [0, 0, 2, 1]}), "crops", "crops out of range")
    refused(dict(GOOD, extra=1), "params are", "an unknown key")


def game():
    print("-- with the game's files")
    if not (os.path.isfile(EXE) and os.path.isdir(CONTENT) and os.path.isfile(PORTRAIT)):
        print("skip: the game or Dana's portrait is not here")
        return
    stack = hodmod.Stack(hodmod._wrexxial_game_data(EXE), None, CONTENT)

    def read(rel):
        rel = rel.replace("\\", "/").lower()
        return stack.original(rel if rel.startswith("dlc:") else "data/" + rel)
    portrait = open(PORTRAIT, "rb").read()
    old = rr.run("nathan-menu-art", {"files": {"nathan_menu_art.png": "files/x.png"}}, None, read,
                 {"nathan_menu_art.png": portrait})
    new = rr.run("character-menu-art", rr.parse("character-menu-art", dict(GOOD, seat=12)), None, read,
                 {"portrait.png": portrait})
    check(old == new and len(new) == 4, "nathan-menu-art = character-menu-art (dlc:15, slot 9, seat 12): byte for byte")
    for n, b in sorted(new.items()):
        print("     %-16s %7d bytes  sha256 %s" % (n, len(b), hashlib.sha256(b).hexdigest()[:16]))
    jon = rr.run("character-menu-art", rr.parse("character-menu-art", dict(GOOD, reference="base", slot=0)), None,
                 read, {"portrait.png": portrait})
    check(sorted(jon) == ["chara_SEL12.dds", "g_face12.dds", "ui_chara12.dds", "ui_face12.dds"],
          "Jonathan's reference (base, slot 0), seat 13: four textures named 12")
    for n in jon:
        ref = read("menu/%s00.dds" % n[:-6])
        check(jon[n][:128] == ref[:128] and len(jon[n]) == len(ref), "%s: the reference's header and size" % n)
    check(jon["ui_face12.dds"] != new["ui_face11.dds"], "another reference, another face panel (the shared frame rule)")
    try:
        rr.run("character-menu-art", rr.parse("character-menu-art", dict(GOOD, reference="dlc:15", slot=3)), None,
               read, {"portrait.png": portrait})
        check(False, "a slot the reference package does not hold is refused")
    except rr.RecipeError as e:
        check("not in the game" in str(e), "a slot the reference package does not hold is refused (%s)" % str(e)[:80])


def main():
    params()
    game()
    print("\n%s" % ("%d failed" % len(FAILS) if FAILS else "all passed"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
