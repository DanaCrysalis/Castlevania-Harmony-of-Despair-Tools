"""Nathan's module code (tools/nathanmodule).

  .venv/Scripts/python.exe -I tools/nathanmodule/test_nathanmodule.py [--headers <folder>] [--build]

Always: nathanmodule.py's balance header (Dana's numbers), the headers() / write_headers() / extra() checks and
patch_stubs on a synthetic plain XEX2. With the Wrexxial build tree (its compiler, flags and SDK headers) and the
generated headers (--headers, default work/nathan_module_n3/headers): test/test_nathanmodule.cpp, which compiles
src/nathan_module.cpp against fake game functions and checks the port's changes, built in a temporary folder and run.
With --build as well: Nathan's library built by playermodule.build with nathanmodule.extra() (package 15's
dllSimon.dll from the game in use; into work/player_modules/n3_test_out, removed afterwards).
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)

import nathanmodule as nm   # noqa: E402

FAILS = []


def check(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, text):
    try:
        fn()
    except nm.NathanModuleError as e:
        check(text in str(e), "%s (%s)" % (what, e))
        return
    check(False, what + " (no error)")


def fake_xex(nathan=b"\0" * 0x200):
    """A plain XEX2 with a PE image at 0x1000 holding .text and .nathan (as Dana's module lays them out)."""
    pe = bytearray(0x2E000)
    struct.pack_into("<HHI", pe, 0, 0x5A4D, 0, 0)
    struct.pack_into("<I", pe, 0x3C, 0x80)
    nt = 0x80
    pe[nt:nt + 4] = b"PE\0\0"
    struct.pack_into("<HH", pe, nt + 4, 0x1F2, 2)
    struct.pack_into("<H", pe, nt + 20, 0xE0)
    sec = nt + 24 + 0xE0
    for i, (name, va, size) in enumerate(((b".text", 0x10000, 0x1BED4), (b".nathan", 0x2C000, 0x200))):
        s = sec + i * 40
        pe[s:s + 8] = name.ljust(8, b"\0")
        struct.pack_into("<IIII", pe, s + 8, size, va, size, va)
    pe[0x2C000:0x2C200] = nathan
    head = bytearray(0x1000)
    head[0:4] = b"XEX2"
    struct.pack_into(">I", head, 8, 0x1000)
    return bytes(head + pe)


def pure():
    h = nm.balance_header()
    check("constexpr float kMercuryMp[10]={2,1,2,2,2,2,3,3,5,10};" in h and "kCrashCost[7]={10,15,20,25,15,20,15}" in h
          and "kUranusCost[10]={40,30,25,25,50,20,25,50,25,25}" in h, "balance header: Dana's costs at scale 0.25")
    check("kTackleMp=15.0f, kTacklePower=1.75f" in h and "kMpRegenPerSecond=2.0f;" in h and h.endswith("}\n"),
          "balance header: tackle, MP regeneration")
    check(nm.cost(6) == 2 and nm.cost(2) == 1 and nm.cost(0) == 0 and nm.cost(40) == 10, "cost: max(1, ceil(v/4))")
    art = {n: "namespace harmony::nathan {}\n" for n in nm.ART_HEADERS}
    body = {n: "namespace harmony::nathan {}\n" for n in nm.BODY_HEADERS}
    texts = nm.headers(art, body)
    check(set(texts) == set(nm.HEADERS), "headers: every header the module includes")
    raises(lambda: nm.headers(dict(art, **{"nathan_uranus_assets.h": "junk"}), body), "a broken art header refused",
           "nathan_uranus_assets.h")
    raises(lambda: nm.headers(art, {}), "no tackle header refused", "nathan_tackle_assets.h")
    tmp = tempfile.mkdtemp()
    try:
        raises(lambda: nm.extra(tmp), "extra: missing headers refused", "lack")
        nm.write_headers(tmp, texts)
        e = nm.extra(tmp)
        check(e["sources"] == [os.path.join(nm.SRC, "nathan_module.cpp")] and tmp in e["includes"]
              and e["functions"] == nm.STUBS and e["header_define"] == "NATHAN_MODULE_HEADER", "extra: source, includes, stubs")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    x = fake_xex()
    y = nm.patch_stubs(x)
    check(len(y) == len(x) and y[0x1000 + 0x2C160:0x1000 + 0x2C164] == nm.BLR and y[0x1000 + 0x2C170:0x1000 + 0x2C174] == nm.BLR
          and sum(a != b for a, b in zip(x, y)) == 6, "patch_stubs: two blr at .nathan +0x160 / +0x170, nothing else")
    check(nm.patch_stubs(y) == y, "patch_stubs: again, the same bytes")
    used = bytearray(0x200)
    used[0x160:0x164] = b"\x38\x60\x00\x01"
    raises(lambda: nm.patch_stubs(fake_xex(bytes(used))), "stub bytes in use refused", "in use")
    raises(lambda: nm.patch_stubs(x, 0x83700000), "another image base refused", "image base")


def harness(headers):
    from hodlib import enemymodule
    why = enemymodule.available("wrexxial")
    if why or not os.path.isdir(headers):
        print("(no Wrexxial build tree or no generated headers (%s): the C++ harness was skipped)" % (why or headers))
        return
    p = enemymodule.profile("wrexxial")
    ref = enemymodule.reference_commands(p)
    env = dict(enemymodule.msvc_env(p))
    compiler = '"%s"' % p["compiler"] if p["source"] == "kit" else ref["compiler"]
    comp = ref["comp"]
    includes = enemymodule._remap(enemymodule._ninja_unescape(comp["INCLUDES"]), p)
    flags = enemymodule._strip_pch(enemymodule._ninja_unescape(comp["FLAGS"]))
    defines = enemymodule._ninja_unescape(comp["DEFINES"])
    tmp = tempfile.mkdtemp()
    try:
        exe = os.path.join(tmp, "test_nathanmodule.exe")
        cmd = '%s %s %s -I"%s" -I"%s" -I"%s" %s -fuse-ld=lld -o "%s" "%s" -lkernel32' % (
            compiler, defines, includes, os.path.join(HERE, "test").replace("\\", "/"), nm.SRC.replace("\\", "/"),
            headers.replace("\\", "/"), flags.replace("-c ", ""), exe, os.path.join(HERE, "test", "test_nathanmodule.cpp"))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=tmp)
        if r.returncode:
            check(False, "harness compile:\n%s" % (r.stderr or r.stdout)[-3000:])
            return
        r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
        print(r.stdout.rstrip())
        check(r.returncode == 0, "the C++ harness (test/test_nathanmodule.cpp)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build(headers):
    from hodlib import enemymodule, library, playermodule, xexclone
    why = enemymodule.available("wrexxial")
    src = os.path.join(library.CONTENT, "2DFBA40020122B64483033DAAF9ABDCA3D88E1CB58", "data", "player", "dllSimon.dll")
    if why or not os.path.isfile(src) or not os.path.isdir(headers):
        print("(no clone tools, package 15 or headers here: the build was skipped)")
        return
    out = os.path.join(REPO, "work", "player_modules", "n3_test_out")
    work = os.path.join(REPO, "work", "player_modules", "n3_test_work")
    try:
        with open(src, "rb") as f:
            data, _ = xexclone.build(f.read())
        os.makedirs(out, exist_ok=True)
        dll = os.path.join(out, "dllTest12.in.dll")
        with open(dll, "wb") as f:
            f.write(data)
        info = playermodule.build("wrexxial", dll, out, work=work, log=lambda s: None, extra=nm.extra(headers))
        check(info["functions"][-2:] == ["0x836EC160", "0x836EC170"] and info["extra_sources"] == ["nathan_module.cpp"]
              and info["runtime_check"] == "checked" and os.path.isfile(os.path.join(out, playermodule.LIBRARY)),
              "build: Nathan's library with the DSS code, the stubs generated, the runtime imports checked")
        with open(dll, "rb") as f:
            check(f.read() == data, "build: the guest module itself is not changed (only codegen's copy has the stubs)")
    except (enemymodule.ModuleBuildError, xexclone.XexCloneError, nm.NathanModuleError, OSError) as e:
        check(False, "build: %s" % e)
    finally:
        shutil.rmtree(out, ignore_errors=True)
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    if "--headers" in sys.argv and sys.argv.index("--headers") + 1 >= len(sys.argv):
        sys.exit("usage: python -I test_nathanmodule.py [--headers <folder>] [--build]")
    hdr = sys.argv[sys.argv.index("--headers") + 1] if "--headers" in sys.argv else \
        os.path.join(REPO, "work", "nathan_module_n3", "headers")
    pure()
    harness(hdr)
    if "--build" in sys.argv:
        build(hdr)
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
