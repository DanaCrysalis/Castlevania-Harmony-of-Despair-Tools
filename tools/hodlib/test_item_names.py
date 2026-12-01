"""Item names come from each row's own text index (weapon +0x3C, subweapon +0x26), never from the row number.
Real table bytes from the player's game files when present (paths.json; read only)."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hodlib import items, library  # noqa: E402

FAILS = []


def ok(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        FAILS.append(name)


def row(size, off, value):
    r = bytearray(size)
    struct.pack_into(">I", r, off, value)
    return bytes(r)


# synthetic: rows out of text order name themselves by their own field
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "weaponset.dat")
    b = bytearray(0x14)
    b[:4] = b"WEPN"
    struct.pack_into(">I", b, 8, 2)
    open(p, "wb").write(bytes(b) + row(150, 0x3C, 5) + row(150, 0x3C, 2))
    recs = items._records(p)
    ok("weapon rows: name index at +0x3C",
       [struct.unpack_from(">I", r, items.NAME_AT["weaponset"])[0] for r in recs] == [5, 2])

gd = os.path.join(library.GAME_DATA, "data", "player", "weaponset.dat")
if os.path.exists(gd) and os.path.exists(os.path.join(library.GAME_DATA, "data", "text", "textres_en.txrc")):
    cat = {i["id"]: i["name"] for i in items.catalog()}
    ok("weapon row 65 is Mace (text 69)", cat.get(3 << 16 | 65) == "Mace", cat.get(3 << 16 | 65))
    ok("weapon row 105 is Cinquedea (text 107)", cat.get(3 << 16 | 105) == "Cinquedea", cat.get(3 << 16 | 105))
    ok("0x30044 is not Shield Rod", cat.get(0x30044) != "Shield Rod", cat.get(0x30044))
    ok("subweapon rows keep their own names (no Stopwatch row)",
       cat.get(5 << 16 | 4) == "Ricochet Rock" and "Stopwatch" not in [v for k, v in cat.items() if k >> 16 == 5],
       cat.get(5 << 16 | 4))
else:
    print("skip real-table checks: no game files")
print("FAILED %d" % len(FAILS) if FAILS else "all passed")
sys.exit(1 if FAILS else 0)
