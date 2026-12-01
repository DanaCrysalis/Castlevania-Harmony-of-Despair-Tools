# Enemy Maker: start here

**Status 2026-12-01 (own sounds for enemies made from scratch, offline):** Sounds list + `sound "NAME"` / `sound N` +
picks for hurt / death / each shot; the exe loads the bank through s103 (once a stage, deduped) and plays through the
s94/s95 queues (`hodlib/scratch/soundlib.py`; design: FROM_SCRATCH_ENEMY_DESIGN.md "Own sounds"). Game check owed:
side-session-notes\local_876cf27e-...\own-sounds-game-check.md.

**Status 2026-11-30 (M5 game test):** the separate attack box works (flags 0x40000001, mirrored, hurts; check 3 had
failed on geometry: the player's hurt box is 8 px wide, so a box only starting at the body's edge misses; the Frames
tab now warns). Own shots: a boot crash fixed (the boot scan loads every package file named "dllshot…": the staged
XEX is `shot<5>.xex` now, `ownkind.staged_name`); shots fly, draw, hurt and end by life; **"hits end" didn't end
them: a player hit is s17, not s14 (s14 = terrain); fixed in shotlib `CONTACT_ENDS`; s17 also fired on the shooter's own body (spit ended at spawn), so the factory turns
on the exe's owner filter (+0x2D5/+0x2D7, `CONTACT_FILTER_U8`); game-checked 18:48: hits end, walls end, pass and
the 600 px/s cap all pass; the spawn death was a wall at the mouth, and own-body s17 never happens (the filter is not
needed; kept as a safeguard, user 2026-11-30; attack-box hit check 5 still owed)**. Details: FROM_SCRATCH_ENEMY_DESIGN.md "Game test 2026-11-30"; scripts
enemy_maker_scripts/m5_*.py.

**Status 2026-11-29 (own sounds, attack own):** custom enemies' own sounds: Sounds list (import via ffmpeg),
`sound "NAME"` (EXT own_sound 43), a VX_ENEMY_<tag> bank per enemy built at install (`hodlib/enemysounds.py`), loaded
once a stage by the DLC module (HAIS record) or the HoD proxy ("sound" line), `tools/enemyai/hodai_sound.h` (runtime
facts: `docs/research/ENEMY_SOUNDS_RUNTIME.md`). `attack own` entries for 18 more classes (decoding:
`docs/research/ai_copies/attack_own/`; AttackOwn need_* / no_sprite). Game-tested 2026-11-29 (own sounds on a base-game
copy and a DLC clone, heard via the audio meter; all 18 classes' code words; most attacks: enemy_maker_scripts/
game-test-results.md, run_snd.py / run_atk.py). Astarte / Dracula own-AI files written (asyu, x1dr00). Skeleton Bomber's thrown bomb no longer 8 px low (`kFeet` dropped in
`tools/cotmmodule/src/sbomb_module.cpp`, 2026-11-29; game check owed).

**Status 2026-11-29 (Imp AI copy):** AI bytecode format 2 (engine 3: velocity, room, picture, sound, effect...;
`docs/research/AI_COPY_FIDELITY.md`), every "its own AI" file rewritten from new decoding (`docs/research/ai_copies/`),
the Imp with "only my AI" and its own three attacks (game-tested).

**Status 2026-11-29 (boss settings):** every clone and base-game copy can be the stage's boss or not; base-game copies
of Gergoth (can keep the floor), Puppet Master, Menace, Brauner and Death; HoD proxy `poke` lines; level check for the
boss chest. Game-tested (not yet Menace, Brauner or Death copies). Astarte and Dracula copies too (2026-11-29,
game-tested): Astarte's record from the Pyramid Map Pack (customenemies.BASE_GAME_DLC); Dracula's copies keep base
stats (BASE_GAME_BASE_STATS) and get their forms' net ids from the proxy; Astarte wakes only for a player in the room
of her floor cell (level check). Notes: side-session-notes\local_e4aa0fe9-...\astarte-wake.md. What each boss needs:
`docs/research/BOSS_STAGE_DEPENDENCIES.md`.

Hand-over from the "Make-new-enemy tool for both recomps" session, 2026-11-22. Read this first, then the files it
points to. Everything targets **Wrexxial v0.6.0** (`recomps\wrexxial\game`); Dojutsu is dropped.

## 1. Purpose, scope, files owned

**Purpose:** the Enemy Maker tab of HoD Tools. It makes custom enemies for Harmony of Despair levels, in four kinds:
- **variants** (stats/drops of a DLC enemy);
- **clones** of DLC enemies (an own module, AI, colours, gravity);
- **base-game copies** (AI beside or instead of the class's own, colours, gravity, run by the HoD proxy);
- **enemies made from scratch** (own art, frames, hitboxes, animations, AI compiled to PowerPC; M1-M4).

**Owned code:**
- **Editor:** `tools/editor/enemymaker.py`, `tools/editor/static/enemies*.{html,js,css}` (enemies_ai.js, enemies_own.js).
- **Library:** `tools/hodlib/enemylib.py`, `customenemies.py`, `enemyclone.py`, `enemymodule.py`, `enemyai.py` (the script language + VM + preview), `aioriginals.py` and `ai_originals/`, `aiscenarios.py`, `enemypreview.py`, `procs.py` (the kill-by-path fix).
- **Engines:** `tools/enemyai/hodai_engine.cpp` (the DLC module engine), `hodai_vm.h`, `hodai_game.h`, `hodai_exe.h` (the base-clone engine run by the proxy; `kEngine` must equal `enemyproxy.EXE_ENGINE`).
- **From scratch:** everything under `tools/hodlib/scratch/` (ownedit, ownkind, ownstart, aicomp, ailib, guestlib, walker, ppcasm, ppcsim, XEX writer/checker, selftests).
- **Proxy side:** `tools/hodlib/enemyproxy.py` (the sync/settings side of the proxy).

**NOT mine any more:** `tools/hodproxy/` and `dxgi.dll` belong to the "HoD Proxy (dxgi.dll) owner" session, from 2026-11-22. Ask it for proxy changes; see `HOD_PROXY_START_HERE.md` and side-session-notes\local_dff61272-…\proxy-handover-from-enemy-maker.md.

## 2. Current state

**My recent commits (all local, none pushed):**
- `99812ac`: proxy Extended collision. Now proxy-owner territory.
- `8e65d6c` / `df0c66a`: per-copy sprite names (base-game copies keep their colours beside stock ones).
- `29008a1`: M4, enemies made from scratch in the editor.
- `d961a8c`: the DLC clone Gravity fix, the handle-table lookup. Engine version 1b48d0cdce10.
- `6dc4326`: Play/tools close only their own install's game. Its shared-file parts are in `9932b7a`.
- `b2c6061`: the Axe Knight thrown-axe note.

**Releases:**
- 0.3.0-ALPHA (`fc20efc`) shipped M4.
- 0.4.0-ALPHA (`268ccfd`, rebuilt after) carries the gravity and Play fixes. Every enemy module is flagged "built with another version of the AI engine" until rebuilt.

**Uncommitted:** nothing of mine. Throwaway test levels and the built test stores live in projects/ (git-ignored or untracked), see section 7.

## 3. How it works (pointers)

- **Design and game facts:**
  - `docs/research/ENEMY_AI.md`: the AI language, both engines, the game's movement rules and gravity (section 4.9: the handle table at `*(0x8291D9F0)+0xAC`), base-game classes and their own AI.
  - `docs/research/ENEMY_DLLS.md`: DLC enemy DLLs, records, sprite caching by bare file name, per-copy sprite sets.
  - `docs/research/FROM_SCRATCH_ENEMY_DESIGN.md`: from-scratch enemies M1-M4, the PPC generator, guest slots, the M4 plan, and the user's decisions.
- **Language docs:**
  - `docs/research/AI_SCRIPT_REFERENCE.md` + `docs/research/ai_reference/`: the AI language annex in the guide PDF.
  - `docs/research/NEW_ENEMY_WALKTHROUGH.md`: a reskin walkthrough (a clone, not from scratch).
  - `docs/research/enemy_contract.json`: the 309-slot DLC enemy vtable contract (guestlib reads it at runtime; the package ships it).
- **Key rules:**
  - **Copy the engine:** the AI calls the game's own functions for every action; own code only as a last resort.
  - **Never edit or hook original base-game enemies/AI;** act only on copies (copied vtable per clone object).
  - **The game loads one sprite set per file name per stage.** So copies get unique same-length sprite names (`customenemies.rename_copy_sprites`).
  - **Game art in from-scratch enemies is a reference only, never embedded** (the user's decision): installs, chapters and share packs redraw it from the player's own files or refuse.

## 4. Build, test, run

- **Offline suites** (from `tools/`):
  - `python -m hodlib.scratch.selftest`: all from-scratch tests, 40.
  - `python -m hodlib.test_copy_sprites`.
  - `python -m unittest hodlib.test_procs_paths`.
  - `python tools/enemyai/vm_test.py`.
- **Browser suites:** `tools/editor/static/tests/*.js` (enemymaker, enemylib, customenemies, ownai, ownmaker, ownedit, ownflow, gravity, cereopen, previewgame, clonekit). Run them with `.venv/Scripts/python.exe -I tools/run_suites.py [name words]` (starts its own editor server and headless Edge on free ports, stops them by PID; `--list`, `--timeout S`). The older `docs/start_here/enemy_maker_scripts/runsuites.py` needs PORT edited by hand.
- **DLC module engine harness:** it lived in the scratchpad (fix168/harness, run_dlc.py, 1408 tests). It's not kept; rebuild one from enemyai/vm_test.* if needed.
- **Building modules:** the Enemy Maker's "Build modules". On Wrexxial it needs clone building set up first ("Set up clone building…": downloads Wrexxial's release package + toolchain after asking; MSVC needed). Dojutsu's release can't build.
- **In-game tests:** only with the user's go-ahead, through `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md`. Take it with a Log line, release with one, message the next session, close the game after every run, kill only your own PIDs.
  - Start Wrexxial through the editor's Play or `play_chapter.py --launch` with `gamepaths.launch_command`. NEVER through run-game.ps1, which refuses Wrexxial now.
  - Runner scripts: `docs/start_here/enemy_maker_scripts/` (gt.py: export + Play + per-frame memory reads; slot1.py: backup/restore of the game folder; run_coll.py, run168.py, run_slot9.py, run_m4.py). They have scratchpad paths inside, so adjust before use.
- **Owed tests and past results:** `docs/start_here/enemy_maker_scripts/owed-game-tests.md` and `game-test-results.md`, copies of the group notes.
- **Reviews:** 3 reviewers (medium/high/max), ~5 minutes each. Repeat until two rounds in a row have no MAJOR; minor-only counts as clean. Example brief: `docs/start_here/enemy_maker_scripts/review_brief_example.md`.

## 5. Open items, known issues, decisions

**Open:**
- M5 for from-scratch enemies: own projectiles and a separate attack box built 2026-11-30, offline only
  (FROM_SCRATCH_ENEMY_DESIGN.md "M5"; shotlib.py; contract SHOT_MODULE_CONTRACT.md). The proxy's
  `dll/shot/dllshot<5>.dll` modules.txt line is committed (07c6b60; boot passed, b1ba9af). Owed: the game checks listed there. Still open:
  own sounds (`sound` is refused for them) and boss flags for these enemies.
- ~~The Mod Loader's game folder isn't passed to the from-scratch art lookup.~~ Done 2026-11-30 (game_data through ownedit.art_folder ... ownkind.finalize_one).
- ~~The level check doesn't warn ahead of time that a base game/DLC is needed.~~ Done 2026-11-30 (ceCheck; tests/levelneeds.js).
- Owed in-game: 207 (compendium after a stage clear), 226/230/231 (collision: Ch1, online, setup copy).

**Known issues:**
- ~~Ectoplasm copies: the blob alternates palette rows 7/8 (set both).~~ Done 2026-11-30 (BASE_GAME_PAL_MIRROR); in-game look owed.
- ~~The Axe Knight's thrown axe stays stock colours~~ (own object loaded the stock `p_axe_am.opd`, ai_copies/axe_am.md).
  Done 2026-11-30: proxy fix 766d954, passed in game (runner 3, 50af83d; record efa1bff).
- An old proxy plus a renamed copy alone = invisible copy (only with a hand-swapped dxgi.dll).
- Some own-AI states show the AI's anim briefly (items 155-157): mode 1 by design (both set animations); not the
  glide's cause.
- ~~The Dead Warrior's own glide cuts `jump 48` to 28-46 px.~~ 2026-11-30: its skid writes vy = 0; engine keeps the
  jump's vy (hodai_exe.h Services::vy_keep, vykeep_test.py); the proxy's kVyKeep fill passed in game 2026-11-30 (runner 3, 50af83d).
- ~~Native-Linux process matching in procs.py doesn't work.~~ Done 2026-11-30 (unit test; not run on real Linux).

**User decisions (verbatim where given):**
- From scratch: own C++/library engine; real PPC XEX; LLVM-only; no shooting until own projectiles.
- "Copying an enemy to fill in the gaps should just be a helper".
- "Allow game art but make it require dependency that the base game or dlc is installed".
- M4 then M5.
- Base-game AI: read-only, clones fine.
- Tests are fine: no more collision re-tests.

## 6. Standing rules

- No exe rebuilds or patches. Runtime changes only via the proxy, which is the proxy owner's now.
- Ask the user before committing (overnight windows may allow commits; follow what the user said then).
- Commit through a PRIVATE index: `GIT_INDEX_FILE=<tmp>; git read-tree HEAD`, stage only your files or hunks, then a plain `git commit`, unset, and `git restore --staged -- <those paths>`. Never `git add -A`, `.`, `-a`, or `-- <paths>`; leave shared files to the main session.
- CHANGELOG.md is CRLF: edit with the Edit tool or byte-safe code, never `sed -i`.
- Minor-only review rounds count as clean.
- Wrexxial only.
- Close the game after tests; kill only your own PIDs, never by image name.
- No game launches without the user's go-ahead.
- Don't put the user's name or personal data in modules or exports.
- Downloads only with the user's OK; never accept Microsoft's licence for them.

## 7. Notes and memory

- **Memory:** `C:\Users\<you>\.claude\projects\C--Users-<you>-Desktop-HoD-Map-Editor\memory\` (MEMORY.md index). Notable files: enemy-ai-plan, from-scratch-enemy-goal, from-scratch-next-2026-11-16, copy-the-engine, no-engine-on-base-game-ai, game-collision-bits, test-window-2026-11-23, proxy-owned-by-proxy-session.
- **Group notes:** `C:\Users\<you>\AppData\Roaming\Claude\side-session-notes\local_c47badf5-ccb1-446a-9e12-c0ecf4d1d9b7\`. Owed tests, results parts 1-34, summaries. Copies of the two main files are in `enemy_maker_scripts/`.
- **Test stores (git-ignored):** `projects/enemymods/` holds DLL_Gloop/Fungo/Snort (M1-M3 examples), DLL_APD3Z (M4 Spikelet), DLL_U4G7S (the Grave Ghoul gravity test clone), DLL_TTA9X (the Wickwalker reskin).
- **Test levels kept:** `projects/zz_test_scratch_m1..m3.json`, `zz_test_m4_ui.json`.
