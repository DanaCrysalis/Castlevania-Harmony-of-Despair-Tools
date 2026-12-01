"""Start a stage on Wrexxial the way the editor's Play does (play_chapter --launch <the editor's launch command>)."""
import json
import os
import subprocess
import sys

ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import gamepaths, library  # noqa: E402

cmd = gamepaths.launch_command(library.PATHS)
exe = cmd[0]
r = subprocess.run([os.path.join(ROOT, ".venv", "Scripts", "python.exe"), "-I", os.path.join(ROOT, "tools", "play_chapter.py"),
                    "--stage", sys.argv[1], "--difficulty", "normal", "--exe", exe, "--launch", json.dumps(cmd)] + sys.argv[2:],
                   cwd=ROOT, capture_output=True, text=True, timeout=240)
print(r.stdout[-1500:], r.stderr[-800:])
