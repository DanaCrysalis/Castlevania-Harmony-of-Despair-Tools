"""`attack own` entries test (2026-11-29): python run_atk.py GROUP [SECS] [DLL]. Run only with the user's OK and the test
lock held. GROUP 1, 2 or 3 (six classes each, below).

As run_imp.py: a fresh copy recomps/wrexxial/game_atk of recomps/wrexxial/game (never game_fresh_v060), the given dev
proxy in it, an editor server on port 8813 inside this process with the copy's paths, Play's fast start of a level with
one copy of each class of the group beside its own AI ("its base's AI plus mine"), each running a script that asks its
own attacks in turn (attack own 1, 2, ... every 6 s, a `say` after each). Proof: no "not as the tools know it" line for
these classes in the proxy log (every code word checked at the first stage), and its state fields (memory, each frame)
entering the attack states. Closes only the game it started."""
import json
import os
import shutil
import sys
import threading

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(REPO, "recomps", "wrexxial", "game")
COPY = os.path.join(REPO, "recomps", "wrexxial", "game_atk")
GROUP = sys.argv[1] if len(sys.argv) > 1 else "1"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 45.0
DLL = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get("TEMP", ""), "claude", "5884175b14474b45",
                                                        "cb2a9067-7fb6-4eef-adab-16fecd5b589a", "scratchpad",
                                                        "proxybuild", "dxgi.dll")
GROUPS = {"1": [("frdm", 2), ("sedm", 1), ("sakyu", 1), ("troop", 2), ("boosk", 1), ("oferia", 2)],
          "2": [("harpy", 2), ("amala", 2), ("syoku", 2), ("snip0", 2), ("succ", 1), ("wdrag", 2)],
          "3": [("disk00", 1), ("cyupa", 3), ("grasha", 1), ("majo", 3), ("maze", 4), ("minoHD", 4)],
          # (again, set up so they reach their idle states: Spit on (nibble 3); the Sea Demon beside the player)
          "1b": [("boosk", 1, 200, 700, 0x1000), ("sedm", 1, 50, 660, 0)],
          # (the Minotaur waits for a player within 200 px; the Sniper drops from higher up)
          "3b": [("minoHD", 4, 120, 700, 0), ("amala", 2, 260, 560, 0)]}
OFFS = [0xF3A4, 0xF3A8, 0xF3B0, 0xF3C8, 0xF3D8, 0xF3F5, 0xF3F6, 0xF430, 0xF434, 0xF470, 0xF4B6]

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
    import gt  # noqa: E402
    from hodlib import enemyproxy
    enemyproxy.PROXY = DLL
    import server
    srv = server.Server(("127.0.0.1", 8813), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    gt.URL = "http://127.0.0.1:8813"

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
        return None, (pids[0] if pids else None)
    gt.play = play

    gt.RAW = True
    gt.EXTRA_OFFS[:] = list(OFFS)
    L = gt.Level("zz_test_atk%s" % GROUP)
    px = 40 * 16
    for i, row in enumerate(GROUPS[GROUP]):
        base, n = row[0], row[1]
        body = "".join("    wait %d\n    attack own %d\n    say \"%s own %d\"\n" % (3 if k == 1 else 6, k, base, k)
                       for k in range(1, n + 1))
        script = "state a:\n" + body
        cid = "ta%d" % i
        L.clone(cid, base, script, mode="extend")
        if len(row) > 2:
            L.enemy("@" + cid, px + row[2], row[3], right=False, flags=row[4])
        else:
            L.enemy("@" + cid, px + 140 + 90 * i, 700 if base not in ("frdm", "sedm", "harpy", "oferia", "maze", "majo",
                                                                      "boosk", "wdrag") else 620, right=False, flags=0)
    p = L.build(players_x=px)
    try:
        rows, log = gt.run("atk" + GROUP, p, secs=SECS, follow="all", frames_every=6)
    finally:
        srv.shutdown()
    bad = [l for l in log.splitlines() if "not as the tools know" in l]
    print("checks failed:", bad if bad else "none")
    print("\n".join(gt.ai_lines(log))[:8000])
    # each copy's state fields: the distinct values seen, in order
    seen = {}
    for r in rows:
        for k, v in r.items():
            if k == "t" or not v:
                continue
            ex = {kk: vv[1] for kk, vv in v.items() if kk in ["x%X" % o for o in OFFS] and vv}
            for off, val in ex.items():
                lst = seen.setdefault((k, off), [])
                if not lst or lst[-1][1] != val:
                    lst.append((r["t"], val))
    for (k, off), lst in sorted(seen.items()):
        if len(lst) > 1:
            print(k, off, lst[:30])
