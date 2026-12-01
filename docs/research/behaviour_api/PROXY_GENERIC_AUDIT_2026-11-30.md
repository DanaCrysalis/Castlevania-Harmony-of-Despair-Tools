# HoD proxy generic audit: mod-specific code and its generic replacements (2026-11-30, Opus; design only)

User request (2026-11-30): "I was still finding times when compiled code for specific mods was inside the proxy
instead of generic calls/hooks/etc that any mod can use. Review for them. Make them generic and make our updated mods
use them." Rule: everything not in base HoD goes in Lua/WASM, and the proxy holds generic engine features only. Facts
about the **base game** (its enemy classes, characters, item rows, functions) are generic knowledge that any mod can
use. Code that knows **one mod** (its ids, numbers, files or behaviour) is not.

Scope: all of `tools/hodproxy` at HEAD 59aaba7 (the proxy's working tree equals HEAD; K2-K4 are committed in
4c6cd2c). That covers every `.h`/`.cpp`/`.py`, the `features.h` rows and thunks, `charhost*`, `behaviour/*`,
`hodproxy.cpp`, the generated tables and `gen_*.py`. Nothing here was edited. The proxy writer builds this list.

Companion: `COMPILED_MODS_TO_LUA_PLAN.md` (K0-K11). This audit adds what that plan does not cover (A1-A5) and gives
the current status of what it does cover (C1-C4).

## 1. Findings

"Plan" = `COMPILED_MODS_TO_LUA_PLAN.md` step. Severity: **MAJOR** = mod-specific code inside a part every mod uses, or
a blocker for a planned retirement. **minor** = narrow, or attribution only.

| # | Where | Mod(s) | What is mod-specific | Plan covers? | Generic replacement |
| --- | --- | --- | --- | --- | --- |
| **A1** | `features.h` (~390 uses), `charhost.h` (65), `cardicon.h`, `behaviour/*` via features.h: `glyphs::rd/wr/rdf/wrf/entity_of/player_of/stats_of/local/alive/max_hp/facing_left`, `glyphs::Art` + `art_check/art_draw/art_keep/art_resource/opd_frames` (the whole `hod.draw` sprite path, features.h 1236-1350), `glyphs::kEntityManager/kResourceManager/kFn*`; `shieldrod::kCollider*`, `submit_area`, `in_stage`, `stage_size`, `kStageManager`, `kPlayerList`, `kFnSoundAt/kFnBankQueue/kFnBankKick/kAudioQueue`, `kGuardShape*`, `kFnResolve`, `kFnGame`, `call1`, `kFnFloorPush/WallLeft/WallRight/IntTotal/Hearts/SpawnEvent` (features.h 85-92, 151-286, 1668, 2303-2362) | Glyphs, Shield Rod | The **generic engine runs on helpers that live inside two compiled mod ports.** Strikes, the guard box, targets, sounds, banks, stage size, players, art and every guest read go through `glyphs.h` / `shieldrod.h`. Deleting either file (K7) breaks the build | **No.** K7 assumes the files can just be deleted | **No new API.** A pure move, with identical behaviour: guest memory and object helpers → `gamecore.h`; the sprite loader and draw (`Art`) → `behaviour/bh_art.h`; colliders, the stage manager, sound/bank and player-list addresses and functions → `behaviour/bh_gamefacts.h` (base-game addresses only). `glyphs.h`, `shieldrod.h`, `familiars.h` and `nathan.h` then include these files. The engine includes no mod file |
| **A2** | `behaviour/bh_enemies.h` 26-150 (templates `bat`/`legion`/`legion_body`/`zombie_soul`, options), `features.h` 482-510 (`floor_walker`: the 8-bit Skeleton Bomber's sensor numbers 12/0/-34/-8/-14, mask 0x24012, sprite +0x66), 503-510 (`hide_layers`: Legion/Cerberus layers), 615-628 + 650-672 (`no_corpses`, `own_shots_only`, Cerberus's death run beside Legion's think), 641-647 (`behaviour_bat_sync`: CotM's BatSpriteSync), 860-1030 (`zombie_soul` / `legion_body` end recipes, `shot_end_now`, `SF_DIR`/`SF_ENDS`/S2 state fields in `bh_game.h` 109-133) | CotM enemies (Catacombs: Skeleton Bomber, Cerberus, Puppet/Worm souls, Lightning Orb) | The **options are generic in name but each copies one compiled CotM enemy** (comments cite `cerbs_module.cpp`, `cotm_common.h GiveGravity/BatSpriteSync`, `pworm_soul.cpp`). The base-game template offsets are compiled in, so a new template or option needs a proxy build | Designed that way by `COTM_ENEMIES_BEHAVIOUR_PLAN.md` parts B/E/F/D2 (built). Not in K7 | **One mechanism: enemy templates as data plus named field writes** (§2.2). This is the character host's pattern (`tools/charhost/templates/*.json` → `gen_charhost.py`) applied to DLC enemy and shot modules. The base-game facts move into template JSON. The Skeleton Bomber's and Cerberus's numbers move into the CotM mod's markup. Replaces 5 options (`poison_touch`, `floor_walker`, `no_collision_dying`, `hide_layers`, `no_corpses`), the bat sync, the 4-entry template table and the 2 end recipes |
| **A3** | `hodproxy.cpp` 191 (`kMarkShotModules "hodshotmodules cotm"`), 267-299 (`kExtra`: the seven Catacombs shot modules `dllshotPWorm`, `dllshotSoulPWorm`, `dllshotCerbs`, `dllshotSoulCerbs`, `dllshotLearnCerbs`, `dllshotSBomb`, `dllshotSoulSBomb`) | CotM enemies | One mod's module names are hard-coded in the modules.txt filter | No | Widen the existing generic shot rule (hodproxy.cpp 300-313: `dll/shot/dllshot<5 of a-z0-9>.dll`) to **3-12** characters. Same checks: lower-case guest and PE names, library in any case, never `dllshotfcaxe` or a path the exe registers. Delete `kExtra`'s shot rows (the seats `dlltest12-15` are generic and stay). New mark `hodshotmodules 2`; `cotm` stays one release (K8) |
| **A4** | `behaviour/bh_game.h` 346-352 (`game_skill_kind`: only cast kind 6 → game kind 3, "glyph, Dana's mods"); `bh_game_api.h` ~648 and `wg_kind` ~880 with its callers | Glyphs | `hod.add_mastery` and `hod.skill_power` work only for the one kind Glyphs needed | Partly: Familiars G7b adds spell (8) | Fold into G7b: RE the full cast-kind → game-skill-kind table once (factory `82487EF8` switch, `82533878`) and fill every kind the game has. No new call (minor) |
| **A5** | `charhost.h` 64, 370-373, 618-640 (`held` rules write ctrl+612 = 2 while held, 3 at release: "Dana's hold-to-spin") | Nathan (host) | The generic `held` rule always does Nathan's whip-spin side effect | No (`held` is spec v0.29) | Make it data: the rule's optional `phase = {field = "attack_phase", held = 2, release = 3}`, with `attack_phase` a catalogued field in `simon.json`/`soma.json` (ctrl +612). The engine writes it only when the rule names it. Nathan's host package names it. Do it **after** the held-spin fix (hand-over "First"), in the same area (minor) |
| **C1** (**retired 2026-12-01**: side-by-side checks passed; the built-in mod is a behaviour mod, Mod Loader 08b5594; the header and its rows deleted) | `glyphs.h` + rows `refectio`/`arma-custos` (features.h 2504-2513) | Glyphs | Whole compiled port | **K7**. Proofs `proof-refectio` (Lua and WASM) and `proof-arma-custos` exist; side-by-side game check owed | Existing API (modifier, claims, draw queue). Needs A1 first |
| **C2** (**retired 2026-12-01**: side-by-side checks passed; the built-in mod is a behaviour mod, Mod Loader 08b5594; the header and its rows deleted) | `shieldrod.h` + 14 rows + thunks `shield-rod/prepare,attack` (2516-2529, 2602-2603) | Shield Rod | Whole compiled port | **K7**; `SHIELD_ROD_BEHAVIOUR_PLAN.md` I (side-by-side) owed | Existing API (strikes, guard box, net, sounds). Needs A1 first |
| **C3** (**retired 2026-12-01**: side-by-side checks passed; the built-in mod is a behaviour mod, Mod Loader 08b5594; the header and its rows deleted) | `familiars.h` + 8 rows + thunks (2531-2538, 2620-2621) | Familiars | Whole compiled port | **K7**; `FAMILIARS_BEHAVIOUR_PLAN.md` G1-G11 (G1 next), then the Lua mod and §5 tests | G1-G11 (generic, already designed) |
| **C4** | `nathan.h` + 22 rows (2546-2573) incl. `nathan::art_when` | Nathan | Whole compiled port | **K7** after H6 (host Nathan; held spin fix owed) | Character host |
| **C5** | `collshapes.h` 167-177 + 1162-1185 (ELEF's six masks for `HOD_COLLSHAPES=1`), `hiddenwarp.h` 34-36 + 106-137 (HIDE/AUTO/DOOR for row `hidden-warp`), `cardicon.h` 40-60 + 121-164 (`card-icon.txt` reader, rows `card-icon`), features.h 2575-2592 | Enhanced Level Editor Features, Familiars/Nathan card icon | One-release legacy defaults (spec v0.28 F) | **K8** (built as planned) | Delete in the release after K5/K6. ELEF's markup (`make_hodmods.py` v7/v8 `kinds_markup`) and the `menu_icons` rows already carry the data |

**Reviewed, generic, no action** (base-game facts or engine mechanics any mod uses):

- `hodproxy.cpp` base clones (`bcx`, 537-3100: per-class tables for base enemy classes, `axe_am`, `fm68`, `evil`,
  `disk00`). These are Enemy Maker engine facts about base-game classes.
- `charhost_templates.h` / `gen_charhost.py` (Simon and Soma are base characters). The seats `dlltest12-15` with
  marks. The `census` and `hubtest*` rows (dev only).
- The item events' index exceptions (consumable 22 and 62, features.h 2030/2063) are base-game item rows.
- `bh_move.h` and the speed/jump/attack_speed hooks were scanned over all 12 base modules. Simon's `835B970C` is the
  base module's address.
- The `behaviour` hub rows; guard/target shapes (the game's own guard helper); `bh_net.h` (spawn event 11/1); the
  `GameFn` list (`GF_CEILING_PUSH` and `GF_WEAPON_ATK` only cite their first user); `EO_BOSS_START`;
  `own_shots_only` and `bank` as such. `own_shots_only` filters the module's requests by its own preload lines, which
  is generic. It moves with A2 only because it is checked against templates.
- Comments that cite Dana's mods or Shield Rod as the first user are attribution only. Optional rewording (minor).

**Outside `tools/hodproxy`, noted:** `tools/cotmmodule` (compiled CotM module overrides) leaves the package when the
CotM plan's SCRIPTED path is on (`COTM_ENEMIES_BEHAVIOUR_PLAN.md` line 157). `tools/nathanmodule` is retired by H6. Neither is proxy code.

**Not a proxy finding, but urgent for every session:** the **shared git index is stale**. `git diff --cached` shows
83 staged deletions of files that exist on disk and in HEAD (for example `tools/hodproxy/behaviour/bh_character.h`,
`charhost.h`, `COMPILED_MODS_TO_LUA_PLAN.md`, `tools/charhost/templates/soma.json`): 223 files, -31,560 lines. A
plain `git commit` from the shared index would delete them. Only private-index commits are safe until someone runs
`git read-tree HEAD` on the shared index (coordinator's call).

## 2. Generic replacements (spec sketches)

### 2.1 A1: shared helpers out of the mod ports (no API change)

- `gamecore.h` (next to `hubcore.h`): `rd/wr/rdf/wrf/rd8`, `entity_of`, `player_of`, `stats_of`, `local`, `alive`,
  `max_hp`, `facing_left`, plus the managers' and game functions' addresses that the engine uses. The same SEH guest
  reads apply. The engine's `glyphs::` and `shieldrod::` names become `gc::`. Also the **settings reader**
  `Settings`, `read_settings`, `need`, `parse_number` and `opd_frames` (glyphs.h ~116-128): `cardicon.h` (until K8), `shieldrod.h`, `familiars.h` and `nathan.h` call them, so C1 (deleting
  `glyphs.h`) would break the other ports without this move. Every remaining port then includes `gamecore.h`.
- `behaviour/bh_art.h`: `Art`, `art_check`, `art_resource`, `art_keep`, `art_draw` (unchanged code).
  `glyphs.h` uses it for its own art until C1.
- `behaviour/bh_gamefacts.h`: the collider heap/vtable/bytes/table, `kFnColliderAlloc/Init/Submit`, `kFnSlotFree`,
  `kFnResolve`, `submit_area`, `in_stage`, `stage_size`, the stage manager, the player list, the guard shape vtable
  and caller, sound and bank functions, the audio queue.
- Check: `run_all` green with no test edits except the include lines. `grep -n "glyphs::\|shieldrod::\|familiars::\|nathan::"`
  outside those four files, their own rows and their settings calls must be empty. One boot check.

### 2.2 A2: enemy and shot templates as data, named field writes (spec v0.30 "module templates")

*Specified 2026-12-01: `BEHAVIOUR_API_SPEC.md` "v0.30: module templates and named field writes" (wins over this sketch
where they differ: moment sides `:before`/`:after`, base catalogues, template `lines`, recipes, the golden test).*

**Templates (base-game facts, data):** `tools/enemyhost/templates/<name>.json` → `gen_enemy_templates.py` →
`behaviour/bh_enemy_templates.h`. This is generated, like `charhost_templates.h`, and fingerprints are read from the
recompiled module. One file per DLC module class:

```json
{"name": "bat", "module": "dll_fcbat", "shot": false,
 "think": "0x117E8", "hit_flag": "0x44D2", "alloc": "0x314A4",
 "pointers": {"sprite": "0x2B8"},
 "fields": {"attributes": ["u32", "0x1DC"], "collision_on": ["u8", "0x229"], "floor_probe": ["u8[4]", "0x268"],
            "sensor_x": ["f32", "0x23C"], "sensor_y": ["f32", "0x240"], "body_top": ["f32", "0x244"],
            "body_left": ["f32", "0x248"], "body_right": ["f32", "0x24C"], "floor_sensor": ["f32", "0x250"],
            "body_bottom": ["f32", "0x254"], "collision_mask": ["u32", "0x44A0"], "collision_mask2": ["u32", "0x44A4"],
            "sprite.ground": ["u8", "sprite+0x66"], "sprite.pos": ["u8[8]", "sprite+0x40"], "sprite.drawn_pos": ["u8[8]", "sprite+0xC4"]}}
```

`legion`: `think 0x12548`, `alloc 0x31564`, pointer `layers 0x2C8` with an array `layer[31]` stride 0x84 `{shown: u8
+0x29}`, and `corpse_mask u32 +0x44C4`. `legion_body` (shot): update `0x11D40`, `state i32 +0x324`, `end` recipe
`state = 4`, die recipe `state = 2`. `zombie_soul` (shot): update `0x11D38`, `end_now` vtable slot 16, `timer f32
+0x320`, `limit f32 +0x32C`, `dir i32 +0x324`, `state +0x318`, `end` recipe = velocity 0 and `timer = limit + 1` each
think. The field names above are the generator's job to settle against the RE notes. They are not a fixed list.

**Mod markup (the declaration):** `behaviour.enemies[i].fields`, written to behaviour.txt as `field <enemy id>
<moment> <name> <op> <value>`:

- moments: `setup` (after s2 and at the first think), `activate` (after s3 and at the first think), `died` (before and
  after s32), `death_start` (once), `death_beside` (before and after the template's think in a death sequence with
  `template = "beside"`: today's `behaviour_enemy_death_beside`), `after_think` (after the mod's think when the
  template's think did not run: today's bat sync point).
- ops: `set`, `or`, `clear`, `copy <field>`. A value is a number, or one per element for an array (`floor_probe = [1,
  1, 1, 1]`); `layer[1..30].shown = 0` is a range.
- Rules (loader and engine): only names the template catalogues (no raw offsets: `behaviourmod.py`'s "never raw
  pokes" stays true); only on the declared clone's own module object and the pointers its template names, never a
  base enemy object. Each write runs through `block_ok`. The engine applies a field line only while the clone's think
  is the template's (today's `tmpl_ok`). At most 32 lines per enemy. Applied natively at the moment, lock-free, with
  no script.
- Reading: the existing handle fields read any catalogued field of the clone's template, as `e.<name>` on a mod's own
  enemy and `s.<name>` on a declared shot (`bh_game_api.h` `enemy_field_of` gains a template lookup). This replaces
  `SF_DIR`, `SF_ENDS` and the S2 state fields with names from the template. Existing names stay as aliases for one
  release. No new call.

**What the CotM mod writes instead of options** (the loader translates the old names for one release):

| Old option | Field lines |
| --- | --- |
| `poison_touch` | `setup attributes or 0x4000` |
| `floor_walker 8` | `setup collision_on set 1; floor_probe set [1,1,1,1]; sensor_x set 12; sensor_y set 0; body_top set -34; body_left set -8; body_right set -14; floor_sensor set 8; collision_mask set 0x24012; collision_mask2 set 0; body_bottom set -14; sprite.ground set 1` |
| `no_collision_dying` | `death_start collision_on set 0` |
| `hide_layers 1-30` | the same lines at both `activate` and `death_beside`: `layer[0].shown set 1; layer[1..30].shown set 0` |
| `no_corpses` | `died corpse_mask or 0x1FF` and `death_beside corpse_mask or 0x1FF` |
| bat sync (implicit for `template bat`) | `after_think sprite.drawn_pos copy sprite.pos` |
| `legion_body` / `zombie_soul` end, `shot_keep` | the template's `end` / `die` recipes and `end_now` slot (template data, no mod lines) |

Engine work: the generator plus a table; `bh_enemies.h` parses `field` lines against it; the 6 moments call one
`apply_fields(moment)` in place of the per-option code; template field reads go through `enemy_field_of`. The options' code and `kEnemyTemplates` are deleted.
`own_shots_only` and `bank` stay as generic options.

### 2.3 A3, A4, A5

Specified in the table. A3 is ~15 lines in `hodproxy.cpp`. A4 is RE plus a table (G7b). A5 is one optional rule key
and one catalogued field.

## 3. Work list by owner (in order)

**Proxy writer** (`local_91d9e751-…`, Opus; one Sonnet high reviewer per change; boot check owed each):

1. The held-spin fix already in its hand-over ("First"). Unchanged.
2. **A1 helper move.** Pure refactor, at a clean point before Familiars G1 (both touch `features.h`). Every K7
   retirement is blocked until this lands.
3. **A3 shot-module rule.** Small; can ride in the same boot DLL as A1.
4. Familiars G1-G11 as handed over. A4 joins G7b (full kind table).
5. **A2 module templates** (spec v0.30 text first, Opus): generator, `field` lines, `apply_fields`, template field reads
   (`e.<name>` / `s.<name>`); delete the options' code and `kEnemyTemplates`. Offline: the old option tests rewritten as field
   lines must give the same writes (golden: per moment, the bytes written).
6. **A5** held phase as data (after 1 passes in game).
7. **K7 retirements**, each after its side-by-side game check: C1 Glyphs → C2 Shield Rod → C3 Familiars → C4 Nathan.
   Each one deletes the `.h`, its rows and thunks, and its `#include` in `features.h`.
8. **K8** (the release after K5/K6): C5 legacy defaults, the `hidden-warp`/`card-icon` rows, the `hodshotmodules cotm`
   mark, the old enemy option names and the `SF_*` aliases.

**Mod side:**

- **Mod Loader session** (`tools/hodlib`, `tools/modloader`): `behaviourmod.py` parses and validates `fields` against
  the template catalogue, which the generator also writes as JSON for Python. It translates the old option names to
  field lines for one release, with tests (A2). `hodmod.py` drops each K7 feature from `FEATURES` /
  `SHARED_FEATURES`, and drops `nathan_dss_computed` with C4. `hodmods.py` log lines for the new mark.
- **CotM kit / Catacombs line** (`make_hodmods.py` ~2170-2190, the CotM `.hodmod`): write `fields` instead of
  `options` (table in §2.2), and raise the mod version. No module renames are needed for A3: the modules.txt lines are
  already in the generic form.
- **Built-in mods** (`make_hodmods.py`): Glyphs, Shield Rod and Familiars switch from `features` to `behaviour` at
  their K7 steps (the proofs become the built-ins). ELEF ships `kinds_markup` (v7/v8) as default before K8.
- **Nathan builder** (host package): names the A5 `phase` in its `held` rules. Switches to the host package at C4.
- **Familiars Lua** (`proof-familiars`, per `FAMILIARS_BEHAVIOUR_PLAN.md` §3) after G1-G11.

**Game checks** (only with the user's chat OK, under the shared test lock; fast captures or memory reads):

| Check | For | Pass |
| --- | --- | --- |
| GC1 | A1 + A3 boot DLL | Boot; a Catacombs start logs no `modules: refused line` and the seven shots fire (Cerberus spit, a Worm soul); one Glyph cast and one Shield Rod guard behave as before |
| GC2 | A2 side by side (old proxy + old options vs new proxy + field lines, same Catacombs chapter) | Skeleton Bomber walks floors and doesn't fall through; Cerberus shows layer 0 only, breaks no corpses, its death runs beside with only its own shots (offline golden test of the `death_beside` moment first); Bat sprite follows the body; souls and the Lightning Orb end on time and `shot_keep` holds; poison on touch. Memory reads of the written fields equal the old ones |
| GC3 | A5 | Host Nathan hold X: spin (motion 191), release ends it; phase field reads 2 then 3 |
| GC4-7 | C1-C4 | The existing side-by-side plans (glyph proofs; Shield Rod I; Familiars §5; H6) |
| GC8 | K8 | An ELEF level and a tagged mirror start from kind files only; card icons from `menu_icons` |

**Done** means: `grep -rn` of `tools/hodproxy` (without `behaviour/proof` and the generated catalogues) for mod ids,
mod names and the CotM/Nathan/Familiars/Glyph/Shield Rod constants finds only attribution comments; `features.h`
holds only the `behaviour`, `collision-guard`, kind, `census` and `hubtest*` rows.

## 4. New API surface (kept small)

One mechanism (module templates: data plus named field writes) replaces the enemy options, the bat sync and the
template table. Template field reads on the existing handles (`e.<name>`, `s.<name>`) replace the per-field shot
constants, with no new call. One optional rule key (A5). A1 and A3 add no API. A4 fills an existing table.
