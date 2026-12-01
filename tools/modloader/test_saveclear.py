"""Offline test of Clear Save Data Options (hodlib/saveclear.py, modloader.clear_options / clear_selected) on a
synthetic save in a temporary loader data folder and content root (never the real ones): every group, the backups,
the refusals (game running, store.lock held, a key not offered), id 16 and official items never touched, and the old
/api/saves/clear function still working.

  .venv/Scripts/python.exe -I tools/modloader/test_saveclear.py
"""
import json
import os
import shutil
import struct
import sys
import tempfile
import types
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import charsave, customenemies, identity, itemslots, modstores, saveclear, saveremap as sr  # noqa: E402
from modloader import modloader as ml  # noqa: E402

FAILS = []
XUID = "B13EBABEBABEBABE"
LEVEL = "22222222-2222-4222-8222-222222222222"        # a custom chapter (installed at 12)
OLDLEVEL = "33333333-3333-4333-8333-333333333333"     # a chapter no longer installed (the save has it at 20)
REFECTIO = "11111111-1111-4111-8111-111111111111"     # a mod item (glyph 8), owner unknown
CHAR = "44444444-4444-4444-8444-444444444444"         # a character seated at 13
PARKED = "55555555-5555-4555-8555-555555555555"       # a character with rows kept in its mod's folder
CHARMOD = "66666666-6666-4666-8666-666666666666"      # its mod
STOREMOD = "77777777-7777-4777-8777-777777777777"     # a mod with a store
NATHAN_CARD = next(u for u, v in itemslots.FIXED.items() if v[2] == 90)
GLYPH = itemslots.KINDS["glyph"].base
SOUL = itemslots.KINDS["soul"].base


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def u32(d, o):
    return struct.unpack_from(">I", d, o)[0]


def i32(d, o):
    return struct.unpack_from(">i", d, o)[0]


def make_save():
    d = bytearray(sr.SAVE_SIZE)
    for n in range(1, 33):
        for h in (0, 1):
            struct.pack_into(">i", d, sr.HIGH_SCORE + 8 * (n - 1) + 4 * h, -1)
            struct.pack_into(">i", d, sr.BEST_TIME + 8 * (n - 1) + 4 * h, 600000)
    for n, score in ((1, 5000), (12, 1234), (20, 777)):   # official 1, custom 12, old custom 20
        struct.pack_into(">i", d, sr.HIGH_SCORE + 8 * (n - 1), score)
        struct.pack_into(">i", d, sr.BEST_TIME + 8 * (n - 1) + 4, 12345)
        d[sr.CLEARED + 2 * (n - 1)] = 1
    struct.pack_into(">I", d, sr.MUSIC + 12 * 11 + 4, 0xDEADBEEF)   # chapter 12, boss slot
    d[sr.MUSIC_SET + 3 * 11 + 1] = 1
    struct.pack_into(">I", d, sr.MUSIC + 12 * 2, 0xCAFEF00D)        # chapter 3 (official): stage slot
    d[sr.MUSIC_SET + 3 * 2] = 1
    d[sr.INVENTORY + GLYPH + 8] = 0x13             # Refectio owned
    d[sr.INVENTORY + GLYPH + 2] = 0x13             # an official glyph: never touched
    d[sr.INVENTORY + SOUL + 90] = 0x23             # a Nathan card, 2 copies
    struct.pack_into(">I", d, sr.EQUIP + 60 * 5 + 4 * 3, GLYPH + 8)   # Shanoa (6) has Refectio equipped
    struct.pack_into(">I", d, sr.MASTERY + 200 * 5 + 4 * 8, 500)       # and its mastery
    struct.pack_into(">I", d, sr.MASTERY + 200 * 5 + 4 * 2, 900)       # an official glyph's mastery
    for cid in (12, 13, 16):                                           # Nathan at 12, CHAR at 13, Axe Armor at 16
        charsave.write_rows(d, cid, bytes([cid]) * charsave.ROW_SIZE)
    d[charsave.SELECTED] = 13
    struct.pack_into(">I", d, sr.KILLS + 4 * 96, 42)    # a custom enemy of LEVEL
    struct.pack_into(">I", d, sr.KILLS + 4 * 10, 9)     # a base-game enemy: never touched
    struct.pack_into(">I", d, 0x2474, 123456)           # gold: never touched
    return d


def main():
    tmp = tempfile.mkdtemp(prefix="saveclear_")
    real = {k: getattr(ml, k) for k in ("DATA", "HODMODS", "config", "game_running", "packages")}
    real_running = modstores.game_running
    modstores.game_running = lambda running=None: False
    try:
        data = os.path.join(tmp, "loader_data")
        root = os.path.join(tmp, "content")
        save = os.path.join(root, XUID, ml.TITLE_ID, "00000001", "dchd_savedata", "savedata.dat")
        os.makedirs(os.path.dirname(save))
        os.makedirs(data)
        d = make_save()
        with open(save, "wb") as f:
            f.write(d)
        slots = os.path.join(data, itemslots.REGISTRY_FILE)
        itemslots.save_registry(slots, {"glyph": {REFECTIO: 8}})
        lvl = os.path.join(tmp, "pkg5")
        os.makedirs(os.path.join(lvl, *customenemies.RECIPE.split("/")[:-1]), exist_ok=True)
        with open(os.path.join(lvl, *customenemies.RECIPE.split("/")), "w") as f:
            json.dump({"installed": {"enemies": [{"id": "bat", "index": 96}]}}, f)
        enemy = identity._v5(LEVEL, ["enemy", "bat"], "custom enemy")
        pk = [{"kind": "mod", "package": 5, "title": "My Level", "name": "pkg5", "folder": lvl,
               "stages": [{"chapter": 12}], "mod": {"uuid": LEVEL, "installed_chapter": 12}}]
        cfg = {"exe": os.path.join(tmp, "game", "harmonyrecomp.exe"), "content_root": root}
        ml.DATA = data
        ml.HODMODS = types.SimpleNamespace(slots_path=slots, list=lambda c: [
            {"uuid": STOREMOD, "title": "Store Mod"}, {"uuid": CHARMOD, "title": "Char Mod"}])
        ml.config = lambda: cfg
        ml.game_running = lambda: False
        ml.packages = lambda c: pk
        # The save's record: LEVEL at 12, OLDLEVEL at 20, CHAR at 13, the enemy at 96.
        nums = sr.current_numbers({"glyph": {REFECTIO: 8}}, {"chapter": {LEVEL: 12, OLDLEVEL: 20},
                                                             "enemy_record": {enemy: 96}})
        nums["character"] = {CHAR: 13}
        snap = sr.snapshot_path(data, XUID, save)
        sr.write_snapshot(snap, nums, sr.sha256(d))
        # Stores: STOREMOD's store; CHARMOD's folder holds PARKED's rows only.
        sd = modstores.store_dir(root, STOREMOD, XUID)
        os.makedirs(sd)
        with open(os.path.join(sd, "store.json"), "wb") as f:
            f.write(modstores.encode({"level": 3}, "Store Mod", 1, 1))
        rows_p = charsave.rows_path(root, CHARMOD, XUID)
        charsave.write_file(rows_p, {PARKED: {"rows": bytes([7]) * charsave.ROW_SIZE, "items": None, "seat": 14,
                                              "name": "Parked One", "written": "x"}})

        r = ml.clear_options(save)
        g = {x["id"]: x for x in r["groups"]}
        keys = {x["id"]: [it["key"] for it in x["items"]] for x in r["groups"]}
        check(r["from_record"] and set(g) == {"chapter", "music", "seat", "items", "kills", "store", "official"},
              "all groups, read from the save's record: %s" % sorted(g))
        ch = {it["key"]: it for it in g["chapter"]["items"]}
        check("chapter:12" in ch and "My Level" in ch["chapter:12"]["label"] and "score 1234" in ch["chapter:12"]["detail"],
              "custom chapter 12 by its title, with its records: %s" % ch.get("chapter:12"))
        check("chapter:20" in ch and not ch["chapter:20"]["empty"], "a chapter no longer installed is still offered")
        check(all(int(k.split(":")[1]) > 11 for k in keys["chapter"]), "custom group: only numbers 12-32")
        check("chapter:32" in ch and ch["chapter:32"]["empty"], "the editor's Play chapter listed (nothing saved)")
        check(keys["music"] == ["music:12"], "music: the custom chapters with remembered music: %s" % keys["music"])
        check(keys["official"] == ["official:1", "official:3", "music:3"] and g["official"].get("base_game"),
              "base-game chapters apart, flagged: %s" % keys["official"])
        check(keys["seat"] == ["seat:12", "seat:13", "rows:%s:%s" % (modstores.uuid32(CHARMOD), PARKED)],
              "characters: seats 12 and 13 and the parked rows, never 16: %s" % keys["seat"])
        check("16" in g["seat"]["about"] and "Axe Armor" in g["seat"]["about"], "the group says why 16 isn't there")
        check(keys["items"] == ["items:%s" % itemslots.FIXED[NATHAN_CARD][0], "items:unknown"],
              "items: Nathan's card under his mod, Refectio unknown: %s" % keys["items"])
        check(keys["kills"] == ["kills:%s" % LEVEL] and "42 kills" in g["kills"]["items"][0]["detail"],
              "kills: the level's own enemy: %s" % g["kills"]["items"])
        check(sorted(keys["store"]) == sorted(["store:%s:%s" % (modstores.uuid32(STOREMOD), XUID),
                                               "store:%s:%s" % (modstores.uuid32(CHARMOD), XUID)]),
              "stores: %s" % keys["store"])

        # Refusals: a game running, store.lock held, a key not offered.
        ml.game_running = lambda: True
        try:
            ml.clear_selected(save, ["chapter:12"])
            check(False, "a game running: refused")
        except ml.chapterpack.PackError as e:
            check("close the game" in str(e), "a game running: refused")
        ml.game_running = lambda: False
        with modstores.StoreLock(root):
            try:
                ml.clear_selected(save, ["chapter:12"])
                check(False, "store.lock held: refused")
            except ml.chapterpack.PackError as e:
                check("nothing was cleared" in str(e), "store.lock held: refused (%s)" % e)
        for bad in (["seat:16"], ["official:2"], ["chapter:abc"]):
            try:
                ml.clear_selected(save, bad)
                check(False, "%s refused" % bad)
            except ml.chapterpack.PackError as e:
                check("not offered" in str(e), "%s refused" % bad)
        with open(save, "rb") as f:
            check(f.read() == bytes(d), "and the save untouched")
        check(not os.path.exists(os.path.join(data, "save_backups")), "no backup made for a refused clear")

        # Custom chapter 12 (cleared marks kept), music of chapter 3.
        res = ml.clear_selected(save, ["chapter:12", "music:3"], {"chapter": False})
        with open(save, "rb") as f:
            o = f.read()
        check(i32(o, sr.HIGH_SCORE + 88) == -1 and i32(o, sr.BEST_TIME + 88 + 4) == 600000 and o[sr.CLEARED + 22] == 1,
              "chapter 12: records reset, cleared mark kept")
        check(u32(o, sr.MUSIC + 12 * 11 + 4) == 0 and o[sr.MUSIC_SET + 34] == 0, "chapter 12: its music reset too")
        check(u32(o, sr.MUSIC + 24) == 0 and o[sr.MUSIC_SET + 6] == 0 and i32(o, sr.HIGH_SCORE) == 5000,
              "chapter 3: music only; chapter 1 untouched")
        check(i32(o, sr.HIGH_SCORE + 8 * 19) == 777, "chapter 20 untouched")
        check(os.path.isfile(res["backup"]) and open(res["backup"], "rb").read() == bytes(d) and not res["mods_backup"],
              "one save backup (the save before), no mod files backup")
        check(len(res["lines"]) == 2, "two lines: %s" % res["lines"])
        # Chapter 20 with uncleared.
        ml.clear_selected(save, ["chapter:20"], {"chapter": True})
        with open(save, "rb") as f:
            o = f.read()
        check(i32(o, sr.HIGH_SCORE + 8 * 19) == -1 and o[sr.CLEARED + 38] == 0, "chapter 20: records and cleared mark")
        # Characters: seat 13 and the parked rows.
        res = ml.clear_selected(save, ["seat:13", "rows:%s:%s" % (modstores.uuid32(CHARMOD), PARKED)])
        with open(save, "rb") as f:
            o = f.read()
        check(not any(charsave.read_rows(o, 13)), "id 13's rows zeroed")
        check(charsave.read_rows(o, 12) == bytes([12]) * 290 and charsave.read_rows(o, 16) == bytes([16]) * 290,
              "ids 12 and 16 untouched")
        check(o[charsave.SELECTED] == 13, "the selected character stays")
        check(not os.path.exists(rows_p), "the parked rows file deleted (it had one entry)")
        check(res["mods_backup"] and "MOD SAVE" not in res["mods_backup"] and any(
            n.endswith(charsave.ROWS_FILE) for n in zipfile.ZipFile(res["mods_backup"]).namelist()),
            "the rows file is in the mod files backup")
        # Items: Refectio (unknown owner), Nathan's card.
        nathan = itemslots.FIXED[NATHAN_CARD][0]
        ml.clear_selected(save, ["items:unknown", "items:%s" % nathan])
        with open(save, "rb") as f:
            o = f.read()
        check(o[sr.INVENTORY + GLYPH + 8] == 0 and u32(o, sr.EQUIP + 60 * 5 + 12) == 0
              and u32(o, sr.MASTERY + 200 * 5 + 32) == 0, "Refectio: inventory, equipped slot, mastery reset")
        check(o[sr.INVENTORY + SOUL + 90] == 0, "Nathan's card gone")
        check(o[sr.INVENTORY + GLYPH + 2] == 0x13 and u32(o, sr.MASTERY + 200 * 5 + 8) == 900,
              "an official glyph and its mastery untouched")
        # Kills.
        ml.clear_selected(save, ["kills:%s" % LEVEL])
        with open(save, "rb") as f:
            o = f.read()
        check(u32(o, sr.KILLS + 4 * 96) == 0 and u32(o, sr.KILLS + 40) == 9, "custom kills reset, base-game kills kept")
        # Stores.
        res = ml.clear_selected(save, ["store:%s:%s" % (modstores.uuid32(STOREMOD), XUID)])
        check(not os.path.exists(sd) and os.path.isfile(res["mods_backup"]) and not res["backup"],
              "the store folder deleted, zipped first, the save not rewritten")
        # Official chapter 1, then everything else of the save is as it was.
        ml.clear_selected(save, ["official:1"], {"official": True})
        with open(save, "rb") as f:
            o = f.read()
        check(i32(o, sr.HIGH_SCORE) == -1 and o[sr.CLEARED] == 0, "official chapter 1 cleared when ticked")
        check(u32(o, 0x2474) == 123456, "gold untouched")
        r = ml.clear_options(save)
        left = {x["id"]: [it["key"] for it in x["items"] if not it["empty"]] for x in r["groups"]}
        check(left["chapter"] == ["chapter:12"] and left["items"] == [] and left["kills"] == [] and left["seat"] == ["seat:12"] and left["store"] == [],
              "after: only what wasn't ticked is offered: %s" % left)
        # No record: read in this install's numbers, with a note.
        os.remove(snap)
        r = ml.clear_options(save)
        check(not r["from_record"] and any("no number record" in n for n in r["notes"]), "no record: the note")
        # A pending change is resolved by the save's sha (unchanged: the old numbers).
        sr.write_snapshot(snap, {"chapter": {LEVEL: 25}}, "0" * 64,
                          pending={"to": {"chapter": {LEVEL: 26}}, "save_sha256_before": sr.sha256(o)})
        nn, fr = saveclear.save_numbering(save, XUID, data, o, {})
        check(fr and nn == {"chapter": {LEVEL: 25}}, "pending + save unchanged: the old numbering")
        try:
            ml.clear_selected(save, ["seat:12"])
            check(False, "a pending number change: clear refused")
        except ml.chapterpack.PackError as e:
            check("interrupted" in str(e), "a pending number change: clear refused")
        # The old route's function still works.
        bk = ml.clear_chapters(save, [3], cleared=False)
        check(os.path.isfile(bk), "the old clear_chapters still works")
        # An unknown save is refused.
        try:
            ml.clear_options(os.path.join(tmp, "x.dat"))
            check(False, "an unknown save refused")
        except ml.chapterpack.PackError as e:
            check("unknown save" in str(e), "an unknown save refused")
    finally:
        for k, v in real.items():
            setattr(ml, k, v)
        modstores.game_running = real_running
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
