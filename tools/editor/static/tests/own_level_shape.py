"""The level entry of a library enemy made from scratch: hodlib/enemylib.to_level must make own_level_shape.json's
"level" from its "library" (the browser suite ownshotslevel.js checks the Level Editor's ceFromLib / sanitizeProject
against the same file, so the Python and JS shapes agree; its own projectiles' names were dropped by ceFromLib once).
  .venv/Scripts/python.exe -I tools/editor/static/tests/own_level_shape.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, TOOLS)
from hodlib import enemylib  # noqa: E402


def main():
    with open(os.path.join(HERE, "own_level_shape.json"), encoding="utf-8") as f:
        fx = json.load(f)
    entry, art = enemylib.to_level(fx["library"])
    fails = []
    if art is not None:
        fails.append("an enemy made from scratch has no shared art (got %r)" % (art,))
    if entry != fx["level"]:
        fails.append("to_level made %s, the fixture's level entry is %s" % (json.dumps(entry, sort_keys=True),
                                                                        json.dumps(fx["level"], sort_keys=True)))
    if entry.get("own", {}).get("shots") != ["spit", "big rock"]:
        fails.append("its own projectiles' names are not in the level entry")
    for f in fails:
        print("FAIL", f)
    print("ok   to_level: the fixture's level entry, its own shots' names kept" if not fails else "%d failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
