# Release review: every change since 0.7.0-SUPERALPHA

The Opus max review before the next release (2026-12-04, overnight). Range: `c1755c4..759319b` on main (65 commits,
174 files, +13,105 / -448). Method: the committed code only (a clean export of HEAD; the shared working tree holds
other sessions' uncommitted edits), split by area: five Opus reviewers for the proxy and engine areas, one Opus
reviewer for the Python tools / Mod Loader / editor, one Sonnet build-and-test run, one Sonnet docs reviewer. Every
finding below was checked again against the code (and, for game facts, the game's recompiled code) before it went in.
Only MAJOR and CRITICAL problems count; minor notes are at the end and need no fix before the release.

## Result: 3 MAJOR, 0 CRITICAL

### 1. MAJOR: the online role check makes every machine the host (scripted enemies online, `hod.is_host`)

- **Where:** `tools/hodproxy/features.h:1263-1264` (`behaviour_enemy_sync_send`, commit 1ec1604):
  `role = hub::call(c, b, 0x82441B00, ...) && (uint32_t)host ? ROLE_HOST : ROLE_GUEST;`
- **What goes wrong:** `82441B00()` is not "am I the host": it returns the local session member's id, which is
  non-zero on every machine in a session. So every PC takes the host role and none ever takes the guest role:
  - no guest follows the host's positions, so the Unreleased entry "Fixed: scripted enemies out of step in online
    co-op" does nothing (every PC still runs its own copy of each `"think": "instead"` enemy);
  - `hod.is_host()` (`behaviour/bh_net.h:23`, WASM `:28`: false only for ROLE_GUEST) returns true on every guest, so a
    mod that does host-only work behind it (spawns, rewards, rules) does it on every PC;
  - every PC sends position records (twice the traffic; harmless otherwise).
- **Evidence (the game's own host check, two calls):** the enemy-switch update `sub_8238F0A8` at 0x8238F1D0-0x8238F1F4
  (`harmonyrecomp_recomp.14.cpp` ~2140): online (`8243F6D0 & 0xFF`) -> `me = 82441B00()`; `me & 0xFF` zero -> not host;
  else host only when `82441F48(me) & 0xFF` is non-zero. The stage loader (0x8232AC2C-0x8232AC3C, recomp.10 ~5600)
  marks a player local when `82440E68(player) & 0xFF == 82441B00() & 0xFF`: an identity comparison, so `82441B00` is
  the local member's id. `82441F48(id)` asks the session about that member and returns 1/0. The research notes have
  the two-call pattern already (ENEMY_GATES.md "8243F6D0 / 82441B00 / 82441F48"; enemy_contract.json
  "r4 = sub_82441B00() ? sub_82441F48() : 0"); the scripted-enemies spec (OE-1) read it as one call.
- **Why the tests missed it:** only the single-player regression (284) ran; the two-player tests (285-288) are owed.
- **Fix:** copy the game's check: `me = 82441B00()`; host only if `me & 0xFF` and `82441F48(me) & 0xFF` (pass the full
  r3 as the argument, test the low byte of each result as the game's `clrlwi.` does); offline stays ROLE_OFFLINE.
  Then run owed test 285 (two players) before the release notes call it fixed.

### 2. MAJOR: patrol paths stop silently past 64 paths / 256 placements across the whole start

- **Where:** `tools/hodlib/enemypaths.py:26-27` (`MAX_ROWS = 256`, `MAX_PATHS = 64`), `:311` (`if npaths >=
  MAX_PATHS: break`), `:321` (rows past 256 skipped), `:209` (`clean_data` also caps ONE level at 64 paths for both
  difficulties together); the proxy's tables `tools/hodproxy/enemypaths.h:38` (`kMaxPaths = 64 ... kMaxRows = 256`);
  the editor allows 64 per layer (`tools/editor/static/editor.js:6017` `PT_MAX = 64`).
- **What goes wrong:** the caps are for the whole start, not a level. At every Start the Mod Loader gathers the paths of
  every custom chapter in the start (`tools/modloader/modloader.py:703-749`, `path_data[s] = pdata` for every
  chapter's stages, the editor's Play copy included). And a Hard layer with no enemies plays Normal's
  (`enemypaths.py:164`), so every Normal path is written twice (`:h`, id + 5000): the real budget is about 32 Normal
  paths across all installed chapters (the game test log shows it: 10 drawn paths gave "enemy_paths on (20 placements
  on 20 paths)"). Past the cap, paths and placements are dropped with no message anywhere: the linked enemies just
  stand still. Examples: one level with 33 to 64 linked paths and an empty Hard layer loses Hard paths even alone;
  a designer with three installed levels of 10 paths each who presses Play on a fourth gets 4 of its 20 paths (the
  reviewer ran `text()` from HEAD on that case: `rv\work_paths\cap.py` in the review session's scratchpad).
- **Fix:** raise the caps a lot in both places (e.g. 1024 paths / 4096 rows; a `Path` is about 300 bytes and the file
  is read once at boot), or use growable tables in the proxy; when `text()` still has to drop something, show a Mod
  Loader note naming the chapters whose paths were dropped; make the editor's per-level limit fit the file's (counting
  Hard's reused paths).

### 3. MAJOR: one-way stair support changes custom levels that never opted in

- **Where:** `tools/hodproxy/collshapes.h:426` (`cell`) and `:603` (`floor_probe`): `ext && stage && ... &&
  stair_support(t, ...)` with no check of `t`, the stage's table. The ports run with `ext = true`
  (`tools/hodproxy/hodproxy.cpp:4282-4283`) in every stage once `collision_shapes.txt` exists, and a stage without a
  table gets `g_table = null` (`hodproxy.cpp:4275`); `stair_support` (`collshapes.h:378`) then works on stock codes.
- **What goes wrong:** whenever any chapter in the start needs Enhanced Level Editor Features (half blocks, hidden
  warps, boss rules, gates, paths, stairs), every unfilled stock one-way floor slope in every stage becomes a one-way
  stair: the empty cell under it holds players, enemies and item drops (a body jumping up under it is lifted onto
  it). 0.7.0's Slope line defaulted to "Floor" with "fill the solid side" unchecked (`c1755c4`
  `tools/editor/static/index.html:221,224`), so 0.7.0 levels have such slopes. Those levels now play differently
  depending on which OTHER chapters are installed, and two online players with different chapter sets get different
  enemy physics there (desync). The CHANGELOG presents the support as applying to stairs drawn with the one-way options.
  Default chapters are not affected as far as the static data goes: every one-way floor slope of the stock stages has
  0x01/0x02 under it (the reviewer's scan of the 11 stock `*_hit.hit2` files, 6 base and 5 DLC; collshapes.h's own
  comment counts 2,077 in the base stages); runtime cell changes were not checked.
- **Fix:** minimal: add `t &&` to both conditions. Levels drawn with the Stairs options keep it: `oneway_stairs` puts
  collision-shapes in the level's needs (`tools/hodlib/build_package.py:584-586`), and the mod's default codes give
  that chapter's stages a table (`tools/hodlib/kinds.py:705`). Full: a per-stage "stairs" flag in the kind file,
  written only for levels with `oneway_stairs`, so 0.7.0 levels that need the mod for other things keep stock slopes.

## Checked and fine

- **Build and tests at HEAD:** the release proxy compiles (`-fsyntax-only` with build.cmd's flags, no errors); unit
  tests pass: test_collshapes 88, test_enemypaths 98, test_enemysync 63, test_bh_rules 153, test_bh_castfire 32; the
  changed Python tests pass (game-dependent checks skipped: no built game in the export).
- **Boot and hub:** DllMain and init order unchanged; no `thread_local`; the hub decoder's bswap / `cmp eax, imm32`
  forms decode right; all 77 hooked prologues and all 84 `hubmasks.h` entries recomputed against the reference exe;
  no branch lands inside a hooked prologue; fingerprints only warn. The Axe Armor `char_id` thunk only goes into host
  seats' own vtables (base characters vanilla); move modifiers act only under a live modifier; Getsu's word patches
  go into the in-memory clone only; 48135e0 left features.h whole.
- **Script powers** (abilities, statuses, timed stone, cast 'handled', cast_fire, strike_touched): nothing saved is
  written; every hook passes the game's result through when no mod uses it; ids, status names and durations from
  scripts are bounded; statuses go through the game's own calls.
- **Enemy-switch groups / warp mirrors / boss rules:** the chain works end to end (editor -> manifest -> loader writes
  boss_rules.txt "kinds 2" -> proxy); default chapters untouched; only the host fires a switch online.
- **Music zones:** nothing runs unless a mod calls `hod.music`; the state-2 switch waits for the stage's music.
- **Patrol paths otherwise:** default chapters and levels without paths stay vanilla (no rows: no hooks); guest
  memory guarded, handles re-checked every use; writer and parser limits agree; old projects open, save and build.
- **One-way collision otherwise:** old levels keep their shapes (new kinds appended); the walk-check hook goes in only
  with a one-way wall and does nothing in a stage without a table; the shipped collision-shapes.hodmod v10 matches
  HEAD's make_hodmods.py output.
- **Python tools / Mod Loader / editor:** level saves still go through a temp file and a replace (the locked-file
  retry can't truncate or save stale data); no change to .hodmod / chapter / share-pack unpacking; kind files written
  only into HOD_FEATURE_DATA\kinds, and boss_rules.txt / enemy_paths.txt removed on a Start that doesn't write them;
  shipped.json versions match the rebuilt mods; DS ROM reads are bounds-checked; build_exe compiles all of hodlib.
- **Package rules:** no Windows user name or local path in anything the package ships (the only hits are test
  scripts under docs/start_here, which the package doesn't carry and publish_snapshot.py scrubs); Dana's five mods
  are not in tools/modloader/mods or shipped.json; no zz_test_* level or test clone in a shipped folder; the proxy's new
  code is engine kinds, generic script calls and character-host support, nothing for one mod.
- **Docs:** no instruction to write into the game install; tested claims match game-test-results.md (one exception
  below); every new API name exists in the code.

## Minor notes and unverified risks (not counted; no fix needed before the release)

- CHANGELOG (patrol paths entry) and HODMOD_REFERENCE_FOR_AI.md: "a game mod's scripted enemy [follows its path] when
  its script calls `hod.enemy_path(e)`" reads as tested, but game-test-results.md says it was never run in the game
  (built and compiled only). Add "(not tried in the game yet)".
- Patrol paths online (owed test 277): the proxy moves path enemies on every machine; if a guest's copy never reaches
  the idle state where the host decides, it could show the enemy elsewhere until the host's next command. Unconfirmed.
- New hooks (8238F070, 8238F0A8, 823AF7D0) joined the existing boss-rules and gimmick-tags features: a player build
  whose decoder refused one of them would also turn off 0.7.0's boss tags and hidden warps. The player log of 12-02
  shows all prologues decode, so unlikely; giving the new hooks their own feature ids would remove the risk.
- One-way stairs in default chapters: runtime cell changes (breakable walls, doors) under a stock slope not checked.
- Abilities granted mid-stage are not shown on other players' screens until the game's next send (visual only).
- `tools/modloader/modloader.py:726`: the "not an official stage" check compares stage names case-sensitively.
- `tools/hodlib/resources.py:38`: an invalid `"\,"` escape in a docstring (a SyntaxWarning now, an error in a future
  Python; the shipped program is built with today's).
