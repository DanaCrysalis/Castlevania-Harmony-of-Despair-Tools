# Catacombs port: design review (CVHDmods Phase 9)

Status: **built** (2026-11-24): the `cotm-enemies` mod (its kit package, enemy kit and ten modules), the editor and
loader steps L1-L8 and a test level of our own are in; spikes S1 and S2 passed in game (§9). This review was written
first, on 2026-11-24, from reading the files only (no game run, nothing from Dana's repo executed); the facts below
are updated where the build settled them. Not for the current release. The Catacombs needs a **dev build of the HoD
proxy**: only its dev (hub) builds register the kit's seven shot, soul and spell modules (`cotmkit.proxy_ready`, the
mark `hodshotmodules cotm`).

## 0. The user's decisions this review is built around (2026-11-24)

> "Catacombs should be able to be built using all the data from our level editor."
>
> "As a .hodchapter"

What follows from them:
- **Dana's Chapter 14 becomes a Level Editor project.** That covers the map, rooms, collision, walls, gimmicks, enemy
  placements on Normal and Hard, chests and their contents, background and music. It is built by the editor's normal
  pipeline (`build_package` → `.hodchapter`) and installed by the Mod Loader's chapter path (`chapterpack.install`).
  Dana's hand-made package (`catacombs_dlc.py build`) is not ported.
- **The chapter ships as a `.hodchapter`.** Whatever must come from the player's CotM ROM, or is native code, is
  outside the chapter file. The chapter only **names** it (§3).
- The editor features this needs are listed as their own build steps (§9, steps L1 to L8).

This review answers the plan's §3 M4 rule as the Nathan review did: every change of Dana's is sorted into bins. Here the
**module** place (clone-kit-built game modules) holds almost everything native. There is no proxy feature and no exe
hook (§2.4).

Source snapshot: `work/cvhdmods_dl/x/CVHDmods-main/`, shortened to `dana/`. Shorter names:
- `notes` = `dana/mods/catacombs/docs/CATACOMBS_NOTES.md`;
- `tools/` = `dana/mods/catacombs/tools/`;
- `src/` = `dana/mods/catacombs/src/`.

Our files are `tools/hodlib/...`, `tools/editor/...` and `tools/modloader/...`.

Tags:
- **[src]**: Dana's source says or does it.
- **[RE]**: must be found in the recompiled code before relying on it.
- **[game]**: only an in-game test can settle it.

---

## 1. Summary

- **What it is.** Chapter 14 "The Moonlight Within", a level a stage designer made in **our** HoD Level Editor
  (0.3.1-ALPHA, level format 7), delivered to Dana as a `.hodchapter` (`notes:195-197`). Dana adds three CotM enemies
  as DLC-style code modules, three Soma souls and one Charlotte spell, and packs it all as package 10, chapter 14
  (`dana/mods/catacombs/README.md:1-19`; `mod.json:56-76`).
  - **The enemies:**
    - Poison Worm, working in game;
    - Cerberus, the boss in place of Legion, working with sounds;
    - Skeleton Bomber in place of every Nova Skeleton, built but untested (`README.md:9-17`).
  - **The modules:** 10 in all (3 enemies, 3 enemy shots, 3 soul shots, 1 spell shot), each a rebased official DLC
    module with module-internal C++ overrides (`mod.json:78-94`).
  - **Upstream state:** test install only (`README.md:7`).
- **Dana adds no exe hooks** (`README.md:21-25`; `mod.json:79, 92-93`). The early `pworm` exe hooks were retired on
  2026-11-20 (`notes:142`). So the port has **no proxy feature**, **no memory patch** and no hub handlers. The proxy's
  only part is registering the modules' host libraries from `hodmods\modules.txt`, as it does for Enemy Maker clones.
- **The chapter data is already ours.** The designer's level is an editor level. The `.hodchapter` carries
  `editor/level.hodlevel.zip` (`notes:197`), which our Share import reads (`tools/editor/server.py:1073-1097`;
  `tools/hodlib/sharepack.py:455`). Dana's build-time edits to its game files (worm, boss and bomber placements, chest
  entries, renumbering) become ordinary project edits or are already done by `chapterpack.install` (§2.1).
- **Recommended split** (§3, Q1): one **`.hodchapter`** (the level, made and edited in the editor, no game art, no
  native code) plus one **built-in `.hodmod` "CotM enemies"** (`cotm-enemies`).
  - **The `.hodmod`:** the CotM ROM as a resource source, the converters, the module sources and the clone-kit build.
    Its own small package holds the souls, the spell and the shot modules once per game.
  - **The chapter** places the mod's enemies as a new custom-enemy kind ("enemy from a game mod") and lists the mod in
    `needs_hodmods`, so the loader refuses to start it while the mod is off. The enemies' per-package files are made
    when the chapter is installed, in its own package, as Enemy Maker clones are today.
- **Biggest risks** (§7):
  - the clone kit for every player;
  - shot modules are not registered by the proxy today (guest path rule, `tools/hodproxy/hodproxy.cpp:214-222`);
  - Cerberus as a Legion clone in a clone slot is untested in game;
  - CotM audio acceptance (as Nathan Q3);
  - the Skeleton Bomber is untested upstream;
  - **the designer's level is not in our checkout**, and redistributing it needs the designer's permission (Q2).

---

## 2. Every change Dana makes, sorted into bins

Bins, in order of preference:
1. **data**: files the game reads, made by recipes;
2. **patch**: a `.hodmod` memory patch;
3. **call**: the game's own function;
4. **proxy**: a hook.

**module** means code in a game module built on the player's PC by the clone kit, as for Nathan
(`NATHAN_PORT.md` §2.3). **editor** means a project field the Level Editor already writes or must learn to write.

Inputs:
- **CotM**: the player's USA ROM (SHA-1 `d661b01e…c522`, `tools/poison_worm_art.py:23`);
- **HoD**: the player's official DLC, which are 04 (8-bit, `B7ED140B…58`) and 02 (Chapter 8, `9CF52007…58`)
  (`tools/poison_worm_module.py:40-43`; `tools/cerberus_module.py:29-31`);
- **Dana**: Dana's numbers, text and code;
- **Designer**: the stage designer's level.

### 2.1 The chapter itself (`tools/catacombs_dlc.py`)

| # | Dana's change | What it does | Bin | Our version | Input |
| --- | --- | --- | --- | --- | --- |
| C1 | Read the designer's `.hodchapter` (`catacombs_dlc.py:53, 80-84`) | zip: `manifest.json`, `package/…`, `package.header`, `editor/level.hodlevel.zip` (`notes:197`) | editor | **Share import** of `editor/level.hodlevel.zip` into `projects/<name>.json` (`server.py:1073-1097`). Level format 7 means share pack v5 (`tools/hodlib/version.py:30-31, 42-43`), below our v6 limit. The game files in `package/` are ignored, which is what we want: they are rebuilt. [check] that it opens cleanly (step L1) | Designer |
| C2 | Renumber file names, `.arc` dds paths and `stageNN_def` names from 31 to 10 (`catacombs_dlc.py:87-90, 192-205`) | the package number in names | **drop** | `chapterpack.install` already renumbers everything for the package the loader picks (`tools/hodlib/chapterpack.py:362-373, 386-487`) | — |
| C3 | Chapter number 14 at def `+0x20` (`catacombs_dlc.py:61, 208`) | which slot | **drop** / editor | the loader assigns it. The `.hodchapter` manifest's `preferred_chapter` asks for 14 (`chapterpack.py:4, 274`). Q13 | Dana |
| C4 | Chapter-name and music-title text ids re-banked (`catacombs_dlc.py:185-189, 209, 211-216`; `notes:259-261`) | Dana's "blank name" fix | **drop** | `chapterpack.install` re-banks def `+0x24` and `bgmNN_def.dat` (`chapterpack.py:422-427, 432-436`) | — |
| C5 | Wall picture packs re-pointed (`catacombs_dlc.py:93-110`) | `attackBreakWall`/`eraseWall` word 0 | **drop** | own walls (pack −1) are the editor's `own_walls`, renumbered on install (`ownwalls.py:10, 24`; `chapterpack.py:428-431`) | Designer |
| C6 | Moldy Corpse markers → Poison Worms on the ceiling above (`catacombs_dlc.py:74-75, 123-149`) | 4 worms per set file at world (1429, 2016), (1249, 2240), (1438, 2240), (1568, 2240) (`notes:204`) | editor | place the worm (a mod enemy, L2) **in the project** at those spots, Normal and Hard, with y = the ceiling's underside. Nice to have: a "snap to ceiling" in the placement inspector (L8) | Designer + Dana |
| C7 | Legion (`DLL_Region`) → Cerberus on the floor below (`catacombs_dlc.py:152-182`) | the boss, at (2528, 1248) (`notes:503`) | editor | place Cerberus as the boss enemy in the project's `boss_room` (L2, L3). Legion's record is removed | Designer + Dana |
| C8 | Every Nova Skeleton (`YA_SK7`) → Skeleton Bomber (`skeleton_bomber.py:124-135`) | 25 per set file (`notes:576`) | editor | a project edit ("replace all of one enemy": the editor's object list, or one batch action, L8) | Designer + Dana |
| C9 | Text merge: stage names in group 12; enemy names and descriptions in groups 9/10; souls and spell in 13/14 (`catacombs_dlc.py:76-77, 233-245`) | — | 1 | group 12 is the editor's (`build_package.py:431-462`); groups 9/10 come from `customenemies._finalize` (`customenemies.py:1346-1357`). Groups 13/14 move to the mod's kit package (K-rows, §2.3) | Dana |
| C10 | Boss chest: Cerberus soul (6, 117) at weight 2500 in the type-4 chest of both set files (`cerberus_soul.py:202-208, 226-229`; `notes:557`) | — | editor | the project's `treasureBox` (style 4) contents, set in the editor (`editor.js:3510-3546`). The item catalog must know the mod's items (L5) | Dana |
| C11 | Arma Custos chest entry (9, 9, 2500) and its glyph row, text and art in package 10 (`catacombs_dlc.py:300-301`; `README.md:19`) | Shanoa's glyph from `mods/glyphs` | **not here** | `GLYPHS_PORT.md` §7 already moves Arma Custos to its own package. The chest entry depends on the Glyphs mod being on (Q10) | Dana |
| C12 | Package 10, content id `…435400000A58`, tag "CT" (`catacombs_dlc.py:59-68`) | — | **drop** | the loader picks the package from `SAFE_PACKAGES` (20, 19, 18, 17, 10, 9) for chapters with custom enemies (`customenemies.py:38`; `tools/modloader/modloader.py:1049-1062`), so the ≤ 20 rule is met. Dana's README says our loader hands out 05-10 (`README.md:46`): out of date | — |
| C13 | `install` into the test copy, retiring packages 22/23, copying host DLLs next to the exe (`catacombs_dlc.py:361-409`) | — | **drop** | Mod Loader install; host libraries go in `hodmods\` (`enemyproxy.py:1167-1172`) | — |
| C14 | `hodchapter` back to the designer (`catacombs_dlc.py:327-358`) | the chapter in the editor's format, worms re-added from the markers | **drop** | the project *is* the source. The designer edits it in the editor; our build carries the enemies | — |
| C15 | `seed-save`, `grant` (`catacombs_enemies.py:135-152`; `cerberus_soul.py:238-258`; `skeleton_bomber_soul.py:156-173`) | test-save edits | **drop** | never port save writers (runtime-only rule) | — |

**The chapter as the editor will hold it:** the designer's level, minus Legion and the Moldy Corpse markers, plus 8
worm records, 50 bomber records (25 per difficulty) and Cerberus, plus the boss chest entry. Music (`bgm`, `bgm_boss`),
far background, area, title and walls stay as the designer chose them. Dana changes none of them (`catacombs_dlc.py`
touches no music field).

### 2.2 The enemy rows, pictures and Compendium (`catacombs_enemies.py`, `*_module.py stats_row`)

| # | Dana's change | Bin | Our version | Input |
| --- | --- | --- | --- | --- |
| R1 | `EnemyParam10.dat`: **20 rows**, keys 146-165, Compendium No. 93-112. Row 0 is the worm; then 19 others in CotM order, of which only Cerberus (row 10) and the Skeleton Bomber (row 1) have code. 17 rows are Compendium-only frameworks: no module, never placed (`catacombs_enemies.py:1-16, 38-44, 58-85`; `notes:298-304`; roster from `config/cotm_enemies.json`, group "catacombs", 21 entries minus the Mummy). `mod.json:65` says 146-164: one fewer, stale | 1 | written by `customenemies._finalize` for the placed mod enemies only (key `56 + (pkg−1)×10 + k`, Compendium number `93 + …`, `customenemies.py:334-336, 1214-1227, 1345`). **3 rows, not 20** (Q3); `MAX_ENEMIES` = 10 (`customenemies.py:39`) | Dana (stats) + HoD (template rows) |
| R2 | Worm row from 8-bit `DLL_FCbat` with HP 22, attack 4, defense 0, score 100, poison resist +100, no drops, soul (6, 116) rate 1000 test (`poison_worm_module.py:46-49, 184-215`) | 1 | the mod enemy's stats in its definition (§3.3). Rate: Q9 | Dana |
| R3 | Cerberus row from Legion's (`DLL_Region`, EnemyParam02): HP 1200, attack 20, score 3000, soul (6, 117) rate 0 as the official bosses (`cerberus_module.py:51, 95-113`) | 1 | as R2. The boss's row template is the base's own (Region). Enemy Maker already copies a base row (`customenemies.py:1214-1227`) | Dana + HoD |
| R4 | Bomber row from the framework template, drops soul (6, 118) at 40/1000 (`skeleton_bomber_soul.py:141-152`) | 1 | as R2 | Dana |
| R5 | Compendium pictures `enemy_<key>.dds`, 384×272, DXT1 with transparency, 3× sprites (`poison_worm_art.py:306-372`; `catacombs_enemies.py:96-126`; `notes:277, 282`) | 1 | made from the ROM by the mod's converter. Written on install as Enemy Maker portraits are: ARGB with alpha (`customenemies.py:1070-1074, 1318-1329`), not Dana's DXT1 | CotM |
| R6 | Names (group 9) and descriptions (group 10); only the worm has a description (`catacombs_enemies.py:88-93`) | 1 | the mod enemy's text, written by `_finalize` (it overwrites groups 9 and 10, `customenemies.py:1346-1357`). Dana's English text; descriptions for Cerberus and the bomber are new (Dana has none) | Dana |

### 2.3 The ten modules

All are rebased official DLC modules. Dana uses `xexrebase.py` (`dana/core/tools/xexrebase.py`) plus in-place string
and word patches (`xexpatchstr.py`, `xexpatchword.py`). Our equivalent:
- `enemyclone.clone` rebases to a clone slot, with same-length-or-shorter string renames (`enemyclone.py:384-480`).
- Word patches come from `xexclone.apply_patches`, which checks the original bytes (`xexclone.py:112-133`).
- The host library is built by `enemymodule.build` with **extra sources**, a new hook modelled on `playermodule`'s
  `extra` (`playermodule.py:403-413, 495-510`).

| # | Module (Dana) | Template, Dana's base → **ours** | Patches | Overrides (`src/`) | Bin |
| --- | --- | --- | --- | --- | --- |
| M1 | `DLL_Cm050` Poison Worm | `DLL_FCbat` (DLC 04), `0x89380000` → **a clone slot** (`enemyclone.py:29-35`) | strings: sprite `DLL_FCbat/p_FCbat.opd` → own; `DLL_FCcommon/p_FCcommon.opd` → a missing own path (the R. Fireball lesson, `notes:563`); name (`poison_worm_module.py:62-69`) | factory `893913F0`, slot 1 `893917E0` (shared empty `blr`, guarded per object, `notes:225`), setup `893915A0`, update `893917E8` (`poison_worm_module.cpp:581-703`) | module |
| M2 | `dllshotCm050w` small worms | `dllshotRegionHuman` (DLC 02), `0x85780000` → **a clone slot** (Q6) | sprite → `p_Cm050w.opd`; ID `li r7,0x65` → `0x4050`; attributes `0x4A` → `0x404A` (+ player-side poison) (`poison_worm_shot.py:46-53`) | setup `85791AB8`, update `85791D40` (`poison_worm_shot_module.cpp:106, 140`) | module |
| M3 | `dllshotSoulCm050` worm soul (116) | `dllshotSoulFCzombi` (DLC 04), `0x85700000` → **a clone slot** | sprite → `p_Cm050s.opd`, FCcommon redirect; ID `li r11,73` → 116; attributes `0x42` → `0x2042` (`poison_worm_soul.py:46-64, 67-77`) | update `85711D38` (`poison_worm_soul_module.cpp:41`) | module |
| M4 | `DLL_Cm068` Cerberus | `DLL_Region` (DLC 02), `0x8BF00000` (the DLC bosses' shared base) → **a clone slot** if the spike passes (Q7) | sprite, name, the unused PDB path → `VX_ENEMY_CERBERUS`; vtable slot 103 word `8BF10478` → `8BF13F90` (`cerberus_module.py:39-47`) | slot 1 `8BF11A18`, bank name `8BF13F90`, setup `8BF11B08`, draw setup `8BF12090`, hit `8BF13798`, death `8BF13810`, update `8BF12548` (`cerberus_module.cpp:887-1006`) | module |
| M5 | `dllshotCm068` Cerberus's beam, orbs, bolts | `dllshotRegionHuman`, `0x85800000` → clone slot | sprite → `p_Cm068s.opd`; ID → `0x4068` (`cerberus_shot.py:34-38`) | setup `85811AB8`, update `85811D40` (`cerberus_shot_module.cpp:63, 85`) | module |
| M6 | `dllshotSoulCm068` Cerberus soul (117) | `dllshotSoulFCzombi`, `0x85880000` → clone slot | sprite → `DLL_Cm068/p_Cm068s.opd`, FCcommon; ID 117; attributes `0x402` (`cerberus_soul.py:86-117`) | update `85891D38` → `cerberus_orb_spell.h` (`cerberus_soul_module.cpp:9-11`) | module |
| M7 | `dllshotLearnCm068` Lightning Orb (learningset 26) | the same, `0x85900000` → clone slot | as M6, plus category `li r10,0` → 8, which also sets the learnable byte (`cerberus_soul.py:87, 114-115`; `notes:558`) | update `85911D38` (`cerberus_spell_module.cpp:9-11`) | module |
| M8 | `DLL_Cm007` Skeleton Bomber | `DLL_FCbat`, `0x89400000` → clone slot | as M1 (`skeleton_bomber.py:40-43`) | factory `894113F0`, slot 1 `894117E0`, setup `894115A0`, update `894117E8` (`skeleton_bomber_module.cpp:325-361`) | module |
| M9 | `dllshotCm007` bombs | `dllshotRegionHuman`, `0x85980000` → clone slot | sprite → `p_Cm007s.opd`; ID → `0x4007` (`skeleton_bomber.py:44-46`) | setup `85991AB8`, update `85991D40` (`skeleton_bomber_shot_module.cpp:57, 79`) | module |
| M10 | `dllshotSoulCm007` bomber soul (118) | `dllshotSoulFCzombi`, `0x85A00000` → clone slot | sprite → `DLL_Cm007/p_Cm007s.opd`, FCcommon; ID 118; attributes `0x102` (`skeleton_bomber_soul.py:39-48, 67-78`) | update `85A11D38`, "end now" slot 16 `85A12038` (`skeleton_bomber_soul_module.cpp:48, 137`) | module |

**26 overrides (27 in the port: Cerberus's factory is ours, so a later Cerberus at the same address gets its
preloads), 14 word patches, 22 string patches** (`moduleclone.MODULES`). All overrides are reached through the module's own
vtable or export, so none needs a call-site rewrite (`notes:61`; `poison_worm_module.cpp` header).

**Module names.** Dana's `DLL_Cm050`, `DLL_Cm068` and `DLL_Cm007` pass the proxy's shape (`dll/enemy/dll_xxxxx.dll`,
`hodproxy.cpp:214-222`) but fail the Enemy Maker's clone rule of at least 3 letters among the 5
(`customenemies.py:858-862`). That rule exists because each package gets its own case flip
(`customenemies.py:865-882`). So ours are renamed, for example `DLL_PWorm`, `DLL_SBomb`, `DLL_Cerbs` (Q6). Shot and
soul modules are matched by guest path too (`notes:202`), so their names are ours as well.

**Addresses in Dana's C++.** Every function and data address in the overrides is module-relative, with the
template's base plus Dana's shift. Rebased to a clone slot, they move by a different amount. As built, each module's
base is **pinned** to one of ten fixed clone slots, the last ten (`moduleclone.RESERVED_SLOTS`, 0x87600000-0x87F00000),
the same on every install and never picked for the Enemy Maker's clones (`enemylib.free_slot`); the sources name
their addresses in that slot (`kBase`, checked against the generated header's `REX_IMAGE_BASE`), moved from Dana's by
`moduleclone.from_dana`. An installed clone at one of those slots blocks the mod (`cotmkit.slot_clashes`). Exe
addresses stay as they are (§2.5).

### 2.4 Exe side: nothing (bins 2 and 4)

- **Exe overrides:** none (`mod.json:79`, `exe_sources: []`; `shared_hooks: []`, `:93`).
- **Proxy hooks: 0.** The former poison hook in `8244BF10` was replaced by the module's own body flags, OR `0x4000`
  into `+0x1DC` (`notes:136-142`).
- **Memory patches: 0.**
- **The only proxy work** is in the module registry (§4): accept the shot, soul and spell modules' guest paths, and
  perhaps a boss base.

### 2.5 Game functions the modules call (bin 3, kept)

These calls follow the "copy the engine" rule:
- floor push-out `823C2D80` and ceiling push-out `823C29C8` (both with r5 = r6 = 0, `notes:566`);
- wall probes `823C2468` and `823C2720` (`skeleton_bomber_module.cpp:63-64`);
- the skill factory `82487EF8` for bolt pieces (`cerberus_orb_spell.h:46`);
- the handle table `*(0x8291D9F0)+0xAC` (`cerberus_orb_spell.h:45`);
- the stage map `0x8291D918`;
- the enemy manager `0x8291D8F4` (log only);
- the game allocator pointers written into module globals (`notes:215`);
- the DLL-shot request list `+0x1C8`, fired by the exe (`notes:214-218`);
- the cue list at module `+0xFC` with bank name slot 103 (`notes:539`).

All are read through `REX_CALL_INDIRECT_FUNC` (`cerberus_module.cpp:156`; `poison_worm_module.cpp:231-241, 280`).
They are valid for v0.6.0 and get one byte-check table (§4.2).

**Dropped:** the enemy-spawn route for small worms, spawn `8224C478` plus a child flag. It was refused above 200
live enemies, and the chapter has 223 (`notes:205-212`). It survives behind `shots = 0` (`notes:224`).

### 2.6 Fixes while porting (Dana allowed them)

1. **`thread_local`** `g_spawning_child` (`poison_worm_module.cpp:120`). It belongs to the dropped spawn route, so it
   goes with it. No `thread_local` anywhere else (the memory rule is the proxy's, but the modules follow it too).
2. **Tuning files next to the exe.** `poison_worm_tuning.txt` and `cerberus_tuning.txt` are read by `std::ifstream`
   (`poison_worm_module.cpp:133`; `cerberus_module.cpp:235-254`). They become compiled-in constants holding Dana's
   final values (`beam_rotation_sign = -1`, `anim_bias = 0`, calibrate off: `notes:524, 532`). No files next to the
   exe (Q12).
3. **Diagnostic logging** (`[pworm]`, `[cerb]` dumps, the 600-frame dumps): off by default, one line per event at
   most.
4. **The wrapper scan** in the soul and spell update (`notes:569`) walks the handle table once per shot and is then
   re-checked. Keep it; the R. Zombie soul class never sets `+0x298`.
5. **FCcommon:** every copy of an 8-bit module names its own missing path (`notes:563`). Our clones copy the base's
   sprite folders (`BASES`, `customenemies.py:49-72`, FCbat → `DLL_FCbat`, `DLL_FCcommon`). Decided (final review,
   2026-11-24): the mod's modules keep Dana's way. The game opens `data/enemy/DLL_{PWorm,Cerbs,SBomb}/p_*c.opd`, which
   no package has, on purpose: asking for the real `DLL_FCcommon` path from the kit package is what broke R. Fireball
   in every chapter (`notes:563-564`), and nothing the ports draw comes from that sheet (own kit sprites and puppet
   rows, CotM's own deaths), so the failed lookup is harmless (Dana's test `harmonyrecomp_074`) and no copy is shipped
   (`moduleclone.py` FC_COMMON).
6. **The worm soul's test drop rate** (1000) becomes a real value (`README.md:44`; Q9).
7. **Cerberus's death explosions last the whole death.** A removed shot row waits 30 ticks before reuse, and only
   the living AI's update counted that down, so after he died every used row stayed blocked and the explosions ran
   out after about 2 s (64 rows) instead of lasting to tick 420. Dana's code has the same gap; the death update now
   counts the cooldown down too (`cerbs_module.cpp` DeathTick; final review round 4, 2026-11-24).

---

## 3. How the chapter, the enemies and the items depend on each other

### 3.1 What a `.hodchapter` carries today

These facts are read from `chapterpack.py`:
- `manifest.json`, `package/…` and `package.header` (`chapterpack.py:1-16`).
- Formats 1-8 cover custom enemies, base-game copies, clones with modules, base-game AI, from-scratch enemies, own
  walls and Extended collision (`chapterpack.py:31-43`).
- `needs_hodmods`, then only for `collision-shapes` (`NEEDABLE_HODMODS`). Start refuses while that mod is off. Now
  (L7, done) it names any built-in game mod (`chapterpack.needable`; `modloader.chapter_needs` / `needs_text`), and the
  editor's Play refuses with the same words while a needed one is off (`server.game_mod_need_problem`).
- Custom enemies as a recipe, `data/enemy/custom_enemies.json`, with placeholder names `~CE<k>` in the set files.
  Their DLC files (code, sprites, portraits, `EnemyParamNN.dat`, `VX(J)_ENEMY_*`) are **never carried**: they are made
  on install from the player's DLC (`customenemies.py:20-23, 1024-1029`). A pack carrying them is refused
  (`chapterpack.py:258-260`).
- Clone host libraries built in the Enemy Maker under `hodmods/<profile>/` (`customenemies.MODULES_DIR`,
  `customenemies.py:932`). These *are* shared (`enemymodule.py:21`); the import asks first (`NativeCodeQuestion`,
  `sharepack.py:455-458`).

What it can't carry today:
- shot modules (`dll/shot/`);
- soul or learning rows (`soulset_dlcNN`, `learningset_dlcNN`);
- text groups 13/14;
- a voice bank other than the three official ones (`customenemies.py:296, 1309-1317`);
- any reference to files made from another game's ROM;
- any `needs_hodmods` entry other than Extended collision (now any built-in game mod: L7, done).

### 3.2 Three ways to tie the chapter to the CotM parts

| Option | What | Verdict |
| --- | --- | --- |
| A. One mod | a `.hodmod` that brings the chapter as its package | **not allowed:** a mod package refuses chapter files ("chapters are installed as chapters", `modpackage.py:55, 158`). The chapter would also stop being an editor project |
| B. `.hodchapter` + built-in `.hodmod` | the chapter places "mod enemies" and names the mod in `needs_hodmods`; the mod owns the ROM, converters, module sources and the clone-kit builds | **recommended** |
| C. `.hodchapter` that names resources | the chapter manifest gets a `resources` block (CotM ROM) and enemy definitions whose art and code are made on install | possible, but it puts ROM conversion and native-code sources under a third-party file |

**Why B.**
1. **The chapter stays a plain editor level.** It holds no other game's art (hard rule 1, plan §4.1) and no native
   code. The designer can open it, change it and share it like any level. It is "all the data from our level editor"
   (§0).
2. **Native code only from mods that come with the tools.** That is the rule for player modules
   (`hodmod.py:55-60, 962-967`). Module C++ sources compiled on the player's PC must not arrive inside a shared
   chapter. The kit's sources live in `tools/` (for example `tools/cotmmodule/`, as `tools/nathanmodule/`) and are
   built by the clone kit.
3. **One ROM extraction, many chapters.** The gear (⚙) and the `<id>-RESOURCES-<hash>` folder belong to the mod, as
   for every CVHDmods port (plan §4.2). Any designer can then place a Poison Worm in their own level, and Dana's
   planning file already lists 112 CotM enemies (`notes:320-332`).
4. **Global things exist once.** Souls 116-118, the Lightning Orb (learningset 26) and shot IDs `0x4050`, `0x4068`
   and `0x4007` are global: the soul tables continue global numbering, and the shot registry is a linear list of
   (category, ID) pairs (`notes:219`). Each chapter carrying its own copies would define them twice. In B they live in
   the mod's own **kit package**, once.
5. **Off is clean.** With the mod off, the chapter is refused at Start (the existing `needs_hodmods` behaviour) and
   the kit package isn't installed. With the mod on and no such chapter, only the souls and spell exist, reachable
   from nothing.

**Against C:** it would need a third copy of the resources flow (mods, then chapters), a new trust question for every
shared chapter, and duplicated global rows. It gains nothing over B except one file fewer.

### 3.3 Option B in detail

**The mod `cotm-enemies`** ships with the tools, built-in like Nathan:
- `needs`: `resources`, `packages`, `enemy-kit` (new capability).
- `resources`: the CotM ROM, `gba-rom`, accepted by game code AAME plus the whole-ROM SHA, as `resrecipes`' Nathan
  kinds do (`resrecipes.py:101, 112`); the converters of §5.
- **Kit package** (modpackage `HoDGameMod_NN`). It holds:
  - `soulset_dlcNN.dat` rows 116-118 (`table-row` blank or from DLC 04's R. Zombie row, `recipes.py:26-46`);
  - `learningset_dlcNN.dat` row 26 (from DLC 04's Deathscythe row);
  - text groups 13/14;
  - the 7 shot, soul and spell modules (`dll/shot/`);
  - their sprites (Dana's `p_Cm050w`, `p_Cm050s`, `p_Cm068s`, `p_Cm007s`; ours, as built: `DLL_PWorm/p_PWormw.opd`,
    `DLL_PWorm/p_PWorms.opd`, `DLL_Cerbs/p_Cerbss.opd`, `DLL_SBomb/p_SBombs.opd`; names apart from the enemies' own
    sprite files, as the game loads one sprite set per file name per stage).

  modpackage allows only `data/` and `000info/` today (`modpackage.py:48`); `dll/shot/` is gap L6. It needs no number
  ≤ 20, since it has no enemy rows.

  [RE]/[game] whether a shot module's sprite loads from its own package's device. Dana's lived in the same package as
  the enemy.
- **Enemy definitions**: one entry per CotM enemy. Each gives:
  - the template base (`DLL_FCbat`, `DLL_Region`);
  - the module sources;
  - the patch list;
  - stats, text and the soul drop;
  - the sprite, picture and voice-bank outputs;
  - which kit shots it fires.
- **Its host libraries** (3 enemy and 7 kit modules) are built by the clone kit on the player's PC and registered by
  the proxy. The mod shows "needs clone building" as Nathan does (`NATHAN_PORT.md` Q4).

**The chapter** (`.hodchapter`):
- `custom_enemies` entries with a new base kind, `mod:cotm-enemies/<enemy>` (L2). Each holds a placement name and,
  optionally, its own stats. The level stays format 7 or 8, plus a new `.hodchapter` format number (`FORMAT_MOD_ENEMIES`,
  so an older loader says "newer tools").
- `needs_hodmods: ["cotm-enemies"]` (L7).
- Chest entries naming kit items by their global ids (6, 117), shown by name when the mod is installed (L5).

**On install,** `customenemies._finalize` does for a mod enemy what it does for a clone:
- the row;
- the case-flipped name;
- the sprites (from the mod's resource folder, not the player's DLC);
- the portrait;
- groups 9/10;
- the module, linked to the host library the mod built;
- the voice bank (Cerberus).

All of this goes into the chapter's own package. Gap L4.

---

## 4. The proxy part: module registration only

### 4.1 What has to change (HoD Proxy session)

| # | Need | Today | Change |
| --- | --- | --- | --- |
| P1 | Kit shot, soul and spell modules registered from `modules.txt` | only `dll/enemy/dll_xxxxx.dll` lines (5 lowercase letters or digits), plus Nathan's one dev line (`hodproxy.cpp:214-248`) | accept `dll/shot/dllshot<name>.dll` lines with the same checks: never an official module's name, a library in `hodmods\modules` named after it. Dana's names run to 17 characters (`dllshotLearnCm068`; `notes:558` says the 20-character name didn't fit the template's name field) |
| P2 | (not needed: S2 passed) Cerberus at the bosses' base, if the clone-slot spike fails (Q7) | `enemyproxy._clean_info` refuses image bases outside `0x86000000-0x87F00000` (`enemyproxy.py:177`) | allow `0x8BF00000` for one boss line. All DLC bosses share it, one per stage (`ENEMY_DLLS.md:58-61`) |
| P3 | Shot modules loaded at **boot** | the game scans every installed package for "dllshot" files at boot (`ENEMY_AI.md:1112-1138`; Dana: "loaded at game start for every chapter", `notes:564`) | none, but the host libraries must be registered before that scan. [RE] that `modules.txt` registration happens before `82486CC8`'s boot scan |

No feature, no `HOD_FEATURES` id, no hook. The proxy stays the only native code we ship. The module libraries are
built on the player's PC.

### 4.2 Guards

- **Template modules:** sha256 of `DLL_FCbat.dll`, `DLL_Region.dll`, `dllshotRegionHuman.dll` and
  `dllshotSoulFCzombi.dll` in the player's DLC 04/02, checked before the rebase.
- **Word patches:** each checked against the original bytes (`xexclone.apply_patches`).
- **Exe addresses the modules read** (§2.5): a table of byte checks the module's init runs once. On a mismatch, the
  enemy runs its template's native update (the Bat, Legion) and logs one line, never a crash.
- **v0.6.0 only**, as every clone (`ENEMY_MAKER_START_HERE.md:4`).

---

## 5. Recipes and converters needed (in the `cotm-enemies` mod)

As built, the kinds are named differently from this plan (`resrecipes.py`): the sprite reader and the compendium
picture went into the three art kinds `cotm-worm-art`, `cotm-cerberus-art` and `cotm-bomber-art` (shared code in
`cotm_gfx.py`, `cotm_enemy_art.py`), the voice banks are `cotm-voice-banks`, the enemies' modules `cotm-enemy-modules`
and the kit package's shot, soul and spell modules `cotm-kit-modules` (`moduleclone.py`). The table below is the plan.

| Kind | New? | Inputs | Outputs | Reuse |
| --- | --- | --- | --- | --- |
| `gba-rom` source | exists | the player's ROM | `raw/cotm/rom.gba` (8 MB, whole) | `dumps.GbaRom` (`dumps.py:754`); `resrecipes.COTM_ROM` (`:101`); `cotm_nathan.check_rom` (`:85`) |
| `cotm-enemy-sprite` | new | ROM; the enemy's graphics row `0x080CDAA8 + 16 i` (palette, BIOS-LZ77 tiles) and sprite row `0x080CD400 + 12 i` (script, OAM parts); a template `.opd` from the player's DLC | `p_<stem>.opd`, `f_*.csr`, `c_*.col`, plus a frame and animation map | port of Dana's `core/tools/cotm_sprites.py` and `poison_worm_art.py:31-74`. Ours: `cotm_nathan.lz77` (`:794`), `SIZES` (`:64`), `_palette5` (`:104`), the part-to-pixel loop (`:240-271`), `pack` (`:322`); `cotm_dss_art._script` (`:226`); `sotn_sprites.OpdDoc` writers. **No general CotM row reader exists yet** |
| `cotm-worm-art` | new | as above, enemy 50 | body (20 frames, `MODULE_ANIMS`), shot sprite (128 animations, debris `0x60-0x63`, explosion `0x64`, `SHOT_DROP` 16), soul sprite (unshifted) (`poison_worm_art.py:90-305`) | effects sheet loader `0x0800D174` (tiles `0x084548A4`, palettes `0x08453F00…`) for the explosion (`notes:251-253`) |
| `cotm-cerberus-art` | new, largest art | ROM: body def `0x08101884` (parts `0x083C72AC`, script `0x083C7784`, raw tiles `0x083C782C`), head anchors `0x08101890`, palettes `0x083C6A04`, shot row of enemy 68 (LZ77 `0x083CE604`) | 54+ composited frames (aim poses at 31 angles × 2 mouth states, walk frames 70-85), 3 palettes, shots incl. three straight beam pieces the shot stretches and turns (Dana's builds 5+; his early pre-rotated pieces left seams) (`cerberus_art.py:1-20`; `notes:501, 509-532`) | as above. Dana's art moved through 16 builds: port the **final** layout only |
| `cotm-bomber-art` | new | ROM, enemy 7 | body `p_Cm007.opd` (26 frames, 8 px lower), shot `p_Cm007s.opd` (bomb 6×6, growing explosion boxes) (`skeleton_bomber_art.py:1-17`) | as above |
| `cotm-compendium-picture` | new | the frames above | 384×272 portrait | `customenemies`' ARGB portrait writer (`:1070-1074`); `dds.encode_dxt1` is opaque only (`dds.py:104`) |
| `cotm-voice-bank` | new | ROM m4a song table; cue list | `VX_ENEMY_<NAME>.xsb/.xwb` + `VXJ_` twin, mono 22050 Hz, one shared gain to −1 dBFS peak, category 7, volume 110 (`cerberus_audio.py:30-41, 92-105`; `notes:539-541`) | `gba_m4a.render_song` (`gba_m4a.py:1368`) for any id; `cotm_nathan_audio.render_clips/wavebank/soundbank` (`:180, 227, 252`) with the cue names and category made parameters; `xact.py`. Cerberus cues `0x163-0x169`, `0x186`; the bomber's explosion `0x18A` is new (`notes:583`) |
| `table-row` (kit) | exists | DLC 04 `soulset_dlc04.dat` row 73, `learningset_dlc04.dat` row 25 | soul rows 116-118, learningset row 26, text ids in the kit package's bank | `recipes.py:26-46, 102` (`MAX_TABLE_ROWS` 32) |
| `text-add` / `text-bank` | exist | Dana's six-language strings | kit groups 13/14: worm, Cerberus, bomber souls, Lightning Orb (`cerberus_soul.py:77-84`; `skeleton_bomber_soul.py:49-56`; `poison_worm_soul.py:55-58`, English only) | `recipes.py` |
| `module-clone` | new (`enemyclone` + `xexclone`) | the template module from `dlc:04`/`dlc:02` | a rebased image in a clone slot, strings renamed, words patched with checks | `enemyclone.clone` (`:384-480`) + `xexclone.apply_patches` (`:112-133`) |
| clone-kit build with extra sources | new in `enemymodule` | the image; `tools/cotmmodule/*.cpp` (Dana's `src/`, ported) | `harmonyrecomp_<name>.dll` per module | `playermodule`'s `extra` hook (`:403-413, 495-510`) as the model; `enemymodule.build` today only adds `hodai_engine.cpp` (`:457-478`) and only `dll/enemy/` guest paths (`:414, 519`) |

**Not needed:** `arm7.py` and `cotm_trace.py`. Dana's Cerberus, worm and bomber behaviour comes from static reads of
the ROM (`dana/mods/catacombs/docs/CERBERUS_SPEC.md`, `SKELETON_BOMBER_SPEC.md`, `notes:410-459`), and the C++ already
encodes it. They stay available if a timing question needs CotM's own code run (`cotm_trace.py:381`, `ACTOR_TABLE`).

Dana's planning manifest `config/cotm_enemies.json` (112 entries) and its writer `tools/cotm_enemies.py` are reference
only. Our mod lists only built enemies.

---

## 6. What is shared and what reuses Nathan's work

| Shared piece | With | Note |
| --- | --- | --- |
| CotM ROM source, AAME + SHA check | **Nathan** | one `gba-rom` accept; each mod has its own resource folder (plan §4.2) |
| `cotm_nathan.lz77`, `SIZES`, `_palette5`, part loop, `pack`; `cotm_dss_art._script` | **Nathan** | move into a shared `hodlib/cotm_gfx.py` both use (Nathan's tests keep passing) |
| `gba_m4a.render_song`, `cotm_nathan_audio` bank writers | **Nathan** | same acceptance as Nathan Q3: by ear plus length and loudness. `test_gba_m4a.test_cotm` checks Nathan's 22 ids only (`test_gba_m4a.py:863`); add Cerberus's 7 and `0x18A` |
| `xact.py` | Shield Rod, Familiars, Nathan | |
| clone kit (`clonekit.py`), `enemymodule`, `enemyclone`, `xexclone` | **Enemy Maker**, Nathan | the Enemy Maker session owns them (`ENEMY_MAKER_START_HERE.md:16-19`) |
| `customenemies._finalize`, `SAFE_PACKAGES`, portraits, groups 9/10 | **Enemy Maker** | the mod-enemy kind is one more base kind there |
| soul numbering 116-118 | Nathan 90-110, Familiars 111-115 | souls continue after the others' (`poison_worm_soul.py:46`); the gap test covers all three |
| learningset 26 | (8-bit DLC 23-25) | base 0-22 (`cerberus_soul.py:66`) |
| Arma Custos | Glyphs | its chest entry is Q10 (`GLYPHS_PORT.md` §7, Q2) |
| proxy module registry | Enemy Maker, Nathan | P1/P2 |

---

## 7. Risks

1. **Clone kit for every player.** Ten host libraries are compiled on the player's PC, which needs Wrexxial's release
   zips plus MSVC with the player accepting Microsoft's licence (`clonekit.py:24-37, 82-111`). Same as Nathan risk 1.
2. **Shot modules through `modules.txt`** (P1, P3). **Closed by spike S1 (PASS, 2026-11-24):** `dllshotCerbs`
   registers in the boot burst and the boot shot scan registers it; the registry key comes from the shot module's info
   function (class, id), which moduleclone's SHOT_ID patch sets to (11, 0x4068), and Dana's Cerberus requests exactly
   that. The first "no shot" was missing art (`p_Cerbss.opd`); with art the request fires and hits. Needs the dev
   proxy (its fixed list of the seven names).
3. **Cerberus as a Legion clone in a clone slot.** **Closed by spike S2 (PASS, 2026-11-24):** an unchanged
   `DLL_Region` clone in slot 0x87900000 was fought as a stage boss: it died, the boss chest came, Success and Results.
   P2 is not needed. No boss HP gauge was seen, but stock Death in the same level shows none either, so it is not the
   clone. Still true: the overrides depend heavily on Legion's internals (31 layers, corpse mask `+0x44C4`,
   `notes:522, 536-537`). In game (2026-11-24) a Cerberus placed at Legion's float height hovered and never acted:
   placements go on the floor, and the module now starts on the floor below a placement above the ground.
4. **The designer's level.** It is not in our checkout: it lives in Dana's test install, `stage\` (`notes:195`). Its
   owner is the stage designer, not Dana. Q2.
5. **Skeleton Bomber and its soul** are untested upstream: Build 2 of the bomber, one fix of the soul
   (`notes:584, 591`).
6. **CotM audio.** There is no byte match against agbplay. Until our renderer is accepted, Cerberus has no sounds
   (Dana's build 15).
7. **Sprites draw from the first package that loads a file name.**
   - That is the R. Fireball loss (`notes:563`): kit shots, chapter enemies and the 8-bit DLC's `p_FCcommon.opd` must
     not shadow each other. [game]
   - Two installed chapters with the same mod enemy: the case flip gives different records, but the sprite files have
     the same names, so the sprite cache may share them (`ENEMY_MAKER_START_HERE.md:52`; `rename_copy_sprites`).
     [game]
8. **200 live enemies.** The chapter has about 223 placed (`notes:212`). That is why small worms are shots. More
   mod-enemy spawns during play are refused; no new spawn route.
9. **Saves keep souls 116-118 and item `0x75F`** after the mod is off. [game] what the menus do with them; the same
   check as Nathan risk 9.
10. **Online.** Dana tested offline only. Boss sync goes through Legion's slots 6 and 83 (`notes:500`). [game] with
    two machines.
11. **Dependencies.** DLC 04 (worm, bomber, all three souls and spell templates) and DLC 02 (Cerberus and all shot
    templates) are both required (`customenemies.missing_dlc`).
12. **Code ownership.**
    - `enemymodule` / `enemyclone` / `customenemies` / `clonekit`: Enemy Maker session.
    - `hodproxy`: HoD Proxy session.
    - `chapterpack`, `build_package`, the editor: Level Editor session.
    - Each step names its owner (§9).

---

## 8. Open questions for the user

Each has a recommended answer.

**Overnight 2026-11-24 (user asleep, told the plan session to keep going without questions until 07:00):** the
plan session took every recommendation below (Q1 option B, Q3 leave out, Q4 player's PC, Q5 kit package, Q6 our
names, Q7 Legion clone after S2, Q8 wait for sounds, Q9 worm 40, Q10 leave out, Q11 ship after our test, Q12
compile in, Q13 preferred 14). **Q2 stays open for the user**: asking Dana and the stage designer is the user's
call; until then a test level of our own stands in.

- **Q1. How does the chapter tie to the CotM parts?** Recommended: **option B**, a `.hodchapter` plus the built-in
  `cotm-enemies` mod. The chapter places "mod enemies" and lists the mod in `needs_hodmods`; the mod owns the ROM,
  converters, sources, builds and a kit package for souls, spell and shots (§3.2).
- **Q2. The designer's level: source file and permission.** Recommended: ask Dana for the designer's original
  `Catacombs-mwld6cy6dcg6.hodchapter` and for the designer's permission to publish it rebuilt with our tools. Until
  then, steps L1-L8 and C1-C5 use a test level of our own.
  **Permission granted 2026-11-24 (Discord, shown by the user):** the stage was made by REDRUM, not Dana. Dana:
  "you have my consent for the monster code". REDRUM: "you guys can use whatever you need from the maps i
  compile. if you need the latest versions, i can send them on break but my job comes first." Open: the file
  itself (not in Dana's repo or on this PC); the user gets REDRUM's latest compiled .hodchapter, then step C7
  imports it (L1) and swaps in the mod enemies (L8).
  **Decided 2026-11-24 (user): we don't recreate the chapter.** "As long as enemies and the new items can be used in
  the Level Editor the original author can add them himself." The deliverable is the cotm-enemies mod plus the
  editor support (mod enemies in the palette, Cerberus as boss, the souls and Lightning Orb in chests); step C7
  (the designer's chapter) is dropped; our test level stays a test.
- **Q3. Dana's 17 Compendium-only rows** (enemies with no code, never placed). Recommended: **leave them out.** Only
  the three built enemies get rows. That fits `MAX_ENEMIES` 10 and doesn't spill into package 11's keys (`notes:295`).
  The others come back when they are built as enemies.
- **Q4. Where are the host libraries built?** Recommended: **on the player's PC by the clone kit**, as for Nathan
  (Q4 there), never carried in the `.hodchapter`. Enemy Maker chapters do carry clone libraries today
  (`enemymodule.py:21`), but this mod's are made from its own sources, and the chapter must not bring native code.
- **Q5. Souls, spell and shots once per game in the mod's kit package**, or in each chapter's package as Dana does?
  Recommended: **the kit package** (§3.2 point 4).
- **Q6. Our names and slots**, not Dana's: for example `DLL_PWorm`, `DLL_SBomb`, `DLL_Cerbs`, with every module in a
  clone slot. Recommended: **yes**. Dana's names fail our 3-letter rule and Dana's bases sit outside our slot range.
  The souls, spell and shot ids keep Dana's numbers.
- **Q7. Cerberus's base.** Recommended: a **Legion clone in a clone slot** (the Enemy Maker's way) after spike S2.
  Fallback: Dana's `0x8BF00000` with the proxy exception P2. **Closed:** S2 passed, the clone slot it is (0x87900000);
  no P2.
- **Q8. Cerberus's sounds.** Recommended: **as Nathan Q3**. Ship once our m4a renderer makes its 7 cues and the
  bomber's explosion `0x18A`, accepted by ear plus length and loudness. No silent first build.
- **Q9. Soul drop rates.** Dana: worm 1000 (test), bomber 40, Cerberus 0 (boss chest weight 2500). Recommended:
  **worm 40**, the same as the bomber and within the 8-bit souls' 30-40 (`skeleton_bomber_soul.py:46`); the others
  as Dana.
- **Q10. Arma Custos in Cerberus's chest.** Recommended: **leave it out of the chapter.** It exists only with the
  Glyphs mod on, and the chapter's chests are fixed data. Glyphs keeps its own fallback chest (GLYPHS_PORT Q2).
- **Q11. The untested Skeleton Bomber.** Recommended: ship it once our own in-game test passes. If it fails, the
  chapter keeps the designer's Nova Skeletons.
- **Q12. Dana's tuning files.** Recommended: **compile in Dana's final values**, with no files next to the exe.
- **Q13. Chapter number.** Recommended: `preferred_chapter` 14 (Dana's). The loader still assigns the slot and never
  gives two chapters one number.

---

## 9. Phased build order

Every phase ends with the 3-reviewer rounds. In-game steps only with the user's go-ahead, on Wrexxial, never in
`game_fresh_v060`, with the install hash check before and after (plan §8).

**Owners:**
- **LE**: Level Editor / Mod Loader session;
- **EM**: Enemy Maker session;
- **PX**: HoD Proxy session;
- **ML**: Mod Loader / hodlib session.

**Spikes**

| Step | What | Owner | Settles |
| --- | --- | --- | --- |
| S1 | [game] One rebased `dllshotRegionHuman` in a clone slot, registered as `dll/shot/…` (P1, dev proxy), in a mod package: does it register before the boot scan and fire from a test enemy's request? | PX + EM | P1, P3, risk 2 |
| S2 | [game] An unchanged `DLL_Region` clone in a clone slot as a stage's boss: gauge, death, chest, clear. Fallback: P2 | EM + PX | Q7, risk 3 |
| S3 | [game] Soul rows 116-118 and learningset 26 in a mod package (with and without Nathan's and Familiars' rows); a chest giving 117 | ML | gap test, risk 9 |
| S4 | Import the designer's `.hodchapter` level into a project (or a format-7 test level); check walls, chests and enemies survive | LE | C1, Q2 |

Results (proxy session, 2026-11-24): **S2 PASS** (Legion clone at 0x87900000 fought as the stage boss: death, boss
chest, Success, Results; no P2; no HP gauge, as for stock Death in the same level). **S1 PASS** (`dllshotCerbs`
registered in the boot burst and by the boot shot scan; the request (11, 0x4068) fires and hits once its art is
there). Q7, P2 and risks 2-3 are closed by them.

**Level Editor and loader gaps (own steps)**: L1-L8 are **done** (2026-11-24; the editor's `catacombs.js` and
`tools/hodlib/test_catacombs_editor.py` cover them).

| Step | What | Owner |
| --- | --- | --- |
| L1 | Share import of a `.hodchapter`'s level: confirm format 7 / share pack v5 imports with `own_walls`; say clearly that the `package/` files are not used | LE |
| L2 | **Mod enemies** in `custom_enemies`: base `mod:<mod id>/<enemy>`. Listed in the editor's enemy palette when the mod is installed; `check_project` validation; counted in `MAX_ENEMIES` / `MAX_PER_BASE`; new `.hodchapter` format number | LE + EM |
| L3 | A mod enemy as the **boss** (`BOSSES` / `boss_room`, `editor.js:5004`), one per stage | LE |
| L4 | `_finalize` for mod enemies: row, case-flipped name, sprites and portrait from the mod's resource folder, groups 9/10, host-library link, its voice bank. `generated()` already keeps these out of the pack (`customenemies.py:1024-1029`) | EM |
| L5 | Item catalog: chest pickers and inspectors list a mod's souls and spells by name when it is installed, else "Unknown item" as today (`items.py:60-74`; `editor.js:3521-3528`) | LE |
| L6 | `modpackage`: a built-in mod's package may carry `dll/shot/` modules made by its build (`modpackage.py:48`) | ML |
| L7 | `needs_hodmods` names built-in game mods beyond `collision-shapes` (`chapterpack.py:48-50`; `modloader.py:433-438`); Start refuses while one is off | LE |
| L8 | Placement helpers: "snap to ceiling" for hanging enemies and "replace every X with Y" on both difficulties (C6, C8). Nice to have: manual placement works | LE |

**Converters, modules and the chapter**

| Step | What | Owner | In-game check |
| --- | --- | --- | --- |
| C1 | `cotm-enemy-sprite` reader, shared `cotm_gfx`, worm art, compendium picture; tests on synthetic ROM bytes | ML | — |
| C2 | `module-clone`; `enemymodule` extra sources and `dll/shot` guest paths; P1 in the proxy | EM + PX | boot check of the proxy |
| C3 | **Poison Worm** end to end: M1-M3, kit rows (116, text), mod enemy in a test project | ML + EM | hangs, creeps, releases small worms, poison on contact, death explosions and chunks, Compendium No. and picture, soul drop and cast (Dana's confirmed list, `notes:143-147, 246-256, 275, 184`) |
| C4 | **Cerberus**: art, M4-M5, voice bank (Q8), boss placement | ML + EM | walk, leaps, ledges, laser sweep with the head following, orbs and bolts, CotM death with no Legion pieces, boss chest (`notes:523-541`) |
| C5 | **Cerberus soul + Lightning Orb**: M6-M7, rows 117 and 26 | ML + EM | Soma casts it; Charlotte guards an orb or bolt and learns it; R. Fireball still works in Chapter 1 and 14 (`notes:563-572`) |
| C6 | **Skeleton Bomber + soul**: M8-M10, row 118 | ML + EM | walks, turns to the player, throws, bombs explode on floor, wall and ceiling; the soul explodes on enemies (`notes:584, 591`) |
| C7 | **The chapter as a project**: the designer's level with C6-C10 edits, `needs_hodmods`, `preferred_chapter` 14; export `.hodchapter`; install through the Mod Loader | LE | a full play-through on Normal and Hard; package ≤ 20; title and music; walls |
| C8 | Off and saves | all | mod off: the chapter refuses to start and the game is stock; saves holding 116-118 / `0x75F` with the mod off; online with two machines |

---

## 10. Counts

| Bin | Items |
| --- | --- |
| editor (project data) | C1 level; C6 worms (8 records), C7 Cerberus, C8 bombers (50 records), C10 boss chest. C2-C5 and C12-C13 are already done by `chapterpack.install` |
| 1 data | R1-R6 (3 rows, 3 portraits, text 9/10) per chapter; kit: 3 soul rows, 1 learningset row, text 13/14, 10 sprites (3 bodies, 4 shot or soul sheets incl. Cerberus's), 1 voice bank (+ `VXJ_` twin) |
| module (clone kit) | 10 modules, 27 overrides (Dana's 26 and Cerberus's factory), 14 word patches, 22 string patches |
| 2 memory patch | 0 |
| 3 game function | ~10 calls kept (§2.5); one route dropped (spawn `8224C478`) |
| 4 proxy | 0 hooks; registry changes P1 (shot guest paths; dev proxy builds only); no P2 (S2 passed) |
| fixes | `thread_local`, tuning files, logging, drop rate (§2.6) |
| dropped | Dana's package build, renumbering, install, `.hodchapter` round trip, save grants, 17 framework rows, the planning manifest |
| editor/loader gaps | L1-L8 (done) |
