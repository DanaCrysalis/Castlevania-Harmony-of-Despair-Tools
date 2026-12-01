# Catacombs port: mod enemies (L2 data model, L4, L6) - API for the editor side

Written 2026-11-24 by the enemy/loader-side agent. Not committed. Code: `tools/hodlib/customenemies.py`
(section "mod enemies"), `enemyproxy.py`, `modpackage.py`, `enemylib.py`, `tools/modloader/hodmods.py`.
Test: `.venv/Scripts/python.exe -I tools/hodlib/test_mod_enemies.py` (67 checks).

## 1. What a level stores

A custom enemy (`project["custom_enemies"][i]`) with

    {"id": "w1", "base": "mod:cotm-enemies/DLL_PWorm", "name": "", "desc": "", "bestiary": true,
     "hp": 30, ...optional stats (customenemies.LIMITS keys, "resist"), "portrait": optional own picture}

- `base` shape: `customenemies.MOD_BASE_RE` = `mod:<mod id>/DLL_<5 letters or digits>`; helpers
  `mod_base_parts(base) -> (mod, name) | None`, `is_mod_base(base)`.
- Not allowed on a mod enemy (check_project refuses): `clone`, `own`, `ai`, `art`, `gravity`.
- Counts in `MAX_ENEMIES` (10 per level) and `MAX_PER_BASE` (5 copies of one mod enemy per level; each copy gets its
  own case flip `variant_name(name, pkg, j)`).
- Empty `name` / `desc`: the install uses the mod's title and description (groups 9/10).
- Placed as usual: `@<id>` in enemies/spawners.
- A level's own clone may no longer be called like a mod enemy's module (DLL_PWorm, DLL_Cerbs, DLL_SBomb).

## 2. What the editor calls

- **List for the enemy palette:** `customenemies.mod_enemies(content_dir=library.CONTENT)` ->

      [{"base": "mod:cotm-enemies/DLL_PWorm", "mod": "cotm-enemies", "name": "DLL_PWorm",
        "title": "Poison Worm", "desc": "...", "boss": false, "template": "DLL_FCbat",
        "dlc": "<the template's official DLC name>",
        "values": {hp, attack, ..., resist: [11], bestiary}   (the template's row with the mod's stats; like bases())
        "picture": "<absolute path of portrait.png>" or None, "sprites": {folder: path},
        "ready": true/false, "why": None or text}]

  Only built-in mods (`tools/modloader/mods/<id>.hodmod`) with a kit on this PC are listed. A broken kit is listed
  as `{"base", "mod", "name", "title", "ready": false, "why"}` only. `ready` false = can be placed, but Play and
  install will refuse with `why` (e.g. no host library yet). The server has to serve `picture` itself (it is a
  local path, not a URL).
- **Bosses (L3):** `"boss": true` (Cerberus). The one-boss-per-stage rule is the editor's (BOSSES / boss_room).
- **Chapter manifest (needs chapterpack.py, which I did not touch: yours):**
  - `customenemies.chapter_needs(package_dir) -> {"format": 9 or None, "needs_hodmods": ["cotm-enemies", ...]}`.
  - `customenemies.FORMAT_MOD_ENEMIES = 9`. chapterpack must add it to `FORMATS` and raise the manifest format to it
    in `_write_pack` / `recipe_format` when `chapter_needs(...)["format"]` is set; otherwise `_read_manifest`
    refuses format 9.
  - L7: put `needs_hodmods` from `chapter_needs` into the manifest and allow those ids in `NEEDABLE_HODMODS`
    (`modloader.py` Start check).
  - `customenemies.mod_ids(enemies)` gives the same mod list from a project's `custom_enemies`.
- **Recipe:** `placeholders()` now writes recipe `"format": 2` (`RECIPE_FORMAT_MOD`) when mod enemies are placed.
- **Packs:** `customenemies.generated(rel)` is now also true for a mod enemy's host library in `hodmods/<profile>/`
  (`harmonyrecomp_DLL_PWorm.dll`, `DLL_PWorm.<profile>.json`). So exports leave them out and `_read_manifest` refuses
  a pack that carries them. Clone libraries with other names are carried as before.
- `missing_dlc([...mod bases...], content_dir)` names the template's DLC (read from the kit).

## 3. The contract for the cotm-enemies mod (its build must write this)

One folder per enemy: `<tools root>/work/mod_enemies/<mod id>/<module name>/` (`customenemies.mod_kit_dir`). It is
local to this PC and never shared. The Mod Loader's build of the mod writes it when the mod is turned on and its
resources are taken:

    enemy.json   {"format": 1, "mod": "cotm-enemies", "name": "DLL_PWorm", "title": "Poison Worm",
                  "desc": "...", "boss": false,
                  "template": "DLL_FCbat",          a customenemies.BASES enemy: its row is the start
                  "image_base": "0x87600000",       = moduleclone.MODULES[name]["slot"]
                  "stats": {"hp": 22, "attack": 4, "defense": 0, "points": 100, "soul": 393332 (0x60074),
                            "soul_chance": 40, "resist": [11 numbers, -100..100]},
                  "sprites": ["DLL_PWorm"],         folders under sprites/; its own name's folder is required
                  "portrait": "portrait.png",       optional
                  "voice": "ENEMY_CERBERUS",        optional (Cerberus)
                  "mod_version": 1, "kit_shots": ["dllshotPWorm", "dllshotSoulPWorm"]}   optional, said only
    module/DLL_PWorm.dll                           moduleclone.clone_module(name, ...) output (own name inside,
                                                   clone layout, at image_base)
    hodmods/wrexxial/DLL_PWorm.wrexxial.json       moduleclone.build_module output: name, image_base,
    hodmods/wrexxial/harmonyrecomp_DLL_PWorm.dll   layout = enemyclone.LAYOUT
    sprites/DLL_PWorm/p_PWorm.opd, ...             installed as data/enemy/<folder>/ (the module draws from
                                                   data/enemy/DLL_PWorm/p_PWorm.opd and p_PWormc.opd)
    portrait.png                                   Compendium picture (fitted to 384x272, ARGB with alpha)
    sound/VX_ENEMY_CERBERUS.xsb/.xwb (+ VXJ_ twin) its voice bank (VX_ required, VXJ_ optional)

Rules: the mod must be built-in, and the module name must be one of `moduleclone.ENEMIES` (`mod_module_names()`).
For any other built-in mod, add its names there.

**On install** (`customenemies.finalize`, called by chapterpack.install and Play), for each mod enemy, into the
chapter's own package:
- the row: the template's (player's DLC) + kit stats + the level's own stats;
- the case-flipped name `variant_name(DLL_PWorm, pkg, j)`;
- `dll/enemy/<flip>.dll` = the kit XEX;
- the host library copied into `hodmods/wrexxial/` (approved by chapterpack's `approve_package`);
- sprites, portrait, voice;
- groups 9/10.

A guest-address or name clash with another installed package is refused (same check as clones). `out` entries carry
`"clone": true, "mod": <id>, "module": <name>`. enemyproxy's plan then checks the module as a clone's, with no
AI-engine-version note.

**Kit package shot modules (L6).** A package of a built-in mod may name `dll/shot/dllshot<1-13 alnum>.dll` (or the
folder `dll/shot/`) in `make`, made by a resrecipes PACKAGE_KIND. The future cotm kind's `output()` must return
`("package", "dll/shot/<name>.dll")` and list `"dll/shot/"` in its `package` folders. Never own files or `add`;
never an official shot name (`enemyproxy.OFFICIAL_SHOTS`). `spec["shot_modules"]` lists them, and
`modpackage.carries_modules(specs)` makes hodmods.Mods.scan refuse non-built-in mods.

The mod's build must also put each kit module's host library + description in
`<HoDGameMod_NN>/hodmods/wrexxial/<name>.wrexxial.json` (as playerhost.place does) and approve it
(`enemyproxy.approve_files`). `enemyproxy.package_modules` then lists it (only in a `HoDGameMod_NN` whose mod.json
names a built-in mod, and only with `dll/shot/<name>.dll` in the package). modules.txt gets
`moduleclone.modules_line(name)` = `module dll/shot/<lower>.dll|<lower>.dll|modules\harmonyrecomp_<name>.dll`.
The proxy must accept those lines (P1, the proxy session).

`enemylib.free_slot` never picks `moduleclone.RESERVED_SLOTS` (0x87600000-0x87F00000). Existing levels whose clones
already sit there are not refused; the install-time clash check covers them.
