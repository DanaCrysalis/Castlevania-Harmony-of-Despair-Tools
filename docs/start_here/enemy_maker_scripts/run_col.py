"""Colour tests: python run_col.py TAG SPEC.json
SPEC: {"custom": [...custom enemy entries...], "enemies": [[name, px, py], ...], "secs": 12, "every": 0.08}
Installs through Play's export, grabs frames (half res), copies the runtime log, kills the game."""
import ctypes
import json
import os
import shutil
import sys
import time

import gt
from PIL import Image

TAG, SPEC = sys.argv[1], json.load(open(sys.argv[2]))
OUT = os.path.join(gt.HERE, TAG)
os.makedirs(OUT, exist_ok=True)


class LII(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


li = LII(); li.cbSize = 8
ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
idle = (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000
print("user idle %.0f s" % idle)
if idle < 30:
    print("note: recent input (could be our own keys)")

L = gt.Level("zz_test_col")
L.custom.extend(SPEC["custom"])
for name, px, py in SPEC["enemies"]:
    L.enemy(name, px, py)
p = L.build(players_x=SPEC.get("player", 160))
r = gt.export(p)
if not r.get("ok"):
    raise SystemExit("export failed: %s" % json.dumps(r)[:800])
stage = r["result"]["stage"]
pid = None
frames = []
try:
    pr, pid = gt.play(stage)
    hwnd = gt.pc.find_window()
    g = gt.Grabber(hwnd)
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < SPEC.get("secs", 12):
        a = g.grab()
        frames.append((time.perf_counter() - t0, a[::2, ::2].copy()))
        time.sleep(SPEC.get("every", 0.08))
    g.close()
finally:
    if pid:
        gt.kill_pid(pid)
for i, (t, f) in enumerate(frames):
    Image.fromarray(f).save(os.path.join(OUT, "%04d_%05.2f.png" % (i, t)))
logs = os.path.join(gt.EXE_DIR, "logs")
last = sorted(os.listdir(logs), key=lambda f: os.path.getmtime(os.path.join(logs, f)))[-1]
shutil.copy(os.path.join(logs, last), os.path.join(OUT, "runtime.log"))
shutil.copy(gt.LOG, os.path.join(OUT, "hodproxy.log"))
print("frames", len(frames))
