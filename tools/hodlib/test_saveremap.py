"""Offline test of the save remap (hodlib/saveremap.py, docs/research/UUID_IDENTITY_DESIGN.md §6, D2; piece C2) on
synthetic saves: the plan (moves, swaps, chains, newcomers, vacated and pinned numbers), every number-keyed field of
SAVE_NUMBER_KEYED_FIELDS.md, numbers.json at a start (no record, same, remapped, interrupted, damaged), the hooks and
"Import a save" with numbers.json.

  .venv/Scripts/python.exe -I tools/hodlib/test_saveremap.py
"""
import json
import os
import shutil
import struct
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import itemslots, saveremap as sr  # noqa: E402

FAILS = []
XUID = "B13EBABEBABEBABE"
GLYPH = itemslots.KINDS["glyph"].base       # 0x80D
SPIRIT = itemslots.KINDS["spirit"].base     # 0x871
WEAPON = itemslots.KINDS["weapon"].base     # 0x33


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, needle=None):
    try:
        fn()
    except sr.RemapError as e:
        check(needle is None or needle in str(e), what + " (%s)" % e)
        return
    check(False, what + " (no error)")


def U(n):
    return str(uuid.UUID(int=0x10000000000040008000000000000000 + n))


def blank():
    """A save as the game's reset leaves it, for the fields the remap reads."""
    d = bytearray(sr.SAVE_SIZE)
    for i in range(64):
        struct.pack_into(">i", d, sr.HIGH_SCORE + 4 * i, -1)
        struct.pack_into(">i", d, sr.BEST_TIME + 4 * i, 600000)
    d[sr.LAST_CHAPTER] = 1
    return d


def u32(d, off):
    return struct.unpack_from(">I", d, off)[0]


def s32(d, off):
    return struct.unpack_from(">i", d, off)[0]


def equip(d, cid, slot, item_id):
    struct.pack_into(">I", d, sr.EQUIP + 60 * (cid - 1) + 4 * slot, item_id)


def equipped(d, cid, slot):
    return u32(d, sr.EQUIP + 60 * (cid - 1) + 4 * slot)


def mastery(d, cid, i):
    return u32(d, sr.MASTERY + 200 * (cid - 1) + 4 * i)


def set_mastery(d, cid, i, v):
    struct.pack_into(">I", d, sr.MASTERY + 200 * (cid - 1) + 4 * i, v)


def chapter_rows(d, n):
    return (s32(d, sr.HIGH_SCORE + 8 * (n - 1)), s32(d, sr.HIGH_SCORE + 8 * (n - 1) + 4),
            s32(d, sr.BEST_TIME + 8 * (n - 1)), s32(d, sr.BEST_TIME + 8 * (n - 1) + 4),
            bytes(d[sr.MUSIC + 12 * (n - 1):sr.MUSIC + 12 * n]), bytes(d[sr.MUSIC_SET + 3 * (n - 1):sr.MUSIC_SET + 3 * n]),
            bytes(d[sr.CLEARED + 2 * (n - 1):sr.CLEARED + 2 * n]))


def set_chapter(d, n, score):
    struct.pack_into(">i", d, sr.HIGH_SCORE + 8 * (n - 1), score)
    struct.pack_into(">i", d, sr.BEST_TIME + 8 * (n - 1) + 4, score // 10)
    struct.pack_into(">I", d, sr.MUSIC + 12 * (n - 1) + 4, 0xABC00000 + score)
    d[sr.MUSIC_SET + 3 * (n - 1) + 1] = 1
    d[sr.CLEARED + 2 * (n - 1)] = 1


def test_offsets():
    # (the module's offsets against SAVE_NUMBER_KEYED_FIELDS.md §2 and modloader's own constants)
    check((sr.HIGH_SCORE, sr.BEST_TIME, sr.CLEARED, sr.KILLS) == (13020, 13276, 14012, 14080), "chapter/kill offsets")
    check(sr.MUSIC + 12 * (5 - 1) == 13520 + 12 * 5 and sr.MUSIC_SET + 3 * (5 - 1) == 13913 + 3 * 5,
          "music rows match modloader.clear_chapters' 13520 + 12N / 13913 + 3N")
    check(sr.KILLS + 4 * sr.RECORDS == sr.SAVE_SIZE, "kill counts end at the last byte")
    check(sr.INVENTORY + sr.INVENTORY_SIZE == 0x2473, "inventory ends at 0x2473")
    check(max(k.base + k.count for k in itemslots.KINDS.values()) == sr.INVENTORY_SIZE, "every item id fits the inventory")


def test_plan():
    old = {"glyph": {U(1): 8, U(2): 9, U(3): 10, U(4): 11}, "chapter": {U(10): 12}}
    new = {"glyph": {U(1): 9, U(2): 8, U(3): 12, U(5): 11, U(6): 13}, "chapter": {U(10): 12}}
    p = sr.plan(old, new)
    check(p.moves["glyph"] == {8: 9, 9: 8, 10: 12}, "a swap and a move")
    check(p.clear["glyph"] == {10, 11, 13}, "cleared: vacated 10, newcomer 11 (U4's old number), newcomer 13")
    check("chapter" not in p.moves and "chapter" not in p.clear, "an unmoved chapter: nothing")
    chain = sr.plan({"glyph": {U(1): 8, U(2): 9, U(3): 10}}, {"glyph": {U(1): 9, U(2): 10, U(3): 11}})
    check(chain.moves["glyph"] == {8: 9, 9: 10, 10: 11} and chain.clear["glyph"] == {8}, "a chain: only its head cleared")
    off = sr.plan({"glyph": {U(1): 8, U(2): 9}}, {"glyph": {U(1): 8}})
    check(not off, "a thing that is off (gone from N, number free): nothing")
    pin = next(iter(itemslots.pins()["soul"].items()))
    pp = sr.plan({"soul": {}}, {"soul": {pin[0]: pin[1]}})
    check(not pp, "a pinned number is never cleared (an older record without the pins)")
    pp = sr.plan({"weapon": {U(7): 3}}, {"weapon": {U(7): 4}})
    check(not pp, "an official number in a record is ignored")
    check(not sr.plan({}, {}), "empty: nothing")
    check(not sr.plan({"package": {U(1): 20}}, {"package": {U(1): 21}}), "packages aren't in the save")


def test_merge():
    old = {"glyph": {U(1): 8, U(2): 9, U(3): 10}, "character": {U(9): 12}}
    new = {"glyph": {U(1): 8, U(4): 10}}
    m = sr.merge(old, new)
    check(m["glyph"] == {U(1): 8, U(2): 9, U(4): 10}, "off thing kept, the reused number's old owner dropped")
    check(m["character"] == {U(9): 12}, "other kinds kept")


def test_numbers():
    raises(lambda: sr.clean_numbers({"glyph": {U(1): 8, U(2): 8}}), "two uuids at one number", "twice")
    raises(lambda: sr.clean_numbers({"glyph": {"refectio": 8}}), "a name, not a uuid")
    raises(lambda: sr.clean_numbers({"glyph": {U(1): True}}), "a bool number")
    up = sr.clean_numbers({"glyph": {U(1).upper(): 8}})
    check(up == {"glyph": {U(1): 8}}, "upper case read, canonical kept")
    cur = sr.current_numbers({"glyph": {U(1): 8}}, {"chapter": {U(2): 12}})
    check(cur["glyph"] == {U(1): 8} and cur["chapter"] == {U(2): 12}, "this start's numbers")
    check(cur["soul"] == itemslots.pins()["soul"], "pins are in this start's numbers")
    # a mod that took its pinned indexes over (the scripted CotM build: its own items at 116-118 and 26): the registry
    # owns those numbers, the legacy pin uuid is not a second owner at them
    own = {"soul": {U(10): 116, U(11): 117, U(12): 118}, "spell": {U(13): 26}}
    cur2 = sr.current_numbers(own)
    check(cur2["soul"][U(10)] == 116 and cur2["spell"] == {U(13): 26} and
          len(set(cur2["soul"].values())) == len(cur2["soul"]) == 3,
          "a registry item at a pinned number: no second owner (no 'given twice')")
    mix = sr.current_numbers({"soul": {U(10): 116}})
    check(mix["soul"][U(10)] == 116 and 117 in mix["soul"].values() and 118 in mix["soul"].values(),
          "the pins at numbers the registry doesn't hold stay (117, 118)")


def test_items():
    d = blank()
    d[sr.INVENTORY + GLYPH + 8] = 0x13   # (Refectio: 1 copy)
    d[sr.INVENTORY + GLYPH + 9] = 0x23
    d[sr.INVENTORY + GLYPH + 11] = 0x53  # (U4 at 11, dropped: a newcomer takes 11)
    d[sr.INVENTORY + 0xAC] = 0x20        # (the official item the game sets every time)
    equip(d, 6, 8, GLYPH + 8)            # (Shanoa)
    equip(d, 6, 9, GLYPH + 9)
    equip(d, 6, 10, GLYPH + 11)
    equip(d, 6, 12, GLYPH + 0)           # (an official glyph)
    equip(d, 1, 3, GLYPH + 8)            # (an odd save: someone else holds the id too)
    set_mastery(d, 6, 8, 100)
    set_mastery(d, 6, 9, 200)
    set_mastery(d, 6, 10, 300)
    set_mastery(d, 6, 11, 400)
    set_mastery(d, 2, 8, 777)            # (Jonathan's row: subweapon 8, not a glyph)
    old = {"glyph": {U(1): 8, U(2): 9, U(3): 10, U(4): 11}}
    new = {"glyph": {U(1): 9, U(2): 8, U(3): 60, U(5): 11}}
    out = sr.apply(d, sr.plan(old, new))
    inv = lambda i: out[sr.INVENTORY + i]  # noqa: E731
    check(inv(GLYPH + 9) == 0x13 and inv(GLYPH + 8) == 0x23, "inventory swapped as whole bytes")
    check(inv(GLYPH + 11) == 0 and inv(GLYPH + 60) == 0 and inv(GLYPH + 10) == 0, "newcomer and vacated cleared")
    check(inv(0xAC) == 0x20, "official byte untouched")
    check(equipped(out, 6, 8) == GLYPH + 9 and equipped(out, 6, 9) == GLYPH + 8, "equipped ids swapped")
    check(equipped(out, 6, 10) == 0, "an equipped id whose number a newcomer took: emptied")
    check(equipped(out, 6, 12) == GLYPH and equipped(out, 1, 3) == GLYPH + 9, "official kept; every row's words mapped")
    check(mastery(out, 6, 9) == 100 and mastery(out, 6, 8) == 200, "Shanoa's glyph mastery swapped")
    check(mastery(out, 6, 10) == 0, "moved to index 60 (>= 50): its points are lost, the old slot cleared")
    check(mastery(out, 6, 11) == 0, "a newcomer's mastery slot cleared")
    check(mastery(out, 2, 8) == 777, "Jonathan's row (another kind in the same slots) untouched")
    check(d[sr.INVENTORY + GLYPH + 8] == 0x13, "the input is not changed")


def test_mastery_users():
    d = blank()
    equip(d, 8, 8, SPIRIT + 3)           # (Maria: a mod spirit)
    set_mastery(d, 8, 3, 50)
    set_mastery(d, 7, 3, 60)             # (someone with no spirit equipped)
    us = sr.mastery_users(d)
    check(us["spirit"] == {8} and us["glyph"] == {6}, "users: equipped spirits + Shanoa for glyphs")
    out = sr.apply(d, sr.plan({"spirit": {U(1): 3}}, {"spirit": {U(1): 4}}))
    check(mastery(out, 8, 4) == 50 and mastery(out, 8, 3) == 0, "Maria's spirit mastery moved")
    check(mastery(out, 7, 3) == 60, "a character not using spirits: row untouched")
    check(equipped(out, 8, 8) == SPIRIT + 4, "and her equipped spirit")
    w = blank()
    equip(w, 2, 0, WEAPON + 150)
    out = sr.apply(w, sr.plan({"weapon": {U(1): 150}}, {"weapon": {U(1): 151}}))
    check(equipped(out, 2, 0) == WEAPON + 151, "a weapon (no mastery) moves in the equipped slots")


def test_chapters_and_kills():
    d = blank()
    set_chapter(d, 12, 1000)
    set_chapter(d, 13, 2000)
    set_chapter(d, 14, 3000)
    set_chapter(d, 6, 99)                # (official: never in a numbering)
    d[sr.LAST_CHAPTER] = 12
    struct.pack_into(">I", d, sr.KILLS + 4 * 66, 5)
    struct.pack_into(">I", d, sr.KILLS + 4 * 76, 7)
    struct.pack_into(">I", d, sr.KILLS + 4 * 2, 9)
    r12, r13, r6 = chapter_rows(d, 12), chapter_rows(d, 13), chapter_rows(d, 6)
    old = {"chapter": {U(1): 12, U(2): 13, U(3): 14}, "enemy_record": {U(4): 66, U(5): 76}}
    new = {"chapter": {U(1): 13, U(2): 12, U(6): 14}, "enemy_record": {U(4): 86, U(5): 300}}
    out = sr.apply(d, sr.plan(old, new))
    check(chapter_rows(out, 13) == r12 and chapter_rows(out, 12) == r13, "chapter records, music rows, cleared swapped")
    check(chapter_rows(out, 14) == (-1, -1, 600000, 600000, bytes(12), bytes(3), bytes(2)),
          "a newcomer's chapter: reset values")
    check(chapter_rows(out, 6) == r6, "official chapter untouched")
    check(out[sr.LAST_CHAPTER] == 13, "the last-chapter byte follows its chapter")
    check(u32(out, sr.KILLS + 4 * 86) == 5 and u32(out, sr.KILLS + 4 * 66) == 0, "kill counts moved")
    check(u32(out, sr.KILLS + 4 * 76) == 0, "a record moved past 255: dropped (the game can't count it)")
    check(u32(out, sr.KILLS + 4 * 2) == 9, "an official record untouched")
    raises(lambda: sr.apply(bytearray(10), sr.Plan()), "a short save refused")


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def test_start(tmp):
    data_dir = os.path.join(tmp, "loader_data")
    save = os.path.join(tmp, "user", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    d = blank()
    d[sr.INVENTORY + GLYPH + 8] = 0x13
    equip(d, 6, 8, GLYPH + 8)
    write(save, d)
    snap = sr.snapshot_path(data_dir, XUID, save)
    n1 = sr.current_numbers({"glyph": {U(1): 8}}, {"chapter": {U(2): 12}})
    r = sr.remap_profile(save, XUID, n1, data_dir)
    check(r["state"] == "new" and any("no number record" in n for n in r["notes"]), "first start: no record, a note")
    check(sr.load_snapshot(snap)["numbers"] == n1 and read(save) == bytes(d), "snapshot = N, save untouched")
    r = sr.remap_profile(save, XUID, n1, data_dir)
    check(r["state"] == "same" and not r["notes"], "same numbers: nothing, no note")
    # (Refectio moves from 8 to 12; a game save in between changed the sha: normal)
    d2 = bytearray(d)
    d2[0x2474] = 1   # (gold)
    write(save, d2)
    n2 = sr.current_numbers({"glyph": {U(1): 12}}, {"chapter": {U(2): 12}})
    names = {U(1): "Refectio"}
    r = sr.remap_profile(save, XUID, n2, data_dir, name=lambda u: names.get(u, u[:8]))
    out = read(save)
    check(r["state"] == "remapped" and "Refectio moved from glyph 8 to 12" in r["notes"][0], "remapped, with the note")
    check(out[sr.INVENTORY + GLYPH + 12] == 0x13 and equipped(out, 6, 8) == GLYPH + 12, "the save was rewritten")
    check(r["backup"] and read(r["backup"]) == bytes(d2) and os.path.basename(r["backup"]).startswith(XUID)
          and r["backup"].endswith("-remap.dat"), "backup of the old save in save_backups")
    s = sr.load_snapshot(snap)
    check(s["pending"] is None and s["numbers"]["glyph"] == {U(1): 12} and s["save_sha256"] == sr.sha256(out),
          "snapshot = N, no pending")
    check(not [f for f in os.listdir(os.path.dirname(save)) if f.endswith(".tmp")], "no temp file left")
    r = sr.remap_profile(save, XUID, n2, data_dir)
    check(r["state"] == "same", "a second start: nothing more")
    # (turned off: the item leaves this start's numbers; its bytes stay, the record keeps it)
    n3 = sr.current_numbers({}, {"chapter": {U(2): 12}})
    r = sr.remap_profile(save, XUID, n3, data_dir)
    check(r["state"] == "same" and read(save) == out, "an off item keeps its bytes")
    check(sr.load_snapshot(snap)["numbers"]["glyph"] == {U(1): 12}, "and its number in the record")

    # Hooks (CHARACTER_SLOTS S6): run in the same write; raising stops it.
    seen = []

    def hook(data, old, new, xuid, path):
        seen.append((dict(old.get("glyph", {})), dict(new.get("glyph", {}))))
        data[0x32C8] = 2
        return ["hook note"]
    r = sr.remap_profile(save, XUID, n2, data_dir, hooks=[hook])
    check(seen and seen[0] == ({U(1): 12}, {U(1): 12}) and read(save)[0x32C8] == 2 and "hook note" in r["notes"],
          "a hook's change is written (with a backup)")

    def bad(data, old, new, *_):
        raise sr.RemapError("hook refused")
    before = read(save)
    raises(lambda: sr.remap_profile(save, XUID, n2, data_dir, hooks=[bad]), "a hook that raises stops it", "hook refused")
    check(read(save) == before and sr.load_snapshot(snap)["pending"] is None, "nothing written")

    # A write that fails: RemapError, the record says B with a pending change resolved by the sha.
    real = sr._write_atomic
    calls = []

    def failing(path, data):
        calls.append(path)
        if path == save:
            raise OSError("disk full")
        return real(path, data)
    sr._write_atomic = failing
    try:
        n4 = sr.current_numbers({"glyph": {U(1): 14}}, {"chapter": {U(2): 12}})
        raises(lambda: sr.remap_profile(save, XUID, n4, data_dir), "a failed save write raises", "disk full")
    finally:
        sr._write_atomic = real
    s = sr.load_snapshot(snap)
    check(s["pending"] and read(save) == before, "interrupted before the replace: pending kept, save unchanged")
    r = sr.remap_profile(save, XUID, n4, data_dir)
    out = read(save)
    check(r["state"] == "remapped" and out[sr.INVENTORY + GLYPH + 14] == 0x13 and out[sr.INVENTORY + GLYPH + 12] == 0,
          "next start: the save's sha says B, remapped from it")
    # (interrupted after the replace: the save holds N already; the pending entry says so)
    n5 = sr.current_numbers({"glyph": {U(1): 15}}, {"chapter": {U(2): 12}})
    p = sr.plan(sr.load_snapshot(snap)["numbers"], n5)
    moved = sr.apply(out, p)
    sr.write_snapshot(snap, sr.load_snapshot(snap)["numbers"], sr.sha256(out),
                      pending={"to": sr.merge(sr.load_snapshot(snap)["numbers"], n5), "save_sha256_before": sr.sha256(out)})
    write(save, moved)
    r = sr.remap_profile(save, XUID, n5, data_dir)
    check(r["state"] == "same" and read(save) == bytes(moved), "after the replace: N already, never moved twice")
    check(sr.load_snapshot(snap)["pending"] is None, "pending resolved")

    # Damaged record: put aside, treated as no record.
    with open(snap, "w") as f:
        f.write("{not json")
    r = sr.remap_profile(save, XUID, n5, data_dir)
    check(r["state"] == "new" and any("could not be read" in n for n in r["notes"]), "damaged record: a note")
    check(any(f.startswith("numbers.json.damaged-") for f in os.listdir(os.path.dirname(snap))), "kept aside")
    # Wrong size: skipped, nothing written.
    write(save, b"x" * 100)
    r = sr.remap_profile(save, XUID, n5, data_dir)
    check(r["state"] == "skipped" and read(save) == b"x" * 100, "a save of another size: skipped")
    raises(lambda: sr.snapshot_path(data_dir, "../x", save), "a profile id that isn't one")
    # A copied folder that isn't a profile's: skipped with a note, never a refused start.
    copy = os.path.join(tmp, "user", XUID + " - Copy", "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    write(copy, blank())
    notes = sr.remap_all([{"xuid": XUID + " - Copy", "path": copy}], n5, data_dir)
    check(notes and "not in a profile's folder" in notes[0], "a non-profile folder: skipped with a note")
    # Two game installs with a save of one profile: each its own record and numbering.
    a = os.path.join(tmp, "installA", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    b = os.path.join(tmp, "installB", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    da = blank()
    da[sr.INVENTORY + GLYPH + 8] = 0x13
    write(a, da)
    write(b, blank())
    check(sr.snapshot_path(data_dir, XUID, a) != sr.snapshot_path(data_dir, XUID, b), "one record per save folder")
    m1 = sr.current_numbers({"glyph": {U(1): 8}}, {})
    m2 = sr.current_numbers({"glyph": {U(1): 9}}, {})
    sr.remap_profile(a, XUID, m1, data_dir)
    sr.remap_profile(a, XUID, m2, data_dir)
    check(read(a)[sr.INVENTORY + GLYPH + 9] == 0x13, "install A remapped")
    r = sr.remap_profile(b, XUID, m2, data_dir)
    check(r["state"] == "new" and read(b) == bytes(blank()), "install B: its own first record, A's never applied")


def test_import(tmp):
    # PC A: Refectio at glyph 8; PC B: Refectio at 12, and something else at 8.
    a_dir, b_dir = os.path.join(tmp, "a"), os.path.join(tmp, "b")
    a_save, b_save = os.path.join(tmp, "a_save", "savedata.dat"), os.path.join(tmp, "b_save", "savedata.dat")
    da = blank()
    da[sr.INVENTORY + GLYPH + 8] = 0x13
    equip(da, 6, 8, GLYPH + 8)
    write(a_save, da)
    na = sr.current_numbers({"glyph": {U(1): 8}}, {})
    sr.remap_profile(a_save, XUID, na, a_dir)
    bundle = os.path.join(tmp, "my" + sr.BUNDLE_EXT)
    e = sr.export_save(a_save, XUID, a_dir, bundle)
    check(e["numbers"] and os.path.isfile(bundle), "exported with numbers.json")
    db = blank()
    db[sr.INVENTORY + GLYPH + 8] = 0x43
    write(b_save, db)
    nb = sr.current_numbers({"glyph": {U(1): 12, U(2): 8}}, {})
    sr.remap_profile(b_save, XUID, nb, b_dir)
    i = sr.import_save(bundle, b_save, XUID, b_dir)
    check(i["numbers"] and read(b_save) == bytes(da) and read(i["backup"]) == bytes(db), "imported, B's save kept")
    check(sr.load_snapshot(sr.snapshot_path(b_dir, XUID, b_save))["numbers"]["glyph"] == {U(1): 8}, "A's numbering came along")
    r = sr.remap_profile(b_save, XUID, nb, b_dir)
    out = read(b_save)
    check(r["state"] == "remapped" and out[sr.INVENTORY + GLYPH + 12] == 0x13 and equipped(out, 6, 8) == GLYPH + 12,
          "next start: Refectio at 12 on this PC")
    check(out[sr.INVENTORY + GLYPH + 8] == 0, "PC B's other item at 8 starts from nothing")
    # A bare savedata.dat: no record.
    i = sr.import_save(a_save, b_save, XUID, b_dir)
    check(not i["numbers"] and not os.path.exists(sr.snapshot_path(b_dir, XUID, b_save)), "bare save: no record")
    r = sr.remap_profile(b_save, XUID, nb, b_dir)
    check(r["state"] == "new" and any("no number record" in n for n in r["notes"]), "then the no-record note")
    # Interrupted import over a save that had no record: never read as an empty numbering (that would clear all).
    os.remove(sr.snapshot_path(b_dir, XUID, b_save))
    real = sr._write_atomic

    def failing(path, data):
        if path == b_save:
            raise OSError("cut")
        return real(path, data)
    sr._write_atomic = failing
    try:
        raises(lambda: sr.import_save(bundle, b_save, XUID, b_dir), "import write failure raises", "cut")
    finally:
        sr._write_atomic = real
    before = read(b_save)
    r = sr.remap_profile(b_save, XUID, nb, b_dir)
    check(r["state"] == "new" and read(b_save) == before, "interrupted import, save unchanged: still no record")
    raises(lambda: sr.read_bundle(os.path.join(tmp, "my" + sr.BUNDLE_EXT + ".nope")), "a missing file")
    short = os.path.join(tmp, "short.dat")
    write(short, b"1234")
    raises(lambda: sr.read_bundle(short), "a file of another size", "bytes")


def test_record_place(tmp):
    """The record sits next to the save (<root>/hodmods/_profiles/<XUID>/numbers.json, MOD_SAVE_DATA §6.1); a loader
    data copy moves there once; two installs' copies: the first moved wins, the other is set aside."""
    root = os.path.join(tmp, "content")
    save = os.path.join(root, XUID.lower(), "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    da, db = os.path.join(tmp, "loaderA"), os.path.join(tmp, "loaderB")
    check(sr.content_root_of(save, XUID) == root and sr.snapshot_path(da, XUID, save) ==
          os.path.join(root, "hodmods", "_profiles", XUID, "numbers.json"), "the record's place next to the save")
    check(sr.snapshot_path(da, XUID, os.path.join(tmp, "x", "savedata.dat")) ==
          sr.legacy_snapshot_path(da, XUID, os.path.join(tmp, "x", "savedata.dat")), "another shape: the old place")
    write(save, blank())
    la, lb = sr.legacy_snapshot_path(da, XUID, save), sr.legacy_snapshot_path(db, XUID, save)
    sr.write_snapshot(la, {"glyph": {U(1): 9}}, sr.sha256(blank()))
    sr.write_snapshot(lb, {"glyph": {U(1): 30}}, sr.sha256(blank()))
    new = sr.migrate_snapshot(da, XUID, save)
    check(sr.load_snapshot(new)["numbers"] == {"glyph": {U(1): 9}} and os.path.isfile(la + ".moved")
          and not os.path.exists(la), "install A's copy moved")
    sr.remap_profile(save, XUID, sr.current_numbers({"glyph": {U(1): 9}}, {}), db)
    check(sr.load_snapshot(new)["numbers"]["glyph"][U(1)] == 9 and os.path.isfile(lb + ".unused"),
          "install B reads the save's record; its own copy is set aside")


def test_real_save(tmp):
    """A real Wrexxial save (a copy; never game_fresh_v060): an empty plan leaves it byte for byte; a glyph move
    touches only the bytes it should."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    src = os.path.join(root, "recomps", "wrexxial", "game", "user", XUID, "58410A7A", "00000001", "dchd_savedata",
                       "savedata.dat")
    if not os.path.isfile(src):
        print("skip real save (not here)")
        return
    d = bytearray(read(src))
    check(len(d) == sr.SAVE_SIZE, "real save size")
    check(sr.apply(d, sr.Plan()) == d, "real save: an empty plan changes nothing")
    out = sr.apply(d, sr.plan({"glyph": {U(1): 20}}, {"glyph": {U(1): 21}}))
    diff = [i for i in range(len(d)) if d[i] != out[i]]
    allowed = {sr.INVENTORY + GLYPH + 20, sr.INVENTORY + GLYPH + 21} | set(
        range(sr.MASTERY + 200 * 5 + 80, sr.MASTERY + 200 * 5 + 88))
    check(set(diff) <= allowed, "real save: a glyph move touches only its bytes")


SOUL = itemslots.KINDS["soul"].base         # 0x673
CARDS = sorted(sr.FORMER_NUMBERS["soul"].items(), key=lambda kv: kv[1])   # (uuid, former index) Bat..Sword


def test_former_numbers(tmp):
    """The familiar cards of CVHDmods (souls 111-115 before the Mod Loader) move to the loader's numbers (Dana's report
    2026-12-03): old cards only, old + new copies added, idempotent, another item on a former index, a fresh save, the
    mod never numbered, the mod off with its numbers in the record, numbers equal to the former ones."""
    check(SOUL + 111 == 0x6E2 and [i for _u, i in CARDS] == [111, 112, 113, 114, 115], "the cards: items 0x6E2-0x6E6")
    data_dir = os.path.join(tmp, "loader_data")
    save = os.path.join(tmp, "user", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    now = {u: 119 + n for n, (u, _i) in enumerate(CARDS)}
    nums = sr.current_numbers({"soul": now}, {})
    hook = [sr.former_numbers_hook()]
    check(set(nums["soul"].values()) >= {116, 117, 118}, "this start's numbers hold the CotM pins 116-118")
    # Old cards only, no record yet: Bat 2 copies equipped by Alucard (character 2, word 13), Sword 1, Ghost equipped
    # with no copies left.
    d = blank()
    d[sr.INVENTORY + SOUL + 111] = 0x23
    d[sr.INVENTORY + SOUL + 115] = 0x13
    equip(d, 2, 13, SOUL + 111)
    equip(d, 5, 13, SOUL + 112)
    write(save, d)
    r = sr.remap_profile(save, XUID, nums, data_dir, hooks=hook)
    out = read(save)
    check(r["state"] == "remapped" and r["backup"] and os.path.isfile(r["backup"]), "old cards: moved, backup kept")
    check(read(r["backup"]) == bytes(d), "the backup is the save before")
    check(out[sr.INVENTORY + SOUL + 119] == 0x23 and out[sr.INVENTORY + SOUL + 123] == 0x13, "Bat -> 119, Sword -> 123")
    check(all(out[sr.INVENTORY + SOUL + i] == 0 for i in range(111, 116)), "souls 111-115 emptied")
    check(equipped(out, 2, 13) == SOUL + 119 and equipped(out, 5, 13) == SOUL + 120, "equipped words follow (Ghost too)")
    check(sum(1 for n in r["notes"] if "before the Mod Loader" in n) == 3, "one note per card moved (%s)" % r["notes"])
    check(sr.load_snapshot(sr.snapshot_path(data_dir, XUID, save))["numbers"] == nums, "the record: this start's numbers")
    # Idempotent: the next start changes nothing.
    r = sr.remap_profile(save, XUID, nums, data_dir, hooks=hook)
    check(r["state"] == "same" and not r["notes"] and read(save) == out, "a second start: nothing")
    # Old + new copies: added, at most 9, flags of both.
    d = bytearray(out)
    d[sr.INVENTORY + SOUL + 111] = 0x51
    d[sr.INVENTORY + SOUL + 119] = 0x72
    d[sr.INVENTORY + SOUL + 112] = 0x21
    d[sr.INVENTORY + SOUL + 120] = 0x33
    write(save, d)
    r = sr.remap_profile(save, XUID, nums, data_dir, hooks=hook)
    out = read(save)
    check(out[sr.INVENTORY + SOUL + 119] == 0x93 and out[sr.INVENTORY + SOUL + 120] == 0x53, "copies added (5+7 -> 9, "
          "2+3 -> 5), flags of both")
    check(out[sr.INVENTORY + SOUL + 111] == 0 and out[sr.INVENTORY + SOUL + 112] == 0, "old ones emptied")
    # Another item has a former index now: that card stays, the others move.
    other = dict(now, **{U(9): 111})
    n2 = sr.current_numbers({"soul": other}, {})
    d = bytearray(out)
    d[sr.INVENTORY + SOUL + 111] = 0x13
    d[sr.INVENTORY + SOUL + 113] = 0x13
    write(save, d)
    r = sr.remap_profile(save, XUID, n2, data_dir, hooks=hook)
    out = read(save)
    check(out[sr.INVENTORY + SOUL + 111] == 0 and out[sr.INVENTORY + SOUL + 119] == 0x93, "a newcomer at 111: the "
          "remap clears its bytes, the hook moves nothing onto Bat")
    d = bytearray(out)
    d[sr.INVENTORY + SOUL + 111] = 0x13   # (that item's own copy, after a game session)
    write(save, d)
    r = sr.remap_profile(save, XUID, n2, data_dir, hooks=hook)
    out = read(save)
    check(r["state"] == "same" and out[sr.INVENTORY + SOUL + 111] == 0x13 and out[sr.INVENTORY + SOUL + 119] == 0x93,
          "soul 111 is another item's: left alone")
    check(out[sr.INVENTORY + SOUL + 113] == 0 and out[sr.INVENTORY + SOUL + 121] == 0x13, "Faerie still moved")
    # A fresh save: nothing.
    fresh = os.path.join(tmp, "user2", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    write(fresh, blank())
    r = sr.remap_profile(fresh, XUID, nums, data_dir, hooks=hook)
    check(r["state"] == "new" and read(fresh) == bytes(blank()), "a fresh save: untouched")
    # The mod never numbered on this install: the old cards stay (they move once it is).
    never = os.path.join(tmp, "user3", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    d = blank()
    d[sr.INVENTORY + SOUL + 111] = 0x13
    equip(d, 2, 13, SOUL + 111)
    write(never, d)
    n0 = sr.current_numbers({"glyph": {U(1): 8}}, {})
    r = sr.remap_profile(never, XUID, n0, data_dir, hooks=hook)
    check(r["state"] == "new" and read(never) == bytes(d), "mod never numbered: the save untouched")
    r = sr.remap_profile(never, XUID, nums, data_dir, hooks=hook)
    out = read(never)
    check(out[sr.INVENTORY + SOUL + 119] == 0x13 and equipped(out, 2, 13) == SOUL + 119, "numbered later: moved then")
    # The mod off with its numbers only in the record (merge keeps them): the cards still go to those numbers.
    d = bytearray(out)
    d[sr.INVENTORY + SOUL + 114] = 0x13
    write(never, d)
    r = sr.remap_profile(never, XUID, n0, data_dir, hooks=hook)
    out = read(never)
    check(out[sr.INVENTORY + SOUL + 114] == 0 and out[sr.INVENTORY + SOUL + 122] == 0x13, "mod off, numbers in the "
          "record: Demon -> 122")
    check(out[sr.INVENTORY + SOUL + 119] == 0x13, "mod off: the moved Bat stays at 119")
    # The loader gives the former numbers (an install from before the CotM pins): nothing moves.
    same = os.path.join(tmp, "user4", XUID, "58410A7A", "00000001", "dchd_savedata", "savedata.dat")
    d = blank()
    d[sr.INVENTORY + SOUL + 111] = 0x13
    write(same, d)
    r = sr.remap_profile(same, XUID, sr.current_numbers({"soul": dict(CARDS)}, {}), data_dir, hooks=hook)
    check(read(same) == bytes(d), "numbers = the former ones: untouched")
    # Only item kinds without mastery.
    try:
        sr.former_numbers_hook({"glyph": {U(1): 3}})
        check(False, "a mastery kind refused")
    except ValueError:
        check(True, "a mastery kind refused")
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modloader", "modloader.py"),
               encoding="utf-8").read()
    check("saveremap.former_numbers_hook(name=name)]" in src, "the Mod Loader's start runs the hook last")


def main():
    tmp = tempfile.mkdtemp(prefix="saveremap_")
    try:
        test_offsets()
        test_plan()
        test_merge()
        test_numbers()
        test_items()
        test_mastery_users()
        test_chapters_and_kills()
        test_start(os.path.join(tmp, "s"))
        test_import(os.path.join(tmp, "i"))
        test_record_place(os.path.join(tmp, "p"))
        test_real_save(tmp)
        test_former_numbers(os.path.join(tmp, "f"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
