# Compiled proxy mods to Lua/WASM + engine kinds: plan (2026-11-30, Opus; design only)

User rule (2026-11-30): everything not in base HoD goes in Lua/WASM; no compiled mod code. The HoD proxy stays the
only native code and holds **generic engine features only**. This plan covers every mod still compiled into
`tools/hodproxy/*.h`. Its main subject is **Enhanced Level Editor Features** (mod id `collision-shapes`). Its markup
is the data the Level Editor and the Mod Loader write.

**Status:** design, not built. The spec text is merged as **v0.28** ("v0.28 amendments: level and menu kinds" in
`BEHAVIOUR_API_SPEC.md`; v0.27 is the item events). The spec's v0.28 section is the normative text and follows
§8; this plan's §6 is the earlier draft, kept for history (its `collision_shapes` row matches §8).

**Revision 2 (2026-11-30, the user via the coordinator):** collision shapes are a general markup that
third-party mods define (§8), with ELEF's six as the worked example (§9). This replaces the first draft's fixed
six-part `collision_shapes`.

Standing rules: base-game AI is never edited or hooked. No exe or runtime changes. Each change gets one Sonnet high
reviewer (2 clean rounds, at most 3). Game launches only with the user's chat OK and the shared test lock. The proxy
code is the proxy writer's: other sessions ask it for changes.

## 1. Inventory

"Hot" = how often the hooked path runs. "Thread" follows spec v0.5: there is no single game thread, and hooked
functions run on 4+ host workers.

### 1.1 Enhanced Level Editor Features (`collision-shapes` mod: features `collision-shapes` + `hidden-warp`, plus the Jump Boots Lua)

| Part | File | Hooks | Thread / heat | Data it takes |
| --- | --- | --- | --- | --- |
| Extended collision (half and quarter blocks) | `collshapes.h` + `hodproxy.cpp` `collshapes_boot` | Full ports, not hub rows: whole-function entry patches of the cell read `sub_823C31D8` and the four probes (floor `823C2D80`, ceiling `823C29C8`, walls `823C2468` / `823C2720`). The ports call the game's own object functions (`823C3F30`, `823C44D0`, `823C4708`). There is a boot self-check (the ports with ext off must equal the game's functions, bit for bit), and the code is fingerprinted with `hubmasks.h` | **The hottest path in the game.** 564 call sites: every entity's movement, every frame, several probes each. Runs on any worker, often inside the game's collision work. No lock, no allocation, no script is possible here | The level's own collision layer: cell codes **0x11-0x16** in the stage's `hit` u16 cells. Turned on by `HOD_COLLSHAPES=1` in the start's environment (Mod Loader start, Play `--collision-shapes`). The six shapes are a fixed `part_of` table in the code, so it has no settings file |
| Hidden warp mirrors | `hiddenwarp.h`, 4 hub rows in `features.h` | `823ADF68` warpMirror parameter reader (after: records the object and its kind); `823AEBF8` warpMirror draw (skips it for a marked mirror); `82461BF8` the player's mirror prompt (AUTO: sets `+0x1A8` itself, no prompt); `825A0E88` button prompt constructor (DOOR: text id `0x000C001A` "Enter mirror" becomes `0x000C001C` "Enter") | Parameter reader: once per mirror at setup. Draw: once per mirror per rendered frame. Prompt: per player per frame while in a mirror's zone. Prompt constructor: rare. All on workers, under a small SRW lock over a 256-entry record table | The level's warpMirror gimmick params, **word 3** (the game never reads it): `"HIDE"` 0x48494445, `"AUTO"` 0x4155544F, `"DOOR"` 0x444F4F52 (`build_package.py` `HIDDEN_WARP_*`). No settings file |
| Jump Boots | `tools/modloader/builtin/jump-boots/jump_boots.lua` | already a behaviour mod (item slot + Lua) | n/a | `item_slots` + `behaviour.items` in the manifest |

How the Mod Loader feeds them today: `hodmod.py` `FEATURES` maps `collision-shapes` to the env var
`HOD_COLLSHAPES`, and `hidden-warp` to `HOD_FEATURES` (it is in `OPTIONAL_FEATURES`). `make_hodmods.py`
`collision_shapes_manifest` (version 6) lists both under `features` and `needs`. `build_package.py` derives the
chapter's `needs_hodmods`: `collision-shapes` when any cell uses `EXT_CODES` (and refuses when Level settings has
Extended collision off), and `hidden-warp` when `hidden_warps()` counts a marked mirror. `chapterpack.py`
`NEEDABLE_HODMODS` names both "Enhanced Level Editor Features". `hodmods.py` parses the proxy log lines
(`collshapes: on/off/warning`).

### 1.2 The other compiled mods

| Mod (feature) | File | Hooks (`features.h` rows) | Hot paths | Data | Lua/WASM state today |
| --- | --- | --- | --- | --- | --- |
| Glyphs (`refectio`, `arma-custos`) | `glyphs.h` | skill factory, player update, STR total, status summary, owner draw | STR total: a stat getter on any thread (hot, return value). Owner draw: per player per frame | `<id>.txt` (glyph index, ticks, STR numbers, art keys) + art OPDs from the player's ROM | Proofs `behaviour/proof/proof-refectio` (Lua), `proof-refectio-wasm`, `proof-arma-custos` (Lua): engine step-1 acceptance |
| Shield Rod (`shield-rod`) | `shieldrod.h` | guard start, weapon attack, INT total, physical DEF, status summary, incoming damage, owner draw, spawn event, enemy HP, shape register x3 (guard box, collision lock, targets), collision lists lock, request guard; colliders' thunks `prepare`/`attack` | Stat getters (any thread). Shape register runs per shape per frame **inside the collision lock**. Owner draw per frame | `shield-rod.txt` + `shield-rod.dat` (SotN traces, from the player's disc) | `proof-shield-rod/main.lua`; gap list + engine parts in `SHIELD_ROD_BEHAVIOUR_PLAN.md` (A-I) |
| Familiars (`familiars`) | `familiars.h` | player update, owner draw, spawn event, enemy HP, shape register (lock + hurt boxes), collision lists lock, request guard | Hurt-box collection in shape register (inside the collision lock). Owner draw per frame | `familiars.txt` (≈40 balance keys), card rows/art/bank from recipes | none yet |
| Card icon (`card-icon`) | `cardicon.h` | `823E0410` icon frame + five equipment-screen column loops | Menu frames only (equipment screens), any worker | `card-icon.txt`: `card_frame`, `card_dim_frame`, `character_1..5` | none; it is a UI table, not behaviour |
| Nathan (`nathan-dss`) | `nathan.h` | ~25 rows: spawn event, heart pickup, item text, menu footer, Martial Arts page, mastery, status summary, incoming damage, DEF, attack value, collision lock, frame draw, weapon scope, whip clip, palette lookup, select draw, contact | Frame draw + palette lookup are render-hot. Contact and damage paths are return-value paths | `nathan-dss.txt` + `.dat` | Moving to the **character host** (spec v0.23, H6 session `character-host-h6-proper`); `proof-nathan-host` |

Generic infrastructure that is **not** a mod and stays native: `hub.h`/`hubcore.h` (chains, the collision lock
`collision_locked`, `request_guard`), the implied `collision-guard`, `hubmasks.h` (generated fingerprints),
`redirects.h`, the `behaviour/` engine, `charhost*.h`.

## 2. The split, per mod

The rule for deciding: a script can run only at the engine's queued points under its mod's lock (spec v0.5, v0.6). It
never runs on a path that is (a) hot enough that a lock or a VM call per use costs frames, (b) inside a game lock
(the collision lock, a critical section), or (c) a return-value path that must answer at once. Those paths get a
**declarative engine kind**. A kind is a table that a mod's markup fills, which the engine applies natively and
lock-free. A kind is generic: it names game concepts (a cell code, a gimmick tag, a menu slot), never a mod.

### 2.1 Extended collision → engine kind **`collision_shapes`** (general shapes in markup; no script)

- **Engine (proxy writer):** `collshapes.h` stays as the port (the boot self-check is unchanged: with no custom
  code it must equal the game). Its custom-code branches read **per-shape tables** built at boot from the markup,
  instead of `ext_code()` / `part_of()`. The tables are chosen **per stage** at the stage enter (§8.5). Each call
  costs a fixed number of table loads, whatever the shape (§8.7). Full design: **§8**.
- **Markup:** mods define shapes (`behaviour.collision_shapes`: body + kind + water). Levels allocate local codes
  0x11-0x1F to the shapes they use, by identity (§8.5). ELEF's six are ordinary entries (§9).
- **Script:** none. Collision can't call scripts. `hod.debug`'s cell view shows the shape (§6.5).
- `HOD_COLLSHAPES=1` stays only as the one-release legacy switch (§3.4); Play stops setting it.

### 2.2 Hidden warp mirrors → engine kind **`gimmick_tags`** (warpMirror options) + an optional event

- **Engine:** `hiddenwarp.h` becomes table-driven. A **tag** is the 4-byte word 3 of a warpMirror's params. The
  merged per-start table maps a tag to options:
  - `draw` (bool, default true): false skips the game's draw (today's HIDE).
  - `activation`: `"prompt"` (game default) or `"touch"` (today's AUTO: on the prompt call for the mirror's own end,
    set `+0x1A8` as message 521 does, and show no prompt; the game's own checks still run).
  - (No `ends` option: a `touch` mirror warps from its first end only, because the hook acts only at
    `+0x1A4 = 0`, and the second end shows nothing. That is today's AUTO.)
  - `prompt_text`: a game text id (u32). DOOR = `0x000C001C`. Only the prompt constructor's text id is swapped, and
    only when `r4 = 0x000C001A`, `r5 = 267` and the sender is a tagged mirror (as today). Any id is allowed, so mod
    text from text overlays works too. The loader checks the id is a valid group/line.
  - Records: same as today (the 256-entry ring, vtable check). Hooks are installed only when the table is non-empty: the loader names the hub feature in `HOD_FEATURES` then
    (§3.3).
  - The legacy tags HIDE/AUTO/DOOR are **not** built into the proxy. Enhanced Level Editor Features declares them in
    its markup.
- **Script:** none in v0.28. A later `mirror_warp` notification (for door sounds, counters) would need a new hook on
  the mirror's step `823AE6C0` or its message-521 handler `823AF7D0`, with a fingerprint, a queued event and its own
  tests. It is left out until a mod needs it; Enhanced Level Editor Features does not.
- Base-game rule: a warpMirror is a gimmick, not an enemy or AI. Today's hooks (skip a draw, set the byte that RT
  sets, swap a prompt text) stay as they are, so the rule is unchanged.

### 2.3 Card icon → engine kind **`menu_icons`** (no script)

- The menu columns run per menu frame on workers, and the answer is a return value (the frame number). This is a
  pure table: `{slot: "enchanted", characters: [2, 12, ...], frame: <id>, dim_frame: <id>}`, which the engine
  applies in `cardicon.h`'s hooks. Frames are named by an overlay output (the loader resolves the appended frame
  numbers, as it writes `card-icon.txt` today). Today the two frames come from the loader's own append to
  `p_ui_equip0.opd` for Familiars/Nathan. K1 must make that append a declared overlay output (a `sprite-edit`
  append that reports its frame numbers), so a `menu_icons` row can name it. Each mod (Familiars, Nathan) declares its own row. The engine merges
  them and refuses a character claimed twice with different frames.
- `cardicon.h` already has no Familiars/Nathan code: only its settings source changes (from `card-icon.txt` to the
  merged kind table). It is the smallest kind.

### 2.4 Glyphs, Shield Rod → existing API (scripts), retire the compiled features

- Hot paths are already covered by declarative API: STR/INT/DEF getters → `hod.modifier` (§5.4, lock-free
  snapshots); incoming damage → damage rules (v0.6 A); attack value → attack rules (v0.8); casts → claims
  (v0.7 A, v0.21 A). Shape register / collision lists → the engine's own native guard-box and target tables
  (`behaviour_guard_shape`, `behaviour_target_shape`, already built). Scripts read them later with
  `hod.guard_box` and `hod.nearest_enemy`. Owner draw → the draw queue (§5.7, v0.7 B).
- Work left: finish `SHIELD_ROD_BEHAVIOUR_PLAN.md` I (side-by-side game test, compiled vs Lua) and the glyph proofs'
  game checks. Then the built-in `.hodmod`s switch from `features` to `behaviour` and the rows are deleted from
  `features.h` together with `glyphs.h` / `shieldrod.h`.
- No new kind needed.

### 2.5 Familiars → scripts on existing API + a gap list (like Shield Rod's)

- Same engine surface as Shield Rod: per-player driver (`after_update`), strikes (`bh_strike.h`) for the familiars'
  attack areas (owner machine applies damage), `hod.nearest_enemy` from the native target table (replaces
  `hurt_shape` collection), net through the spawn-event channel (Sword Brothers "SB"/"RO" → `hod.net`), draw queue,
  sounds, combo window (v0.20 I: down, down-forward, ... + X/Y within 30 frames), `hod.store`, not needed.
- Probable gaps to confirm by a `FAMILIARS_BEHAVIOUR_PLAN.md` inventory (proxy writer, Opus, from `familiars.h`):
  a follower actor that isn't a shot (scripted actor §5.6 may cover it), casting a base skill (the Faerie's
  Charlotte Heal, kind 8 index 2), curing status (poison/curse/stone), soul-steal HP heal, orb-ring art.
  Each gap becomes either a generic call or a declared form. Nothing familiar-specific goes in the engine.
- Retire `familiars.h` after a side-by-side test.

### 2.6 Nathan → character host (H6), already planned

- `nathan.h` is retired by the character host (spec v0.23, CHARACTER_HOST_DESIGN.md H6, session
  `character-host-h6-proper`). Nothing new here. Its `card-icon` row moves to `menu_icons` (§2.3).
- Render-hot paths (frame draw, palette lookup) are host features (`charhost.h`, generic per seat), not script calls.

### 2.7 What stays in the proxy afterwards

The hub, locks, guards, redirects, the behaviour engine and its kinds (`collision_shapes`, `gimmick_tags`,
`menu_icons`, modifiers, rules, claims, strikes, targets, stores, character host). Also `collshapes.h` and
`hiddenwarp.h` as **generic** kind implementations (renamed `behaviour/bh_cellshapes.h`, `bh_gimmicktags.h` when
moved), and `cardicon.h` as `bh_menuicons.h`. No mod id, item id or mod-specific number is left in proxy code.

## 3. Enhanced Level Editor Features as a normal behaviour mod

### 3.1 Its `.hodmod` (built-in, `make_hodmods.py` `collision_shapes_manifest`, version 7)

Same id `collision-shapes` and the same UUID, so installed chapters that need it keep resolving. The title stays.

```json
{
  "format": "hodmod", "format_version": 1, "id": "collision-shapes", "version": 7,
  "title": "Enhanced Level Editor Features",
  "needs": ["item-slots", "behaviour", "file-overlay", "sprite-edit"],
  "touches": ["collision-checks"],
  "builds": [{"name": "...v0.6.0", "family": "wrexxial", "tested": true}],
  "item_slots": ["jump-boots"],
  "overlays": ["...jump boots icon..."],
  "behaviour": {
    "api": 1,
    "scripts": [{"id": "jump-boots", "lua": "files/behaviour/jump_boots.lua"}],
    "items": {"boots": {"item": "jump-boots"}},
    "collision_shapes": [
      {"id": "half-left",            "name": "Half block, left",            "kind": "solid", "rects": [[0, 0, 8, 16]],  "default_code": 17},
      {"id": "half-right",           "name": "Half block, right",           "kind": "solid", "rects": [[8, 0, 16, 16]], "default_code": 18},
      {"id": "quarter-top-left",     "name": "Quarter block, top left",     "kind": "solid", "rects": [[0, 0, 8, 8]],   "default_code": 19},
      {"id": "quarter-top-right",    "name": "Quarter block, top right",    "kind": "solid", "rects": [[8, 0, 16, 8]],  "default_code": 20},
      {"id": "quarter-bottom-left",  "name": "Quarter block, bottom left",  "kind": "solid", "rects": [[0, 8, 8, 16]],  "default_code": 21},
      {"id": "quarter-bottom-right", "name": "Quarter block, bottom right", "kind": "solid", "rects": [[8, 8, 16, 16]], "default_code": 22}
    ],
    "gimmick_tags": [
      {"gimmick": "warpMirror", "tag": "HIDE", "draw": false},
      {"gimmick": "warpMirror", "tag": "AUTO", "draw": false, "activation": "touch"},
      {"gimmick": "warpMirror", "tag": "DOOR", "draw": false, "prompt_text": 786460}
    ],
    "families": ["wrexxial"]
  },
  "groups": []
}
```

(786460 = `0x000C001C`. The `features` block and the `collision-shapes` / `hidden-warp` entries in `needs` are gone.
Codes are written in decimal because JSON has no hex; the editor shows them in hex. ELEF can add more shapes later
(the 16 v1 bodies include proper top/bottom halves, diagonals and L shapes) as plain entries.)

### 3.2 The markup the Level Editor writes

- **Collision:** cell codes in `hit` as today, plus the level's **shape table** `collision_shapes: [{room, code,
  mod, shape}]` (mod = UUID; §8.5), saved in the project (`LEVEL_FORMAT` 8 → 9) and carried per stage in the
  `.hodchapter` (`chapterpack.py` FORMAT bump: an older loader can't run such a chapter, and its format check says
  so). A level with no custom shape writes no table, and its files stay as before.
- **Warps:** unchanged. The warpMirror Behaviour setting writes the tag into params word 3 (HIDE/AUTO/DOOR).
- **Editor (K6):**
  - The collision picker gets a "Shapes" group from the catalogue (`hodlib/kinds.py` over the built-in and
    installed `.hodmod`s, served by `server.py`), grouped by mod, each drawn from its body.
  - Painting a shape gives it the next free code **of that cell's room**, or the code it already has there. A
    shape beyond the room's limit (15, or 16 if K1a clears 0x10) is refused with a message naming the room (§8.8). Codes in use are never renumbered. Codes no cell uses are dropped on save.
  - The collision view draws each custom cell from its mask: body filled, platform tops as a line, water tint on open
    pixels, hazard hatch. Tooltips name the mod and the shape.
  - Copy/paste and prefabs carry shape identity and remap codes on paste, per destination room. A cell whose room
    changes is remapped into the new room (§8.8).
  - The level check lists the shapes' mods. A shape whose mod is not installed shows as a red "missing shape"
    cell. Building is refused until it is installed or the cells are cleared.
  - The "Extended collision" Level setting (`collision_ext`) turns on by itself when a shape is painted. It is kept
    for older projects.
- **Needs:** `build_package.py` derives the needed mods from the shape table (UUID → mod id) and from the
  (gimmick, tag) catalogue, instead of `EXT_CODES` / `COLLISION_SHAPES_MOD` / `HIDDEN_WARP_*`. A legacy level (codes
  0x11-0x16, no table) maps through the `default_code`s to `collision-shapes`, so the result is unchanged.
  `needs_hodmods` entries stay **mod ids**. `"hidden-warp"` (a feature id, written by levels built since 2026-11-29)
  stays an alias of `collision-shapes` in `chapterpack.NEEDABLE_HODMODS` and the loader's needs check. New builds
  write only `collision-shapes`.

### 3.3 What the Mod Loader writes for a start

- For each enabled mod with kinds, the loader validates them (§6.1, §9.3) and merges all mods into one file per kind:
  `HOD_FEATURE_DATA\kinds\collision_shapes.txt`, `gimmick_tags.txt` and `menu_icons.txt` (a folder of its own, so
  no mod id can clash with it). The format is the
  proxy's usual "key value" lines, one row per line, with the owning mod id on each row (for logs and fail-closed).
  A conflict makes the loader refuse the start, naming both mods: the same `default_code` from two mods, the same
  tag with different options, or the same character's icon twice. Shapes themselves can't conflict: they are
  identified by mod UUID, and codes are allocated per room of a level (§8.8). `collision_shapes.txt` holds the definitions of every
  shape the start's chapters use, and one code table per stage (keyed by the stage's name, §8.5).
- Hub rows: `gimmick_tags` and `menu_icons` run as hub rows, and the hub installs only rows named in `HOD_FEATURES`.
  So the loader adds the hub feature ids **`gimmick-tags`** and **`menu-icons`** (the renamed `hidden-warp` and
  `card-icon` rows) to `HOD_FEATURES` when the merged table is non-empty. `hodmod.py` `FEATURES` keeps them as
  engine features, not mod features: no `.hodmod` names them. `collision_shapes` is not a hub row (entry patches); it is
  on when `collision_shapes.txt` has rows. `HOD_COLLSHAPES` is not set.
- The proxy reads the kind files at its boot:
  `collision_shapes.txt` in `collshapes_boot` itself, before the self-check and the entry patch (it has to be there
  before the first collision call). The other two are read by their rows' boot check (`Spec::when`,
  as `card-icon.txt` is read today). Every kind file is read
  whether or not any mod has scripts.
- Proxy capability check: the proxy build carries the mark **`hodkinds 1`** (like `hodstores 1`). If the installed
  proxy lacks it and an enabled mod declares kinds, the loader refuses the start: "update the HoD proxy" (the needs
  check style).

### 3.4 Keeping existing levels and installs working

| Case | Result |
| --- | --- |
| Old `.hodchapter` with `needs_hodmods: ["collision-shapes"]` and/or `["hidden-warp"]` | Resolves to the built-in v7 mod (`hidden-warp` alias); level bytes unchanged; plays the same |
| New loader + new proxy, built-in v7 | Tables from markup; golden test guarantees identical collision |
| Third-party mod manifest still naming `features: collision-shapes/hidden-warp` (none known; the features were built-in only) | Loader translates to the legacy tables (loader-side compatibility, one release), with a warning. The proxy has no alias |
| New loader + **old proxy** (no `hodkinds 1`) | Start refused with "update the HoD proxy". The tools ship loader and proxy together, so this only happens with a hand-mixed install |
| Old loader + new proxy | The old loader still sets `HOD_COLLSHAPES=1` / `HOD_FEATURES=hidden-warp`. The new proxy keeps honouring those two for **one release**, with the six codes and three tags as *test defaults* in the dev-override path, logged `collshapes: legacy switch`. Removed in the release after |
| Play (`play_chapter.py --collision-shapes`) | Becomes "enable the built-in mod for this run". The keep-file `hodmods\collision-shapes.keep` path is unchanged; `HOD_COLLSHAPES` is no longer set |
| A level made before shape tables (codes 0x11-0x16, no table) | The loader writes ELEF's `default_code` table for its stages: unchanged behaviour |
| Share packs / `SHARE_PACK_VERSION` | Bump only if a share pack carries a level with a shape table (the editor's share-pack writer adds the table); old packs load as legacy levels |

The one-release legacy path in the proxy is the only mod-shaped data left in native code. It has an end date (the
next release after the kinds ship), and the release review checks that it was removed.

## 4. Order of work and owners

The proxy writer is busy (speed/jump done, then attack speed v0.26, item events, CotM D2). The engine kinds queue
**after** those, in this order, each with offline tests, one Sonnet high review, and a boot check owed:

| Step | Owner | Work | Depends on |
| --- | --- | --- | --- |
| K0 | coordinator | Merge §6 into `BEHAVIOUR_API_SPEC.md` with the next free number; one Sonnet doc review | this plan |
| K1 | **Mod Loader session** | `hodlib/kinds.py`: parse and validate `collision_shapes` (rects/mask, kinds, v1 rules §9.3), the reference table derivation (§8.7) and the shared vector file, `gimmick_tags`, `menu_icons`; resolve chapters' per-stage shape tables (and legacy `default_code`s); merge plus conflict check; write the kind files; `hodkinds 1` check; tests | K0 |
| K1a | Mod Loader session (small, any time) | Scan every library and DLC stage for codes 0x10 and 0x17-0x1F. The result decides the allocatable range (§8.5) | none |
| K2 | **proxy writer** | `collision_shapes` v1: per-shape tables (§8.7) built at boot before the patch, probe branches on run tables, profile stand-ins (§8.4), kinds/water, per-stage table pointer at `h_stage_enter` (check the stage-name read), golden tests (§4.1), legacy-switch path, `hodkinds 1` mark | K0 (file format from K1's spec), K1a |
| K3 | proxy writer | `gimmick_tags` kind: table-driven `hiddenwarp.h`, hub rows renamed `gimmick-tags` (`hidden-warp` kept as a legacy alias for one release); offline tests with a fake mirror object | K2 (same mark) |
| K4 | proxy writer | `menu_icons` kind: `cardicon.h` rows renamed `menu-icons`, reading the kind file (`card-icon.txt` stays read while Familiars/Nathan are compiled) | K2 |
| K5 | **Mod Loader session** | `make_hodmods.py` v7 manifest; translation of legacy `features`; `FEATURES` entries `collision-shapes`/`hidden-warp` kept only for the legacy path; log parsing of the new lines (`kinds: collision_shapes on (stage <name>: N shapes from <mods>)`) | K1-K3 |
| K6 | **Level Editor session** | Shapes in the picker and the collision view, per-room code allocation (§8.8) and the shape table (`LEVEL_FORMAT` 9), copy/paste remap, missing-shape cells, `build_package.py` needs via `kinds.py`, chapter format bump, `NEEDABLE_HODMODS` alias, Play switch, the user guide ("Enhanced Level Editor Features" is now a normal behaviour mod; custom shapes), headless Edge suites | K1, K5 |
| K6b | Mod Loader session | Copy §9 into `docs/HODMOD_REFERENCE_FOR_AI.md` ("Collision shapes") as built; one Sonnet doc review | K1, K2, K6 |
| K7 | proxy writer + CVHDmods line | **C1-C3 done 2026-12-01** (`glyphs.h`, `shieldrod.h`, `familiars.h` deleted; built-ins switched in Mod Loader 08b5594); `nathan.h` (C4) stays until H6. Retire `glyphs.h`, `shieldrod.h` after their side-by-side game checks; `familiars.h` after its gap plan (§2.5) and Lua; `nathan.h` after H6. Each retirement: built-in `.hodmod` switches to `behaviour`, rows deleted from `features.h` | per mod |
| K8 | proxy writer | Release after K2-K6: remove the legacy-switch path | one release |
| K9 | Mod Loader + Level Editor | v1b: open 1-px columns and kind `walls` in the validator and the editor after G7 passes (no proxy code) | G7 |
| K10 | proxy writer (Opus RE first) | v2 free heights: RE of the cell-classifying callers (`82454AA8`, `82456150`, enemy edge checks), a design note, then the shape-aware answer. **RE, design and the loader side done 2026-12-03** (COLLISION_SHAPES.md §7: no new hook; stand-ins from each column seen by halves, bodies within 4 rows; `kinds 2`, mark `hodkinds 2`); proxy side to build (`collshapes.h` `build_shape`, vectors v2), then game checks K10-G1..G7 | v1 shipped |
| K11 | proxy writer | v3 partial stock slopes: the per-pixel "answer as stock code" mode in the probes, slope stand-ins, `slopes` markup in `kinds.py` and the editor | v1 shipped |

K2-K4 touch only `tools/hodproxy` (one writer at a time). K1/K5 touch `tools/hodlib`, `tools/modloader`,
`make_hodmods.py`. K6 touches `tools/hodlib/build_package.py`, `chapterpack.py`, `play_chapter.py`, editor files.
So K1 and K2 can run in parallel (K2 builds against the file format K1 writes down first).

### 4.1 Test plan

Offline (no game):
- **Golden collision** (K2): `test_collshapes.py` with the game image runs today's ports (ext on) and the
  table-driven ports with **ELEF's six markup entries** allocated to 0x11-0x16 (as the loader writes for a legacy
  level), for every code 0x00-0xFF × every in-cell position × the five functions, with object paths. They must agree
  **bit for bit**: r3, and the registers the self-check compares. The cell read's stand-ins must equal today's
  `cell_standin` at every point. Also:
  - an empty stage table must equal ext off;
  - the same six allocated to other codes (e.g. half-left at 0x17) must answer at those cells as 0x11 does today;
  - a stage without a table (a base stage) must be stock after a custom stage, which checks the pointer swap.
  - an override-layer byte of 0x11-0x16 over any main cell must answer as today (the code is the override byte, the
    room the main cell's);
  - per room: one shape at different codes in two rooms, a room with its own entries plus defaults, and the wall
    probes' extra rows crossing into another room.
- **General shapes** (K2): each v1 body (the 16 quarter unions × each kind × water) against a reference model (the
  §8.2 rules on the mask, in Python), and the stand-ins against §8.4's table. `kinds.py` and the proxy must give
  byte-identical tables for the shared vector file.
- `test_collshapes.cpp` boot self-check unchanged and green.
- K3: fake warpMirror object + prompt messages. HIDE skips the draw; AUTO sets `+0x1A8` only for end 0 at idle;
  DOOR swaps only the mirror's prompt text; untagged mirrors and other prompts are untouched; record ring overflow.
- K1/K5: validator tests (each §9.3 rule, rects and mask both given, a bad mask line, `water` with a hazard kind,
  `hazard-platform` with a B column, a bad text id, two mods with one `default_code`, `hodkinds` missing); per-stage
  tables from chapters; a legacy chapter gets the default codes; a v7 manifest round trip; the legacy translation.
- K6: editor suites for painting a shape, per-room allocation, a refused shape beyond a room's limit, the remap
  when a cell's room changes (brush, Auto rooms overflow), copy/paste remap across rooms, a missing-shape
  cell, mask drawing; `build_package` tests: a level with 0x11-0x16 cells and HIDE/AUTO/DOOR mirrors gives the same
  `needs_hodmods` as before (except `hidden-warp` → `collision-shapes`); old chapters load; headless Edge suites
  (`tools/editor/static/tests/`); Play dry run (`--collision-shapes`) sets no `HOD_COLLSHAPES`.
- Proxy `run_all.ps1`, `check_proxy.ps1`; boot check of the built dxgi.dll (no `thread_local`, nothing heavy in
  DllMain: memory `proxy-no-thread-local`).

In game (Wrexxial `game`, the user's OK + test lock; never `game_fresh_v060`; ViGEm pad, no mnk mode):
- G1 collision level (the existing half/quarter test level, a legacy level): walk on and under each of the six
  blocks, wall-slide both sides, jump into ceilings, a moving platform next to a block. Compare against the
  2026-11-22 notes (identical behaviour expected). `hodproxy.log` shows the kinds line. Then the same level
  re-saved with a shape table, and one with half-left at 0x17.
- G2 warp level with HIDE, AUTO and DOOR mirrors: nothing drawn; AUTO warps on entry only from the first end; DOOR
  prompt reads "Enter"; an untagged mirror unchanged.
- G3 card icon: Alucard with Familiars, and Nathan, on the equipment screens (normal and dimmed).
- G4 legacy: an old chapter (`needs_hodmods: ["hidden-warp"]`) starts and plays.
- G6 new v1 bodies and kinds: the L shapes and diagonals (walk, wall, ceiling, stand), a platform quarter (stand,
  drop through), `solid` + water (in water above, dry on top), `hazard` and `hazard-platform` (hurt on entry, not
  standing). Enemies walking near the shapes (edge checks see the stand-ins).
- G7 (for v1b) 1-px column bodies: a 4-px pillar, a 4-px step, kind `walls`; find the narrowest run the player's
  body sampling never misses.
- G5 (optional, if a second machine or instance is available) online: host and guest both with the mod; the guest
  walks on half blocks and uses an AUTO mirror.

## 5. Risks

- **Performance (collision):** the cell read and probes are the hottest code in the game. A custom code costs a
  stage-table pointer load, a slot byte and one or two per-pixel table bytes, whatever the shape. A stock code
  costs the pointer load and the slot byte, where today there is a range compare. Tables are immutable for the
  start and the pointer changes only at stage enter, so there is no lock or atomic read-modify-write per call. Do not route it through the behaviour engine's
  snapshot machinery. Measure: the self-check's comparison timing, plus a frame-time capture on G1 against today's.
- **Performance (warps):** draw and prompt hooks take a shared SRW lock per call over ≤256 records (as today). Only
  installed when the table is non-empty.
- **Thread safety:** kind tables are written once at boot, before any hook is installed, and only read afterwards.
  The per-stage pointer is one aligned store at stage enter; tables are never freed, so a stale read is harmless.
  No script ever runs on these paths.
- **Stand-in approximation:** callers that classify cells see stock codes per point (§8.4), and they are exact only
  for v1 profiles. That is why v2 is gated on RE (K10), and why the validator refuses other profiles until then.
- **Two derivations:** the editor/loader (Python) and the proxy (C++) both derive tables. The shared vector file
  catches any drift; the proxy's own derivation is what runs.
- **Stage identity:** the per-stage table is chosen by the stage's name. Two installed chapters whose stages share
  a name would share a table. The loader already refuses duplicate stage files (chapter numbers are never shared:
  memory `no-shared-chapter-numbers`); K1 adds a check that names are unique among the start's chapters.
- **Fail-closed semantics:** a mod that fails closed at run time loses its scripts, but **not** its level kinds. The
  level geometry can't change mid-stage, because a half block turning into a 0x0x fallback mid-jump would trap
  players. The kinds are part of the level contract, fixed for the start. The spec says so (§6.3). A bad kind file
  at boot: that kind is off, one log line, and the loader's log parse reports it. A level that needs it still
  starts (as today's "collshapes: off"), and the Mod Loader shows the warning.
- **Boot:** the kind files are read at engine boot (small, bounded: ≤256 rows each). The collision patch keeps its
  current order (self-check first, then the patch). A failure leaves the game's own functions, never a half patch.
  No new DllMain work.
- **Online:** there is no mod-matching rule (user 2026-11-23). A guest without the mod sees 0x11-0x16 as 0x01-0x06
  (COLLISION_SHAPES.md §4) and mirrors as normal, drawn ones. That is the same as today: HoD syncs each player from
  its owner, so each machine moves its own player on its own collision. The needs check refuses a start of such a
  chapter without the mod on that machine, which covers anyone using the Mod Loader.
- **Compatibility:** covered in §3.4. The main risk is a hand-mixed loader/proxy pair, which `hodkinds 1` catches.
- **Rule drift:** a kind must stay generic. The reviewer of K2-K4 checks that no mod id, item id or mod-only
  constant is in proxy code (outside the one-release legacy path).

## 6. Spec additions (merged as v0.28; the spec's v0.28 section wins where they differ)

### 6.1 `.hodmod` `behaviour` block: level and menu kinds

New optional keys in `behaviour` (§1). A mod with only kinds and no `scripts` is valid. `scripts` becomes 0-16.
Levels: the project and the `.hodchapter` carry per stage `collision_shapes: [{room 0-255, code 0x11-0x1F, mod UUID,
shape id}]` (§8.5, §8.8).

| Key | Rule |
| --- | --- |
| `collision_shapes` | ≤64 rows `{id, name?, kind, rects \| mask, water?, default_code?}` (§8.1, §9): `id` `^[a-z0-9][a-z0-9-]{0,39}$`, unique in the mod; `kind` `solid` \| `platform` \| `hazard` \| `hazard-platform` (`walls` from v1b); `rects` 1-16 `[x0, y0, x1, y1]` within 0..16, exclusive ends, or `mask` 16 strings of 16 `#`/`.`; v1 bodies: every column E/F/T/B in 8-px column groups, not empty, not the full cell; `water` bool, only with `solid`/`platform`; `default_code` 0x11-0x1F, for legacy levels only; `slopes` reserved for v3 (refused before it) |
| `gimmick_tags` | ≤32 rows `{gimmick, tag, draw?, activation?, prompt_text?}`; `gimmick` = `"warpMirror"` (v1 only); `tag` 4 printable ASCII chars (word 3 of the params, big-endian), not all zero; `draw` bool (default true); `activation` `"prompt"` (default) or `"touch"` (warps from the first end only); `prompt_text` u32 game text id (group << 16 \| line), checked against the text tables the start will load |
| `menu_icons` | ≤5 rows `{slot, characters, frame, dim_frame}`; `slot` = `"enchanted"` (v1 only); `characters` 1-5 character numbers (2, 12-15; 1 Soma refused); `frame` / `dim_frame` = an overlay output frame name the loader resolves to numbers in `data/opd/menu/p_ui_equip0.opd` |

### 6.2 Merging and conflicts (the loader)

All enabled mods' rows merge. Shapes are keyed by (mod UUID, id), so they never conflict. Each stage of the start's
chapters gets its code table from its chapter (or from the `default_code`s for a legacy chapter). An entry naming
a shape no enabled mod defines refuses the start. Identical tag/icon rows from two mods are allowed (one owner
logged). Different rows for the same (gimmick, tag) or (slot, character), or one `default_code` from two mods,
refuse the start, naming both mods. The merged
tables are written to `HOD_FEATURE_DATA\kinds\` and read by the proxy at boot; the loader names `gimmick-tags` /
`menu-icons` in `HOD_FEATURES` when their table has rows (§3.3). A proxy without the
mark `hodkinds 1` can't run them: the start is refused.

### 6.3 Engine semantics

- Kinds are **fixed for the start**: loaded at engine boot, never changed by scripts, **kept when their mod fails
  closed** (level and menu contracts must not change mid-stage). This is an exception to §2's "undo everything the
  mod owns", for kinds only.
- `collision_shapes`: per stage, the codes in that stage's table answer as their shapes: the probes per §8.2-8.3,
  the cell read with the per-point stand-in of §8.4. Other codes and other stages are stock. Off when no stage of
  the start has a table.
- `gimmick_tags` (warpMirror): `draw=false` skips the mirror's draw; `activation="touch"` starts the warp when the
  game would show the prompt for the first end (the game's own checks still run); `prompt_text` replaces the
  mirror prompt's text id. Untagged mirrors and other prompts are unchanged.
- `menu_icons`: the slot's icon frame for those characters, drawn while the column draws (today's card icon).
- No kind path ever calls a script.

### 6.4 Events

None in v0.28 (a `mirror_warp` notification is deferred: §2.2).

### 6.5 Debug

`hod.debug` cell view (v0.20 C) adds the shape of a custom cell (mod, shape id, the point's body/open state and
stand-in). The Mod Loader's debug
mode lists the merged kind tables.

### 6.6 Checks owed (game)

G1-G7 in §4.1.

## 7. Open questions (decided here on Opus; the user may override)

1. **Kinds survive fail-closed.** Decided yes (§6.3). Removing collision mid-stage is worse than keeping a
   failed mod's geometry.
2. **General shapes, staged** (revision 2, the user's goal). v1 = E/F/T/B column profiles at 8-px groups with
   kinds and water (tables only); v1b = 1-px columns + `walls` (game checks only); v2 = free heights (RE of the
   cell-classifying callers first); v3 = partial stock slopes (a probe mode). The first draft's "six only" is
   withdrawn.
3. **Keep the mod id `collision-shapes`.** Decided yes (UUID, installed chapters). The title already says
   "Enhanced Level Editor Features".
4. **One-release legacy switch in the proxy.** Decided yes, to cover old-loader starts during the release that
   ships kinds; removed in the next (K8).
5. **Per-room codes, global identity** (revision 3). Decided: up to 15 (16) custom shapes per **room**, allocated by
   the editor, identified by mod UUID + shape id, with no global code space (§8.8). A per-cell side grid (option b)
   is staged for later if rooms ever need more; more low-byte codes (option c) stay staged, only with RE proof.
   The user confirmed per-room allocation on 2026-11-30.

## 8. Your own collision shapes: the general design (revision 2026-11-30, the user's goal)

The user: "I want people to be able make their own collision in our mark-up by following our example." So
`collision_shapes` is a general shape language. Enhanced Level Editor Features' six blocks are just its first six
entries (§9 is the worked example). The engine has no list of shapes. It builds lookup tables from whatever the
markup defines.

### 8.1 What a shape is

A shape belongs to one 16×16 cell. It has:
- a **body**: the pixels that block, given as rectangles (`rects`) or as a 16-line picture (`mask`);
- a **kind**: what the body does, using the game's own collision meanings:

| `kind` | Floor probe | Ceiling probe | Wall probes | Stock code class it matches | Stage |
| --- | --- | --- | --- | --- | --- |
| `solid` | stands on the body's tops | stops at the body's bottoms | pushes out sideways | 0x03 (bits 0x01 + 0x02) | v1 |
| `platform` | stands on the tops, drop-through allowed (the game's `pass` rule for cells without 0x02) | passes | passes | 0x01 / 0x21 / 0x31 | v1 |
| `hazard` | passes | passes | passes; the body hurts when entered | 0x04 | v1 |
| `hazard-platform` | as `platform`; the body hurts when entered from the side or below | passes | passes | 0x05 | v1 (body runs from row 0 only, §8.4) |
| `walls` | passes | stops | pushes out | 0x02 | v1b (after game check G7) |

- `water` (bool, `solid` / `platform` only): the cell's open pixels are water, as the game's 0x08 bit means "water
  in the open part". Water never hurts (game rule), so `water` + a hazard kind is refused.

The game has one bit for "ceiling and walls" (0x02), and a shape follows that. Separate ceiling and wall answers are
possible in the probes, but no stock code could stand in for them (§8.4), so they are not offered.

### 8.2 What the engine answers in each of the five port functions

These are per point (x, y) in a cell whose code is allocated to a shape in the current stage (§8.5). "Run" means the
contiguous body pixels through the point: vertically for floor and ceiling, horizontally for walls. Each rule is
the six-block rule of today's `collshapes.h`, written for any body. That is why ELEF's six give the same answers
(§8.7).

| Function | Body pixel at the point | Not a body pixel |
| --- | --- | --- |
| Floor probe `823C2D80` (kinds with a floor) | `step = run_top - 1 - y` (to the row above the run; the climb goes on into the cell above when `run_top = 0`), exactly as the six do with `p.y0` | return `acc` (no floor here) |
| Ceiling probe `823C29C8` (`solid`, `walls`) | `step = run_bottom - y` (exclusive end; the walk goes on below) | return `acc` |
| Left wall `823C2468` (`solid`, `walls`) | `r27 = run_right - x` | 0, then the rows 4 and 8 px above the point (§8.3) |
| Right wall `823C2720` | `r27 = run_left - 1 - x` | as left |
| Cell read `823C31D8` (every other caller: the 95 raw readers, the in-water test, hazard checks) | the stand-in from §8.4 for this point; never the raw code | the stand-in from §8.4 for this point |

Kinds without a floor make the floor probe return `acc` at every point, as a stock cell without bit 0x01 does.
`platform`: when the caller passes `pass` (dropping down) the floor probe returns `acc`. This is the stock check
`(pass & 0xFF) && !(cc & 2)`. `solid` ignores `pass`, as the six do today and as stock cells with 0x02 do.

### 8.3 The wall probes' extra rows

Today's six also count the rows 4 and 8 px above the point. Body points are sampled 16 px apart, so this stops an
8-row quarter from being missed. The general rule is unchanged: such a row counts where it lands on a body pixel of
any allocated shape with walls, using that shape's horizontal run. With the six this is the same code path.

### 8.4 Stand-ins, derived automatically

The cell read never shows a custom code to anyone. Every other caller gets a **stock code chosen per point**. The
engine works it out at boot from the body's **column profile**: in column x, which rows the body covers. Mod makers
never write stand-ins. The table below is a fixed engine table about stock game codes; it holds nothing about
any mod. Its `solid` column is exactly today's `cell_standin` for the six (which was tuned in game on 2026-11-22).

Column profiles in v1: **E** empty; **F** full (rows 0-15); **T** top (rows 0-7); **B** bottom (rows 8-15).
"rows<8 / rows≥8" means the stand-in depends on the row of the point asked.

| Profile | `solid` | `solid` + water | `platform` | `platform` + water | `hazard-platform` | `hazard` |
| --- | --- | --- | --- | --- | --- | --- |
| E | 0x00 | 0x08 | 0x00 | 0x08 | 0x00 | 0x00 |
| F | 0x03 | 0x0B | 0x01 | 0x09 | 0x05 | 0x04 |
| T | 0x03 (all 16 rows: today's top-quarter rule, so the walk is blocked) | 0x0B (all rows) | 0x21 (all rows) | 0x29 (all rows) | rows<8 0x05, rows≥8 0x00 | rows<8 0x04, rows≥8 0x00 |
| B | rows≥8 0x33, rows<8 0x00 (today's bottom-quarter rule) | rows≥8 0x3B, rows<8 0x08 | rows≥8 0x31, rows<8 0x00 | rows≥8 0x39, rows<8 0x08 | refused in v1 (no stock hazard ledge at row 8: 0x35 is not a player hazard) | rows≥8 0x04, rows<8 0x00 |

The water, platform and hazard stand-ins are the game-tested meanings of those codes (memory
`game-collision-bits`: 0x09, 0x21/0x31, 0x29/0x39, 0x2B/0x3B, 0x05, 0x04). A stand-in lands where the shape is
only if the caller reads the cell through the cell read. The 2026-11-22 audit (COLLISION_SHAPES.md "Direct readers")
found that no code reads the main cells' low byte any other way. That includes the in-water test `823C2340`, which
is not a direct reader. Check G6 confirms water and hazards in game.

**Why stand-ins limit v1 geometry:** callers that classify a cell themselves (the player's ground and step checks
`82454AA8` / `82456150`, enemy edge checks) only know the surfaces stock codes have: row 0, row 8, and the stock
slope lines. The probes would answer any body exactly, but a column whose surface is at row 5 would get a stand-in
that says 0 or 8. The player's own checks and the probes would then disagree by up to 7 px. So v1 allows only
profiles E/F/T/B, and v2 is port work (§8.6).

### 8.5 Codes: per-room allocation by identity (like item slots)

- **Identity:** a shape is `<mod UUID>/<shape id>` (UUID_IDENTITY_DESIGN.md, as for item slots). Shape ids follow
  `^[a-z0-9][a-z0-9-]{0,39}$`, at most 64 per mod. Any number of mods can define any number of shapes, with no
  global code space and no cross-mod conflicts.
- **Codes are local to a room of a level** (§8.8). The cell's low byte is the code and its high byte is the room
  number (COLLISION_PROBES_FLOOR.md). The Level Editor gives each custom shape a room uses one of the codes
  **0x11-0x1F**, plus 0x10 if the K1a scan clears it: up to 15 (16) different custom shapes per room.
  Without the engine, 0x1x reads like 0x0x (COLLISION_SHAPES.md §1, §4). The Mod Loader refuses a start without the
  needed mod, so that fallback is only what a hand-started game would see. K1a must confirm that no library or DLC
  stage uses 0x17-0x1F (only 0x11-0x16 were checked).
- **The level's table:** the project and the `.hodchapter` carry `collision_shapes: [{room, code, mod, shape}]` per stage
  (mod = UUID). The loader resolves each entry to an installed mod's definition and lists the mod in the needs.
- **Per-stage tables in the engine:** at boot the proxy builds one table per stage of the start's chapters (a
  `room_row[256]` plus `slot[row][256]` per stage, §8.8: 0 = stock code, otherwise a shape number). At the stage enter it already hooks
  (`h_stage_enter`, `82479490`), it reads the stage's name and publishes that stage's table pointer, or "none"
  (base stages always stay stock). The name comes from the stage manager `0x8291D9C8`: current index +0x0C, list
  +0xCC, entry +0x10 → name, the same fields `stagetime.py` reads. K2 checks that the index already points at the
  new stage when the enter runs, and that no collision call for the new stage runs before it (the stage loads in
  the task's updates after the enter; if one could, the table is keyed by the stage pointer `0x8291D918` instead). All tables are immutable and live for the whole start, so a worker that reads the
  previous pointer for a moment during a stage change is harmless.
- **Legacy levels** carry 0x11-0x16 with no table. A shape may declare `default_code` (0x11-0x1F). For a stage of a
  chapter that needs that mod and has no table, the loader writes the default codes. ELEF's six declare 0x11-0x16.
  Two mods declaring the same `default_code` are refused when both are enabled.
- **More than 16 per room** would need the per-cell side grid (§8.8 option b; COLLISION_SHAPES_SCOPE.md option A),
  staged for later.

### 8.6 Stages

| Stage | What | Port work? |
| --- | --- | --- |
| **v1** | Bodies whose columns are E/F/T/B, at **8-px column groups** (any union of the four quarters: 16 bodies, the six among them, plus top/bottom halves done right, the two diagonals and four L shapes). Kinds `solid`, `platform`, `hazard`, `hazard-platform`, `water` | Tables only. `collshapes.h`'s probe branches read the run tables instead of `part_of` |
| **v1b** | The same profiles at **1-px column resolution** (narrow pillars, steps a few px wide; runs at least 4 px wide, to confirm in game), and kind `walls` (0x02 class; its stand-in column, F/T → 0x02, B to choose from G7, is added to §8.4 by K9) | None: the same tables. Validation opens after game checks G7 |
| **v2** | **Free heights**: any run top or bottom per column, several runs per column | The probes already answer them from the run tables. Work: RE of the callers that classify cells (ground/step checks, enemy edge checks: Opus) and a shape-aware answer for them. Possibly a hook on the player's ground check, which is generic (it reads collision, not a mod). Design note first **Decided 2026-12-03 (K10, COLLISION_SHAPES.md §7):** the callers take the height from the probes and only the kind of ground from the stand-in, so no hook: stand-ins come from each column seen by halves (a half counts at 4+ body rows) and a body is allowed when that view is within 4 rows of it |
| **v3** | **Slopes** (≤45°, the game's gradients 1, 1/2, 1/4 only), alone or beside v1 columns in one cell: "partial slope cells" | A per-pixel "answer as stock code c" mode in the probes. In a slope column the floor, ceiling and wall probes run the stock slope branch with the stand-in slope code, whose line passes through that column. The stand-in is that slope code. A segment is allowed only where it lies on a stock slope line (offset 0/4/8/12 + gradient), so stand-ins exist and nothing steeper than 45° is possible |

Markup for v3 (reserved now so v1 files stay valid): `"slopes": [{"from": [x, y], "to": [x, y], "fill": "below"|"above"}]`
in cell pixels. "below" is a floor slope, solid under the line. "above" is a ceiling slope.

### 8.7 Engine tables (built once per shape at boot; constant cost per call)

Per shape: `mode[256]` (0 open, 1 body; 2 = answer as a stock code, v3), `top`, `bottom`, `left`, `right` [256]
(the run through each body pixel), `standin[256]`, and the kind flags: about 1.6 KB. At most 255 shapes per stage.
A call does: the cell's u16 → `room_row[room]` → `slot[row][code]` → the shape → index `(y & 15) * 16 + (x & 15)` →
the answer. That is a fixed number of loads, whatever the shape. No lock, atomic, allocation or script.

The proxy derives the tables from the markup rows itself (one engine source of truth). The loader's `kinds.py`
runs the same derivation to validate early and to draw in the editor. Both must give byte-identical tables for a
shared vector file (`tools/hodlib/tests/collision_shape_vectors.json`: masks → tables). `kinds.py` writes it, and
the proxy's `test_collshapes.cpp` checks against it.

### 8.8 Raising the limit: codes per room (revision 3, 2026-11-30; decided)

The user asked whether 15-16 custom shapes per level can be raised. Three options were weighed. **The user confirmed
per-room allocation (2026-11-30: "Allocate per room instead of per level ... Yes let's go with this for now.")**;
the side grid and more free codes stay staged for later.

| Option | What | Verdict |
| --- | --- | --- |
| **(a) Per room** | Allocate codes per (room, code). The cell's high byte is already the room number (`stage.py`: u16 cells, high byte room id, 0 = outside) | **Chosen.** `cell_raw` in `collshapes.h` already loads the whole u16 (`mainv`) and drops the high byte only when it returns. So the ports have the room at no extra cost, and the hot path stays fixed-cost table loads. That gives 15 (16) shapes per room, which is effectively unlimited per level |
| (b) Side grid | The proxy keeps a per-cell shape map per stage (a u16 per cell from the level data), and the low byte becomes a free per-cell stock fallback | **Staged (later, only if per-room proves tight).** The coordinates are available: `cell_raw` computes `cx`, `cy` and reads the width from the stage header. Costs: one more array read per call (a w×h array, colder than a small table), a per-stage file in the chapter and the loader, a dimension check against the stage, and the editor keeping a new layer in sync |
| (c) More low-byte codes | Use codes outside 0x1x | **Staged (later, only with RE proof of each code's fallback; not expected to pay).** 0x40-0xFF are slope codes (bits 0xC0 pick the gradient in every probe; memory `game-slope-formula`), and 0x2x/0x3x are half cells and platforms, all meaningful and game-tested. Only the aliases are left (0x0C = 0x08, 0x0B), which stages may use. That is a few codes for a large RE and testing cost |

**(a) in detail:**
- **Engine table:** per stage, `room_row[256]` (u8: 0 = a stock-only room) plus rows `slot[n][256]` (u8:
  0 = stock, else the index into the stage's shape list, at most 255 distinct shapes per stage). Call: the room byte
  (`mainv >> 8`) → `room_row` → `slot[row][code]` → the shape. That is two byte loads where v1-per-level had one;
  the cost is still fixed.
- **The code looked up is the one `cell_raw` returns**: the override-layer byte when it is non-zero (gimmicks write it
  at run time), otherwise the main cell's low byte. That is exactly what `ext_code()` tests today, so an override
  byte of 0x11-0x16 keeps triggering the shape, as now. The **room** always comes from the main cell (`mainv >> 8`),
  which `cell_raw` already loads. The golden test includes an override byte of 0x11-0x16.
- The wall probes' extra rows, 4 and 8 px above, use the room of the cell each row lands in. So a shape near a room
  border answers by its own room's table.
- **The loader materialises every room's row**: the room's own entries, plus the stage's default entries (legacy
  `default_code`s) for codes the room doesn't use itself. A room with nothing custom but defaults points at one
  shared defaults-only row. A room with neither has `room_row = 0` (stock). Room 0 (outside) is handled the same
  way. A legacy stage (no table) is thus one defaults-only row shared by every room.
- **Markup:** per stage, `collision_shapes: [{room, code, mod, shape}]` (room 0-255). The loader resolves the entries
  as before.
- **Editor (K6):**
  - A painted shape takes a code from **that cell's room's** allocation. The limit message names the room.
  - When a cell's room changes (room brush, room pieces with a fresh number, Auto rooms, the Rooms layer), its code
    is remapped into the new room's allocation. If that room is full, the change is refused for those cells with
    a message, and they keep their old room. Auto rooms checks every new room first (it renumbers all cells): if any
    room would overflow it reports them and changes nothing at all.
  - Copy/paste, prefabs and room prefabs remap codes per destination room.
  - The level check lists shapes per room.
- **Unchanged:** shape identity, the kinds, stand-ins, per-stage selection, fail-closed, and ELEF's golden test.
  Legacy 0x11-0x16 cells keep their meaning through the defaults-only row, in every room.
- **Limits:** 15 (16) per room, ≤255 distinct shapes per stage, and at most 255 rooms plus room 0 (the room id is
  the cell's u8 high byte; the header's `n_rooms` is a u32 count).


## 9. Mod-maker guide: your own collision shapes (ELEF is the example)

This section goes into `docs/HODMOD_REFERENCE_FOR_AI.md` (a "Collision shapes" section) once K1 and K2 ship (step
K6b). Until then it describes planned behaviour.

**1. Define the shapes in your `.hodmod`,** under `behaviour.collision_shapes`. Each entry is one cell-sized shape:

```json
"behaviour": {
  "api": 1,
  "collision_shapes": [
    {"id": "half-left",            "name": "Half block, left",            "kind": "solid", "rects": [[0, 0, 8, 16]],  "default_code": 17},
    {"id": "half-right",           "name": "Half block, right",           "kind": "solid", "rects": [[8, 0, 16, 16]], "default_code": 18},
    {"id": "quarter-top-left",     "name": "Quarter block, top left",     "kind": "solid", "rects": [[0, 0, 8, 8]],   "default_code": 19},
    {"id": "quarter-top-right",    "name": "Quarter block, top right",    "kind": "solid", "rects": [[8, 0, 16, 8]],  "default_code": 20},
    {"id": "quarter-bottom-left",  "name": "Quarter block, bottom left",  "kind": "solid", "rects": [[0, 8, 8, 16]],  "default_code": 21},
    {"id": "quarter-bottom-right", "name": "Quarter block, bottom right", "kind": "solid", "rects": [[8, 8, 16, 16]], "default_code": 22}
  ],
  "families": ["wrexxial"]
}
```

These are Enhanced Level Editor Features' own six entries (§3.1). `rects` are `[x0, y0, x1, y1]` in the cell's
pixels, (0, 0) top left, with exclusive ends. `default_code` is only for levels made before shapes had ids; your mod
does not need it.

**2. Or draw the body as a picture:** `"mask"`, 16 strings of 16 characters, `#` body and `.` open. This L shape
(solid except the top-right quarter) is a v1 body:

```json
{"id": "corner-l", "name": "Corner block", "kind": "solid", "mask": [
  "########........", "########........", "########........", "########........",
  "########........", "########........", "########........", "########........",
  "################", "################", "################", "################",
  "################", "################", "################", "################"]}
```

More examples: a one-way ledge in the bottom-left quarter, `{"id": "ledge-low-left", "kind": "platform", "rects":
[[0, 8, 8, 16]]}`; a pool edge, `{"id": "pool-half", "kind": "solid", "water": true, "rects": [[0, 8, 16, 16]]}`
(solid lower half, water above); a spike strip, `{"id": "spikes-top", "kind": "hazard-platform", "rects": [[0, 0,
16, 8]]}`.

**3. The rules the Mod Loader checks** (v1): each body column is empty, full, top half or bottom half, in 8-px
column groups (1-px columns come with v1b); `rects` and `mask` are not both given; the body is not empty and not the
full plain cell (use the game's own codes for those); `water` only with `solid` / `platform`; `hazard-platform` only
with bodies that start at row 0; at most 64 shapes per mod; ids unique in the mod. Each failure names the shape and
the rule.

**4. Use them:** install the mod. The Level Editor's collision picker shows your shapes under your mod's name, drawn
from the body. Paint them like any collision. The editor gives each shape a code of its own in each room that uses it (up to 15
shapes per room) and records which mod it comes from. The level then needs your mod, and the Mod Loader won't start it
without it.

**5. Test:** Play the level from the editor. The proxy's log shows `kinds: collision_shapes on (stage <name>: N
shapes from <mods>)`. `hod.debug`'s cell view shows the shape under the player.

**What players without your mod see:** they can't start the level from the Mod Loader. A game started without the
proxy reads code 0x1N like the stock 0x0N.

## 10. Generic audit (2026-11-30, pointer)

`PROXY_GENERIC_AUDIT_2026-11-30.md` swept all of `tools/hodproxy` for mod-specific code. It adds work this plan
lacks: **A1** (the engine's helpers live in `glyphs.h` / `shieldrod.h`: move them out before any K7 retirement),
**A2** (the CotM enemy options, bat sync and template table become template data plus named field writes, spec
v0.30), **A3** (the hard-coded Catacombs shot module names become the generic shot-name rule), **A4** (full skill kind
table, with Familiars G7b), **A5** (`held` rules' phase write as data). It also lists K7/K8 status. Its §3 is the
ordered work list by owner.
