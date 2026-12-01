"""Test helper: clone an installed stage DLC into a new content package.

  python tools/clone_stage_package.py <src content id> <src pkg> <src stage> <new pkg> <new stage> <chapter> [--keep-text-num]

Example (Pyramid pack, package 01, stage00_04 -> package 20 as stage20_00, chapter 12):
  python tools/clone_stage_package.py Pyramid_Map_Pack.pkg 1 stage00_04 20 stage20_00 12
"""
import os
import shutil
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib.arc import read_arc, write_arc  # noqa: E402

CONTENT = os.path.join(ROOT, "game", "content", "0000000000000000", "58410A7A")


def main():
    src_id, src_pkg, src_stage, new_pkg, new_stage, chapter = sys.argv[1:7]
    src_pkg, new_pkg, chapter = int(src_pkg), int(new_pkg), int(chapter)
    new_id = "HoDEditor_Test%02d" % new_pkg
    src = os.path.join(CONTENT, "00000002", src_id)
    dst = os.path.join(CONTENT, "00000002", new_id)
    shutil.rmtree(dst, ignore_errors=True)
    for d in ("000info", "data/arc", "data/stage", "data/enemy", "data/text"):
        os.makedirs(os.path.join(dst, d), exist_ok=True)
    open(os.path.join(dst, "000info", "package%02d.dat" % new_pkg), "wb").write(b"PackageInfo\r\n")
    src_map = src_stage.replace("stage", "map", 1)
    new_map = new_stage.replace("stage", "map", 1)
    copies = {
        "data/arc/%s_bg.arc" % src_stage: "data/arc/%s_bg.arc" % new_stage,
        "data/arc/%s_fg.arc" % src_stage: "data/arc/%s_fg.arc" % new_stage,
        "data/stage/%s.dds" % src_map: "data/stage/%s.dds" % new_map,
        "data/enemy/EnemyParam%02d.dat" % src_pkg: "data/enemy/EnemyParam%02d.dat" % new_pkg,
    }
    for suffix in ("hit.hit2", "set.dat", "set_hard.dat", "far.dds"):
        copies["data/stage/%s_%s" % (src_stage, suffix)] = "data/stage/%s_%s" % (new_stage, suffix)
    for lang in ("de", "en", "es", "fr", "it", "ja"):
        copies["data/text/textres%02d_%s.txrc" % (src_pkg, lang)] = "data/text/textres%02d_%s.txrc" % (new_pkg, lang)
    for a, b in copies.items():
        if not os.path.exists(os.path.join(src, a)):
            print("missing in source:", a)
        elif a.endswith(".arc"):
            # Textures are registered under the name stored inside the arc, so it must follow the stage name.
            entries = read_arc(open(os.path.join(src, a), "rb").read())
            entries = [(n.replace(src_stage, new_stage), d) for n, d in entries]
            open(os.path.join(dst, b), "wb").write(write_arc(entries))
        else:
            shutil.copyfile(os.path.join(src, a), os.path.join(dst, b))
    d = bytearray(open(os.path.join(src, "data/stage/stage%02d_def.dat" % src_pkg), "rb").read())
    d[0:16] = new_stage.encode().ljust(16, b"\0")
    d[16:32] = new_map.encode().ljust(16, b"\0")
    struct.pack_into(">I", d, 0x20, chapter)
    open(os.path.join(dst, "data/stage/stage%02d_def.dat" % new_pkg), "wb").write(d)
    hdr_dir = os.path.join(CONTENT, "Headers", "00000002")
    h = bytearray(open(os.path.join(hdr_dir, src_id + ".header"), "rb").read())
    h[8:8 + 256] = ("HoD Editor Test %02d" % new_pkg).encode("utf-16-be").ljust(256, b"\0")
    h[0x108:0x108 + 42] = new_id.encode().ljust(42, b"\0")
    open(os.path.join(hdr_dir, new_id + ".header"), "wb").write(h)
    print("built", new_id)


if __name__ == "__main__":
    main()
