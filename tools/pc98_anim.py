"""Rusty (PC-98) animation and draw tables, read from the player's own game files (hodlib/pc98.py;
docs/research/PC98_RUSTY_FORMATS.md 4 explains every field).

  python tools/pc98_anim.py JO.EXE                 Rusty: her frames' places in her box, the whip, hurt and
                                                   special-move tables
  python tools/pc98_anim.py ENEMY1.COM             a stage's animation scripts (every type, action and step)
  python tools/pc98_anim.py DISK.hdi ENEMY1.COM    the same, the file found on the disk image by name
  add --json for the tables as JSON

Places are in pixels. Rusty's: each frame's top-left in her 64x48 player box (origin "game" puts the recipe origin
at the box's bottom centre, 32, 48). A stage's parts: added to the object's place, where each frame is drawn by its
bottom centre (pc98.draw_anchor). A step's ticks are game ticks (one pass of the game's main loop).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hodlib import dumps, pc98  # noqa: E402


def read(args):
    if len(args) == 2:
        d = dumps.Pc98Hdi(args[0])
        try:
            found = d.search(args[1], 2)
            if len(found) != 1:
                sys.exit("%s: %s" % (args[1], "not on the disk" if not found else "on the disk more than once: " +
                                     ", ".join(found)))
            return found[0], d.read_file(found[0])
        finally:
            d.close()
    with open(args[0], "rb") as f:
        return args[0], f.read()


def rusty(name, b):
    offs = pc98.rusty_offsets(b, name)
    whip = pc98.whip_offsets(b, name)
    return {"frames": {f: {"x": x, "y": y} for f, (x, y) in offs.items()}, "whip": whip,
            **pc98.rusty_tables(b, name)}


def show_rusty(t):
    print("PAGE0 frames: top-left in her 64x48 box (frames 39-77 are 0-38 mirrored, drawn facing 1)")
    for f, v in t["frames"].items():
        print("  %2d: %4d, %3d" % (f, v["x"], v["y"]))
    print("Whip (PAGE1), by attack phase (1-5; later phases repeat 5): frame at x, y in her box")
    for motion in pc98.WHIP_MOTIONS:
        for facing in (-1, 1):
            print("  %-6s facing %2d: %s" % (motion, facing, "  ".join(
                "%d@%d,%d" % (e["frame"], e["x"], e["y"]) for e in t["whip"]
                if e["motion"] == motion and e["facing"] == facing)))
    print("Hurt frames (by hurt timer / 2, drawn +39): %s" % ", ".join(map(str, t["hurt"])))
    for facing, steps in t["special"].items():
        print("Special move facing %2d (frame, dx, dy from frame 34's place): %s" % (facing, "  ".join(
            "%d %+d,%+d" % s for s in steps)))


def step_text(st):
    parts = " + ".join("%s:%d%s" % (pc98.STAGE_SLOTS[s], f, " @%+d,%+d" % (x, y) if (x, y) != (0, 0) else "")
                       for s, f, x, y in st["parts"]) or "(nothing)"
    return "%s x%d" % (parts, st["ticks"])


def show_script(s, indent):
    if "variants" in s:
        for i, st in enumerate(s["variants"]):
            print("%svariant %d: %s" % (indent, i, step_text(st)))
        return
    for st in s["steps"]:
        print("%s%s" % (indent, step_text(st)))
    print("%sthen %s" % (indent, s["end"]))


def main(argv):
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) not in (1, 2):
        sys.exit(__doc__)
    try:
        name, b = read(args)
    except (OSError, dumps.DumpError) as e:
        sys.exit(str(e))
    try:
        if name.upper().endswith(".EXE"):
            t = rusty(name, b)
            if as_json:
                print(json.dumps(t, indent=1))
            else:
                show_rusty(t)
            return 0
        t = pc98.stage_animations(b, name)
    except pc98.Pc98Error as e:
        sys.exit(str(e))
    if as_json:
        print(json.dumps(t, indent=1))
        return 0
    print("Slots: %s (slot 3 holds the boss in the boss fight; parts @x,y in pixels; xN = ticks)" % ", ".join(
        "%d %s" % kv for kv in enumerate(pc98.STAGE_SLOTS)))
    for ty, v in t.items():
        if "script" in v:
            print("type %d:" % ty)
            show_script(v["script"], "  ")
        else:
            print("type %d: %d actions" % (ty, len(v["actions"])))
            for a, s in enumerate(v["actions"]):
                print("  action %d:" % a)
                show_script(s, "    ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
