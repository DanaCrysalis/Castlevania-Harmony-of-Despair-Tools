"""Wait for a NEW harmonyrecomp.exe (not in the list given), print its PID, then apply the mod to it (apply_triple)."""
import os, subprocess, sys, time
before = set(sys.argv[1:])
end = time.time() + 90
while time.time() < end:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq harmonyrecomp.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    pids = [l.split('","')[1] for l in out.splitlines() if l.startswith('"harmonyrecomp')]
    new = [p for p in pids if p not in before]
    if new:
        print("game PID", new[0], flush=True)
        here = os.path.dirname(os.path.abspath(__file__))
        sys.exit(subprocess.call([sys.executable, "-I", "-u", os.path.join(here, "apply_triple.py"), new[0]]))
    time.sleep(0.05)
print("no game started")
