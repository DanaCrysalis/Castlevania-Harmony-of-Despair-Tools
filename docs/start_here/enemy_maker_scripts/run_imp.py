"""Imp AI-copy test (2026-11-29): python run_imp.py TAG [SECS] [DLL]. Run only with the user's OK and the test lock held.

A fresh copy recomps/wrexxial/game_imp of recomps/wrexxial/game (never game_fresh_v060), the given dev proxy in it
(default: the scratchpad build), an editor server of its own on port 8811 inside this process with the copy's paths (so
Play's copy of the level and the base clones' settings go into the copy, never into the game folder), Play's fast
start of a level with three Imp copies on "only my AI" running the AI copy of basegame_imp.json:
  near   Sight 0 (256 px), 190 px from the player: wakes, hovers, attacks every 7 s (attack own 1 / 2 / 3)
  bob    Idle 1 (bobs while it waits), Sight 4 (64 px), 400 px away: stays in its bobbing wait
  far    Idle 0, Sight 2 (32 px), 600 px away: stays still
Memory each frame (gt.run): position, velocity, its state +0xF3B0 and sub-states, the first sprite's offset; closes
only the game it started."""
import json
import os
import shutil
import sys
import threading

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(REPO, "recomps", "wrexxial", "game")
COPY = os.path.join(REPO, "recomps", "wrexxial", "game_imp")
TAG = sys.argv[1] if len(sys.argv) > 1 else "imp1"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
DLL = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get("TEMP", ""), "claude", "5884175b14474b45",
                                                        "fb43c352-3592-4d26-b74f-2968972b90a5", "scratchpad", "proxy", "dxgi.dll")

sys.path[:0] = [os.path.join(REPO, "tools"), os.path.join(REPO, "tools", "editor"), HERE,
                os.path.join(REPO, "docs", "start_here", "level_editor_scripts")]
from hodlib import gamepaths, procs  # noqa: E402

EXE = os.path.join(COPY, "harmonyrecomp.exe")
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
    import gt  # noqa: E402  (its LOG and EXE are the copy's now)
    from hodlib import enemyproxy
    enemyproxy.PROXY = DLL   # (Play's fast start places this next to the game: the dev build for this run only)
    import server   # (the editor server, with the copy's paths)
    srv = server.Server(("127.0.0.1", 8811), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    gt.URL = "http://127.0.0.1:8811"

    def play(stage, timeout=300):   # (in this process, so play_chapter uses the copy's paths too)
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
        return None, (pids[0] if pids else None)
    gt.play = play

    script = json.load(open(os.path.join(REPO, "tools", "hodlib", "ai_originals", "basegame_imp.json"),
                            encoding="utf-8"))["script"]
    if os.environ.get("IMP_TURNS"):   # (test only: its attacks in turns, shot then swoop, instead of its roll)
        script = script.replace("            pick = randint(0, 15)   # its own roll: 1 in 3 each",
                                "            n_atk = n_atk + 1\n            pick = 10 * (n_atk % 2)")
        assert "n_atk" in script
    gt.RAW = True
    gt.EXTRA_OFFS[:] = [0xF3B0, 0xF3B4, 0xF3B8, 0xF3BC, 0xF41C, 0xF440, 0xF441, 0xF444, 0xF448, 0xF44F, 0xF430]
    gt.EXTRA_OFFS += [0x2C, 0x60, 0x64, 0xF404, 0xF40C, 0xF400, 0xF3E0, 0xF3E4]   # (its target point; the grab's distance, presses, catch)
    L = gt.Level("zz_test_imp")
    L.clone("ti0", "imp", script, mode="replace")
    px = 40 * 16
    if os.environ.get("IMP_CONTROL"):   # (the stock Imp near the player, a dormant copy far away: the original's grab)
        gt.ORIG_VT["imp"] = 0x821E4500
        L.enemy("imp", px + 190, 640, right=False, flags=0x00)
        L.enemy("@ti0", px + 600, 640, right=False, flags=0x20)
    else:
        L.enemy("@ti0", px + 190, 640, right=False, flags=0x00)          # near: Sight 0 (256 px)
        L.enemy("@ti0", px + 400, 600, right=False, flags=0x41)          # bob: Idle 1, Sight 4 (64 px)
        L.enemy("@ti0", px + 600, 640, right=False, flags=0x20)          # far: Sight 2 (32 px)
    p = L.build(players_x=px)
    try:
        rows, log = gt.run(TAG, p, secs=SECS, follow="all", frames_every=3)
    finally:
        srv.shutdown()
    print("\n".join(l for l in gt.ai_lines(log)))
