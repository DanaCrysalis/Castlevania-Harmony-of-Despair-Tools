"""Dana's request 6, outside the game: the Lua check (hodlib/luacheck.py, tools/bin/luacheck/hodluac.exe: the behaviour
engine's own Lua) on scripts at Lua's limits and on every built-in mod's scripts, the Mod Loader's Add refusing a mod
whose script won't load, and `hodtools check` / `build-hashes` (hodlib/modcheck.py): the hashes written back into a
file, and, when the dev Wrexxial game is here, a chest mod with zero hashes made whole again (none of Dana's mods, which
no longer ship, is needed). Nothing is installed and the game is never started.
  .venv/Scripts/python.exe -I tools/hodlib/test_modcheck.py"""
import glob
import io
import json
import os
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import hodmod, identity, luacheck, modcheck  # noqa: E402
from modloader import hodmods  # noqa: E402

FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def behaviour_mod(lua_text, mid="luatest"):
    m = {"format": "hodmod", "format_version": 1, "id": mid, "version": 1, "title": mid.title(),
         "uuid": identity.mint(), "needs": ["behaviour"],
         "behaviour": {"api": 1, "scripts": [{"id": "main", "lua": "files/behaviour/main.lua"}],
                       "families": ["wrexxial"]}}
    return hodmod.build_patch(m, {"files/behaviour/main.lua": lua_text.encode()})


def test_lua():
    print("-- the Lua check (the engine's own Lua 5.4.9)")
    if not luacheck.available():
        check(luacheck.check([("a", b"x(")]) is None, "no hodluac.exe: nothing checked (None)")
        print("   (tools/bin/luacheck/hodluac.exe not built: tools/luacheck/build.cmd; the rest of this part skipped)")
        return
    locals_ = lambda n: "".join("local v%d = %d\n" % (i, i) for i in range(n)).encode()
    cases = [("ok", b"local a = 1\nfunction on_tick(p) return a end\n", None),
             ("l200", locals_(200), None),
             ("l201", locals_(201), "l201:201: too many local variables (limit is 200)"),
             ("syntax", b"local x = = 1\n", "syntax:1:"),
             ("close", b"do local x <close> = nil end\n", "close:1: to-be-closed variables are not supported"),
             ("const", b"local x <const> = 1\n", None),
             ("nest60", b"local t = " + b"{" * 60 + b"}" * 60, None),
             ("nest70", b"local t = " + b"{" * 70 + b"}" * 70, "nest70: C stack overflow"),
             ("goto", b"goto nowhere\n", "goto:2: no visible label 'nowhere'"),
             ("bigstr", b"local s = '" + b"a" * (64 * 1024 + 1) + b"'\n", "bigstr:")]
    for sid, text, want in cases:
        got = luacheck.check([(sid, text)])
        check(got == [] if want is None else (len(got) == 1 and got[0].startswith(want)),
              "%s: %s (%s)" % (sid, "loads" if want is None else "refused", got))
    got = luacheck.check([(sid, text) for sid, text, _ in cases])
    check(len(got) == sum(w is not None for _, _, w in cases) and all(":" in m for m in got),
          "several scripts at once: one message for each that fails, named")
    n = 0
    for path in sorted(glob.glob(os.path.join(TOOLS, "modloader", "mods", "*.hodmod"))):
        p = hodmod.Patch(path)
        sc = luacheck.lua_scripts(p)
        n += len(sc)
        check(luacheck.check(sc) == [], "built-in %s: its %d Lua script(s) load" % (p.id, len(sc)))
    check(n >= 1, "%d built-in scripts checked" % n)
    nathan = os.path.join(TOOLS, "modloader", "mods", "nathan.hodmod")   # (Dana's mods no longer ship: 2026-12-02)
    dss = dict(luacheck.lua_scripts(hodmod.Patch(nathan))).get("dss") if os.path.isfile(nathan) else None
    if dss is not None:
        top = b"local extra_%d = 0\n"
        k = next((k for k in range(1, 260) if luacheck.check([("dss", b"".join(top % i for i in range(k)) + dss)])), None)
        check(k is not None and "too many local variables" in luacheck.check(
            [("dss", b"".join(top % i for i in range(k)) + dss)])[0],
            "Nathan's dss.lua: %s more top-level local(s) and it no longer loads (Lua's 200-local limit)" % k)
    print("-- Add refuses a mod whose script won't load")
    tmp = tempfile.mkdtemp()
    store = {}
    M = hodmods.Mods(os.path.join(tmp, "b"), os.path.join(tmp, "d"), lambda n, x: store.get(n, x),
                     lambda n, v: store.__setitem__(n, v), lambda c: None, None, lambda c: [])
    os.makedirs(os.path.join(tmp, "b"))
    try:
        M.add(behaviour_mod(locals_(201).decode(), "toomany"))
        check(False, "201 locals: Add refused")
    except hodmod.PatchError as e:
        check("won't load" in str(e) and "main:201: too many local variables" in str(e), "201 locals: Add refused (%s)" % e)
    r = M.add(behaviour_mod("local a = 1\n", "fine"))
    check(r["id"] == "fine" and os.path.isfile(os.path.join(tmp, "d", "hodmods", "fine.hodmod")), "a script that loads: added")


def test_with_hashes():
    print("-- build-hashes writes the hashes back (no game needed)")
    z = "0" * 64
    m = {"format": "hodmod", "format_version": 1, "id": "hashme", "version": 1, "title": "Hash me",
         "uuid": identity.mint(), "needs": ["file-overlay", "table-edit"],
         "overlays": [{"id": "chest", "target": "data/stage/stage00_01_set.dat", "expect_sha256": z, "sha256": z,
                       "build": {"kind": "chest-items", "params": {"style": 5, "remove": [[3, 133]]}}},
                      {"id": "chest2", "target": "data/stage/stage00_01_set.dat", "expect_sha256": z, "sha256": z,
                       "build": {"kind": "chest-items", "params": {"style": 4, "add": [[3, 1, 5]]}}}]}
    data = hodmod.build_patch(m, {"files/readme.txt": b"kept"})
    rec = {("overlay", "chest"): {"expect_sha256": "a" * 64, "sha256": "b" * 64},
           ("overlay", "chest2"): {"expect_sha256": "b" * 64, "sha256": "c" * 64}}
    new, n = modcheck.with_hashes(data, rec)
    got = json.loads(zipfile.ZipFile(io.BytesIO(new)).read("hodmod.json"))
    check(n == 4 and [(o["expect_sha256"], o["sha256"]) for o in got["overlays"]] ==
          [("a" * 64, "b" * 64), ("b" * 64, "c" * 64)], "both overlays get their expect_sha256 and sha256 (%d)" % n)
    check(zipfile.ZipFile(io.BytesIO(new)).read("files/readme.txt") == b"kept" and
          {k: v for k, v in got.items() if k != "overlays"} == {k: v for k, v in m.items() if k != "overlays"},
          "every other file and key kept")
    hodmod.Patch(new)
    check(modcheck.with_hashes(new, rec)[1] == 0, "again: nothing to change")


def test_game():
    exe = os.path.join(REPO, "recomps", "wrexxial", "game", "harmonyrecomp.exe")
    if not os.path.isfile(exe):
        print("-- (the dev Wrexxial game is not here: the check / build-hashes run on it is skipped)")
        return
    print("-- check and build-hashes on the dev game: a chest mod with zero hashes (Dana's 20 overlays)")
    tmp = tempfile.mkdtemp()
    z = "0" * 64
    target = "data/stage/stage00_01_set.dat"
    m = {"format": "hodmod", "format_version": 1, "id": "zerohash", "version": 1, "title": "Zero hashes",
         "uuid": identity.mint(), "needs": ["file-overlay", "table-edit"],
         "overlays": [{"id": "a", "target": target, "expect_sha256": z, "sha256": z,
                       "build": {"kind": "chest-items", "params": {"style": 4, "add": [[3, 1, 5]]}}},
                      {"id": "b", "target": target, "expect_sha256": z, "sha256": z,
                       "build": {"kind": "chest-items", "params": {"style": 4, "add": [[3, 2, 5]]}}}]}
    bad = os.path.join(tmp, "zerohash.hodmod")
    open(bad, "wb").write(hodmod.build_patch(m, {}))
    r = modcheck.run(bad, None, tmp, exe)
    diff, missing = modcheck.differences(r)
    check(r["result"]["status"] == "potential" and len(diff) == 4 and not missing,
          "zero hashes: potential, 4 hashes differ (%s)" % r["result"].get("reason"))
    out = os.path.join(tmp, "fixed.hodmod")
    rc = modcheck.main(["build-hashes", bad, "--out", out, "--game", exe, "--loader-data", tmp])
    r = modcheck.run(out, None, tmp, exe)
    diff, missing = modcheck.differences(r)
    fixed = json.loads(zipfile.ZipFile(out).read("hodmod.json"))["overlays"]
    check(rc == 0 and r["result"]["status"] == "compatible" and not diff and
          fixed[1]["expect_sha256"] == fixed[0]["sha256"] != fixed[0]["expect_sha256"],
          "build-hashes: compatible, every hash matches, the second overlay starts from the first's result (exit %d)" % rc)
    check(modcheck.main(["check", out, "--game", exe, "--loader-data", tmp]) == 0, "check on it: exit 0")


def main():
    test_lua()
    test_with_hashes()
    test_game()
    print()
    print("%d failed" % len(FAILS) if FAILS else "all passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
