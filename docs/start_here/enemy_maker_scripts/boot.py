"""Start the game directly (no Play, no fast start) and watch it for N s: does it survive the proxy's boot?
  python boot.py [secs] [dojutsu|wrexxial]"""
import os
import subprocess
import sys
import time
import gt

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20
if gt.game_pids():
    raise SystemExit("a game is running: not mine")
cmd = gt.gamepaths.launch_command(gt.library.PATHS)
print(cmd)
p = subprocess.Popen(cmd, cwd=os.path.dirname(cmd[0]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
t0 = time.time()
alive = True
while time.time() - t0 < secs:
    if p.poll() is not None:
        alive = False
        print("game exited after %.1f s, code %08X" % (time.time() - t0, p.returncode & 0xFFFFFFFF))
        break
    time.sleep(0.25)
if alive:
    print("alive after %.0f s" % secs)
    gt.kill_pid(p.pid)
print(gt.proxylog())
