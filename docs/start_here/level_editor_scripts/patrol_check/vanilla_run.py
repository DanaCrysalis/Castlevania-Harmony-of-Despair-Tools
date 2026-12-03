"""The default-chapter half of the enemy patrol paths game check (owed "Default chapters stay vanilla"): right after
patrol_run.py, start the default chapter 1 with the same start variables Play used (work\\play_start_env.json: the
same HOD_FEATURE_DATA, so the patrol level's enemy_paths.txt is still there and the hooks are installed: the worst
case), no mnk mode, the player standing still; read every enemy for 25 s (as patrol_run.py), then close the game PID.
The proxy log is checked afterwards for `recorded on path` (there must be none).
  py -3.12 vanilla_run.py"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\docs\start_here\level_editor_scripts")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cxbase  # noqa: E402
from hodlib import gamepaths  # noqa: E402

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
OUT = os.path.join(os.environ["TEMP"], "patrol_check", "vanilla")
os.makedirs(OUT, exist_ok=True)


def main():
    if cxbase.game_pids():
        raise SystemExit("a harmonyrecomp is already running (not mine): not launching")
    paths = gamepaths.detect()
    exe = gamepaths.game_exe(paths.get("exe"))
    launch = gamepaths.launch_command(paths, keys=False)
    env_file = os.path.join(REPO, "work", "play_start_env.json")
    args = [os.path.join(REPO, ".venv", "Scripts", "python.exe"), "-I", os.path.join(REPO, "tools", "play_chapter.py"), "--number", "1",
            "--no-mnk", "--exe", exe, "--launch", json.dumps(launch)]
    if os.path.exists(env_file):
        args += ["--start-env", env_file]
    print("run:", args, flush=True)
    pc = subprocess.Popen(args, cwd=REPO)
    pid, rows, t0 = None, [], time.time()
    try:
        for _ in range(240):
            pids = cxbase.game_pids()
            if pids:
                pid = pids[0]
                break
            time.sleep(0.5)
        print("game pid", pid, flush=True)
        if not pid:
            raise SystemExit("no game")
        from patrol_run_mem import Mem
        m = Mem(pid)
        o, last, still = None, None, 0
        while time.time() - t0 < 180:
            o = m.player()
            s = m.pstate(o) if o else None
            if s:
                still = still + 1 if last and abs(s["ox"] - last["ox"]) < 0.01 and abs(s["oy"] - last["oy"]) < 0.01 else 0
                last = s
                if still > 80:
                    break
            time.sleep(0.01)
        print("player", hex(o) if o else None, last, flush=True)
        t1 = time.time()
        while time.time() - t1 < 25:
            rows.append({"t": round(time.time() - t1, 3), "en": m.enemies()})
            time.sleep(0.02)
    finally:
        if pid:
            cxbase.kill_pid(pid)
        try:
            pc.wait(30)
        except subprocess.TimeoutExpired:
            cxbase.kill_pid(pc.pid)
        with open(os.path.join(OUT, "rows.jsonl"), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print("rows", len(rows), "->", OUT, flush=True)


main()
