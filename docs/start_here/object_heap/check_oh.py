"""Offline checks of the object memory part of sound-heap.hodmod (Bigger sound and object memory): parse, loader check per build and option, pattern-only resolve, listing."""
import os, sys, copy
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "modloader"))
from hodlib import hodmod
import make_hodmods as mh

MOD = os.path.join(ROOT, "tools", "modloader", "mods", "sound-heap.hodmod")
p = hodmod.Patch(MOD)
print("parsed:", p.id, "v%d" % p.m["version"], "options", [(o["id"], [c["value"] for c in o["choices"]]) for o in p.m["options"]])
fails = 0
for build, rel in mh.OBJECT_HEAP_BUILDS.items():
    exe = os.path.join(ROOT, rel)
    if not os.path.isfile(exe):
        print("  skip", build); continue
    for size in [str(m) for m in (mh.OBJECT_HEAP_STOCK_MIB,) + mh.OBJECT_HEAP_MIB]:
        r = hodmod.check(p, exe, None, {"objects": size}, set(hodmod.CAPABILITIES))
        ok = r["status"] == "compatible" and len(r["plan"]["early"]) == (2 if size == "24" else 3)
        fails += not ok
        print("  %-26s objects=%s  %s (%s)  build=%s" % (build, size, r["status"], r["reason"], r["build"]))
        for wid, rva, exp, val, g in r["plan"]["early"] if r["plan"] else []:
            e = hodmod.Exe(exe)
            assert e.read(rva, 4) == exp, wid
            print("     %-16s rva %X  %s -> %s" % (wid, rva, exp.hex(), val.hex()))
        # one write
        if r["plan"]:
            assert [w[0] for w in r["plan"]["early"]] == ["sound-heap/alloc", "sound-heap/size"] + ([] if size == "24" else ["object-heap/size"])
    # pattern only (as on a newer build the mod does not name): no known offset
    e = hodmod.Exe(exe)
    for g in p.m["groups"]:
        for w in g["writes"]:
            rva = hodmod.resolve_host(e, None, w)
            assert rva == w["target"]["rva"][build], (build, w["id"])
    print("     pattern-only resolve OK")
# the code-patch capability: an added (non built-in) copy must be refused
r = hodmod.check(p, os.path.join(ROOT, mh.OBJECT_HEAP_BUILDS[mh.WREXXIAL_060]), None, None,
                 set(hodmod.CAPABILITIES) - {"code-patch"})
print("without code-patch:", r["status"], "-", r["reason"])
fails += r["status"] != "incompatible"
# conflicts with the other built-in mods
others = [hodmod.Patch(os.path.join(mh.OUT, f)) for f in os.listdir(mh.OUT) if f.endswith(".hodmod")]
print("conflicts among built-ins:", hodmod.conflicts(others))
# a Dojutsu exe, if present: refused by family
doj = os.path.join(ROOT, r"runtime\release\HarmonyRecomp-windows-amd64\harmonyrecomp.exe")
if os.path.isfile(doj):
    r = hodmod.check(p, doj, None, None, set(hodmod.CAPABILITIES))
    print("dojutsu:", r["status"], "-", r["reason"])
# the loader's own listing
import hodmods
store = {}
m = hodmods.Mods(mh.OUT, os.path.join(os.environ["TEMP"], "oh_check_data"), lambda n, d: store.get(n, d),
                 lambda n, v: store.__setitem__(n, v), lambda cfg: None)
exe = os.path.join(ROOT, mh.OBJECT_HEAP_BUILDS[mh.WREXXIAL_060_SETUP])
for item in m.list({"exe": exe}):
    print("listed: %-24s %-12s %s" % (item["id"], item["status"], item["reason"]))
    if item["id"] == "sound-heap":
        print("   changes:", item["changes"])
print("FAILS:", fails)
