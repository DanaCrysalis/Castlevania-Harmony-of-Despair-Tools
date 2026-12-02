# Level editor: start here

**2026-12-03, boss rules (not tried in game):** per-placement "Target tag" / "Must be beaten" and Level settings "More
boss rooms"; the proxy's engine kind `boss_rules` (hub `boss-rules`). `docs/research/MULTI_BOSS.md` (status, design,
owed game checks).

Handover for a new session that takes over the **level editor** work of "HoD Map Editor": the browser level editor,
its packages and share packs, the parts of the Mod Loader it needs, **Extended collision**, **Hard-mode enemy
strength** and the **user guide**. (Written 2026-11-22 by the session "HoD map & enemy editor (continue)".)

## 1. Purpose, scope, files

The editor makes Castlevania: Harmony of Despair levels for the PC recomp (Wrexxial's HarmonyRecomp; Dojutsu's is
dropped) and installs them as content packages; the Mod Loader installs `.hodchapter` files and built-in game mods.

Files this work owns (others edit some of them too: stage only your sections when committing):
- Editor UI: `tools/editor/static/editor.js`, `index.html`, `editor.css`; server `tools/editor/server.py`.
- Packages: `tools/hodlib/build_package.py` (stage/set files, `STRENGTH_DEFAULT`, `EXT_CODES`),
  `chapterpack.py` (`.hodchapter`, `FORMAT_*`, `NEEDABLE_HODMODS`), `sharepack.py` (share packs), `version.py`
  (`LEVEL_FORMAT` 8, `SHARE_PACK_VERSION` 6), `tilesets.py`, `stage.py`.
- Mod Loader parts: `tools/modloader/modloader.py` (`launch_game` needs check, `_proxy_features`, `_repack`),
  `tools/modloader/hodmods.py` (`CODE`, `features()`), `tools/hodlib/hodmod.py` (`.hodmod` format, `FEATURES`),
  `tools/modloader/static/loader.js` (`hodmodNeedNote`), `tools/make_hodmods.py` (`collision_shapes()`),
  `tools/modloader/mods/collision-shapes.hodmod`.
- Play: `tools/play_chapter.py` (`collision_request`, `--collision-shapes`).
- Guide: `docs/guide/guide.html` + shots, built by `tools/make_guide.py` into `docs/HoD Level Editor Guide.pdf`.
- Not mine: the HoD proxy (`tools/hodproxy/`, `tools/hodlib/enemyproxy.py`) and the Enemy Maker belong to the
  Enemy Maker session's line of work; music packs / sound heap to the music sessions.

## 2. Current state (2026-11-22)

- Released as **0.4.0-ALPHA** (`268ccfd`, rebuilt since; `dist/HoD-Editor-0.4.0-ALPHA.zip` / `.7z`). Contains:
  - **Hard-mode enemy strength** (`016aa53`): the six strength floats per difficulty, editable in Level settings;
    Make Hard from Normal; On Hard / On Normal row in an enemy's settings; level check warning.
  - **Extended collision** (`49430b2` + `be23f88` + `cf07097`; tested flag in `a6531e0`; proxy part `99812ac` by
    the Enemy Maker session; shared files in `a0f102a`).
  - Earlier: Charlotte triple jump (`7bf4bc9`), 0.3.1 (`957162d`), line-ending fix (`e64e1e0`).
- Uncommitted (left on purpose): `projects/ch1_remake.json` (the user's), `projects/test_level.json` edits,
  `tilesets/collision_shapes/` (coloured tiles over each Extended collision block, made for the user's visual check),
  this file and `docs/start_here/level_editor_scripts/` (the main session commits start-here files).

## 3. How it works (key facts)

- **Collision** is one byte per 16×16 cell (room number in the high byte of the editor's `hit`). Codes and game-tested
  behaviour: the comment block at the top of `editor.js` (`COLLISION`), `docs/research/WATER_ARMC02_LEDGES.md`.
  Slopes ≤45°: height = offset + x ÷ 1/2/4.
- **Extended collision**: codes 0x11-0x16 (left/right halves, four 8×8 quarters), only with the level's
  `collision_ext`. Spec: `docs/research/COLLISION_SHAPES.md` (sections 1-3, 6). The game's own checks, ported by the
  proxy: `COLLISION_PROBES_FLOOR.md`, `COLLISION_PROBES_WALLS.md`. The built-in mod is a hodmod **feature** (no bytes):
  the Mod Loader / Play start the game with `HOD_COLLSHAPES=1` and `hodmods\collision-shapes.keep`; the proxy detours
  the cell read and the four probes (Wrexxial v0.6.0 only) after a boot self-check against the game's functions.
- **Enemy strength**: six big-endian floats after the player starts in `_set.dat` / `_set_hard.dat` (HP, attack,
  defence of enemies, then bosses), multiplied in `sub_82240538`; Hard default = Chapter 1's 4/4/1/2.75/4/2.
- **Formats**: `version.py` notes for level formats 1-8 and share pack versions 1-6; `chapterpack.FORMATS`.

## 4. Build, test, run

- Python: `.venv/Scripts/python.exe` (the plain `python` lacks Nuitka and libs).
- Editor: `.venv/Scripts/python.exe tools/editor/server.py --port 8823` (pick a free port; others use 8797/8811),
  open `http://localhost:8823/`. In-page suites: `tools/editor/static/tests/*.js`, run in the page console:
  `await (await fetch('/static/tests/collext.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))`
  (collext 18, strength 31, e2e 24, qol 58 at last run; they need `projects/suite_ch1.json`, made by testlevel.js).
- **All browser suites in one command:** `.venv/Scripts/python.exe -I tools/run_suites.py [name words]` (free ports,
  headless Edge, per-suite pass/fail, `--list`, `--timeout S`, report `work/suite_report.txt`, exit 1 on failure; skips
  suites needing game files when `paths.json` has none). 2026-12-01: 43/48 passed; failing: collnames, full, gimfields, musictab.
- Python tests: `tools/hodlib/test_collshapes.py` (26).
- Mods: `.venv/Scripts/python.exe tools/make_hodmods.py --only collision-shapes`.
- Release: `tools/build_exe.py`, `tools/build_host.py`, `tools/make_package.py` (refuses stale exe/guide or an
  "Unreleased" changelog top), `tools/leakcheck.py`; guide `tools/make_guide.py`.
- In game: only with the user's go-ahead, holding `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md` (read the
  "Current holder" line; take it with a Log line, message the other sessions, release it the same way). Start the
  game only through the editor's Play or the Mod Loader (never `run-game.ps1` / `play_chapter` without `--launch`).
  Collision runner: `docs/start_here/level_editor_scripts/cxtest.py` (Play through your editor server, player
  feet = obj+2260/2264 via the handle table, enemy HP at stand-in +152, frames); test level builder
  `make_collshapes_level.py`, coloured tiles `collshapes_tiles.py`. Close the game after each run (own PID only).

## 5. Open items and the user's decisions

- Extended collision: done. User: "Tests are fine, stop re-doing the collision test" — the setup build
  (`wrexxial-v0.6.0`) stays marked untested; don't retest. Not tried: two players online.
- Known limits (accepted): Play's own copy (HoDEditor_31) isn't checked at Mod Loader Start;
  a floating top quarter reads solid underneath to cell-read callers.
- UUID follow-ups (2026-11-30): `same_level_as` keyed by uuid, D3 on restored drafts, Save as copy clears the
  original's draft, a chapter missing its mod enemies' `needs_hodmods` is refused at scan: all done.
- Hard strength: done (×4 confirmed in game). The game's own Hard swaps only 3 enemy kinds in a few places; the user
  chose per-enemy swaps (On Hard row) over an automatic swap.
- Survival layer (2026-11-29): `survival` / `survival_hard` placements, built as the package's Survival set files
  (`survivalarena.py`, `docs/research/SURVIVAL_STAGES.md` 6); Mod Loader arena picker. Offline-tested
  (`test_survivallayer.py`), not tried in the game yet.
- Music zones (2026-12-02): layer 9 in the editor (`project.music_zones`, `tools/hodlib/musiczones.py`), the
  built-in game mod `music-zones` (a Lua behaviour mod; the Mod Loader writes its `zones` data at Start) and the
  proxy's `hod.music` / `hod.music_now` / `hod.stage` (`docs/research/MUSIC_SWITCH.md`). Offline-tested
  (`tools/hodlib/test_musiczones.py`, suite `musiczones.js`, test_bh_game); the game checks owed are in that doc.
- Ideas not started: none pending from the user for this area.

## 6. Standing rules

- No exe rebuilds for players; the proxy is the Enemy Maker session's. Never edit or hook base-game enemies.
- Ask the user before committing (night windows may allow commits: follow the main session's rules then).
- Reviews: three reviewers (medium/high/max) per major change, until two rounds in a row have no major (minor-only
  rounds are clean); reviewers get ~5 minutes.
- Commits in the shared checkout: a PRIVATE index (`GIT_INDEX_FILE`, `git read-tree HEAD`, stage only your files /
  sections, plain `git commit`, unset, then `git restore --staged -- <those paths>`). Never `git commit -- paths`,
  `-a`, or staging into the shared index. Never push.
- Line endings: CHANGELOG.md CRLF, everything else LF; scripts keep each file's endings. Every change goes in
  CHANGELOG.md (newest section; a new "## Unreleased" after a release).
- Wrexxial only (Dojutsu dropped). Close the game after tests; kill only your own PIDs (never by image name).
  No game launches without the user's go-ahead.

## 7. Notes and memory

- Session memory: `C:\Users\<you>\.claude\projects\C--Users-<you>-Desktop-HoD-Map-Editor\memory\` (MEMORY.md index;
  e.g. extended-collision.md, game-collision-bits.md, partial-commits-shared-files.md, keep-line-endings.md).
- Shared notes of the session family: `C:\Users\<you>\AppData\Roaming\Claude\side-session-notes\local_c47badf5-ccb1-446a-9e12-c0ecf4d1d9b7\`
  (owed-game-tests.md items 224-231, collision-test-results-2026-11-15.md, the Enemy Maker's `tools/gt.py`).
- Research: `docs/research/` (COLLISION_*.md, ENEMY_AI.md 1.4 for stats, FAST_PLAY.md, CH1_RECREATION.md).
