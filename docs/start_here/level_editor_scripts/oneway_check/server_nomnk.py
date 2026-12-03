"""The editor server, with Play's game start forced to the no-mnk launch (memory: no-mnk-mode-use-vigem): the launch
command without --mnk_mode=true and play_chapter with --no-mnk. Everything else is the server as it is.
  server_nomnk.py <port>
Optional (release review 2026-12-04, MAJOR 3 check):
  OW_PROXY=<dxgi.dll>        Play places this proxy build next to the game (play_chapter --proxy), not tools\\bin's
                             (another session may rebuild that one meanwhile)
  OW_ALSO_ON=<id>[,<id>...]  game mods switched on for Play's run only, as Play does for a level's shape mods (the
                             Mod Loader's own list is not changed): e.g. collision-shapes for a level that needs none"""
import importlib.util
import os
import sys

TOOLS = r"C:\Users\<you>\Desktop\HoD Map Editor\tools"
sys.path.insert(0, TOOLS)
from hodlib import apprun, gamepaths  # noqa: E402

PROXY = os.environ.get("OW_PROXY", "")
ALSO = [m for m in os.environ.get("OW_ALSO_ON", "").split(",") if m]
_lc, _cmd = gamepaths.launch_command, apprun.command
gamepaths.launch_command = lambda paths, keys=False: _lc(paths, keys=False)
apprun.command = lambda name, *a: _cmd(name, *a) + (["--no-mnk"] + (["--proxy", PROXY] if PROXY else [])
                                                    if name == "play" else [])
os.environ["HOD_COLLSHAPES_TRACE"] = "1"   # (re-run: the proxy logs the first 20000 probe meetings with a shape)
path = os.path.join(TOOLS, "editor", "server.py")
spec = importlib.util.spec_from_file_location("server", path)
server = importlib.util.module_from_spec(spec)
sys.modules["server"] = server
spec.loader.exec_module(server)
if ALSO:
    _psm = server.play_shape_mods

    def play_shape_mods(stage):
        ids, notes = _psm(stage)
        return list(ids) + [m for m in ALSO if m not in ids], list(notes) + ["(test: %s on for this run)" % ",".join(ALSO)]
    server.play_shape_mods = play_shape_mods
sys.argv = [path, "--port", sys.argv[1]]
server.main()
