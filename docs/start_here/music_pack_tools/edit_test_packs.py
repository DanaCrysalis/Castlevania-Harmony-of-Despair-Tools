"""In-game test of a track's loop and volume edited after import (Music tab -> export -> Mod Loader Update).

  .venv/Scripts/python.exe -I docs/start_here/music_pack_tools/edit_test_packs.py base     # writes the pack as imported
  .venv/Scripts/python.exe -I docs/start_here/music_pack_tools/edit_test_packs.py edited   # same pack, track edited
  .venv/Scripts/python.exe -I docs/start_here/music_pack_tools/edit_test_packs.py verify   # what the game will load

Both versions go to projects/musicpacks/exports/Edit Test.hodmusic with one uuid (as the Music tab's Export over its
own file does). The track is BGM_MP46_04 of examples/CVHD Blue Custom Music Pack 1 V2.zip under the cue BGM_U_EDIT_TEST
(so it can't clash with the Blue pack installed). As converted: loops 7.80 -> 38.40 s of 41.5 s, in-game volume
-11.9 dB. Edited (musicpack.apply_edit, the same code as the Music tab's export): loops 2.00 -> 12.00 s, -12 dB.
verify reads the installed HoDMusic_NN folder holding the cue and prints its loop region and volume bytes.
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import library, musicpack, xact  # noqa: E402

CUE = "BGM_U_EDIT_TEST"
SRC = "BGM_MP46_04"
UUID = "5d0c1f4e-8a7b-4c2d-9e3f-1a2b3c4d5e6f"
OUT = os.path.join(ROOT, "projects", "musicpacks", "exports", "Edit Test.hodmusic")
EDIT = {"loop": True, "loop_start_s": 2.0, "loop_end_s": 12.0, "gain_db": -12}


def renamed(xsb, xwb, cue):
    sb = xact.read_soundbank(xsb, check_crc=False)
    sb.name, sb.cues[0].name, sb.wavebank_names[0] = cue, cue, cue
    wb = xact.read_wavebank(xwb)
    wb.name = cue
    return xact.write_soundbank(sb), xact.write_wavebank(wb)


def describe(xsb, xwb):
    i = musicpack.bank_info(xsb, xwb)
    sb = xact.read_soundbank(xsb, check_crc=False)
    return "loops %s: %.2f -> %.2f s of %.2f s, in-game volume %.1f dB (sound byte %d, clip byte %d)" % (
        i["loop"], i["loop_start_s"], i["loop_end_s"], i["seconds"], i["cue_db"], sb.sounds[0].volume,
        sb.sounds[0].clips[0].volume)


def main(mode):
    if mode == "verify":
        hits = glob.glob(os.path.join(library.CONTENT, musicpack.PREFIX + "*", "data", "sound", CUE + ".xsb"))
        if not hits:
            print("%s is not installed (content folder %s)" % (CUE, library.CONTENT))
            return 1
        for p in hits:
            print(os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(p)))) + ":",
                  describe(open(p, "rb").read(), open(p[:-4] + ".xwb", "rb").read()))
        return 0
    ex = os.path.join(ROOT, "examples", "CVHD Blue Custom Music Pack 1 V2.zip")
    parsed = musicpack.parse_files(musicpack.read_source(open(ex, "rb").read(), ex), ex)
    t = dict(next(x for x in parsed["tracks"] if x["cue"] == SRC), cue=CUE, title="Edit test", titles={})
    xsb, xwb = renamed(*parsed["banks"][SRC], CUE)
    if mode == "edited":
        xsb, xwb, notes = musicpack.apply_edit(xsb, xwb, EDIT)
        t["loop"] = True
        for n in notes:
            print("note:", n)
    elif mode != "base":
        print(__doc__)
        return 2
    musicpack.write_hodmusic(OUT, {"title": "Edit Test", "uuid": UUID}, [t], {CUE: (xsb, xwb)}, {})
    print("wrote %s (%s): %s" % (OUT, mode, describe(xsb, xwb)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
