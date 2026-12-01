"""A made-up game mod with one cloned enemy and one cloned shot module, to check the HoD proxy's shot-module pool in the game
(Part B: shot modules of mods players add; hodlib/cotmkit.added_shots_problem, hodlib/enemyproxy pool_size).

  .venv/Scripts/python.exe tools/make_test_shot_mod.py [--out work/test_mods/zz_shot_pool.hodmod]

The mod ("zz-shot-pool", package kit) makes, on the player's PC from the official DLC 02 and 04 (no ROM, no disc):
  * the enemy module DLL_ZzTst (module-clone of DLL_FCbat, slot 0x86E00000) with its kit art (a plain picture and a
    placeholder sprite file: the enemy draws the template's own sprite),
  * the shot module dllshotZzTest (module-clone of dllshotRegionHuman, slot 0x86F00000, shot id 0x4051), listed in
    enemy_kit.shots, so the HoD proxy's pool registers it.
It has no behaviour script: the check is that the module loads into the pool (the proxy log lists it) and the game
runs and closes cleanly. See the game-check note for the runner.
"""
import argparse
import copy
import io
import json
import os
import sys
import uuid
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from hodlib import hodmod, identity  # noqa: E402

BASE = os.path.join(HERE, "modloader", "mods", "cotm-enemies.hodmod")   # (a built manifest to take the common fields from)
MOD_ID = "zz-shot-pool"
ENEMY, ENEMY_SLOT = "DLL_ZzTst", "0x86E00000"
SHOT, SHOT_SLOT = "dllshotZzTest", "0x86F00000"


def picture():
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (96, 68), (40, 120, 200, 255)).save(buf, "PNG")
    return buf.getvalue()


def build():
    with zipfile.ZipFile(BASE) as z:
        m = json.loads(z.read("hodmod.json").decode("utf-8"))
    pk = copy.deepcopy(m["packages"][0])
    mod_uuid = str(uuid.uuid4())
    out = {k: m[k] for k in ("format", "format_version", "made_with", "online", "builds") if k in m}
    out.update({
        "id": MOD_ID, "version": 1, "uuid": mod_uuid, "title": "Shot pool check (test mod)",
        "summary": "A made-up test mod: one cloned enemy and one cloned shot module, for checking the HoD proxy's shot-module pool.",
        "author": "HoD Map Editor tests", "needs": ["packages"], "touches": [], "groups": [],
        "packages": [{"id": "kit", "title": "Shot pool check", "built_package": pk.get("built_package", 10),
                      "max_package": pk.get("max_package", 63), "uuid": identity.migrate_package(mod_uuid, "kit"),
                      "make": {"dll/shot/%s.dll" % SHOT: {"kind": "module-clone", "params": {
                          "template": "dllshotRegionHuman", "name": SHOT, "slot": SHOT_SLOT, "set": {"shot_id": 0x4051},
                          "what": "test shot"}}}}],
        "enemy_kit": {
            "package": "kit",
            "recipes": [{"kind": "module-clone", "params": {"template": "DLL_FCbat", "name": ENEMY, "slot": ENEMY_SLOT,
                                                            "what": "test enemy"}}],
            "enemies": {ENEMY: {"title": "Pool test bat", "desc": "A test enemy from a made-up mod.", "boss": False,
                                "template": "DLL_FCbat", "slot": ENEMY_SLOT, "voice": None,
                                "stats": {"hp": 10, "attack": 2, "defense": 0, "points": 1}, "kit_shots": [SHOT]}},
            "shots": {SHOT: SHOT_SLOT}, "items": [], "templates": [2, 4],
            "files": {"%s/portrait.png" % ENEMY: "files/kit/portrait.png",
                      "%s/sprites/%s/p_ZzTst.opd" % (ENEMY, ENEMY): "files/kit/placeholder.opd"}}})
    files = {"files/kit/portrait.png": picture(), "files/kit/placeholder.opd": b"placeholder sprite file"}
    return out, files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "test_mods", "zz_shot_pool.hodmod"))
    a = ap.parse_args()
    manifest, files = build()
    from hodlib import cotmkit
    p = hodmod.parse_manifest(manifest, set(files))   # (checked as the Mod Loader checks it)
    why = cotmkit.added_shots_problem(p)
    if why:
        raise SystemExit("the test mod is refused: %s" % why)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", json.dumps(manifest, indent=1, ensure_ascii=False))
        for name, data in files.items():
            z.writestr(name, data)
    print("wrote %s (%d bytes): enemy %s at %s, shot %s at %s" % (a.out, os.path.getsize(a.out), ENEMY, ENEMY_SLOT, SHOT,
                                                                 SHOT_SLOT))


if __name__ == "__main__":
    main()
