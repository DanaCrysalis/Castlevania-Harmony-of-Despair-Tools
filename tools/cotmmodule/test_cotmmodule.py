"""The CotM enemy modules' code (tools/cotmmodule).

  .venv/Scripts/python.exe -I tools/cotmmodule/test_cotmmodule.py [--build] [--only NAME[,NAME...]]

Always: cotmmodule.py's tables (Dana's 26 overrides and the port's one moved into our clone slots by moduleclone.from_dana; each source
overrides exactly its module's functions, at its own slot), the port's rules read off the sources (no thread_local, no
files next to the exe, nothing at namespace scope that needs dynamic initialisation, no address of Dana's left in the
code), extra() against enemymodule.check_extra, and the exe guard's words (cotm_common.h kExeWords) against the
recompiled game's own disassembly when the Wrexxial build tree is here. With the Wrexxial build tree (its compiler,
flags and SDK headers): test/test_cotmmodule.cpp, which compiles all ten sources against fake game functions and checks
their logic, built in a temporary folder and run. With --build as well: each module cloned from the player's own DLC
(moduleclone.clone_all, the game in use) and its host library built by moduleclone.build_module with extra(name)
(Wrexxial's profile; into work/cotm_modules_test, removed afterwards with the build folders it made). Without the
toolchain, the build tree or the DLC, those parts say so and are skipped.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)

import cotmmodule as cm   # noqa: E402
from hodlib import enemymodule, moduleclone   # noqa: E402

PROFILE = "wrexxial"
GENERATED = os.path.join(REPO, "recomps", "wrexxial", "HarmonyRecomp", "generated", "default")
FAILS = []


def check(cond, what):
    print("%s  %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def code_only(text):
    """The text without // comments and string literals (what the compiler sees as code)."""
    text = re.sub(r'"(?:\\.|[^"\\])*"', '""', text)
    return re.sub(r"//[^\n]*", "", text)


def pure():
    port = sum(len(v) for v in cm.PORT_OVERRIDES.values())
    check(cm.count() == 27 and port == 1 and cm.count() - port == 26 and set(cm.MODULES) == set(moduleclone.MODULES),
          "27 overrides over the ten modules (Dana's 26 and the port's Cerberus factory)")
    check(all(a in [d for d, _w in cm.MODULES[n][1]] for n, v in cm.PORT_OVERRIDES.items() for a in v),
          "the port's overrides are in MODULES")
    for name in cm.MODULES:
        src = read(cm.source(name))
        code = code_only(src)
        slot = moduleclone.MODULES[name]["slot"]
        ours = [a for a, _d, _w in cm.overrides(name)]
        check(all(slot <= a < slot + 0x100000 for a in ours) and
              all(a - slot == d - moduleclone.MODULES[name]["dana"][1] for a, d, _w in cm.overrides(name)),
              "%s: Dana's addresses moved into slot 0x%08X" % (name, slot))
        defined = set(int(x, 16) for x in re.findall(r"REX_EXTERN\(sub_([0-9A-F]{8})\)", code))
        imported = set(int(x, 16) for x in re.findall(r"REX_EXTERN\(__imp__sub_([0-9A-F]{8})\)", code))
        bank = {moduleclone.from_dana("DLL_Cerbs", 0x8BF13F90)} if name == "DLL_Cerbs" else set()
        check(defined == set(ours) and imported == set(ours) - bank,
              "%s: overrides exactly %s" % (name, ", ".join("%08X" % a for a in ours)))
        m = re.search(r"constexpr uint32_t kBase = (0x[0-9A-F]{8});", code)
        check(m and int(m.group(1), 16) == slot and "static_assert(REX_IMAGE_BASE == kBase" in code,
              "%s: kBase is its slot, checked against the generated header" % name)
        left = re.findall(r"0x(?:89[34]|85[789A]|8BF)[0-9A-Fa-f]{5}", code)
        check(not left, "%s: no address of Dana's modules left in the code%s" % (name, (" (%s)" % left) if left else ""))
    # the module data Dana's code names (the game's allocator / free globals, Cerberus's bank name), moved
    data = {"DLL_PWorm": (0x893B14A4, 0x893B14A8), "DLL_Cerbs": (0x8BF31564, 0x8BF31568, 0x8BF02D4C),
            "DLL_SBomb": (0x894314A4, 0x894314A8)}
    for name in cm.MODULES:
        offs = sorted(int(x, 16) for x in re.findall(r"kBase \+ (0x[0-9A-F]+)", code_only(read(cm.source(name)))))
        want = sorted(moduleclone.from_dana(name, a) - moduleclone.MODULES[name]["slot"] for a in data.get(name, ()))
        check(offs == want, "%s: its module data at Dana's offsets (%s)" % (name, ", ".join("+0x%X" % o for o in offs) or "none"))
    texts = {n: read(os.path.join(cm.SRC, n)) for n in os.listdir(cm.SRC)}
    for n, t in sorted(texts.items()):
        code = code_only(t)
        bad = [w for w in ("thread_local", "ifstream", "std::mutex", "recursive_mutex", "GetExecutableFolder",
                           "REX_KERNEL_MEMORY", "8224C478") if w in code]
        bad += re.findall(r"\bstatic\s+(?:const\s+)?std::\w+", code)
        # (namespace-scope objects of class type that need a constructor: the module's state is a heap object)
        bad += re.findall(r"^(?:inline\s+)?std::(?:unordered_map|unordered_set|vector|mt19937|string|atomic<int>\s+g_logged)"
                          r"[^;(]*\s+g_\w+", code, re.M)
        check(not bad, "%s: no thread_local, no tuning file, no dynamic initialisation%s" % (n, (" (%s)" % bad) if bad else ""))
    for name in cm.MODULES:
        e = cm.extra(name)
        try:
            ok = enemymodule.check_extra(e, moduleclone.guest_dir(name), name, moduleclone.MODULES[name]["slot"])
            check(ok["sources"] == [cm.source(name)] and ok["header_define"] == cm.HEADER_DEFINE and
                  len(ok["functions"]) == len(cm.MODULES[name][1]), "%s: extra() passes enemymodule.check_extra" % name)
        except enemymodule.ModuleBuildError as ex:
            check(False, "%s: extra() refused: %s" % (name, ex))
    try:
        cm.source("DLL_Nope")
        check(False, "an unknown module refused")
    except cm.CotmModuleError:
        check(True, "an unknown module refused")
    exe_words()


# ---- the exe guard's words against the recompiled game's disassembly
def _reg(s):
    return int(s.strip().lstrip("r"))


def encode(asm):
    """The word of one instruction of the few forms the guard table uses (the generated code's own spelling)."""
    op, _, args = asm.strip().partition(" ")
    a = [x.strip() for x in args.split(",")] if args else []

    def disp(x):
        m = re.fullmatch(r"(-?\d+)\((r\d+)\)", x)
        return int(m.group(1)) & 0xFFFF, _reg(m.group(2))
    if op == "mflr":
        return 0x7C0802A6 | _reg(a[0]) << 21
    if op == "mr":
        s = _reg(a[1])
        return 0x7C000378 | s << 21 | _reg(a[0]) << 16 | s << 11
    if op == "lis":
        return 0x3C000000 | _reg(a[0]) << 21 | (int(a[1], 0) & 0xFFFF)
    if op == "li":
        return 0x38000000 | _reg(a[0]) << 21 | (int(a[1], 0) & 0xFFFF)
    if op in ("lwz", "stwu"):
        d, ra = disp(a[1])
        return (0x80000000 if op == "lwz" else 0x94000000) | _reg(a[0]) << 21 | ra << 16 | d
    if op == "cmplwi":
        return 0x28000000 | int(a[0][2:]) << 23 | _reg(a[1]) << 16 | (int(a[2], 0) & 0xFFFF)
    if op == "cmplw":
        return 0x7C000040 | int(a[0][2:]) << 23 | _reg(a[1]) << 16 | _reg(a[2]) << 11
    if op == "add":
        return 0x7C000214 | _reg(a[0]) << 21 | _reg(a[1]) << 16 | _reg(a[2]) << 11
    if op == "rlwinm":
        return (0x54000000 | _reg(a[1]) << 21 | _reg(a[0]) << 16 | int(a[2]) << 11 | int(a[3]) << 6 | int(a[4]) << 1)
    raise ValueError("no encoder for %r" % asm)


def guard_table():
    """[(address, word)] of cotm_common.h's kExeWords."""
    t = read(os.path.join(cm.SRC, "cotm_common.h"))
    body = t[t.index("kExeWords[] = {"):]
    body = body[:body.index("};")]
    rows = []
    for at, word in re.findall(r"\{(0x[0-9A-F]{8}), ([^}]+)\}", code_only(body)):
        m = re.fullmatch(r"BlWord\((0x[0-9A-F]+), (0x[0-9A-F]+)\)", word.strip())
        w = (0x48000001 | ((int(m.group(2), 16) - int(m.group(1), 16)) & 0x03FFFFFC)) if m else int(word.strip().rstrip("u"), 16)
        rows.append((int(at, 16), w))
    return rows


def exe_words():
    rows = guard_table()
    check(len(rows) == 33, "guard: 33 code words in kExeWords")
    # the handle table's resolve: hodai_engine.cpp's own (kResolve), as it checks them
    eng = read(os.path.join(TOOLS, "enemyai", "hodai_engine.cpp"))
    res = [int(x, 16) for x in re.findall(r"0x([0-9A-F]{8})u", eng[eng.index("kResolve[] = {"):eng.index("kFill[]")])]
    ours = [w for a, w in rows if 0x8225AE5C <= a < 0x8225AE5C + 4 * len(res)]
    check(ours == res[:len(ours)] and len(ours) == 7, "guard: the handle table words are hodai_engine.cpp's kResolve")
    if not os.path.isdir(GENERATED):
        print("(no Wrexxial build tree: the guard words were not checked against the game's disassembly)")
        return
    starts = {0x823C2D80, 0x823C29C8, 0x823C2468, 0x823C2720, 0x82487EF8, 0x8225AE50}
    found = {}
    for f in sorted(os.listdir(GENERATED)):
        if not f.endswith(".cpp") or "_recomp." not in f:
            continue
        text = read(os.path.join(GENERATED, f))
        for s in list(starts - set(found)):
            i = text.find("DEFINE_REX_FUNC(sub_%08X)" % s)
            if i >= 0:
                j = text.find("DEFINE_REX_FUNC(", i + 10)
                found[s] = re.findall(r"^\t// (.+)$", text[i:j if j > 0 else len(text)], re.M)
        if len(found) == len(starts):
            break
    check(len(found) == len(starts), "guard: every checked function is in the generated code")
    bad = []
    for at, word in rows:
        s = max(x for x in starts if x <= at)
        asm = found.get(s, [])[(at - s) // 4] if (at - s) // 4 < len(found.get(s, [])) else "?"
        try:
            if asm.startswith("bl "):
                want = 0x48000001 | ((int(asm[3:], 16) - at) & 0x03FFFFFC)
            else:
                want = encode(asm)
        except (ValueError, IndexError, AttributeError) as e:
            want = None
            asm += " (%s)" % e
        if want != word:
            bad.append("%08X: %08X is not '%s'" % (at, word, asm))
    check(not bad, "guard: each word is the recompiled game's own instruction%s" % (" (%s)" % "; ".join(bad) if bad else ""))


# ---- the C++ harness
def harness():
    why = enemymodule.available(PROFILE)
    if why:
        print("(no Wrexxial build tree (%s): the C++ harness was skipped)" % why)
        return
    p = enemymodule.profile(PROFILE)
    ref = enemymodule.reference_commands(p)
    env = dict(enemymodule.msvc_env(p))
    compiler = '"%s"' % p["compiler"] if p["source"] == "kit" else ref["compiler"]
    comp = ref["comp"]
    includes = enemymodule._remap(enemymodule._ninja_unescape(comp["INCLUDES"]), p)
    flags = enemymodule._strip_pch(enemymodule._ninja_unescape(comp["FLAGS"]))
    defines = enemymodule._ninja_unescape(comp["DEFINES"])
    tmp = tempfile.mkdtemp(prefix="cotmmodule_")
    try:
        exe = os.path.join(tmp, "test_cotmmodule.exe")
        cmd = '%s %s %s -I"%s" -I"%s" %s -fuse-ld=lld -o "%s" "%s" -lkernel32' % (
            compiler, defines, includes, os.path.join(HERE, "test").replace("\\", "/"), cm.SRC.replace("\\", "/"),
            flags.replace("-c ", ""), exe, os.path.join(HERE, "test", "test_cotmmodule.cpp"))
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=tmp)
        if r.returncode:
            check(False, "harness compile:\n%s" % (r.stderr or r.stdout)[-4000:])
            return
        warn = [ln for ln in (r.stderr or "").splitlines() if "warning:" in ln and "cotmmodule" in ln]
        if warn:
            print("(compiler warnings in the module sources:)\n  " + "\n  ".join(warn[:20]))
        r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
        print(r.stdout.rstrip())
        check(r.returncode == 0, "the C++ harness (test/test_cotmmodule.cpp)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- the ten host libraries
def build(names):
    from hodlib import library
    why = enemymodule.available(PROFILE)
    read_dlc = moduleclone.content_reader(library.CONTENT)
    if why or any(read_dlc(moduleclone.template_source(t)) is None for t in moduleclone.TEMPLATES):
        print("(no clone tools or no official DLC 02 / 04 here: the module builds were skipped)")
        return
    out = os.path.join(REPO, "work", "cotm_modules_test")
    works = [os.path.join(REPO, "work", "enemy_modules", PROFILE, n) for n in names]
    existed = [w for w in works if os.path.exists(w)]
    try:
        clones = moduleclone.clone_all(read_dlc, names=names)
        os.makedirs(out, exist_ok=True)
        for name in names:
            xex = os.path.join(out, name + ".in.dll")
            with open(xex, "wb") as f:
                f.write(clones[name][0])
            try:
                info = moduleclone.build_module(PROFILE, name, xex, out, extra=cm.extra(name), log=lambda s: None)
                want = ["0x%08X" % a for a, _d, _w in cm.overrides(name)]
                check(info["extra_sources"] == [os.path.basename(cm.source(name))] and info["extra_functions"] == want
                      and info["guest_path"] == moduleclone.guest_path(name) and not info["ai_engine_built_in"]
                      and info["image_base"] == "0x%08X" % moduleclone.MODULES[name]["slot"]
                      and os.path.isfile(os.path.join(out, "harmonyrecomp_%s.dll" % name)),
                      "build %s: its library with %s, the overrides generated" % (name, info["extra_sources"][0]))
            except (enemymodule.ModuleBuildError, cm.CotmModuleError) as e:
                check(False, "build %s: %s" % (name, str(e)[-3000:]))
    except (moduleclone.ModuleCloneError, OSError) as e:
        check(False, "clone: %s" % e)
    finally:
        shutil.rmtree(out, ignore_errors=True)
        for w in works:
            if w not in existed:
                shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(cm.MODULES)
    pure()
    harness()
    if "--build" in sys.argv:
        build(only)
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
