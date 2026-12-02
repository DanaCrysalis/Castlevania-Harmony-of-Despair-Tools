"""The package holds what the tools need and nothing the release must not ship (tools/make_package.py, both kinds).

  .venv/Scripts/python.exe -I tools/test_make_package.py
0.5.0-SUPERALPHA shipped without module code it needed; the release after 0.5.5 must ship no compiled Dana mod code
(user, 2026-12-01: hodlib/proxyrelease.DANA_PACKAGES) and nearly left three hodlib data sets out of the compiled
program. Checks: the Dana-port packages are in no list of either kind (build_exe MODULES, PACKAGES, DATA, LEFT_OUT
tells Nuitka not to follow them; make_package TOOL_DIRS, BUILD_INPUTS); the runtime data sets are in build_exe DATA /
DATA_FILES; missing_build_inputs finds a missing or changed file; dana_files / dana_modules find the Dana code in a
package or a module list; missing_tracked_data finds a left-out data file and passes the checkout; Nuitka's report is
read; the proxy's Lua and wasm3 notices are written; and, when dist/HoD Editor is there and not older than the
sources, the last built package passes.
"""
import os
import shutil
import sys
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build_exe  # noqa: E402
import make_package as mp  # noqa: E402
from hodlib import playerhost, proxyrelease  # noqa: E402

FAILS = []


def check(ok, what):
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def lists():
    dana = set(proxyrelease.DANA_PACKAGES)
    check({pkg for pkg, _mod in playerhost.CODE.values()} | {"cotmmodule"} <= dana,
          "every module code package the tools import by name is a Dana-port package (%s)" % sorted(dana))
    check(set(build_exe.LEFT_OUT) == dana, "build_exe tells Nuitka not to follow every Dana-port package")
    for pkg in sorted(dana):
        check(not any(m.split(".")[0] == pkg for m in build_exe.MODULES) and pkg not in build_exe.PACKAGES,
              "the compiled kind doesn't compile %s in" % pkg)
        check(not any(src.split("/")[0] == pkg for src, _dst in build_exe.DATA + build_exe.DATA_FILES),
              "the compiled kind ships none of %s as files" % pkg)
        check(pkg not in mp.TOOL_DIRS, "the Python kind doesn't copy %s" % pkg)
        check(not any(d.split("/")[0] == pkg for d in mp.BUILD_INPUTS), "%s is not a build input" % pkg)
    data = dict(build_exe.DATA)
    for d in ("hodlib/ai_originals", "hodlib/ai_placement", "hodlib/rom_art", "charhost/templates", "enemyhost"):
        check(data.get(d) == d, "the compiled kind ships %s (read at run time)" % d)
    check(dict(build_exe.DATA_FILES).get("hodlib/game_sound_ids.txt") == "hodlib/game_sound_ids.txt",
          "the compiled kind ships hodlib/game_sound_ids.txt (gamesounds.IDS_FILE)")
    check("charhost" in build_exe.PACKAGES and "charhost" in mp.TOOL_DIRS and "enemyhost" in mp.TOOL_DIRS,
          "both kinds ship tools/charhost and tools/enemyhost")
    for d in mp.BUILD_INPUTS:
        check(data.get(d) == d, "the compiled kind ships %s as files, at the same path" % d)
        check(d.split("/")[0] in mp.TOOL_DIRS, "the Python kind copies %s" % d)


def finder():
    tmp = tempfile.mkdtemp(prefix="hodpkg_inputs_")
    try:
        out = os.path.join(tmp, "tools")
        for d in mp.BUILD_INPUTS:
            shutil.copytree(os.path.join(TOOLS, *d.split("/")), os.path.join(out, *d.split("/")),
                            ignore=shutil.ignore_patterns("__pycache__"))
        check(mp.missing_build_inputs(TOOLS, out) == [], "a full copy: nothing missing")
        os.remove(os.path.join(out, "enemyai", "hodai_engine.cpp"))
        with open(os.path.join(out, "enemyai", "hodai_vm.h"), "ab") as f:
            f.write(b"// changed\n")
        gone = sorted(mp.missing_build_inputs(TOOLS, out))
        check(gone == ["enemyai/hodai_engine.cpp", "enemyai/hodai_vm.h"], "a removed and a changed file are both found (%s)" % gone)
        check("enemyai/vm_test.cpp" not in gone, "the engine's own tests are not build inputs")
        shutil.rmtree(os.path.join(out, "enemyai"))
        check("enemyai/hodai_game.h" in mp.missing_build_inputs(TOOLS, out), "a whole folder gone is found")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def dana():
    tmp = tempfile.mkdtemp(prefix="hodpkg_dana_")
    try:
        os.makedirs(os.path.join(tmp, "hodlib"))
        open(os.path.join(tmp, "hodlib", "playerhost.py"), "w").close()
        check(proxyrelease.dana_files(tmp, TOOLS) == [], "a package without Dana's code: nothing found")
        for rel in ("nathanmodule/README.txt", "elsewhere/cerbs_module.cpp", "hodlib/__pycache__/cotmmodule.cpython-315.pyc"):
            os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
            open(os.path.join(tmp, rel), "w").close()
        found = proxyrelease.dana_files(tmp, TOOLS)
        check(found == ["elsewhere/cerbs_module.cpp", "hodlib/__pycache__/cotmmodule.cpython-315.pyc",
                        "nathanmodule/README.txt"],
              "its folder, a moved source and a compiled cache are all found (%s)" % found)
        check(proxyrelease.dana_modules(["hodlib.playerhost", "nathanmodule", "cotmmodule.cotmmodule", "nathanmodulex"])
              == ["cotmmodule.cotmmodule", "nathanmodule"], "dana_modules: the packages and their modules, by name")
        rep = os.path.join(tmp, "report.xml")
        with open(rep, "w") as f:
            f.write('<?xml version="1.0"?><nuitka-compilation-report><module name="__main__" kind="x"/>'
                    '<module name="hodlib.playerhost" kind="x"/><module name="cotmmodule.cotmmodule" kind="x"/>'
                    '</nuitka-compilation-report>')
        mods = build_exe.compiled_modules(rep)
        check(mods == ["__main__", "cotmmodule.cotmmodule", "hodlib.playerhost"], "Nuitka's report: its module list read")
        check(proxyrelease.dana_modules(mods) == ["cotmmodule.cotmmodule"], "… and a Dana module in it found")
        try:
            build_exe.compiled_modules(os.path.join(tmp, "absent.xml"))
            check(False, "no report: the build stops (no error)")
        except SystemExit as e:
            check("can't be read" in str(e), "no report: the build stops (%s)" % e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def example_builds():
    import json
    import zipfile
    tmp = tempfile.mkdtemp(prefix="hodpkg_ex_")
    try:
        def mk(name, m):
            with zipfile.ZipFile(os.path.join(tmp, name), "w") as z:
                z.writestr("hodmod.json", json.dumps(m))
        mk("ok.hodmod", {"behaviour": {"api": 1}, "builds": [{"name": "x", "family": "wrexxial"}]})
        mk("stale.hodmod", {"behaviour": {"api": 1}})
        mk("plain.hodmod", {"needs": ["item-slots"]})
        with open(os.path.join(tmp, "bad.hodmod"), "wb") as f:
            f.write(b"not a zip")
        bad = mp.examples_without_builds(tmp)
        check(sorted(bad) == ["bad.hodmod (unreadable)", "stale.hodmod"],
              "examples_without_builds: a behaviour mod with no list and an unreadable file are found (%s)" % bad)
        check(mp.examples_without_builds(os.path.join(mp.ROOT, "examples")) == [],
              "every shipped example .hodmod in the checkout has a builds list")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def tracked_data():
    tmp = tempfile.mkdtemp(prefix="hodpkg_data_")
    try:
        check(mp.missing_tracked_data(mp.ROOT, TOOLS) == [], "the checkout's own tools folder: every tracked data file there")
        lack = mp.missing_tracked_data(mp.ROOT, tmp)
        for want in ("hodlib/game_sound_ids.txt", "modloader/mods/collision-shapes.hodmod", "enemyai/hodai_engine.cpp"):
            check(want in lack, "an empty package lacks %s" % want)
        check(not [p for p in lack if p.startswith("hodlib/rom_art/") and p.endswith(".png")] and
              any(p.startswith("hodlib/rom_art/") and p.endswith(".json") for p in lack) and
              any(p.startswith("hodlib/ai_placement/") for p in lack),
              "rom_art's tables and ai_placement are needed, rom_art's generated test art is not")
        check(not [p for p in lack if p.endswith(".py") or "/tests/" in p or p.split("/")[-1].startswith("test_") or
                   p.startswith(("modloader/builtin/", "nathanmodule/", "cotmmodule/", "bin/"))
                   or p == "modloader/k7_golden.json" or p.endswith("_test.cpp")],
              "no Python, tests, DATA_SKIP files or unshipped folders are asked for")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def licenses():
    tmp = tempfile.mkdtemp(prefix="hodpkg_lic_")
    try:
        mp.proxy_licenses(tmp)
        with open(os.path.join(tmp, "Lua-LICENSE.txt"), encoding="utf-8") as f:
            lua = f.read()
        with open(os.path.join(tmp, "wasm3-LICENSE.txt"), encoding="utf-8") as f:
            wasm3 = f.read()
        check("Lua.org, PUC-Rio" in lua and "Permission is hereby granted" in lua and "WITHOUT WARRANTY" in lua
              and "* " not in lua and "#endif" not in lua, "Lua's MIT notice, from the end of lua.h, without the comment marks")
        check("Steven Massey" in wasm3 and "Permission is hereby granted" in wasm3, "wasm3's MIT license")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def last_package():
    built = os.path.join(mp.FILES, "tools")
    if not os.path.isdir(built):
        print("skip  the last built package (no %s)" % built)
        return
    newest = max(os.path.getmtime(os.path.join(d, f)) for src in mp.BUILD_INPUTS
                 for d, _, fs in os.walk(os.path.join(TOOLS, *src.split("/"))) for f in fs)
    if os.path.getmtime(built) < newest:
        print("skip  the last built package (dist/HoD Editor is older than the build inputs: build it again)")
        return
    gone = mp.missing_build_inputs(TOOLS, built)
    check(not gone, "the last built package (dist/HoD Editor) has every build input%s" % (": lacks %s" % gone[:4] if gone else ""))
    found = proxyrelease.dana_files(built, TOOLS)
    check(not found, "the last built package has no Dana-port module code%s" % (": %s" % found[:4] if found else ""))


if __name__ == "__main__":
    lists()
    finder()
    dana()
    tracked_data()
    example_builds()
    licenses()
    last_package()
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
