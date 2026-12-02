"""The Hitbox overlay built-in mod (tools/make_hodmods.py hitbox_overlay, HITBOX_OVERLAY_DESIGN.md): the shipped
.hodmod parses, its art overlays come from the debug-font-art recipe, and the behaviour data "options" ({"computed":
"options"}, hodmod.BEHAVIOUR_COMPUTED) carries the player's chosen options without the Debug switch.
Run: .venv/Scripts/python.exe -I tools/modloader/test_hitbox_overlay.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from hodlib import behaviourmod, hodmod, resrecipes  # noqa: E402
import hodmods  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def main():
    with open(os.path.join(HERE, "mods", "hitbox-overlay.hodmod"), "rb") as f:
        p = hodmod.Patch(f.read())
    m = p.m
    check(m["id"] == "hitbox-overlay" and set(m["needs"]) == {"behaviour", "file-overlay", "sprite-edit"},
          "manifest: id and needs")
    check(sorted(o["target"] for o in m["overlays"]) ==
          sorted("data/opd/skill/dbg/" + n for n in ("p_dbg00.opd", "f_dbg00.csr", "c_dbg00.col")) and
          all(o.get("new") and o["build"]["kind"] == "debug-font-art" for o in m["overlays"]),
          "manifest: the art is three new files made by debug-font-art")
    check({o["id"] for o in m["options"]} - {behaviourmod.DEBUG_OPTION} == {"key_all", "key_hit", "key_hurt", "key_cells", "start", "colors", "line", "fill"},
          "manifest: the key, start, colour, line and fill options (8, the loader's cap)")
    with open(os.path.join(os.path.dirname(HERE), "modloader", "builtin", "hitbox-overlay", "overlay.json")) as f:
        cfg = json.load(f)
    colors = next(o for o in m["options"] if o["id"] == "colors")
    check({c["value"] for c in colors["choices"]} == set(cfg["schemes"]) and
          all(set(v) == set(cfg["schemes"]["standard"]) for v in cfg["schemes"].values()),
          "data: every colour set the option offers is in overlay.json, each naming every colour")
    check(any(d.get("computed") == "options" for d in m["behaviour"]["data"]), "manifest: options data computed")
    check("options" in hodmod.BEHAVIOUR_COMPUTED, "hodmod: options is a behaviour computed id")
    check(resrecipes.CAPABILITY["debug-font-art"] in m["needs"], "manifest: names the recipe's capability")
    chosen = dict(p.option_values({"key_all": "INSERT", "start": "hidden_pad", "fill": "outline"}), **{behaviourmod.DEBUG_OPTION: "on"})
    act = [{"id": m["id"], "title": m["title"], "patch": p, "chosen": chosen,
            "check": {"plan": {"features": ["behaviour"]}}}]
    mods = hodmods.Mods.behaviour_mods(act)
    (mid, block, _files, debug), = mods
    data = block["built"]["data"]
    opts = json.loads(data["options"])
    check(mid == "hitbox-overlay" and debug, "start: the mod is a behaviour mod of this start (debug on)")
    check(opts == {"key_all": "INSERT", "key_hit": "F5", "key_hurt": "F9", "key_cells": "F1", "start": "hidden_pad",
                   "colors": "standard", "line": "2", "fill": "outline"}, "start: options data holds the chosen values, the Debug switch left out")
    print("%d failed" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
