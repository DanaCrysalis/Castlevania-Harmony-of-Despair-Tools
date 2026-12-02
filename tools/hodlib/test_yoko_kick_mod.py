"""The Yoko dive kick mod (tools/modloader/mods/yoko-dive-kick.hodmod, make_hodmods.py yoko_dive_kick) outside the
game: an opd-append recipe may now make an official DLC's sprite (dlc:NN/data/opd/...), a carried file there is still
refused; then, when the dev Wrexxial game (recomps/wrexxial/game; read only) and its Yoko DLC are here, the built mod
checked against it: the sprite comes out as the mod's sha256 says with the three kick frames (boxes) and two
animations, and the three module writes start from her stock words. Nothing is installed and the game is never
started.
  .venv/Scripts/python.exe -I tools/hodlib/test_yoko_kick_mod.py"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import gamepaths, hodmod, opd, xexclone  # noqa: E402

FAILS = []
GAME = os.path.join(REPO, "recomps", "wrexxial", "game")
EXE = os.path.join(GAME, "harmonyrecomp.exe")
BUILT = os.path.join(TOOLS, "modloader", "mods", "yoko-dive-kick.hodmod")
TARGET = "dlc:14/data/opd/player/yoko/p_yoko.opd"


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, part=""):
    try:
        fn()
    except hodmod.PatchError as e:
        check(part in str(e), "%s (%s)" % (what, e))
        return
    check(False, what + " (no error)")


def manifest(overlay):
    return {"format": "hodmod", "format_version": 1, "id": "kick-test", "version": 1, "title": "t", "summary": "t",
            "author": "t", "online": "safe", "needs": ["file-overlay", "sprite-edit"], "touches": [],
            "builds": [{"name": "wrexxial-v0.6.0", "family": "wrexxial", "tested": False}],
            "overlays": [overlay], "uuid": "2d43171f-69b5-4474-abc6-61bbc1a28d85"}


def rules():
    recipe = {"kind": "opd-append", "frames": [{"copy": 1, "boxes": [[0, 0, 1, 1]]}],
              "anims": [{"like": 0, "keys": [["new:0", 4]]}]}
    ov = {"id": "frames", "build": recipe, "target": TARGET, "expect_sha256": "0" * 64, "sha256": "1" * 64}
    p = hodmod.Patch(hodmod.build_patch(manifest(ov)))
    check(p.m["overlays"][0]["target"] == TARGET, "an opd-append on an official DLC's sprite reads")
    raises(lambda: hodmod.build_patch(manifest(dict(ov, build=None, file="files/p_yoko.opd")),
                                      {"files/p_yoko.opd": b"x"}),
           "a carried file on an official DLC's sprite is still refused", "never a carried file")
    raises(lambda: hodmod.build_patch(manifest(dict(ov, target="dlc:14/data/player/player_yoko.def"))),
           "an opd-append still makes only .opd files", ".opd")


def built():
    if not os.path.isfile(BUILT):
        check(False, "the built yoko-dive-kick.hodmod is here")
        return
    p = hodmod.Patch(BUILT)
    m = p.m
    check(m["id"] == "yoko-dive-kick" and m["overlays"][0]["target"] == TARGET and
          [w["id"] for w in m["groups"][0]["writes"]] == ["kick/can-kick", "kick/act45", "kick/act46"] and
          {w["target"]["module"] for w in m["groups"][0]["writes"]} == {"dllyoko.dll"},
          "the built mod: one sprite recipe in package 14 and three writes into dllYoko.dll")
    gd = hodmod._wrexxial_game_data(EXE) if os.path.isfile(EXE) else None
    content = os.path.join(GAME, "user", "0000000000000000", gamepaths.TITLE_ID, "00000002")
    if not gd or not os.path.isdir(content):
        print("skip  the dev game (recomps/wrexxial/game) is not here")
        return
    stack = hodmod.Stack(gd, None, content)
    stock = stack.get(TARGET)
    if stock is None:
        print("skip  the Yoko DLC (package 14) is not installed in the dev game")
        return
    res = hodmod.check(p, EXE, gd, None, None, None, stack)
    check(res["status"] in ("compatible", "potential") and res["plan"],
          "yoko-dive-kick.hodmod on the dev game: %s (%s)" % (res["status"], res["reason"]))
    if not res["plan"]:
        return
    new = res["plan"]["files"].get(TARGET)
    check(new is not None and hashlib.sha256(new).hexdigest() == m["overlays"][0]["sha256"] and
          hashlib.sha256(stock).hexdigest() == m["overlays"][0]["expect_sha256"],
          "her sprite starts from the game's own and comes out as the mod's sha256 says")
    fr, an = opd.records(new, "frame"), opd.records(new, "anim")
    check(len(fr) == 163 and len(an) == 42, "160 + 3 frames, 40 + 2 animations")
    from hodlib.sprites import Opd
    tmp = os.path.join(os.environ.get("TEMP", HERE), "p_yoko_kick_check.opd")
    open(tmp, "wb").write(new)
    o = Opd(tmp)
    os.remove(tmp)
    boxes = [[-8, -42, 18, 22], [-2, -16, 24, 20]]
    check(all([list(b) for b in o.frames[i].hitboxes] == boxes for i in (160, 161, 162)) and
          [len(o.frames[i].parts) for i in (160, 161, 162)] == [len(o.frames[i].parts) for i in (100, 101, 102)],
          "frames 160-162: copies of her lunge 100-102 with a body box and a leg attack box")
    check(o.anims[40].keys == [(160, 12)] and {k[0] for k in o.anims[41].keys} == {161, 162},
          "animation 40 holds the straight kick's frame, 41 alternates the diagonal's two")
    img = xexclone.unpack_bytes(stack.get("dlc:14/data/player/dllYoko.dll"), "dllYoko.dll")
    for w in m["groups"][0]["writes"]:
        rva = w["target"]["rva"]
        check(img[rva:rva + 4] == w["expect"],
              "write %s starts from her stock word at rva 0x%X (%s)" % (w["id"], rva, w["expect"].hex()))
    base = hodmod.MODULES["dllyoko.dll"][0]
    ret1 = struct.unpack(">I", m["groups"][0]["writes"][0]["values"][0][1])[0] - base
    check(img[ret1:ret1 + 8] == bytes.fromhex("386000014e800020"), "the switch points at her li r3,1; blr")


rules()
built()
print("%d failed" % len(FAILS))
sys.exit(1 if FAILS else 0)
