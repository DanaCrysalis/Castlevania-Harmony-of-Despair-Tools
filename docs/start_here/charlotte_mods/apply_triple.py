"""Apply the charlotte-triple-jump mod to ONE running game (the PID given, a game this session started), in memory
only, the way the Mod Loader's Session does, and print its status until it is applied or the game ends.


  python apply_triple.py PID
"""
import os, sys, threading, time
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod

pid = int(sys.argv[1])
exe = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
p = hodmod.Patch(open(os.path.join(ROOT, r"tools\modloader\mods\charlotte-triple-jump.hodmod"), "rb").read())
res = hodmod.check(p, exe, allowed={"code-patch"})
print("check:", res["status"], "|", res["reason"])
if res["status"] == "incompatible":
    sys.exit(1)
proc = hodmod.Proc(pid)
s = hodmod.Session(proc, [(p.id, res["plan"])], log=print)
t = threading.Thread(target=s.run, daemon=True)
t.start()
last = None
while t.is_alive():
    st = s.status()[p.id]
    if (st["state"], st["msg"]) != last:
        last = (st["state"], st["msg"])
        print(time.strftime("%H:%M:%S"), st["state"], "-", st["msg"], flush=True)
    time.sleep(0.25)
print("game ended")
