"""proof-familiars: the Mod Loader's side, offline. (1) The behaviour block the built-in Familiars .hodmod would carry
for this proof (scripts main, data settings and art, items for the five cards) passes hodlib.behaviourmod's
parse_block and check_files, the checks a Start runs. (2) Every hod.<call> and hod.net.<call> main.lua uses is one the
engine registers (bh_api.h's Lua tables), so the script names no call the proxy lacks.
  .venv/Scripts/python.exe -I offline/check_block.py <art.json>"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROOF = os.path.dirname(HERE)
BH = os.path.dirname(os.path.dirname(PROOF))
TOOLS = os.path.dirname(os.path.dirname(BH))
sys.path.insert(0, TOOLS)
from hodlib import behaviourmod  # noqa: E402


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    fails = []
    lua = open(os.path.join(PROOF, "main.lua"), "rb").read()
    settings = open(os.path.join(PROOF, "settings.json"), "rb").read()
    art = open(argv[1], "rb").read()
    files = {"files/behaviour/familiars.lua": lua, "files/behaviour/familiars-settings.json": settings,
             "files/behaviour/familiars-art.json": art}
    ref = {"item": "<card>", "kind": "soul"}
    block = {"api": 1, "scripts": [{"id": "familiars", "lua": "files/behaviour/familiars.lua"}],
             "data": {"settings": "files/behaviour/familiars-settings.json", "art": "files/behaviour/familiars-art.json"},
             "items": {n: dict(ref, item=n + "-card") for n in ("ghost", "bat", "faerie", "demon", "sword")},
             "families": ["wrexxial"]}
    try:
        parsed = behaviourmod.parse_block({k: v for k, v in block.items() if k != "items"}, set(files), ["wrexxial"])
        behaviourmod.check_files(parsed, files)
        print("ok   the behaviour block passes parse_block and check_files")
    except behaviourmod.BehaviourError as e:
        fails.append("behaviour block: %s" % e)
    # (2) the calls
    api = open(os.path.join(BH, "bh_api.h"), encoding="utf-8").read()
    start = api.index("static void api_open_lua(lua_State* L)")
    table = api[start:api.index("{nullptr, nullptr}", start)]
    known = set(re.findall(r'\{"([a-z_]+)", api_', table))
    net = set(re.findall(r'\{"([a-z_]+)", api_net_', api))
    text = re.sub(r'"(?:[^"\\\n]|\\.)*"', '""', lua.decode("utf-8"))   # (strings and comments name planned calls too)
    code = "\n".join(line.split("--", 1)[0] for line in text.splitlines())
    used = set(re.findall(r"\bhod\.([a-z_]+)\b", code)) - {"net"}
    used_net = set(re.findall(r"\bhod\.net\.([a-z_]+)\b", code))
    missing = sorted(used - known) + sorted("net." + n for n in used_net - net)
    if missing:
        fails.append("calls the engine doesn't register: %s" % ", ".join(missing))
    else:
        print("ok   every call main.lua makes is registered: %s, net.%s" % (", ".join(sorted(used)),
                                                                          ", net.".join(sorted(used_net))))
    for f in fails:
        print("FAIL " + f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
