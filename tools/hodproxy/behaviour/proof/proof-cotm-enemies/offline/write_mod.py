"""Writes the scripted CotM enemies' mod folder as the Mod Loader writes it at Start (COTM_ENEMIES_BEHAVIOUR_PLAN part
G), for engine.cmd: make_hodmods.cotm_behaviour's block (this folder's scripts, the enemy and shot lines) through
behaviourmod.write_mods into <out>\\behaviour\\cotm-enemies\\ (behaviour.txt and the four scripts), and checks that its
behaviour.txt is the proof folder's own. By Dana (danacrysalis), ported with permission.
usage: python -I write_mod.py <out folder>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import behaviourmod   # noqa: E402
import make_hodmods               # noqa: E402

MOD = "cotm-enemies"


def main():
    out = sys.argv[1]
    block, files = make_hodmods.cotm_behaviour()
    parsed = behaviourmod.parse_block(block, set(files), ["wrexxial"])
    parsed = dict(parsed, items_data=None, characters_data=None)
    # (spec v0.30: the HoD proxy reads field lines, so the Mod Loader writes the old options as field lines)
    behaviourmod.write_mods(out, [(MOD, parsed, files, False)], fields=True)
    folder = os.path.join(out, "behaviour", MOD)
    with open(os.path.join(folder, "behaviour.txt"), "rb") as f:
        written = f.read().replace(b"\r\n", b"\n")
    with open(os.path.join(HERE, "..", "behaviour.txt"), "rb") as f:
        proof = f.read().replace(b"\r\n", b"\n")
    if written != proof:
        print("the Mod Loader's behaviour.txt is not the proof's:\n%s" % written.decode("ascii"))
        return 1
    print("written: %s (behaviour.txt as the proof's)" % folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
