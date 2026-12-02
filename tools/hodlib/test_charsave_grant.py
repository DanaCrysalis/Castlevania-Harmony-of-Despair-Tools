"""Offline test of the start items granted once to seats that played before them (hodlib/charsave.py grant_hook,
START_GRANTS: the host Nathan's Card Swap, nathan v9) on synthetic saves through saveremap.remap_profile, after the
character move (mover) as the Mod Loader's remap_saves runs them.

  .venv/Scripts/python.exe -I tools/hodlib/test_charsave_grant.py
"""
import os
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import charsave as cs, saveremap as sr, test_charsave as TC  # noqa: E402

FAILS = []
HOST = cs.NATHAN_HOST
ITEM = 0xC9
OWNERS = {HOST: cs.NATHAN_MOD}


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def word(d, seat, w):
    return struct.unpack_from(">I", d, 0x28 + (seat - 1) * 60 + 4 * w)[0]


def played(d, seat, whip=0xC8):
    """A seat that played: equipment initialised, the whip in word 0, word 1 empty."""
    d[cs.INITIALISED + seat - 1] = 1
    struct.pack_into(">I", d, 0x28 + (seat - 1) * 60, whip)
    d[cs.INVENTORY + whip] = 0x13


def start(w, seats):
    nums = sr.current_numbers({}, {})
    hooks = [cs.mover(w.root, seats, OWNERS.get, lock=w.lock, now=lambda: "now"), cs.grant_hook(seats)]
    return sr.remap_profile(w.save, TC.XUID, nums, w.data_dir, hooks=hooks)


def test_constants():
    try:
        import make_hodmods
        check(make_hodmods.BUILTIN_UUIDS["nathan"]["character/nathan-host"] == HOST,
              "the host Nathan's uuid matches make_hodmods")
        check(make_hodmods.NATHAN_HOST_CARD_FIELDS["equip_1"] == ITEM == 0x33 + make_hodmods.NATHAN_HOST_CARD_SWAP and
              cs.START_GRANTS[HOST] == [(1, ITEM)], "the grant is his def's start item in word 1 (0xC9)")
    except ImportError as e:
        print("skip make_hodmods check (%s)" % e)


def test_grant(tmp):
    w = TC.World(os.path.join(tmp, "a"))
    d = TC.blank()
    played(d, 13)
    TC.write(w.save, d)
    sr.write_snapshot(sr.snapshot_path(w.data_dir, TC.XUID, w.save), {"character": {HOST: 13}}, sr.sha256(d))
    r = start(w, {HOST: 13})
    s = TC.read(w.save)
    check(word(s, 13, 1) == ITEM and s[cs.INVENTORY + ITEM] == 0x13 and r["state"] == "remapped" and r["backup"],
          "a seat that played: Card Swap owned (0x13) and in word 1, with a backup")
    check(word(s, 13, 0) == 0xC8 and s[cs.INVENTORY + 0xC8] == 0x13, "his whip is left as it was")
    check(any("0xC9" in n for n in r["notes"]), "a note says so")
    check(start(w, {HOST: 13})["state"] == "same" and TC.read(w.save) == s, "the next start: nothing changes")
    # Unequipped by the player later (still owned): never put back.
    s2 = bytearray(s)
    struct.pack_into(">I", s2, 0x28 + 12 * 60 + 4, 0)
    TC.write(w.save, s2)
    check(start(w, {HOST: 13})["state"] == "same" and word(TC.read(w.save), 13, 1) == 0,
          "owned but unequipped: not granted again")


def test_skips(tmp):
    w = TC.World(os.path.join(tmp, "b"))
    d = TC.blank()
    TC.write(w.save, d)
    check(start(w, {HOST: 13})["state"] == "new" and TC.read(w.save) == bytes(d),
          "a fresh seat (not initialised): the game gives the def's items, nothing written")
    d = TC.blank()
    played(d, 13)
    struct.pack_into(">I", d, 0x28 + 12 * 60 + 4, 0xC4)
    TC.write(w.save, d)
    check(word(TC.read(w.save), 13, 1) == 0xC4 and start(w, {HOST: 13})["state"] == "same" and
          TC.read(w.save)[cs.INVENTORY + ITEM] == 0, "word 1 holds something: left alone")
    d = TC.blank()
    played(d, 13)
    d[cs.INVENTORY + ITEM] = 0x23
    TC.write(w.save, d)
    check(start(w, {HOST: 13})["state"] == "same" and word(TC.read(w.save), 13, 1) == 0,
          "the item already owned: left alone")
    d = TC.blank()
    played(d, 13)
    d[cs.INVENTORY + ITEM] = 0x04
    TC.write(w.save, d)
    start(w, {HOST: 13})
    check(TC.read(w.save)[cs.INVENTORY + ITEM] == 0x17, "no copies but other flags: one copy, its flags kept")
    w2 = TC.World(os.path.join(tmp, "c"))
    d = TC.blank()
    played(d, 13)
    TC.write(w2.save, d)
    other = TC.U(7)
    hooks = [cs.grant_hook({other: 13})]
    sr.remap_profile(w2.save, TC.XUID, sr.current_numbers({}, {}), w2.data_dir, hooks=hooks)
    check(TC.read(w2.save) == bytes(d), "another character on the seat: nothing granted")


def test_after_move(tmp):
    """His rows come back from his mod's save folder (seat 13 -> 14), then the grant: on the seat he plays now."""
    w = TC.World(os.path.join(tmp, "d"))
    d = TC.blank()
    played(d, 13)
    TC.write(w.save, d)
    sr.write_snapshot(sr.snapshot_path(w.data_dir, TC.XUID, w.save), {"character": {HOST: 13}}, sr.sha256(d))
    start(w, {})   # (he is off: his rows go to his mod's folder)
    s = TC.read(w.save)
    check(cs.read_rows(s, 13) == bytes(290) and word(s, 13, 1) == 0, "off: seat 13 emptied, nothing granted")
    start(w, {HOST: 14})
    s = TC.read(w.save)
    check(s[cs.INITIALISED + 13] == 1 and word(s, 14, 0) == 0xC8 and word(s, 14, 1) == ITEM and
          s[cs.INVENTORY + ITEM] == 0x13, "on again at 14: his rows back, then Card Swap granted there")


def main():
    tmp = tempfile.mkdtemp(prefix="charsave_grant_")
    try:
        test_constants()
        test_grant(tmp)
        test_skips(tmp)
        test_after_move(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
