"""Music zones outside the game: zones are cleaned as the build and the loader clean them, the built-in .hodmod matches
its maker, installed packages are read for their zones, a level's build carries them, packs the tracks they play and
needs the mod, its chapter carries them, and the Mod Loader writes the mod's data file. Nothing is installed.
  .venv/Scripts/python.exe -I tools/hodlib/test_musiczones.py"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import build_package, chapterpack, hodmod, musiczones, version  # noqa: E402
from hodlib.stage import StageDef  # noqa: E402
from modloader import hodmods  # noqa: E402
import make_hodmods  # noqa: E402

out = []


def ok(what, cond, detail=""):
    out.append((what, bool(cond), detail))


Z = {"x": 256, "y": 192, "w": 512, "h": 384, "cue": "BGM_DLC01_05"}

# ---------------------------------------------------------------- cleaning
ok("a good zone is kept as it is", musiczones.clean_zones([Z]) == [Z])
ok("extra keys go", musiczones.clean_zones([dict(Z, note="x")]) == [Z])
bad = [dict(Z, x=1.5), dict(Z, w=0), dict(Z, x=-16), dict(Z, x=0x4000 - 8, w=16), dict(Z, cue="bad name"),
       dict(Z, cue="A" * 32), dict(Z, cue=""), dict(Z, y=True), "zone", None, {k: v for k, v in Z.items() if k != "cue"}]
ok("bad zones are left out", musiczones.clean_zones(bad + [Z]) == [Z], musiczones.clean_zones(bad + [Z]))
for b in bad:
    try:
        musiczones.clean_zones([Z, b], strict=True)
        ok("strict refuses %r" % (b,), False)
    except ValueError as e:
        ok("strict refuses %r, naming zone 2" % (b,), "music zone 2" in str(e), str(e))
ok("not a list: none", musiczones.clean_zones({"x": 1}) == [] and musiczones.clean_zones(None) == [])
ok("at most 64", len(musiczones.clean_zones([Z] * 70)) == musiczones.MAX_ZONES)
try:
    musiczones.clean_zones([Z] * 65, strict=True)
    ok("strict refuses 65", False)
except ValueError as e:
    ok("strict refuses 65", "at most 64" in str(e), str(e))
ok("the tracks, in order, each once", musiczones.cues([Z, dict(Z, cue="B"), Z]) == ["BGM_DLC01_05", "B"])
ok("a project's zones", musiczones.project_zones({"music_zones": [Z, 5]}) == [Z] and musiczones.project_zones(None) == [])

# ---------------------------------------------------------------- the built-in mod
m, files = make_hodmods.music_zones()
p = hodmod.parse_manifest(m, names=list(files))
ok("the mod parses: behaviour, a computed data file", p["needs"] == ["behaviour"] and
   p["behaviour"]["data"] == [{"name": "zones", "computed": "music-zones"}])
built = os.path.join(TOOLS, "modloader", "mods", "music-zones.hodmod")
bp = hodmod.Patch(built)
ok("its built file matches the maker", bp.m["behaviour"] == p["behaviour"] and bp.m["version"] == m["version"]
   and bp.files.get(make_hodmods.MUSIC_ZONES_SCRIPT) == files[make_hodmods.MUSIC_ZONES_SCRIPT])
shipped = json.load(open(os.path.join(TOOLS, "modloader", "mods", "shipped.json"), encoding="utf-8"))
ok("it ships", "music-zones" in json.dumps(shipped))
try:
    hodmod.parse_manifest(dict(m, behaviour=dict(m["behaviour"], data={"zones": {"computed": "nope"}})), names=list(files))
    ok("an unknown computed id is refused", False)
except hodmod.PatchError:
    ok("an unknown computed id is refused", True)

# ---------------------------------------------------------------- installed packages
tmp = tempfile.mkdtemp()
try:
    def pkg(folder, stage, n, meta_name, meta):
        d = os.path.join(tmp, folder, "data", "stage")
        os.makedirs(d)
        sd = StageDef(stage, stage.replace("stage", "map"), 1, 0, 0, 0, 0, 0, "BGM_1_1", "")
        open(os.path.join(d, "stage%02d_def.dat" % n), "wb").write(sd.serialize())
        json.dump(meta, open(os.path.join(tmp, folder, meta_name), "w"))
    pkg("HoDMod_05", "stage05_00", 5, "mod.json", {"music_zones": [Z]})
    pkg("HoDMod_06", "stage06_00", 6, "mod.json", {"music_zones": [dict(Z, cue="no good")]})
    pkg("HoDMod_07", "stage07_00", 7, "mod.json", {})
    pkg("HoDEditor_31", "stage31_99", 31, "editor_project.json", {"music_zones": [Z, dict(Z, x=0, cue="BGM_1_B1")]})
    pkg("HoDMod_08.abc.old", "stage08_00", 8, "mod.json", {"music_zones": [Z]})   # (a swapped-out old install)
    os.makedirs(os.path.join(tmp, "HoDMod_09"))
    open(os.path.join(tmp, "HoDMod_09", "mod.json"), "w").write("{broken")
    got = musiczones.computed(tmp)
    ok("installed packages' zones by stage", got == {"stages": {"stage05_00": [Z], "stage31_99": [Z, dict(Z, x=0, cue="BGM_1_B1")]}},
       got)
    ok("no folder: none", musiczones.computed(os.path.join(tmp, "nope")) == {"stages": {}}
       and musiczones.zones_from_content(None) == {})
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- the Mod Loader's data file
mod = {"id": "music-zones", "title": "Music zones", "chosen": {}, "check": {"plan": {"features": ["behaviour"]}}, "patch": bp}
try:
    hodmods.Mods.music_zones = {"stages": {"stage31_99": [Z]}}
    bm = hodmods.Mods.behaviour_mods([mod])
    data = bm[0][1]["built"]["data"]
    ok("the loader writes zones from this start's chapters", json.loads(data["zones"]) == {"stages": {"stage31_99": [Z]}}, data)
    inst = hodmods.Mods(os.path.join(TOOLS, "modloader", "mods"), tempfile.mkdtemp(), lambda *a: {}, lambda *a: None,
                        lambda c: None)
    data = inst.behaviour_mods([mod])[0][1]["built"]["data"]   # (as write_behaviour calls it: self.behaviour_mods)
    ok("... also through the loader's instance", json.loads(data["zones"]) == {"stages": {"stage31_99": [Z]}}, data)
    src = open(os.path.join(TOOLS, "modloader", "modloader.py"), encoding="utf-8").read()
    ok("Start sets them on the class the classmethod reads", "hodmods.Mods.music_zones = musiczones.computed(" in src
       and "HODMODS.music_zones" not in src)
    hodmods.Mods.music_zones = None
    data = hodmods.Mods.behaviour_mods([mod])[0][1]["built"]["data"]
    ok("none installed: an empty list", json.loads(data["zones"]) == {"stages": {}}, data)
finally:
    hodmods.Mods.music_zones = None
ok("the loader can name the mod a chapter needs", chapterpack.needable("music-zones") == "Music zones")

# ---------------------------------------------------------------- a level's build and its chapter
scratch = tempfile.mkdtemp(prefix="musiczones_")
try:
    lvl = json.load(open(os.path.join(ROOT, "projects", "suite_ch1.json"), encoding="utf-8"))
    lvl.update(package=31, chapter=31, stage="stage31_99", name="zz_musiczones_test", id="zzmusiczones")
    zones = [dict(Z, cue="BGM_1_B1"), dict(Z, x=0, cue="BGM_DLC01_05")]
    r = build_package.build(dict(lvl, music_zones=zones), install=False, out_dir=os.path.join(scratch, "a"))
    ok("a level with zones: the package needs the mod and carries them", r.get("needs_hodmods") == ["music-zones"]
       and r.get("music_zones") == zones, (r.get("needs_hodmods"), r.get("music_zones")))
    ep = os.path.join(r["path"], "editor_project.json")
    if os.path.isfile(ep):
        ok("its editor_project.json has them", json.load(open(ep, encoding="utf-8")).get("music_zones") == zones)
    r0 = build_package.build(dict(lvl, music_zones=[]), install=False, out_dir=os.path.join(scratch, "b"))
    ok("none: no need, no zones", r0.get("needs_hodmods") == [] and r0.get("music_zones") == [])
    try:
        build_package.build(dict(lvl, music_zones=[dict(Z, cue="bad cue")]), install=False, out_dir=os.path.join(scratch, "c"))
        ok("a bad zone: the build refuses", False)
    except ValueError as e:
        ok("a bad zone: the build refuses", "music zone 1" in str(e), str(e))
    hdr = os.path.join(r["path"], r["content_id"] + ".header")
    man = {"title": "zz", "titles": {}, "author": "", "preferred_chapter": 0, "package": 31, "stage": r["stage"],
           "map": r["stage"].replace("stage", "map", 1), "music": [], "editor_id": "zzmusiczones", "music_packs": [],
           "needs_hodmods": r["needs_hodmods"], "music_zones": r["music_zones"],
           "made_with": version.made_with(version.EDITOR, level_format=8)}
    pk = os.path.join(scratch, "t" + chapterpack.EXT)
    chapterpack.export_package(r["path"], hdr, pk, man)
    info = chapterpack.read_manifest(pk)
    ok("its .hodchapter carries the zones and needs the mod", info["music_zones"] == zones and
       info["needs_hodmods"] == ["music-zones"], (info["music_zones"], info["needs_hodmods"]))
    chapterpack.export_package(r["path"], hdr, pk, dict(man, needs_hodmods=[]))
    info = chapterpack.read_manifest(pk)
    ok("zones with the need left out still need the mod", info["needs_hodmods"] == ["music-zones"], info["needs_hodmods"])
    chapterpack.export_package(r["path"], hdr, pk, dict(man, music_zones="junk", needs_hodmods=[]))
    info = chapterpack.read_manifest(pk)
    ok("junk zones are none", info["music_zones"] == [] and info["needs_hodmods"] == [], info)
finally:
    shutil.rmtree(scratch, ignore_errors=True)

bad = [o for o in out if not o[1]]
for what, good, detail in out:
    print("%s  %s%s" % ("ok  " if good else "FAIL", what, ("  (%s)" % (detail,)) if detail and not good else ""))
print("%d/%d" % (len(out) - len(bad), len(out)))
sys.exit(1 if bad else 0)
