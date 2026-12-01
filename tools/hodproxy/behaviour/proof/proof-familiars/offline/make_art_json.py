"""proof-familiars: writes the mod's data file art.json from a familiars.dat the Mod Loader's art recipe made (the
same frame map, read with hodlib.sotn_familiars.parse_data, the compiled reader's checks). The output is made from the
player's own disc, so it is never committed; the offline run makes it in its temp folder.
  .venv/Scripts/python.exe -I offline/make_art_json.py <familiars.dat> <art.json>"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, TOOLS)
from hodlib import sotn_familiars  # noqa: E402


def art_json(blob):
    art = sotn_familiars.parse_data(blob)
    out = dict(art["frames"])
    out["part_frame"] = list(art["part_frame"])
    out["anim_start"] = list(art["anim_start"])
    out["steps"] = [[t, p] for t, p in art["steps"]]
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], "rb") as f:
        out = art_json(f.read())
    with open(argv[2], "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, separators=(",", ":"))
        f.write("\n")
    print("art.json: %d steps, frames %s" % (len(out["steps"]), {k: out[k] for k in sotn_familiars_frame_names()}))
    return 0


def sotn_familiars_frame_names():
    return [name for name, _k in sotn_familiars.FRAMES]


if __name__ == "__main__":
    sys.exit(main(sys.argv))
