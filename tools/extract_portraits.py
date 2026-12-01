"""Editor icons: enemy portraits from the in-game bestiary, character faces for player starts.

  python tools/extract_portraits.py

Enemy -> portrait: every EnemyParam record carries its bestiary index (u16 at +0x2A). The base game's
portraits are data/opd/enemy/dictionary/enemy_<index>.dds; a DLC package numbers its own portraits from
the lowest file it ships (data/enemy/dictionary/enemy_<first + index>.dds).
Writes library/portraits/<enemy name>.png and library/portraits/index.json {name: file}.
"""
import glob
import json
import os
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hodlib import dds, library  # noqa: E402

OUT = os.path.join(library.ROOT, "library", "portraits")
LAST_IN_BESTIARY = {"DLL_FcDracula"}   # bestiary entries filed after their package's other enemies


def enemy_params(path):
    b = open(path, "rb").read()
    n = struct.unpack_from(">I", b, 8)[0]
    for i in range(n):
        r = b[12 + 0x60 * i:12 + 0x60 * (i + 1)]
        yield r[0x50:0x60].split(b"\0")[0].decode("ascii"), struct.unpack_from(">H", r, 0x2A)[0]


def save_portrait(src, name, out):
    img = Image.fromarray(dds.decode(open(src, "rb").read()))
    bbox = img.getbbox()                     # trim transparent margins
    if bbox:
        img = img.crop(bbox)
    img.thumbnail((96, 96))
    img.save(os.path.join(OUT, name + ".png"))
    out[name] = name + ".png"


def main():
    os.makedirs(OUT, exist_ok=True)
    out = {}
    base_dir = os.path.join(library.GAME_DATA, "data", "opd", "enemy", "dictionary")
    for name, idx in enemy_params(os.path.join(library.GAME_DATA, "data", "enemy", "EnemyParam.dat")):
        p = os.path.join(base_dir, "enemy_%03d.dds" % idx)
        if os.path.exists(p):
            save_portrait(p, name, out)
    for folder in library.official_folders():
        pkg = library.package_number(folder)
        params = os.path.join(folder, "data", "enemy", "EnemyParam%02d.dat" % pkg) if pkg is not None else ""
        files = sorted(glob.glob(os.path.join(glob.escape(folder), "data", "enemy", "dictionary", "enemy_*.dds")))
        if not os.path.exists(params) or not files:
            continue
        first, last = int(os.path.basename(files[0])[6:9]), int(os.path.basename(files[-1])[6:9])
        entries = list(enemy_params(params))
        # Origins files its boss (index 0, the Count) after everyone else: 1..20 -> first.., 0 -> last.
        boss_last = any(n in LAST_IN_BESTIARY for n, _ in entries)
        for name, idx in entries:
            if boss_last:
                number = last if name in LAST_IN_BESTIARY else first + idx - 1
            else:
                number = first + idx
            p = os.path.join(folder, "data", "enemy", "dictionary", "enemy_%03d.dds" % number)
            if os.path.exists(p):
                save_portrait(p, name, out)
    # Player starts: the character select faces.
    for i, f in enumerate(sorted(glob.glob(os.path.join(glob.escape(library.GAME_DATA), "data", "menu", "ui_face*.dds")))[:1]):
        save_portrait(f, "_player", out)
    json.dump(out, open(os.path.join(OUT, "index.json"), "w"), indent=1)
    print(len(out), "portraits")


if __name__ == "__main__":
    main()
