"""Writes Nathan's host mod folder as the Mod Loader writes it at Start (CHARACTER_HOST_DESIGN.md H6), for engine.cmd:
make_hodmods.nathan_host_behaviour's block (this folder's script and data, the host entry) through
behaviourmod.write_mods with this start's seat 13, into <out>\\behaviour\\nathan\\ (behaviour.txt, nathan.lua,
settings.json, motions.json, commands.json and the loader's characters.json). By Dana (danacrysalis), ported with
permission.
usage: python -I write_mod.py <out folder>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import behaviourmod, hodmod   # noqa: E402
import make_hodmods               # noqa: E402

UUID = "4e617468616e486f73745465737431aa"   # (a test identity; the real one is nathan.hodmod's)


def main():
    out = sys.argv[1]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fake_art import fake_art   # (the art built from the DLC at Start: a stand-in, so dss.lua's art-gated parts load)
    art = json.dumps(fake_art(), sort_keys=True).encode("ascii")
    block, files = make_hodmods.nathan_host_behaviour(UUID, dss_art=art)
    parsed = behaviourmod.parse_block({k: v for k, v in block.items() if k != "items"}, set(files), ["wrexxial"])
    n = parsed["characters"]["nathan"]
    seat = {"uuid": UUID, "name": None, "id": 13, "bit": 1 << 12, "index": 12, "base": 0}
    # (his cards as the loader numbers them at their fixed soul indexes: {key: {"index", "id"}})
    items = {k: {"index": make_hodmods.card_soul(c), "id": make_hodmods.SOUL_ITEM_BASE + make_hodmods.card_soul(c)}
             for k, c in zip(make_hodmods.NATHAN_HOST_CARD_KEYS, [c for c in make_hodmods.CARDS if c])}
    # (his computed data files as the loader writes them at Start, hodmods.behaviour_mods: dss-text, package-text
    # {package, text_bank} for his package built as NATHAN_HOST_BUILT)
    comp = {d["name"]: json.dumps(hodmod.package_text_computed(make_hodmods.NATHAN_HOST_BUILT),
                                  sort_keys=True).encode("ascii")
            for d in parsed["data"] if d.get("computed") == "package-text"}
    comp["dss-art"] = art
    parsed = dict(parsed, items_data=items, built={"data": comp},
                  characters_data={"nathan": dict(seat, **{k: n[k] for k in behaviourmod.HOST_KEYS})})
    behaviourmod.write_mods(out, [("nathan", parsed, files, False)])
    print("written: %s" % os.path.join(out, "behaviour", "nathan"))


if __name__ == "__main__":
    main()
