"""Own sounds test (2026-11-29): python run_snd.py TAG [SECS] [DLL]. Run only with the user's OK and the test lock held.

As run_imp.py: a fresh copy recomps/wrexxial/game_snd of recomps/wrexxial/game (never game_fresh_v060), the given dev
proxy in it, an editor server on port 8812 inside this process with the copy's paths, Play's fast start of a level
with one Imp copy on "only my AI" that has two sounds of its own (a 440 Hz and an 880 Hz tone, 0.4 s) and plays them
in turn every second (`sound "beep"` / `sound "boop"`). Proof from the proxy log: its bank asked for, ready, and each
play's handle (not -1); the game's audio peak is sampled too. Closes only the game it started."""
import json
import math
import os
import shutil
import struct
import sys
import threading
import wave

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(REPO, "recomps", "wrexxial", "game")
COPY = os.path.join(REPO, "recomps", "wrexxial", "game_snd")
TAG = sys.argv[1] if len(sys.argv) > 1 else "snd1"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
DLL = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get("TEMP", ""), "claude", "5884175b14474b45",
                                                        "cb2a9067-7fb6-4eef-adab-16fecd5b589a", "scratchpad",
                                                        "proxybuild", "dxgi.dll")

sys.path[:0] = [os.path.join(REPO, "tools"), os.path.join(REPO, "tools", "editor"), HERE,
                os.path.join(REPO, "docs", "start_here", "level_editor_scripts")]
from hodlib import gamepaths, procs  # noqa: E402

EXE = os.path.join(COPY, "harmonyrecomp.exe")
ASSETS = os.path.join(REPO, "projects", "assets")
WAVS = ("snd_zzsnd_1.wav", "snd_zzsnd_2.wav")


def tone(path, hz):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        n = int(22050 * 0.4)
        w.writeframes(b"".join(struct.pack("<h", int(20000 * math.sin(2 * math.pi * hz * i / 22050) *
                                                     min(1.0, (n - i) / 800.0))) for i in range(n)))


if __name__ == "__main__":   # (the copy first: the paths below point at it)
    if [pid for pid, exe in procs.processes() if exe == "harmonyrecomp.exe"]:
        sys.exit("a harmonyrecomp is running: not launching")
    if not os.path.isfile(DLL):
        sys.exit("no dev proxy at " + DLL)
    if os.path.exists(COPY):
        shutil.rmtree(COPY)
    shutil.copytree(SRC, COPY, ignore=shutil.ignore_patterns("logs", "hodproxy.log"))
    shutil.copy2(DLL, os.path.join(COPY, "dxgi.dll"))
gamepaths._override = lambda: {"exe": EXE, "game_data": os.path.join(COPY, "assets"),
                               "content_root": os.path.join(COPY, "user")}
from hodlib import library  # noqa: E402

assert os.path.normcase(library.PATHS["exe"]) == os.path.normcase(EXE), library.PATHS
if __name__ == "__main__":
    import gt  # noqa: E402
    from hodlib import enemyproxy
    enemyproxy.PROXY = DLL
    import server
    srv = server.Server(("127.0.0.1", 8812), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    gt.URL = "http://127.0.0.1:8812"

    def play(stage, timeout=300):
        import play_chapter
        import time
        gamepaths.keep_listed(EXE, library.CONTENT)
        sys.argv = ["play_chapter.py", "--stage", stage, "--difficulty", "normal", "--exe", EXE,
                    "--launch", json.dumps(gamepaths.launch_command(library.PATHS))]
        t0 = time.time()
        try:
            play_chapter.main()
        except SystemExit as e:
            print("play_chapter exit", e)
        pids = gt.game_pids()
        print("play %.1f s, game PIDs %s" % (time.time() - t0, pids), flush=True)
        if pids:   # (the game's own audio peak, every 50 ms, beside the run: docs/start_here/music_pack_tools)
            import subprocess
            meter = os.path.join(REPO, "docs", "start_here", "music_pack_tools", "audio_meter.ps1")
            subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", meter,
                              "-ProcessId", str(pids[0]), "-Seconds", str(SECS - 2), "-EveryMs", "50"],
                             stdout=open(os.path.join(HERE, TAG + "_meter.txt"), "w"))
        return None, (pids[0] if pids else None)
    gt.play = play

    tone(os.path.join(ASSETS, WAVS[0]), 440)
    tone(os.path.join(ASSETS, WAVS[1]), 880)
    script = ("state start:\n    move stop\n    goto a\n"
              "state a:\n    wait 1\n    sound \"beep\"\n    say \"beep\"\n    wait 1\n    sound \"boop\"\n"
              "    say \"boop\"\n")
    if os.environ.get("SND_CONTROL"):   # (the control run: the same script without the sounds)
        script = script.replace('    sound "beep"\n', "").replace('    sound "boop"\n', "")
        assert "sound" not in script
    gt.RAW = True
    import time as _t
    _orig_state, _t0, _dumps = gt.state, [None], []

    def _h(a):   # (the SDK's 0x1000 host offset above 0xE0000000)
        return a + 0x1000 if a >= 0xE0000000 else a

    def _u32(m, a):
        return m.u32(_h(a))

    def _cstr(m, a, n=0x100):
        b = m.rd(_h(a), n) or b""
        return b.split(b"\0")[0].decode("latin-1")

    def _dump(m):   # the game's sound-bank and wave-bank lists, its request ring (hodai_sound.h's addresses)
        out = {}
        for nm, cap_at, ptr_at in (("sb", 0x8291CCF4, 0x8291CCF8), ("wb", 0x8291CCEC, 0x8291CCF0)):
            cap, arr = _u32(m, cap_at), _u32(m, ptr_at)
            ents = []
            for j in range(min(cap or 0, 64)):
                e = arr + j * 0x10C
                if _u32(m, e + 0x100):
                    ents.append(_cstr(m, e))
            out[nm] = (cap, hex(arr or 0), ents)
        ring = []
        for i in range(32):
            r = 0x8291A2A0 + i * 0x10C
            t = _u32(m, r)
            if t:
                ring.append((t, _u32(m, r + 4), _cstr(m, r + 0xC)))
        out["ring"], out["live"], out["jp"] = ring, _u32(m, 0x82902840), _u32(m, 0x8291CB84)
        mgr = _u32(m, 0x8291D9C8)
        out["mgr_flags"] = hex(_u32(m, mgr + 8) or 0) if mgr else None
        return out

    def _state(m, o):
        if _t0[0] is None:
            _t0[0] = _t.time()
        el = _t.time() - _t0[0]
        if (not _dumps and el > 3) or (len(_dumps) == 1 and el > 12):
            _dumps.append((round(el, 1), _dump(m)))
        return _orig_state(m, o)
    gt.state = _state
    L = gt.Level("zz_test_snd")
    if os.environ.get("SND_CLONE"):   # (a DLC clone instead: its module DLL_ZSnd1 at 0x87900000 in the module store)
        L.clone("ts0", "DLL_FCzombi", script, mode="replace")
        L.custom[-1]["clone"] = {"name": "DLL_ZSnd1", "image_base": "0x87900000"}
    else:
        L.clone("ts0", "imp", script, mode="replace")
    L.custom[-1]["sounds"] = [{"name": "beep", "file": WAVS[0]}, {"name": "boop", "file": WAVS[1]}]
    px = 40 * 16
    L.enemy("@ts0", px + 160, 640, right=False, flags=0x00)
    p = L.build(players_x=px)
    try:
        rows, log = gt.run(TAG, p, secs=SECS, follow="all", frames_every=6)
    finally:
        srv.shutdown()
        for w in WAVS:
            try:
                os.remove(os.path.join(ASSETS, w))
            except OSError:
                pass
    print("\n".join(l for l in log.splitlines() if "sound" in l)[:6000])
    for el, d in _dumps:
        print("memory at %.1f s:" % el, json.dumps(d, indent=1)[:5000])
    sd = os.path.join(COPY, "user")
    print("banks:", [os.path.join(r, f) for r, _, fs in os.walk(sd) for f in fs if "VX_ENEMY_B_" in f or "VXJ_ENEMY_B_" in f])
