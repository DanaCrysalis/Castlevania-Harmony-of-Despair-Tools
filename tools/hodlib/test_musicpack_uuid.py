"""Tests of the music pack's UUID (UUID design piece B4): minted at New, kept by save / export / install, an old
.hodmusic migrated (v5 of its id, legacy), an old draft given one, damaged ones refused.

  .venv/Scripts/python.exe -I tools/hodlib/test_musicpack_uuid.py
Uses examples/CVHD Blue Custom Music Pack 1 V2.zip (as test_musicpacks.py). Writes only to a temp folder.
"""
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import chapterpack, identity, music, musicpack  # noqa: E402

EXAMPLE = os.path.join(ROOT, "examples", "CVHD Blue Custom Music Pack 1 V2.zip")
ok = fails = 0


def check(cond, what):
    global ok, fails
    ok, fails = (ok + 1, fails) if cond else (ok, fails + 1)
    if not cond:
        print("FAIL:", what)


def raises(fn, text, what):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        check(text in str(e), "%s (said: %s)" % (what, e))
        return
    check(False, what + " (nothing raised)")


def rewrite(path, fn):
    """The .hodmusic at path with its manifest changed by fn(manifest dict)."""
    with zipfile.ZipFile(path) as z:
        body = {n: z.read(n) for n in z.namelist()}
    m = json.loads(body["manifest.json"])
    fn(m)
    body["manifest.json"] = json.dumps(m).encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, b in body.items():
            z.writestr(n, b)
    return buf.getvalue()


def main():
    if not os.path.exists(EXAMPLE):
        print("skipped: %s is missing" % EXAMPLE)
        return
    tmp = tempfile.mkdtemp(prefix="musicuuid_")
    old = (music.ROOT, musicpack.DRAFTS, musicpack.EXPORTS, identity.LEGACY_NAMES)
    try:
        music.ROOT = os.path.join(tmp, "music")
        musicpack.DRAFTS = os.path.join(tmp, "drafts")
        musicpack.EXPORTS = os.path.join(musicpack.DRAFTS, "exports")
        # a new draft has one; saving, exporting and installing keep it
        d = musicpack.convert(open(EXAMPLE, "rb").read(), "CVHD Blue Custom Music Pack 1 V2.zip")
        check(identity.is_uuid(d["uuid"]), "a converted draft has a uuid")
        u = d["uuid"]
        d2 = musicpack.save_draft(d["id"], dict(d, uuid=identity.mint(), title="Renamed"))
        check(d2["uuid"] == u and d2["title"] == "Renamed", "a rename and a foreign uuid from the page change nothing")
        path, man = musicpack.export(d["id"])
        check(man["uuid"] == u, "export writes the draft's uuid")
        man2, _, _ = musicpack.read_hodmusic(path)
        check(man2["uuid"] == u, "read_hodmusic gives it back")
        path_b, man_b = musicpack.export(d["id"])
        check(path_b == path and man_b["uuid"] == u, "export again: the same file, the same uuid")
        content, headers, hdr = os.path.join(tmp, "c"), os.path.join(tmp, "h"), os.path.join(tmp, "t.header")
        open(hdr, "wb").write(b"\0" * chapterpack.HEADER_SIZE)
        inst = musicpack.install(path, content, headers, 46, hdr)
        check(inst["uuid"] == u and musicpack.installed(content)[46]["uuid"] == u, "install keeps it in mod.json")
        check(musicpack.installed_tracks(content)[0]["pack_uuid"] == u, "installed tracks name the pack by uuid")
        musicpack.uninstall(content, headers, 46)
        # a draft made before UUIDs: one is written at first sight (v5 of its id: the same on every PC)
        raw = os.path.join(musicpack.DRAFTS, d["id"], "pack.json")
        meta = json.load(open(raw, encoding="utf-8"))
        del meta["uuid"]
        json.dump(meta, open(raw, "w", encoding="utf-8"))
        d3 = musicpack.load_draft(d["id"])
        check(d3["uuid"] == identity.migrate_hodmusic(d["id"]), "an old draft gets v5(hodmusic/<id>)")
        check(json.load(open(raw, encoding="utf-8"))["uuid"] == d3["uuid"], "...written into pack.json")
        # an old .hodmusic: migrated at read (legacy), refused once legacy support ends
        oldpack = rewrite(path, lambda m: (m.pop("uuid"), m.update(id="0123456789ab")))
        mo, _, _ = musicpack.read_hodmusic(oldpack)
        check(mo["uuid"] == identity.migrate_hodmusic("0123456789ab"), "an old .hodmusic gets v5 of its id")
        open(os.path.join(tmp, "old.hodmusic"), "wb").write(oldpack)
        inst = musicpack.install(os.path.join(tmp, "old.hodmusic"), content, headers, 45, hdr)
        check(inst["uuid"] == mo["uuid"], "the migrated uuid is written into the installed copy")
        musicpack.uninstall(content, headers, 45)
        identity.LEGACY_NAMES = False
        raises(lambda: musicpack.read_hodmusic(oldpack), "no uuid", "without legacy support an old pack is refused")
        check(musicpack.read_hodmusic(path)[0]["uuid"] == u, "a pack with a uuid still reads")
        d4 = musicpack.load_draft(d["id"])
        check(d4["uuid"] == d3["uuid"], "a draft with one is untouched")
        meta = json.load(open(raw, encoding="utf-8"))
        del meta["uuid"]
        json.dump(meta, open(raw, "w", encoding="utf-8"))
        check(identity.is_uuid(musicpack.load_draft(d["id"])["uuid"]), "an old draft without legacy support gets a random one")
        identity.LEGACY_NAMES = True
        # damaged
        raises(lambda: musicpack.read_hodmusic(rewrite(path, lambda m: m.update(uuid="nope"))), "uuid", "a damaged uuid is refused")
        bad = musicpack.read_hodmusic(rewrite(path, lambda m: m.update(forked_from={"name": "x"})))[0]
        check("forked_from" not in bad, "a damaged forked_from is dropped")
        keep = musicpack.read_hodmusic(rewrite(path, lambda m: m.update(forked_from=identity.ref(identity.mint(), "Old"))))[0]
        check(keep["forked_from"]["name"] == "Old", "a good forked_from stays")
        # the command-line conversion mints one
        out = os.path.join(tmp, "cli.hodmusic")
        mc = musicpack.convert_file(EXAMPLE, out)
        check(identity.is_uuid(mc["uuid"]) and mc["uuid"] != u, "convert_file mints a new uuid")
    finally:
        music.ROOT, musicpack.DRAFTS, musicpack.EXPORTS, identity.LEGACY_NAMES = old
        shutil.rmtree(tmp, ignore_errors=True)
    print("music pack uuid: %d passed, %d failed" % (ok, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
