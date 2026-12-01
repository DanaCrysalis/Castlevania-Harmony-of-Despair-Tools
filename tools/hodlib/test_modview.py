"""Offline test: the HoD Mods tab's server side (hodlib/modview.py): a read-only look inside a .hodmod. A made-up mod
(manifest, Lua, a picture, a DDS, a WAV, an OPD-like blob, a binary, a deep folder) is listed, opened, viewed file by
file, paged as hex, uploaded and fetched through a fake request handler; bad names and the caps are refused and the mod's
bytes never change. No game, no server.

  .venv/Scripts/python.exe -I tools/hodlib/test_modview.py
"""
import base64
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import urllib.parse
import wave
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import numpy as np  # noqa: E402
from hodlib import dds, modview  # noqa: E402

ok = fails = 0


def check(cond, what):
    global ok, fails
    if cond:
        ok += 1
    else:
        fails += 1
        print("FAIL:", what)


class Fake:
    """A request handler that records what was sent."""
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


def get(path, **q):
    h = Fake()
    handled = modview.handle_get(h, urllib.parse.urlparse(path), {k: [v] for k, v in q.items()})
    return handled, h


def make_mod():
    buf = io.BytesIO()
    wav = io.BytesIO()
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\0\0" * 800)
    rgba = np.zeros((4, 8, 4), np.uint8)
    rgba[..., 0], rgba[..., 3] = 200, 255
    manifest = {"format": "hodmod", "format_version": 1, "id": "test-mod", "version": 3, "title": "Test mod",
                "summary": "Looks inside.", "author": "Me", "online": "safe", "needs": ["file-overlay", "behaviour"],
                "overlays": [{"id": "o", "target": "data/x.dat", "file": "files/x.dat"}],
                "features": [{"id": "feat"}], "packages": [{"id": "pk"}]}
    opd = bytearray(0x60)
    opd[0x18:0x1A] = struct.pack(">H", 5)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", json.dumps(manifest))
        z.writestr("scripts/main.lua", "-- hi\nlocal x = 5\nreturn x\n")
        z.writestr("files/a/b/c/deep.txt", "key: value\n")
        z.writestr("files/pic.png", modview._png(rgba))
        z.writestr("files/tex.dds", dds.encode_argb(rgba))
        z.writestr("files/beep.wav", wav.getvalue())
        z.writestr("files/x.dat", bytes(range(256)) * 40)
        z.writestr("files/spr.opd", bytes(opd))
        z.writestr("big.txt", "a" * (modview.MAX_TEXT + 100))
        z.writestr("weird.xwb", b"\0\1\2\3" * 10)
    return buf.getvalue()


def refused(fn, what):
    try:
        fn()
        check(False, what)
    except modview.ViewError:
        check(True, what)


def ext_tests(tmp):
    """A mod's files outside the .hodmod (fake loader data and game folders): listed by group, read through x:, escapes refused."""
    loader = os.path.join(tmp, "ext_loader")
    user = os.path.join(loader, "hodmods")
    os.makedirs(user)
    uid = "11111111-2222-3333-4444-555555555555"
    with zipfile.ZipFile(os.path.join(user, "fakemod.hodmod"), "w") as z:
        z.writestr("hodmod.json", json.dumps({"format": "hodmod", "id": "fakemod", "uuid": uid, "title": "Fake", "version": 1,
                                              "features": [{"id": "fakefeat"}, {"id": "behaviour"}]}))

    def put(rel, data=b"x"):
        p = os.path.join(loader, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    put("hodmods/fakemod-RESOURCES-0123456789ab/raw/a/b.bin", b"\x00\x01\x02" * 10)
    put("hodmods/fakemod-RESOURCES-0123456789ab/out/p.png", b"\x89PNG")
    put("hodmods/fakemod-RESOURCES-0123456789ab.partial-sotn/raw/leftover.bin")
    put("hodmods/other-RESOURCES-0123456789ab/raw/o.bin")
    put("features/fakefeat/fakefeat.txt", b"a = 1\nb = 2\n")
    put("features/behaviour/fakemod/behaviour.txt", b"x")
    put("features/behaviour/other/behaviour.txt", b"y")
    put("features/notmine/n.txt")
    content = os.path.join(tmp, "ext_game", "user")
    pk = os.path.join(content, "0000000000000000", "58410A7A", "00000002")
    os.makedirs(os.path.join(pk, "HoDGameMod_70", "data"))
    with open(os.path.join(pk, "HoDGameMod_70", "mod.json"), "w") as f:
        json.dump({"hodmod": "fakemod", "package_id": "pk"}, f)
    with open(os.path.join(pk, "HoDGameMod_70", "data", "t.txt"), "w") as f:
        f.write("t")
    os.makedirs(os.path.join(pk, "HoDGameMod_71"))
    with open(os.path.join(pk, "HoDGameMod_71", "mod.json"), "w") as f:
        json.dump({"hodmod": "other", "package_id": "pk"}, f)
    with open(os.path.join(loader, "config.json"), "w") as f:
        json.dump({"exe": os.path.join(tmp, "ext_game", "harmonyrecomp.exe"), "content_root": content}, f)
    old = (modview.USER_DIR, modview.MODS_DIR, dict(modview._EXT_CACHE))
    modview.USER_DIR, modview.MODS_DIR = user, os.path.join(tmp, "no_builtin")
    modview._EXT_CACHE.clear()
    put("features/behaviour/x.keep")
    try:
        for key in (uid, "{%s}" % uid.upper(), "fakemod"):
            d = modview.external(key)
            names = sorted(f["name"] for g in d["groups"] for f in g["files"])
            check(names == ["feat/behaviour/fakemod/behaviour.txt", "feat/fakefeat/fakefeat.txt", "pkg/HoDGameMod_70/data/t.txt",
                            "pkg/HoDGameMod_70/mod.json", "res/fakemod-RESOURCES-0123456789ab/out/p.png",
                            "res/fakemod-RESOURCES-0123456789ab/raw/a/b.bin"], "the listing for %s holds only this mod's files: %s" % (key, names))
        d = modview.external("fakemod")
        check(d["built"] and [g["key"] for g in d["groups"]] == ["res", "feat", "pkg"], "three groups, built")
        check(d["groups"][0]["bytes"] == 34 and d["groups"][2]["label"].startswith("Package installed in the game: "), "sizes and the game copy's name")
        none = modview.external("nobody-here")
        check(not none["built"] and all(not g["files"] for g in none["groups"]), "a mod with nothing built lists nothing")
        # reading through x:
        check(modview.file_view("x:fakemod", "feat/fakefeat/fakefeat.txt")["text"].startswith("a = 1"), "an outside text file is shown")
        check(modview.file_view("x:fakemod", "feat/fakefeat/fakefeat.txt")["editable"] is False, "outside files are never editable")
        check(modview.file_view("x:fakemod", "res/fakemod-RESOURCES-0123456789ab/raw/a/b.bin")["kind"] == "hex", "an outside binary is a hex view")
        check(modview.file_view("x:" + uid, "res/fakemod-RESOURCES-0123456789ab/out/p.png")["kind"] == "image", "by uuid too")
        # escapes
        bad = ["../x", "res/../hodmods/fakemod.hodmod", "res/fakemod-RESOURCES-0123456789ab/../../config.json", "res/other-RESOURCES-0123456789ab/raw/o.bin",
               "res/fakemod-RESOURCES-0123456789ab.partial-sotn/raw/leftover.bin", "feat/notmine/n.txt", "feat/behaviour/other/behaviour.txt",
               "pkg/HoDGameMod_71/mod.json", "pkg/HoDGameMod_70", "res", "nokey/a/b", "res\\x", "C:/x/y", "/etc/passwd", "res//a"]
        for n in bad:
            try:
                modview.file_view("x:fakemod", n)
                check(False, "refused: " + n)
            except modview.ViewError:
                check(True, "refused: " + n)
        for k in ("..", "a/b", "", "x" * 80):
            try:
                modview.external(k)
                check(False, "bad mod key refused: %r" % k)
            except modview.ViewError:
                check(True, "bad mod key refused: %r" % k)
        # a link inside a built folder never leads out (skipped when this PC can't make links)
        outside = os.path.join(tmp, "ext_secret.txt")
        with open(outside, "w") as f:
            f.write("secret")
        link = os.path.join(user, "fakemod-RESOURCES-0123456789ab", "raw", "link.txt")
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError):
            link = None
        if link:
            check("link.txt" not in json.dumps(modview.external("fakemod")), "a link is not listed")
            try:
                modview.file_view("x:fakemod", "res/fakemod-RESOURCES-0123456789ab/raw/link.txt")
                check(False, "a link is not read")
            except modview.ViewError:
                check(True, "a link is not read")
        if os.name == "nt":   # a junction (no link flag on Windows) to another mod's folder is neither listed nor read
            import subprocess
            jn = os.path.join(user, "fakemod-RESOURCES-0123456789ab", "raw", "jn")
            r = subprocess.run(["cmd", "/c", "mklink", "/J", jn, os.path.join(user, "other-RESOURCES-0123456789ab")], capture_output=True)
            if r.returncode == 0:
                check("o.bin" not in json.dumps(modview.external("fakemod")), "a junction's files are not listed")
                try:
                    modview.file_view("x:fakemod", "res/fakemod-RESOURCES-0123456789ab/raw/jn/raw/o.bin")
                    check(False, "a junction is not read")
                except modview.ViewError:
                    check(True, "a junction is not read")
                os.rmdir(jn)
        # the cap
        cap = modview.MAX_ENTRIES
        modview.MAX_ENTRIES = 2
        try:
            d = modview.external("fakemod")
            check(d["truncated"] and sum(len(g["files"]) for g in d["groups"]) <= 2, "the listing is capped")
        finally:
            modview.MAX_ENTRIES = cap
        # over HTTP
        h = Fake()
        modview.handle_get(h, urllib.parse.urlparse("/api/modview/external"), {"mod": [uid]})
        check(h.code == 200 and h.json()["built"], "GET /api/modview/external")
        h = Fake()
        modview.handle_get(h, urllib.parse.urlparse("/api/modview/external"), {"mod": ["a/b"]})
        check(h.code == 404, "GET external with a bad key is refused")
        h = Fake()
        modview.handle_get(h, urllib.parse.urlparse("/api/modview/raw"), {"src": ["x:fakemod"], "name": ["res/fakemod-RESOURCES-0123456789ab/out/p.png"]})
        check(h.code == 200 and h.wfile.getvalue() == b"\x89PNG", "raw bytes of an outside picture")
    finally:
        modview.USER_DIR, modview.MODS_DIR = old[0], old[1]
        modview._EXT_CACHE.clear()


def main():
    tmp = tempfile.mkdtemp(prefix="modview_test_")
    try:
        modview.MODS_DIR = os.path.join(tmp, "mods")
        modview.USER_DIR = os.path.join(tmp, "user")
        os.makedirs(modview.MODS_DIR)
        os.makedirs(modview.USER_DIR)
        data = make_mod()
        p = os.path.join(modview.MODS_DIR, "test.hodmod")
        with open(p, "wb") as f:
            f.write(data)
        with open(os.path.join(modview.USER_DIR, "bad.hodmod"), "wb") as f:
            f.write(b"not a zip")
        digest = hashlib.sha256(data).hexdigest()

        rows = modview.listing()
        check([r["src"] for r in rows] == ["b:test.hodmod", "u:bad.hodmod"], "listing sources %r" % rows)
        check(rows[0]["title"] == "Test mod" and rows[0]["id"] == "test-mod" and rows[0]["version"] == 3, "listing header")
        check(rows[1].get("broken"), "a broken file is marked, not fatal")

        info = modview.mod_info("b:test.hodmod")
        m = info["meta"]
        check(m["valid"] and m["title"] == "Test mod" and m["author"] == "Me" and m["kinds"] == ["file-overlay", "behaviour"], "meta")
        check({"file data/x.dat", "feature feat", "package pk"} <= set(m["changes"]), "what it changes %r" % m["changes"])
        names = {f["name"]: f["size"] for f in info["files"]}
        check("files/a/b/c/deep.txt" in names and names["files/x.dat"] == 10240, "files and sizes")

        fv = lambda n, o=0: modview.file_view("b:test.hodmod", n, o)   # noqa: E731
        v = fv("scripts/main.lua")
        check(v["kind"] == "text" and v["lang"] == "lua" and "local x" in v["text"] and not v["truncated"], "lua text")
        check(fv("hodmod.json")["lang"] == "json", "json")
        v = fv("big.txt")
        check(v["truncated"] and len(v["text"]) == modview.MAX_TEXT, "text capped")
        check(fv("files/pic.png")["kind"] == "image", "png is an image")
        v = fv("files/tex.dds")
        check(v["kind"] == "dds" and v["width"] == 8 and v["height"] == 4, "dds header %r" % v)
        check(modview.dds_png("b:test.hodmod", "files/tex.dds")[:8] == b"\x89PNG\r\n\x1a\n", "dds becomes a PNG")
        v = fv("files/beep.wav")
        check(v["kind"] == "audio" and "hex" not in v, "wav is audio")
        v = fv("weird.xwb")   # (not a real bank)
        check(v["kind"] == "hex" and v["hex"].startswith("00000000") and "sound bank" in v["note"], "a damaged .xwb: a note and hex")
        v = fv("files/spr.opd")
        check(v["kind"] == "opd" and "info" in v and v["info"]["size"] == 0x60, "opd info")
        v = fv("files/x.dat")
        check(v["kind"] == "hex" and v["has_more"] and v["page"] == modview.HEX_PAGE, "binary as hex, more follows")
        v2 = fv("files/x.dat", v["offset"] + v["page"])
        check(v2["offset"] == modview.HEX_PAGE and v2["hex"].splitlines()[0].startswith("00001000  00 01 02"), "hex page 2 %r" % v2["hex"][:40])
        v3 = fv("files/x.dat", 10 ** 9)
        check(v3["offset"] <= 10240 and not v3["has_more"], "offset clamped")

        for bad in ("b:../x.hodmod", "b:", "z:foo", "p:C:/nothing.hodmod", "p:" + p[:-7] + ".txt", "t:nope", "b:nothere.hodmod"):
            refused(lambda: modview.mod_info(bad), "refused " + bad)
        refused(lambda: fv("../etc/passwd"), "missing file refused")
        refused(lambda: modview.audio_wav("b:test.hodmod", "weird.xwb"), "junk audio is an error, not a crash")

        h, fk = get("/hodmods")
        check(h and fk.code == 200 and b"hodmods.js" in fk.wfile.getvalue(), "page served")
        h, fk = get("/api/modview/list")
        check(fk.code == 200 and len(fk.json()["mods"]) == 2, "list over HTTP")
        h, fk = get("/api/modview/file", src="b:test.hodmod", name="scripts/main.lua")
        check(fk.json()["lang"] == "lua", "file over HTTP")
        h, fk = get("/api/modview/raw", src="b:test.hodmod", name="files/pic.png")
        check(fk.headers["Content-Type"] == "image/png" and fk.wfile.getvalue()[:4] == b"\x89PNG", "raw png")
        h, fk = get("/api/modview/raw", src="b:test.hodmod", name="files/x.dat")
        check(fk.code == 404, "raw refuses other types")
        h, fk = get("/api/modview/mod", src="b:../../x")
        check(fk.code == 404 and "error" in fk.json(), "bad src is a 404 with a message")
        h, fk = get("/api/other")
        check(not h, "other paths are not this tab's")

        hp = Fake()
        body = json.dumps({"name": "my mod.hodmod", "data": base64.b64encode(data).decode()}).encode()
        check(modview.handle_post(hp, urllib.parse.urlparse("/api/modview/upload"), body), "upload handled")
        src = hp.json()["src"]
        check(src.startswith("t:") and modview.mod_info(src)["meta"]["id"] == "test-mod", "uploaded mod opens")
        hp = Fake()
        modview.handle_post(hp, urllib.parse.urlparse("/api/modview/upload"), json.dumps({"name": "x", "data": base64.b64encode(b"nope").decode()}).encode())
        check(hp.code == 400 and "error" in hp.json(), "upload of a non-zip refused")
        check(not modview.handle_post(Fake(), urllib.parse.urlparse("/api/x"), b""), "other POSTs are not this tab's")
        for i in range(modview.MAX_UPLOADS + 3):
            modview.upload("n%d" % i, base64.b64encode(data + bytes([i])).decode())
        check(len(modview._UPLOADS) <= modview.MAX_UPLOADS, "uploads kept in memory are capped")

        with open(p, "rb") as f:
            check(hashlib.sha256(f.read()).hexdigest() == digest, "the mod file is untouched")
        check(sorted(os.listdir(modview.MODS_DIR)) == ["test.hodmod"], "nothing else written beside the mod")

        # a sound bank of PCM (no ffmpeg needed) and the refusal of playlist-like files
        from hodlib import xact
        pcm = xact.WaveEntry(xact.MiniFormat.pcm(1, 8000, 16), b"\x00\x01" * 400, 400)
        bank = xact.write_wavebank(xact.WaveBank("T", [pcm, pcm]))
        zb = io.BytesIO()
        with zipfile.ZipFile(zb, "w") as z:
            z.writestr("hodmod.json", "{}")
            z.writestr("files/sound/T.xwb", bank)
            z.writestr("files/x.m3u8", "#EXTM3U\nfile:///C:/Windows/win.ini\n")
        up = modview.upload("b.hodmod", base64.b64encode(zb.getvalue()).decode())["src"]
        v = modview.file_view(up, "files/sound/T.xwb")
        check(v["kind"] == "wavebank" and len(v["tracks"]) == 2 and v["tracks"][0]["seconds"] == 0.05, "a wave bank lists its tracks %r" % v.get("tracks"))
        w = modview.audio_wav(up, "files/sound/T.xwb", 1)
        check(w[:4] == b"RIFF" and len(w) > 800, "a PCM track plays as WAV")
        refused(lambda: modview.audio_wav(up, "files/sound/T.xwb", 9), "a track that is not there")
        refused(lambda: modview.audio_wav(up, "files/x.m3u8"), "a playlist is not converted")

        # the game's own files, when this PC has them (read only): sprites drawn, a real XMA bank played through ffmpeg
        game = ""
        ffpath = None
        try:
            from hodlib import ffmpegtools, library
            game, ffpath = library.GAME_DATA, ffmpegtools.path()
        except Exception:  # noqa: BLE001
            pass
        zom = os.path.join(game, "data", "opd", "enemy", "zombi")
        if os.path.isdir(zom):
            from PIL import Image
            for label, keep in (("with its pages and palette", lambda f: True), ("with only the opd: the game's pages and palette", lambda f: f.endswith(".opd"))):
                zs = io.BytesIO()
                with zipfile.ZipFile(zs, "w") as z:
                    z.writestr("hodmod.json", "{}")
                    for f in os.listdir(zom):
                        if keep(f):
                            z.write(os.path.join(zom, f), "files/z/" + f)
                up = modview.upload("s.hodmod", base64.b64encode(zs.getvalue()).decode())["src"]
                v = modview.file_view(up, "files/z/p_zombi.opd")
                check(v["kind"] == "opd" and v["sprite"]["frames"] > 3 and not v["sprite"]["missing"] and v["sprite"]["anims"], "sprite %s: summary %r" % (label, v.get("sprite_error") or v["sprite"]["missing"]))
                im = Image.open(io.BytesIO(modview.sprite_frame_png(up, "files/z/p_zombi.opd", 3))).convert("RGBA")
                check(im.getchannel("A").getbbox(), "sprite %s: a frame has pixels" % label)
                a = v["sprite"]["anims"][0]
                check(Image.open(io.BytesIO(modview.sprite_frame_png(up, "files/z/p_zombi.opd", a["keys"][0][0], 0))).size[0] > 0, "an animation canvas")
            refused(lambda: modview.sprite_frame_png(up, "files/z/p_zombi.opd", 9999), "a frame that is not there")
            cap, modview.MAX_CANVAS = modview.MAX_CANVAS, 10
            try:
                refused(lambda: modview.sprite_frame_png(up, "files/z/p_zombi.opd", 3), "a frame over the canvas cap is refused")
            finally:
                modview.MAX_CANVAS = cap
        check(not modview.SAFE_FILE.match("Z:evil.csr") and not modview.SAFE_FILE.match("..\\x.csr") and modview.SAFE_FILE.match("f_zombi.csr"), "sprite file names with a drive or folder are never written")
        bgm = os.path.join(game, "data", "sound", "BGM_001.xwb")
        if os.path.isfile(bgm) and ffpath:
            zs = io.BytesIO()
            with zipfile.ZipFile(zs, "w") as z:
                z.writestr("hodmod.json", "{}")
                z.write(bgm, "files/sound/BGM_001.xwb")
            up = modview.upload("m.hodmod", base64.b64encode(zs.getvalue()).decode())["src"]
            v = modview.file_view(up, "files/sound/BGM_001.xwb")
            check(v["kind"] == "wavebank" and v["tracks"][0]["format"].startswith("XMA"), "the game's music bank lists an XMA track")
            w = modview.audio_wav(up, "files/sound/BGM_001.xwb", 0)
            check(w[:4] == b"RIFF" and len(w) > 100000, "an XMA track is converted to WAV by ffmpeg (%d bytes)" % len(w))
            from hodlib import xmatracks
            wb = xact.read_wavebank(open(bgm, "rb").read())
            zs = io.BytesIO()
            with zipfile.ZipFile(zs, "w") as z:
                z.writestr("hodmod.json", "{}")
                z.writestr("files/sound/t.xma", xmatracks.entry_to_riff(wb.entries[0]))
            up = modview.upload("x.hodmod", base64.b64encode(zs.getvalue()).decode())["src"]
            check(modview.file_view(up, "files/sound/t.xma")["kind"] == "audio-convert", "a loose .xma is a sound to convert")
            check(modview.audio_wav(up, "files/sound/t.xma")[:4] == b"RIFF", "a loose XMA2 file converts through ffmpeg")

        ext_tests(tmp)
        real = os.path.join(os.path.dirname(HERE), "modloader", "mods")
        for f in sorted(os.listdir(real)) if os.path.isdir(real) else []:
            if f.endswith(".hodmod"):
                mi = modview.mod_info("p:" + os.path.join(real, f))
                check(mi["meta"]["valid"] and any(x["name"] == "hodmod.json" for x in mi["files"]), "real mod " + f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d passed, %d failed" % (ok, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
