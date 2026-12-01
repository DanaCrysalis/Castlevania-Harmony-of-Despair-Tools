import copy, os, sys
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
import make_hodmods
from hodlib import hodmod

base = make_hodmods.charlotte_triple_jump()
exe = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
ok = 0
total = 0


def expect(name, cond):
    global ok, total
    total += 1
    ok += bool(cond)
    print("PASS" if cond else "FAIL", name)


def parse(m):
    try:
        return hodmod.Patch(hodmod.build_patch(m)), None
    except hodmod.PatchError as e:
        return None, str(e)


p, err = parse(base)
expect("the mod parses", p is not None)
expect("the mod checks compatible", hodmod.check(p, exe, allowed={"code-patch"})["status"] == "compatible")

# 1. a long write on a host-aob target (not found through a function) is still refused
m = copy.deepcopy(base)
w = m["groups"][0]["writes"][0]
w["target"] = {"kind": "host-aob", "aob": w["target"]["aob"], "occurrence": 1, "of": 1, "offset": 0, "rva": {}}
p2, err = parse(m)
expect("57-byte change on host-aob refused (%s)" % err, p2 is None and "1 to 4" in (err or ""))

# 2. a 4-byte change on host-aob still parses
m = copy.deepcopy(base)
w = m["groups"][0]["writes"][2]   # allow: one byte, host-module-func; make a host-aob one of it
w["target"] = {"kind": "host-aob", "aob": "8886270100007472", "occurrence": 1, "of": 1, "offset": 6, "rva": {}}
p2, err = parse(m)
expect("1-byte change on host-aob still parses", p2 is not None)

# 3. more than 64 bytes refused
m = copy.deepcopy(base)
w = m["groups"][0]["writes"][0]
w["expect"] = w["expect"] + "00" * 8
w["write"] = w["write"] + "00" * 8
p2, err = parse(m)
expect("over 64 bytes refused (%s)" % err, p2 is None)

# 4. a write that would run past its function's end fails the check
lib, e = hodmod.module_library(exe, "dllcharlotte.dll")
h = e.host_func(0x831CCE90, hodmod.MODULES["dllcharlotte.dll"][2])
b, end = e.func_range(h)
tail = e.read(end - 8, 16)          # the last 8 bytes of the function and the first 8 after it
m = copy.deepcopy(base)
w = m["groups"][0]["writes"][0]
w["target"]["aob"] = e.read(end - 8, 8).hex()
w["target"]["offset"] = 0
w["target"]["of"] = len(e.find(hodmod._aob(w["target"]["aob"], "x"), b, end))
w["expect"] = tail.hex()
w["write"] = tail[:4].hex() + "90" * 4 + tail[8:].hex()
p2, err = parse(m)
if p2 is None:
    expect("past-end test manifest parses (%s)" % err, False)
else:
    res = hodmod.check(p2, exe, allowed={"code-patch"})
    expect("write past the function end refused (%s)" % res["reason"], res["status"] != "compatible"
           and ("inside function" in res["reason"] or "found" in res["reason"]))

# 5. a write running from one function into the next one that touches it (func_range joins those) is refused
funcs = e._funcs[hodmod.MODULES["dllcharlotte.dll"][2]]
by_host = {hv: g for g, hv in funcs.items()}
pair = None
for g, hv in sorted(funcs.items()):
    r = e.func_range(hv)
    if r and r[0] == hv:
        nxt = [s for s in by_host if r[0] < s < r[1]]
        if nxt:
            pair = (g, hv, min(nxt)); break
expect("found two touching functions to test with", pair is not None)
if pair:
    g, hv, nxt = pair
    m = copy.deepcopy(base)
    w = m["groups"][0]["writes"][0]
    start = nxt - 8
    w["target"]["guest_func"] = "0x%08X" % g
    w["target"]["aob"] = e.read(start, 8).hex()
    w["target"]["offset"] = 0
    w["target"]["of"] = len(e.find(hodmod._aob(w["target"]["aob"], "x"), *e.func_range(hv)))
    old = e.read(start, 16)
    w["expect"] = old.hex()
    w["write"] = old[:4].hex() + "90" * 8 + old[12:].hex()
    p2, err = parse(m)
    res = hodmod.check(p2, exe, allowed={"code-patch"}) if p2 else {"status": "?", "reason": err}
    expect("write into the touching next function refused (%s; sub_%08X -> host %X)" % (res["reason"], g, nxt),
           res["status"] != "compatible" and "inside function" in res["reason"])

print("%d/%d passed" % (ok, total))
