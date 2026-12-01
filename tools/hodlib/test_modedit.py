"""Offline test: the HoD Mods tab's editing side (hodlib/modedit.py): drafts of a mod, starters, put / delete / rename (files
and folders), the header fields, the check with the Mod Loader's own reader, and Save as (refusals, backups, the tools'
own folders never written). The mod a draft came from never changes. No game, no server.

  .venv/Scripts/python.exe -I tools/hodlib/test_modedit.py
"""
import base64
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import urllib.parse
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from hodlib import hodmod, modedit, modview  # noqa: E402

ok = fails = 0


def check(cond, what):
    global ok, fails
    if cond:
        ok += 1
    else:
        fails += 1
        print("FAIL:", what)


def refused(fn, what, word=""):
    try:
        fn()
        check(False, what)
    except modview.ViewError as e:
        check(word in str(e), "%s (message: %s)" % (what, e))


class Fake:
    def __init__(self):
        self.code, self.headers, self.wfile = None, {}, io.BytesIO()

    def send_response(self, c):
        self.code = c

    def send_header(self, k, v):
        self.headers[k] = v

    def end_headers(self):
        pass

    def send_error(self, c):
        self.code = c

    def json(self):
        return json.loads(self.wfile.getvalue())


def open_manifest(path):
    with zipfile.ZipFile(path) as z:
        return z.read("hodmod.json").decode("utf-8")


def post(op, **req):
    h = Fake()
    handled = modview.handle_post(h, urllib.parse.urlparse("/api/modview/edit/" + op), json.dumps(req).encode())
    return handled, h


def main():
    tmp = tempfile.mkdtemp(prefix="modedit_test_")
    try:
        modview.MODS_DIR = os.path.join(tmp, "tools", "modloader", "mods")
        modview.USER_DIR = os.path.join(tmp, "tools", "modloader", "loader_data", "hodmods")
        modedit.DEFAULT_DIR = os.path.join(tmp, "work", "my_hodmods")
        os.makedirs(modview.MODS_DIR)
        os.makedirs(modview.USER_DIR)

        # a starter: valid at once, and it is a real .hodmod
        n = modedit.new_draft("lua")
        did = n["src"][2:]
        r = modedit.check(did)
        check(r["ok"] and r["id"] == "my-mod", "the Lua starter passes the Mod Loader's reader %r" % r)
        check(any("author" in w.lower() for w in r["warnings"]), "a warning for the missing author")
        check(modview.mod_info(n["src"])["meta"]["title"] == "My mod", "a draft is viewable like any mod (d: source)")
        check(modview.file_view(n["src"], "files/behaviour/main.lua")["lang"] == "lua", "its script opens as Lua")
        for t in modedit.TEMPLATES:
            check(modedit.check(modedit.new_draft(t)["src"][2:])["ok"], "starter %s is valid" % t)
        refused(lambda: modedit.new_draft("nope"), "an unknown starter is refused")

        # the header fields
        modedit.set_meta(did, {"title": "Hover Boots", "mod_id": "hover-boots", "version": 2, "author": "Me", "summary": "Float."})
        m = json.loads(modedit._draft(did).files["hodmod.json"])
        check(m["title"] == "Hover Boots" and m["id"] == "hover-boots" and m["version"] == 2 and m["uuid"], "header fields written, uuid kept")
        modedit.set_meta(did, {"mod_id": "Bad Id!"})
        r = modedit.check(did)
        check(not r["ok"] and "id" in r["error"], "a bad id: the reader's own message %r" % r["error"])
        refused(lambda: modedit.save(did, "bad.hodmod"), "a mod the loader would refuse is not saved", "Not saved")
        check(not os.path.exists(os.path.join(modedit.DEFAULT_DIR, "bad.hodmod")), "nothing written for it")
        modedit.set_meta(did, {"mod_id": "hover-boots"})
        refused(lambda: modedit.set_meta(did, {"version": "x"}), "a version that is not a number is refused")

        # files: put, text, binary, folders
        modedit.put(did, "files/behaviour/main.lua", b"-- changed\n")
        check(modview.file_view("d:" + did, "files/behaviour/main.lua")["text"] == "-- changed\n", "an edited script reads back")
        modedit.put(did, "files/pics/a b.png", base64.b64decode("iVBORw0KGgo="))
        check(any(f["name"] == "files/pics/a b.png" for f in modview.mod_info("d:" + did)["files"]), "an added picture is listed")
        for bad in ("../x", "/x", "a//b", "a/./b", "C:/x", "x\\y", "", "a/", "n" * 300, "tab\tname"):
            refused(lambda: modedit.put(did, bad, b"x"), "bad name %r refused" % bad[:20])
        refused(lambda: modedit.put(did, "files/pics/a b.png/inner", b"x"), "a file can't be a folder", "is a file")
        refused(lambda: modedit.put(did, "files/pics", b"x"), "a folder can't be a file", "is a folder")
        refused(lambda: modedit.put(did, "hodmod.json", b"{broken"), "hodmod.json must stay JSON", "JSON")
        refused(lambda: modedit.delete(did, "hodmod.json"), "hodmod.json can't be removed", "hodmod.json")

        # rename and remove
        modedit.rename(did, "files/pics", "files/art")
        names = {f["name"] for f in modview.mod_info("d:" + did)["files"]}
        check("files/art/a b.png" in names and "files/pics/a b.png" not in names, "a folder renamed with its files")
        modedit.rename(did, "files/behaviour/settings.json", "files/behaviour/s.json")
        refused(lambda: modedit.rename(did, "files/art", "files/behaviour/s.json/x"), "can't move under a file", "in the way")
        refused(lambda: modedit.rename(did, "files/art", "files/art/deeper"), "can't move into itself")
        refused(lambda: modedit.rename(did, "hodmod.json", "x.json"), "hodmod.json can't be renamed")
        refused(lambda: modedit.rename(did, "files/art/a b.png", "files/behaviour/s.json"), "can't land on a file", "there already")
        check(modedit.check(did)["ok"] is False, "the renamed settings file is missing for the manifest: the check says so")
        modedit.rename(did, "files/behaviour/s.json", "files/behaviour/settings.json")
        check(modedit.check(did)["ok"], "and passes again once it is back")
        check(modedit.delete(did, "files/art")["removed"] == 1 and "files/art/a b.png" not in modedit._draft(did).files, "a folder removed")
        refused(lambda: modedit.delete(did, "files/art"), "removing what is not there is refused")

        # Save as
        res = modedit.save(did, "")   # (no name: <id>.hodmod in the default folder)
        want = os.path.join(modedit.DEFAULT_DIR, "hover-boots.hodmod")
        check(res["path"] == want and os.path.isfile(want) and not res["backup"], "saved in the default folder as <id>.hodmod")
        p = hodmod.Patch(want)
        check(p.id == "hover-boots", "the saved file loads in the Mod Loader's reader")
        check(not modedit._draft(did).dirty and modedit._draft(did).saved == want, "the draft is marked saved")
        first = open(want, "rb").read()
        modedit.put(did, "files/behaviour/main.lua", b"-- v2\n")
        res = modedit.save(did, want)
        check(res["backup"] and open(res["backup"], "rb").read() == first and open(want, "rb").read() != first, "replacing a file keeps a backup of the old one")
        sub = os.path.join(tmp, "elsewhere", "deep")
        res = modedit.save(did, os.path.join(sub, "x"))
        check(res["path"].endswith("x.hodmod") and os.path.isfile(res["path"]), "a path without the extension gets it; folders made")
        res = modedit.save(did, sub)
        check(res["path"] == os.path.join(sub, "hover-boots.hodmod"), "a folder gets <id>.hodmod")
        for folder in (modview.MODS_DIR, modview.USER_DIR, os.path.dirname(modview.USER_DIR), os.path.join(modview.MODS_DIR, "x")):
            refused(lambda: modedit.save(did, os.path.join(folder, "evil.hodmod")), "never into %s" % os.path.basename(folder), "never written")
        check(os.listdir(modview.MODS_DIR) == [] and os.listdir(modview.USER_DIR) == [], "the tools' folders stay empty")

        # a draft of an existing mod; the mod itself never changes
        orig = os.path.join(modview.MODS_DIR, "orig.hodmod")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("hodmod.json", modedit._draft(did).files["hodmod.json"])
            z.writestr("files/behaviour/main.lua", "-- orig\n")
            z.writestr("files/behaviour/settings.json", "{}")
        with open(orig, "wb") as f:
            f.write(buf.getvalue())
        digest = hashlib.sha256(buf.getvalue()).hexdigest()
        o = modedit.open_draft("b:orig.hodmod")
        d2 = o["src"][2:]
        modedit.put(d2, "files/behaviour/main.lua", b"-- mine\n")
        modedit.set_meta(d2, {"title": "Edited"})
        refused(lambda: modedit.save(d2, orig), "a built-in mod is not overwritten in place", "never written")
        res = modedit.save(d2, os.path.join(tmp, "mine.hodmod"))
        check(os.path.isfile(res["path"]), "Save as works for a copy of a built-in mod")
        check(hashlib.sha256(open(orig, "rb").read()).hexdigest() == digest, "the original mod is byte for byte unchanged")
        check(modview.file_view("b:orig.hodmod", "files/behaviour/main.lua")["text"] == "-- orig\n", "viewing the original still shows the original")

        # a user's own file opened by path: saving over it is allowed, with a backup
        own = os.path.join(tmp, "own.hodmod")
        shutil.copy(res["path"], own)
        d3 = modedit.open_draft("p:" + own)["src"][2:]
        modedit.put(d3, "files/behaviour/main.lua", b"-- again\n")
        r3 = modedit.save(d3, own)
        check(r3["backup"] and os.path.isfile(r3["backup"]), "own file replaced with a backup")

        # a copy under another id (a fork): its own mod uuid and item uuids; the same id: the same uuids
        it_uuid = "6d1f0c52-8a3e-4b7d-9c21-5e4f3a2b1c0d"
        m = json.loads(open_manifest(res["path"]))
        m["item_slots"] = [{"uuid": it_uuid, "id": "boots", "kind": "glyph", "tested_index": 8}]
        items_mod = os.path.join(tmp, "items.hodmod")
        with zipfile.ZipFile(items_mod, "w") as z:
            z.writestr("hodmod.json", json.dumps(m))
            z.writestr("files/behaviour/main.lua", "-- names %s" % it_uuid)
            z.writestr("files/behaviour/settings.json", "{}")
        d5 = modedit.open_draft("p:" + items_mod)["src"][2:]
        same = modedit._draft(d5)
        modedit.set_meta(d5, {"title": "Same mod, new version"})
        modedit._fork_items(same)
        check(json.loads(same.files["hodmod.json"])["uuid"] == m["uuid"] and it_uuid.encode() in same.files["hodmod.json"],
              "Save as of the same mod (same id and uuid) keeps its uuids")
        modedit.set_meta(d5, {"mod_id": "hover-boots-fork"})
        modedit._fork_items(same)
        m5 = json.loads(same.files["hodmod.json"])
        check(m5["uuid"] != m["uuid"] and m5["item_slots"][0]["uuid"] != it_uuid and
              it_uuid.encode() not in same.files["files/behaviour/main.lua"] and
              m5["item_slots"][0]["uuid"].encode() in same.files["files/behaviour/main.lua"],
              "Save as of a copy under another id: a new mod uuid and new item uuids, in every text file")
        again = dict(same.files)
        modedit._fork_items(same)
        check(same.files == again, "a second Save as of the copy keeps the copy's uuids")

        # through the handler
        h, fk = post("new", template="lua")
        check(h and fk.code == 200 and fk.json()["src"].startswith("d:"), "new over HTTP")
        did4 = fk.json()["src"][2:]
        h, fk = post("put", id=did4, name="files/x.txt", text="hello")
        check(fk.json()["size"] == 5, "put over HTTP")
        h, fk = post("put", id=did4, name="files/y.bin", data=base64.b64encode(b"\0\1\2").decode())
        check(fk.json()["size"] == 3, "put binary over HTTP")
        h, fk = post("put", id="nope", name="a", text="x")
        check(fk.code == 400 and "gone" in fk.json()["error"], "a missing draft is a clear 400")
        h, fk = post("check", id=did4)
        check(fk.json()["ok"], "check over HTTP")
        h, fk = post("save", id=did4, path=os.path.join(modview.MODS_DIR, "z.hodmod"))
        check(fk.code == 400 and "never written" in fk.json()["error"], "save into the built-in folder refused over HTTP")
        h, fk = post("discard", id=did4)
        h, fk = post("check", id=did4)
        check(fk.code == 400, "a discarded draft is gone")
        h, fk = post("frob")
        check(h and fk.code == 404, "unknown op is a 404")
        g = Fake()
        check(modview.handle_get(g, urllib.parse.urlparse("/api/modview/templates"), {}) and len(g.json()["templates"]) == 2, "templates listed")
        for i in range(modedit.MAX_DRAFTS + 3):
            modedit.new_draft("lua")
        check(len(modedit._DRAFTS) <= modedit.MAX_DRAFTS, "drafts kept in memory are capped")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d passed, %d failed" % (ok, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
