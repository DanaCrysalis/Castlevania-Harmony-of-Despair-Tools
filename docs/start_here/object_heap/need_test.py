"""A busy level's object memory need, offline: objheap helpers, the chapter manifest (read_manifest) and the Mod
Loader's Start rule (objheap.shortfall as start_setup uses it)."""
import json, os, sys, tempfile, zipfile
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import chapterpack, objheap

ok = True


def check(what, cond, got=None):
    global ok
    ok &= bool(cond)
    print(("ok  " if cond else "BAD ") + what + ("" if cond else "  (got %r)" % (got,)))


check("sizes come from the merged mod", objheap.sizes() == (32, 48, 64), objheap.sizes())
check("title", objheap.title() == "Bigger sound and object memory", objheap.title())
check("need_of: a size the mod offers", objheap.need_of(48) == 48 and objheap.need_of("64") == 64)
check("need_of: the game's own / unknown / junk -> 0", objheap.need_of(24) == 0 and objheap.need_of(40) == 0
      and objheap.need_of(None) == 0 and objheap.need_of("x") == 0 and objheap.need_of(-1) == 0)
mod = lambda size: {"id": "sound-heap", "title": "Bigger sound and object memory", "chosen": {"size": "32", "objects": size}}
check("shortfall: nothing needed", objheap.shortfall([("a", 0)], [mod("24")]) == "")
check("shortfall: set high enough", objheap.shortfall([("a", 48)], [mod("48")]) == "" and
      objheap.shortfall([("a", 48)], [mod("64")]) == "")
s = objheap.shortfall([("Level A", 48), ("Level B", 64), ("Level C", 32)], [mod("32")])
check("shortfall: too low names the chapters and the largest need", "Level A, Level B need 64 MiB" in s and "set to 32" in s, s)
check("shortfall: option unset counts as 24", "set to 24" in objheap.shortfall([("a", 32)], [{"id": "sound-heap", "chosen": {}}]))
check("shortfall: mod off is chapter_needs' job", objheap.shortfall([("a", 48)], []) == "")

# build -> .hodchapter -> read_manifest, with the example level (not installed: built into a scratch folder)
from hodlib import build_package
proj = json.load(open(os.path.join(ROOT, "examples", "Example Castle.json"), encoding="utf-8"))
with tempfile.TemporaryDirectory() as td:
    for val, want in ((48, 48), (40, 0), (None, 0)):
        pj = dict(proj, package=20, chapter=12, stage="stage20_00")
        if val is not None:
            pj["object_memory_mib"] = val
        r = build_package.build(pj, install=False, out_dir=os.path.join(td, "b%s" % val))
        check("build object_memory_mib=%r -> needs %r" % (val, want), r["needs_object_heap_mib"] == want and
              ((objheap.MOD_ID in r["needs_hodmods"]) == bool(want)), (r["needs_object_heap_mib"], r["needs_hodmods"]))
        out = os.path.join(td, "t%s%s" % (val, chapterpack.EXT))
        chapterpack.export_package(r["path"], os.path.join(r["path"], r["content_id"] + ".header"), out, {
            "title": "t", "package": int(pj["package"]), "stage": r["stage"], "map": r["stage"].replace("stage", "map", 1),
            "music": [], "needs_hodmods": r["needs_hodmods"],
            **({"needs_object_heap_mib": r["needs_object_heap_mib"]} if r["needs_object_heap_mib"] else {})})
        info = chapterpack.read_manifest(out)
        check("  .hodchapter reads back %r, format %d" % (want, info["format"]), info["needs_object_heap_mib"] == want and
              ((objheap.MOD_ID in info["needs_hodmods"]) == bool(want)) and (info["format"] >= 9 or not want),
              (info["needs_object_heap_mib"], info["needs_hodmods"], info["format"]))
print("OK" if ok else "FAILED")
