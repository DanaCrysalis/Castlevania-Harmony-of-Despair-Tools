"""The editor server, with Play's game start forced to the no-mnk launch (memory: no-mnk-mode-use-vigem): the launch
command without --mnk_mode=true and play_chapter with --no-mnk. Everything else is the server as it is.
  server_nomnk.py <port>"""
import os
import runpy
import sys

TOOLS = r"C:\Users\<you>\Desktop\HoD Map Editor\tools"
sys.path.insert(0, TOOLS)
from hodlib import apprun, gamepaths  # noqa: E402

_lc, _cmd = gamepaths.launch_command, apprun.command
gamepaths.launch_command = lambda paths, keys=False: _lc(paths, keys=False)
apprun.command = lambda name, *a: _cmd(name, *a) + (["--no-mnk"] if name == "play" else [])
sys.argv = [os.path.join(TOOLS, "editor", "server.py"), "--port", sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
