"""API test of the Music tab against a running editor: convert an older pack, edit, export, read back, delete.

  .venv/Scripts/python.exe -I tools/editor/static/tests/musicpacks_api.py [port]
Needs examples/CVHD Blue Custom Music Pack 1 V2.zip. Leaves nothing behind (its drafts and exports are removed).
"""
import base64
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import musicpack  # noqa: E402

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
BASE = "http://localhost:%d" % PORT
EXAMPLE = os.path.join(ROOT, "examples", "CVHD Blue Custom Music Pack 1 V2.zip")
ok = fails = 0


def check(cond, what):
    global ok, fails
    ok, fails = (ok + 1, fails) if cond else (ok, fails + 1)
    if not cond:
        print("FAIL:", what)


def call(path, body=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"} if body is not None else {})
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


def convert(body):
    """A conversion runs in the background: wait for its job, and note the steps it reported (the progress bar)."""
    r = call("/api/musicpacks/convert", body)
    if "job" not in r:
        return r, []
    steps, j = [], r["job"]
    for _ in range(600):
        if j.get("step") and (not steps or steps[-1] != j["step"]):
            steps.append(j["step"])
        if j["state"] != "running":
            break
        time.sleep(0.2)
        j = call("/api/musicpacks/convert_job", {})["job"]
    return ({"draft": j["draft"]} if j["state"] == "done" else {"error": j.get("error")}), steps


def main():
    made, exported = [], []
    try:
        before = call("/api/musicpacks")
        check("drafts" in before and "library" in before, "state")
        data = "data:application/zip;base64," + base64.b64encode(open(EXAMPLE, "rb").read()).decode()
        r, steps = convert({"filename": os.path.basename(EXAMPLE), "data": data})
        d = r.get("draft") or {}
        check(any(s.startswith("Track 20 of 20") for s in steps) or len(steps) >= 2,
              "the conversion reports its steps (%s)" % steps[-3:])
        made.append(d.get("id"))
        check(len(d.get("tracks", [])) == 20, "20 tracks converted (%s)" % r.get("error"))
        check(d.get("title") == "Blue Custom Music Pack 1", "title from the Xbox package")
        cue1 = d["tracks"][0]["cue"]
        with urllib.request.urlopen(BASE + "/api/musicpacks/track?id=%s&cue=%s" % (d["id"], cue1)) as resp:
            ti = json.loads(resp.read())
        check(ti.get("codec") == "XMA" and ti.get("loop") and ti.get("grid") == 128, "a pack track's loop and volume (%s)" % ti)
        tracks = [dict(cue=t["cue"], title=t["title"], titles=t.get("titles") or {}, source=t["source"]) for t in d["tracks"]]
        tracks[0]["edit"] = {"loop": True, "loop_start_s": 2.0, "loop_end_s": 20.0, "gain_db": 3}
        r = call("/api/musicpacks/save", {"id": d["id"], "draft": {"title": d["title"], "author": "", "summary": "", "tracks": tracks}})
        check((r.get("draft") or {}).get("tracks", [{}])[0].get("edit", {}).get("gain_db") == 3, "an edit is saved with the pack (%s)" % r.get("error"))
        r = call("/api/musicpacks/export", {"id": d["id"]})
        if r.get("file"):
            ep = os.path.join(musicpack.EXPORTS, r["file"])
            exported.append(ep)
            got = musicpack.read_hodmusic(ep)
            fs = next(x for x in got if isinstance(x, dict) and any(str(k).endswith(".xwb") for k in x))
            k = next(x for x in fs if x.lower().endswith(cue1.lower() + ".xwb"))
            bi = musicpack.bank_info(fs[k[:-4] + ".xsb"], fs[k])
            check(abs(bi["loop_start_s"] - 2.0) < 0.003 and abs(bi["loop_end_s"] - 20.0) < 0.006 and abs(bi["cue_db"] - ti["cue_db"] - 3) < 0.5,
                  "the export carries the edit (%s)" % bi)
        else:
            check(False, "export with an edit (%s)" % r.get("error"))
        check(all(t["source"] == "carried" and t["codec"] == "XMA" for t in d["tracks"]), "carried XMA tracks")
        # edit: title, reorder, rename a track, drop one; a forged length is ignored
        ts = d["tracks"]
        ts[0], ts[1] = ts[1], ts[0]
        ts[0] = dict(ts[0], title="Renamed track", seconds=9999)
        ts = ts[:-1]
        r = call("/api/musicpacks/save", {"id": d["id"], "draft": dict(d, title="Test pack", author="Tester", tracks=ts)})
        d2 = r.get("draft") or {}
        check(d2.get("title") == "Test pack" and len(d2["tracks"]) == 19, "saved (%s)" % r.get("error"))
        check(d2["tracks"][0]["title"] == "Renamed track" and d2["tracks"][0]["seconds"] < 9999, "only titles come from the page")
        check(d2["tracks"][0]["cue"] == "BGM_MP46_02", "order kept")
        sd = os.path.join(musicpack.DRAFTS, d["id"], "sound")
        check(not os.path.exists(os.path.join(sd, "BGM_MP46_20.xwb")), "a removed carried track's banks go")
        # a track that never came with the pack is refused
        r = call("/api/musicpacks/save", {"id": d["id"], "draft": dict(d2, tracks=d2["tracks"] + [
            {"cue": "BGM_FAKE_99", "title": "x", "source": "carried"}])})
        check("did not come" in str(r.get("error")), "forged carried track refused")
        # export and read back
        r = call("/api/musicpacks/export", {"id": d["id"]})
        check(r.get("tracks") == 19, "exported (%s)" % r.get("error"))
        p = os.path.join(musicpack.EXPORTS, r.get("file", "?"))
        exported.append(p)
        man = musicpack.read_manifest(p)
        check(man["title"] == "Test pack" and man["tracks"][0]["title"] == "Renamed track", "export holds the edits")
        with urllib.request.urlopen(BASE + r["url"]) as resp:
            check(resp.read()[:2] == b"PK", "download works")
        # the page and a damaged upload
        with urllib.request.urlopen(BASE + "/music") as resp:
            check(b"Music packs" in resp.read(), "page served")
        r, _ = convert({"filename": "junk.bin", "data": base64.b64encode(b"hello").decode()})
        check("not a music pack" in str(r.get("error")), "junk refused")
        # the import box: a preview of a file the browser can't play (here a WAV, decoded by the editor)
        wav = os.path.join(ROOT, "projects", "music", "BGM_U_HOD_TEST_PCM_TUNE_2F976.wav")
        if os.path.exists(wav):
            body = json.dumps({"filename": "a.wav", "data": base64.b64encode(open(wav, "rb").read()).decode()}).encode()
            req = urllib.request.Request(BASE + "/api/musicpacks/source_preview", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as resp:
                got = resp.read()
                check(resp.headers.get("Content-Type") == "audio/wav" and got[:4] == b"RIFF", "a preview comes back as a WAV")
        r = call("/api/musicpacks/source_preview", {"filename": "a.exe", "data": base64.b64encode(b"MZ").decode()})
        check("unsupported" in str(r.get("error")), "a preview of a non-audio file is refused")
        # the game's own music to master against: Chapter 1, its loop and cue volume, and its audio
        refs = call("/api/musicpacks").get("reference") or []
        check([x["cue"] for x in refs] == ["BGM_1_1", "BGM_1_B1"], "Chapter 1's stage and boss music are the references")
        if refs:
            check(refs[0]["vs_import_db"] == 0 and refs[1]["vs_import_db"] > 0, "the boss music plays louder in the game (its cue)")
            with urllib.request.urlopen(BASE + refs[1]["url"]) as resp:
                check(resp.read(4) == b"RIFF", "a reference plays (decoded to WAV)")
        r = call("/api/musicpacks").get("ffmpeg") or {}
        check("found" in r and (r.get("plan") or {}).get("sha256"), "the page knows ffmpeg and how to get it")
    finally:
        for pid in made:
            if pid:
                call("/api/musicpacks/delete", {"id": pid})
        for p in exported:
            if os.path.exists(p):
                os.remove(p)
    print("music tab API: %d passed, %d failed" % (ok, fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
