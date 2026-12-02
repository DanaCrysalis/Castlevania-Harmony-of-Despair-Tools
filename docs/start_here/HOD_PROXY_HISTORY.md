# HoD proxy: history

Moved out of `HOD_PROXY_START_HERE.md` on 2026-11-29.

## State on 2026-11-25

**Released:** 0.5.0, 0.5.1 and 0.5.2-SUPERALPHA (main session / 0.5.1 builder session built the packages).
- The 0.5.0 release proxy is built from `cf919ff` (boot check passed, per the main session).
- 0.5.1 added the AOB-style fingerprints (`2f297f8`, `bef9b3d`, `050f72c`; two clean review rounds; on
  `release/0.5.1-superalpha` as `af04d2e`). Boot check passed on `game_release` (the 0.5.1 session, 2026-11-25:
  collision-guard 3, nathan-dss 22, card-icon 6 hooks, self-check passed, no warnings, 53 s; plain start as Nathan in
  stage31_99, 51 s).
- `tools/bin/hodproxy/dxgi.dll` right now: md5 `ef9420b9`, built by the release sessions (check its log line before
  trusting it; every rebuild is a new binary).

**The AOB fingerprints (0.5.1):** a changed game function never blocks a feature; it logs one of:
- `features: warning: <feature id>: sub_XXXXXXXX differs from Wrexxial v0.6.0's (game update?): hooked anyway`
- `collshapes: warning: sub_XXXXXXXX differs from Wrexxial v0.6.0's (game update?): the self-check decides`
- `collshapes: warning: sub_XXXXXXXX differs from Wrexxial v0.6.0's (game update?): not covered by the self-check, used anyway`
Refused only when the function can't be hooked at all (no host function, under 32 readable bytes, a prologue the
decoder can't move). Details: `docs/research/proxy_notes/PROXY_051_AOB_FINGERPRINTS.md`.

**Behaviour engine, step 1: committed `682dcb1` (local, not pushed), NOT reviewed yet.**
- The behaviour API spec (plan session's `BEHAVIOUR_API_SPEC.md`, v0.2 + v0.3-v0.17, v0.18 under review) "Next" 1:
  Lua 5.4.9 with 63 patches, wasm3 main@28ecb9af with 5 patches, handles, per-mod locks, snapshot tables, draw lists,
  CPU time guard, memory/stop rules. No script API, no game hooks yet.
- Compiled in only with `-DHOD_FEATURE_BEHAVIOUR=1` (dev: `work/behaviour_dev/build_proxy.cmd` ->
  `work/behaviour_dev/out/proxy/dxgi.dll`); runs only with `HOD_BEHAVIOUR` set (then a boot self-check of both
  runtimes). The release `build.cmd` is unchanged.
- Tests in `work/behaviour_dev` (gitignored): `test_bh_core` 53, `test_bh_lua` 57, `test_bh_wasm` 19, all pass.
  The dev DLL adds no static TLS (the CRT's 8 bytes, as the release DLL) and no exception/console-handler imports.
- **Review round 1:** the high reviewer reported 3 MAJORs (below, §5); the max reviewer was stopped unfinished when
  the user asked all sessions to stop. None is fixed yet. Rounds continue until two are clean in a row.
- **Boot-checked in game, 2026-11-25 22:51-23:00** (the user: "Do you need to do one check in-game? Do it if so"):
  dev DLL md5 `c5b4e917` on the copy `game_release` (`work/release_tests/bh_boot.py`, only `HOD_BEHAVIOUR` set), as
  Nathan in stage31_99. The log had `behaviour: engine api 1 (Lua 5.4.9, wasm3 28ecb9af)` and
  `behaviour: self-check passed (Lua ok, WebAssembly ok)`, with collision-guard on. The game ran for 30 s (alive.py:
  59 samples, none unchanged). The game was closed by PID and the copy's dxgi.dll restored (`6ea9c436`). Any rebuild
  after the review fixes needs its own boot check.
- The spec corrections found against the code are in `docs/research/proxy_notes/BEHAVIOUR_ENGINE_STEP1.md`
  (wasm3 v0.9.0 lacks metering; gas units; `<close>` guard moved to the VM; the CRT's TLS; and more). They were
  written for the plan session but **not yet sent** (the stop came first).

**Known bugs:** `docs/research/proxy_notes/KNOWN_BUGS.md` (the Tackle stops dashing after one MP refusal; small
terrain limits; the collision lock is not proven deadlock-free; Start-wait minors; Skeleton Bomber kFeet).

## The 3 step-1 review MAJORs as found (2026-11-25; fixed 2026-11-29)

1. **`bh_wasm.h:65` and `:89`: a wasm3 memory limit of 0 means "unlimited".** `wm_sync_memory` sets
   `c_m3Limit_MemoryBytes` to `now + room`, and `wm_load` sets it to `room`. Both are 0 when the mod's 16 MB is used
   and the module has 0 pages. wasm3 (`wasm3/m3_env.c`: `ResizeMemory` only enforces a non-zero limit) then lets
   `memory.grow` reach 65536 pages (4 GB) in the game process before the post-call check runs.
   **Fix:** never pass 0. When the limit would be 0, refuse the load or call (fail closed, "memory cap"), or pass 1.
   Test: fill the mod's cap from Lua (or set `mem.total = cap`), then a WASM module with 0 initial pages calls
   `memory.grow(1)`: it must get -1 (or the load is refused).
2. **`bh_lua.h:405` (nested entries in `lm_call`): nested work is never charged.** On a nested exit,
   `lm->budget_left = saved.budget_left` throws away what the nested call spent (spec v0.17: the nested call's
   instructions are part of the outer budget). And `:417` re-arms the hook with `kHookStep` instead of the outer
   entry's remaining count (v0.16: save and restore it).
   **Fix:** at nested entry save `bh_hookcount(L)`. On nested exit keep `lm->budget_left` as the nested call left it,
   minus the part of its last hook step that ran (`kHookStep - bh_hookcount(L)`), then re-arm the hook with the saved
   count. Also save and restore `lm->dropped` in `LuaEntryState` (MINOR).
   Test: `for i=1,1e6 do nest(function() for j=1,190000 do end end) end` must end in a fatal budget stop.
3. **`bh_lua.h:519-527` (`lm_load`), also `bh_engine.h:52` (`self_check`) and the tests' `run()`: Lua calls that can
   raise run outside any protected call.** `lua_newuserdatauv`, `lua_setfield(LUA_REGISTRYINDEX, ...)`,
   `lua_pushstring(L, scripts[i].id)` and `lua_getglobal` can raise (a memory refusal near the cap; a script
   `__index` on `_G`). With no handler, `lm_panic` returns and Lua calls `abort()`: the game process dies.
   **Fix:** move all of it inside protected C functions run through `lm_call`. For example, an `lm_load_protected`
   C function, pushed with `lua_pushcfunction` (a light C function: no allocation) plus `lua_pushinteger` of the
   script index (no allocation), that makes the load context and calls `lm_require` itself. Handler lookups go the
   same way: a C trampoline that does the `lua_getglobal`/registry lookup inside the protected call, then calls the
   handler. Rule for every later engine path: outside `lm_call`, only push C functions, integers, numbers,
   booleans, nil and light userdata. A Lua panic has no safe recovery, so the fix must make panics unreachable.
   Test: a script fills its heap to just under the cap (calibrate with `collectgarbage("count")`), and a second
   script id isn't interned yet. The mod must fail closed and the process must live.

MINORs from the same review: `bh_drawlist.h` `drawlist_alloc` after a partial failure (only `buf[0]` set) leaves
null buffers that later calls dereference (check all three, or free on failure). `mem_decide` + `mem_book` are two
steps (fine while one mod's Lua and WASM run only under its one lock). The max reviewer was stopped unfinished, so
after the fixes run a fresh round (rule since 2026-11-28: Sonnet high on the diff, 2 clean rounds, cap 3; Opus max
only at build time).

## The 2026-11-25 boot-check recipe (game_release, bh_boot.py in work/release_tests)

1. Take `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md` before writing anything into a game copy.
   - Change the holder line from `none` to yours: detect CRLF/LF, and write it from a .py file.
   - Message the other sessions that test (on 2026-11-25: "Monster and Dryad Race mod fix").
2. Use the copy `recomps\wrexxial\game_release`: never `game_fresh_v060`, never the dev install
   `recomps\wrexxial\game`. Back up its `dxgi.dll` (md5 `6ea9c436` at the stop), then copy the dev DLL in.
3. Run `python -I work\release_tests\bh_boot.py`. It starts the copy without the Mod Loader, with only
   `HOD_BEHAVIOUR=boot-check`, as Nathan in stage31_99, through `work\nathan_module_n3\pc_nathan.py --no-proxy-start`.
4. Pass:
   - `hodmods\hodproxy.log` has `behaviour: engine api 1 (...)` and
     `behaviour: self-check passed (Lua ok, WebAssembly ok)`;
   - `python -I work\release_tests\alive.py 30` reports no unchanged samples.
5. Clean up:
   - close the game by its PID, after checking that the path is the copy's exe;
   - restore the backed-up `dxgi.dll` and release the lock;
   - message the other sessions, and record the DLL's md5 here.
   - The last pass was 2026-11-25 22:51-23:00, dev DLL `c5b4e917`, before the MAJOR fixes. Any rebuild needs a new
     check.


## Status block of 2026-11-29 (moved from the start-here file in the evening)

- **Behaviour engine:** step 1 (`682dcb1`) plus the 3 review-MAJOR fixes (`484e7ec`, §8.2): reviewed (Sonnet high,
  rounds 2 and 3 clean), boot-checked in game 2026-11-29 (dev DLL md5 `3c1ff736`, `work/behaviour_dev/bh_boot.py`).
  Dev builds only; the release `build.cmd` doesn't define `HOD_FEATURE_BEHAVIOUR`.
- **Spec:** v0.2-v0.21 settled (`ad93e0a`; v0.21 adds declared checks/state rules, read-only condition handlers,
  metered debug formatting, the icon-sheet merge with `hod.icon` for Lua and WASM).
- **Engine step 2 (`bh_wasmcheck.h`, `bh_loader.h`, `bh_api.h`, §8.3):** the WASM pre-validator (its old build
  `10f4aeaa` boot-checked, `4527e7b`), mod loading from `HOD_FEATURE_DATA\behaviour\<id>\` and the first `hod.*` calls.
  Reviews 2026-11-29: pre-validator 3 more rounds, each a wasm3 load-time MAJOR (globals, local.set x stack height,
  blocks x locals x stack height), all fixed and measured, the last fix reviewed clean once; loader + API 3 rounds
  (2 MAJORs fixed, round 3 clean). Tests: WASM 80, API 63, loader 42, Lua 69, core 53; ASan fuzz 300k clean.
  **Boot-checked in game 2026-11-29 16:30** (dev DLL md5 `b92008f7`): self-check passed, the demo mod (Lua +
  WASM, `bh_boot.py`) loaded and logged, 45 s responsive.
- **Step 2 part 1 `hod.data` (`bh_data.h`, 2026-11-29):** done, reviewed (Sonnet high: round 1 2 MAJORs fixed,
  rounds 2-3 clean), dev DLL md5 `d11ca085` passed the §8.4 checks; not boot-checked in game yet. Tests: data 102
  (`build_data.cmd`); all suites: `powershell -File work\behaviour_dev\run_all.ps1`; proxy build + §8.4 checks:
  `powershell -File work\behaviour_dev\check_proxy.ps1`.
- **Part 2 timers (`bh_timers.h`, 2026-11-29):** done, reviewed (rounds 1-2 clean), dev DLL `f6595b47` passed §8.4;
  not boot-checked. Tests: timers 41 (`build_timers.cmd`). No driver calls `timers_run` yet (part 5).
- **Part 3 vars/shared (`bh_shared.h`, 2026-11-29):** done, reviewed (rounds 1-2 clean), dev DLL `2eef6c2e` passed
  §8.4; not boot-checked. Tests: state 29 (`build_state.cmd`).
- **Part 4 debug mode (2026-11-29):** done, reviewed (rounds 1-2 clean), dev DLL `d461f3be` passed §8.4; not
  boot-checked. Tests: debug 32 (`build_debug.cmd`).
- **Part 5 first game events (`bh_events.h`, 2026-11-29):** stage_start / stage_end / global frame + tick + timers,
  hooked in `hodproxy.cpp` (only with behaviour mods loaded); reviewed (see §8.3 item 5), dev DLL `853a1142` passed §8.4
  (with `SwitchToThread` now allowed). **Boot-checked in game 2026-11-29 17:37** (DLL `853a1142`, parts 1-5 together):
  self-check passed, the demo mod loaded, "event hooks: stage enter ok, leave ok, update ok, player update ok", 45 s
  responsive at the menus. **Stage test 2026-11-29 17:50** (`work\behaviour_dev\bh_stage.py`, Chapter 1 by Play's
  fast start with the dev DLL, demo mod "evdemo"): the first build's dispatcher hook on the player update never ran
  (its callers reach it directly), so it is now the hub's implied feature "behaviour" (features.h, order 5). With that
  (DLL `669ca0aa (the committed source differs only in a comment)`): stage_start at the stage task's enter, the first frame ~5 s later (once the stage loaded), frame
  ~60/s with dt ≈ 0.0167 on a worker thread, tick exactly 60/s, a 1 s timer on time, 70 s without a problem.
  **Pause and stage_end, 17:47** (a virtual pad: `work\behaviour_dev\bh_pad.py`, ViGEm under py -3.12): the in-stage
  START menu doesn't pause HoD (the stage clock runs on), and frames, ticks and timers go on with it (as the game
  does); Exit Game -> Yes (the runtime's message box takes a mouse click, `bh_click.py`, not the pad) -> the title:
  stage_end fired (frames 4078, ticks 4088, timers 68; a different thread from stage_start) and nothing ran after it
  (the stage timer was dropped). Not tried: game over, a cleared stage, online. Tests: events 25; all 10 suites 536.
- **For the plan session:** the Mod Loader's start build must write `behaviour.txt` + scripts + `data <name>` lines
  and `<name>.json` files as §8.3 says.
- **Item 5's last part (2026-11-29, not tried in game):** before/after_update, cast, cast_preload, equip, anim,
  draw_body, menu (§8.3 item 5); events tests 121, all suites 632; dev DLL `064daeae` passed §8.4.
- **WASM `on` for item 5 (2026-11-29, reviewed 2 rounds clean, dev DLL `4206d4c9`):** before/after_update,
  equip, anim, menu, cast (i32 0/1/2), cast_preload, with fixed signatures (`kSigs` in wapi_on); players as WASM
  handles (`wasm_handle`: slot index 16 bits | gen low 16 bits << 16; no WASM call takes one yet). Events 130.
- **Item 6 deferred work (`bh_deferred.h`, 2026-11-29, reviewed: round 1 one MAJOR fixed, rounds 2-3 clean; dev DLL
  `615242a9` passed §8.4; not tried in game):** per-(mod, owner) queues, §8.3 item 6. Tests: deferred 45; all 11
  suites 686 (`run_all.ps1`).
- **Item 7 declared tables (`bh_rules.h`, `bh_rules_api.h`, 2026-11-29; reviewed: round 1 one MAJOR fixed (a claim's cast handlers now hear only of casts that go ahead, after the MP check: `ev_cast_paid`), rounds 2-3 clean; dev DLL `5359563d` passed §8.4; not tried in game):**
  §8.3 item 7. Tests: rules 58, events 131; all 12 suites 745. **Mod Loader contract addition** (tell the plan
  session): `row <kind 1-11> <index 0-65535> [native]` lines in `behaviour.txt` list a mod's added skill rows.
- **Item 8 budgets and undo (`bh_budget.h`, `ev_undo`, 2026-11-29; reviewed: round 1 no MAJOR (2 minors fixed), round 2 clean; dev DLL `c7c38833` passed §8.4; not
  tried in game):** §8.3 item 8. Tests: budget 23; all 13 suites 768. Items 6-8 done: step 2 is complete.
- **Budget report lines (2026-11-29, for the Mod Loader's meter; reviewed: round 1 two MAJORs fixed, rounds 2-3
  clean; dev DLL `e299f476`):** at stage_end per (mod, owner) that spent anything: `<mod>: budget peak: owner=<global|player
  N> pct=<P> lua=<n>/1000000 wasm=<n>/4000000 top=<label>` (P = the larger share of the costliest frame; top = that
  frame's costliest entry: an event name or `timer`, ≤15 chars); `budget warning: owner= pct= top=` the first frame past
  75% per stage; `budget over: owner= pct= top=` when it fails closed. Own 32 KB cap per start. Told to the plan session.
  Tests: budget 28; all suites 773.
- **Next:** a game test of items 5-8 (the user's OK first: §8.5's recipe, then a stage with a test mod using the new
  events, claims and rules; label the menu screens; check whether the weapon object is reused between swings, and
  the per-frame budgets with many spawns). Then the proof (spec step 3, §8.3). Release proxy unchanged since 0.5.5;
  known bugs in §8.7.

## Behaviour engine proof parts 2-3 and their game test (2026-11-29, evening)

- **Built:** part 2 (cast art: `bh_draw_api.h`, draw lists published per player, drawn in the owner draw through
  glyphs.h's Art helpers) and part 3 (WASM imports for part 1's calls and the draws; `proof-refectio-wasm` in C).
  Committed as `4002681` (reviews: two clean rounds each). Deferred actions from WASM are queued settled (its only stop
  is a trap, which turns the mod off; the drain drops an off mod's actions).
- **Game test** (copy `recomps\wrexxial\game_bhproof`, driver `work\behaviour_dev\bh_proof.py`: setup builds the glyphs
  mod's start for the copy with the Mod Loader's own `hodmods.Mods`, then `run compiled|lua|wasm [s] [glyph]`; Shanoa,
  chapter 1; Refectio or Arma Custos written into her saved slot 8 before the stage; B casts; R3 zooms in):
  - compiled: Refectio level 1, 64.1 HP over 20 ticks, healed about 3.2 HP/s, art drawn (green glow, ring above the
    head, flecks); Arma Custos +17.5 STR at half HP (10 x 1.75).
  - Lua (first try): heals refused (`hod.heal` false) and the cast read "level 2: 76.4". Two bugs, fixed: (1) a player's
    handle made by its spawn event had owner -1, which the player's update now replaces with its index
    (`handle_set_owner` in `obj_get`); (2) the cast event's level byte is 1-based, now passed 0-based. After: "level 1:
    64.1", heals with the game's green numbers, Arma Custos +16.8 at HP about 162/300 (the formula). The plume showed as a dark
    flat band at head height: a frame rectangle learned from a tiny-scale draw. Now only scale-1 draws teach it (the
    Lua teaches with an opacity-0 draw); after that no band, and the Lua art looks like the compiled one. Not shown:
    whether the plume's quads draw at all (an opacity-0 draw the game might skip would leave no rectangle).
  - WASM: "level 1: 64.1", heals at the same rate, rings and flecks drawn.
  - bh-items (step 2 items 6-8): a damage rule, an MP-gain modifier (x2: MP refilled twice as fast) and a body override
    made in a frame handler; the deferred heal path; no mod turned off, no error. Not seen: budget peak lines (they come
    at stage_end; the game was closed in the stage) and the body override's palette (its draw hooks are installed only
    for mods that register draw_body at load, which bh-items doesn't).
  - Open: the status summary's character number (there is no status page in a stage; the lobby's has no live buff).
  - Dev DLL `20a27956` (check_proxy passed); game, pad and lock closed after each slot.
- **Later the same evening (the user's asks):**
  - **Plume:** 80 of 80 band rectangles were learned after a cast, so the opacity-0 teaching draw works. Frame 26 is
    10x2 px at -5,-21. The Lua plume shows in close-ups as smoke wisps at her head, and the user saw it.
  - **STR, read in game:** the getter hook logged the game's total and the modified one, "game 5.00, with modifiers
    25.00" with Arma Custos's +20. The same first hit on the same enemy did 4.8 damage without the buff and 12 with it.
  - **New stats:** int, def, lck and atk modifiers hook the getters 824526D0, 82451AA8, 822300F0 and 824519C8. With
    +10 each: DEF 3.50 -> 13.50, LCK 3.00 -> 13.00 (r3 is the player, as for STR), ATK 4.54 -> 14.54, hit 16.8.
    INT, checked after (Charlotte, chapter 1, her spell on B): 7.00 -> 17.00, the spell's hits 9 -> 13. The status summary takes
    ATK, DEF and INT; LCK's place in it is not known.

## Shield Rod on the behaviour API: plan and batch 1 (2026-11-29, night)

- Plan (gap list, engine parts A-I, build order): `docs/research/behaviour_api/SHIELD_ROD_BEHAVIOUR_PLAN.md`.
- The Shield Rod's data built from the SotN USA disc with the Mod Loader's own code (no game run):
  `work\behaviour_dev\out\sr_loader\` (script `out\sr_scripts\build_sr.py`, about 10 s). `features\shield-rod\`
  holds `shield-rod.dat` (9,346,262 bytes; counts 13, 1, 13, 139640 quads, 29650 ticks, 26, 48, 158, 241, 184, 221)
  and `shield-rod.txt`; `built\e1186f43600b6ce9\` the redirects (`redirects.txt`), the SE_SHIELDROD bank, the
  P_ARSH/T_SF art and the DLC 02 rows. HOD_FEATURE_DATA = its `features\`, HOD_REDIRECTS = that redirects.txt.
- Batch 1 = parts A, D, E: fields `guard`, `held`, `int`; `hod.players`, `spend_mp`, `restore_mp`, `floor_push`,
  `wall`, `stage_size` (Lua + WASM); `weapon=` on atk modifiers (Lua); `pivot_x/pivot_y` on `hod.draw` (Lua). Tests
  in `work\behaviour_dev\test_bh_game_shield.inc` (the game suite: 165). All 14 suites pass; check_proxy passes.
- Next: parts B (binary data views: `bin <name>` lines, `hod.bytes`), C (sound + bank), then F, G, H, then the mod.

## Shield Rod on the behaviour API: parts B-I (2026-11-29/30, second session)

- Batch 2 `3240fcc` (B, C): `bin <name>` lines + `hod.bytes(name):unpack(fmt, off)` (bh_bytes.h; 8 files, 32 MB,
  outside the 16 MB; WASM bytes_len/bytes_read); `hod.sound_bank` (load only; features.h queues each bank once per
  audio queue after the players' updates) and `hod.sound(cue, x, y)` (82239218, 16 a frame; 16 guest cue slots).
- Batch 3 `ae305f2` (F, G, H): `hod.net.send/on` (bh_net.h: the spawn event 8244CA98 kind 11/sub 1, r9 = mod tag
  with bit 15, r10 = name tag; queued from the cast hook, the sender's machine too; 4/s); `hod.strike{...}` +
  `strike_touched` (bh_strike.h; shieldrod.h's colliders, tag "BHSK", thunks behaviour/strike_prepare and
  strike_attack; the hit event's 5th argument); `hod.guard_box`, `hod.nearest_enemy` (823C4C40 at orders 10/95).
  The collision lock and request guard are "behaviour" rows with a `when` (mods that name strikes): **no
  hodproxy.cpp change** (hub_implied untouched). Strike cap raised 32 -> 768 per mod (2048 slots) after the mod's reviews (Fire
  makes ~228 areas a 6-frame pulse, 3 pulses live); slots live life + 0.1 s.
- Part I: `tools/hodproxy/behaviour/proof/proof-shield-rod/` (behaviour.txt: api 1, lua main, bin spells, data
  settings, data items; rod_item = items["shield-rod"].id, rod_weapon = .index). Its accepted differences from
  shieldrod.h are listed at the top of main.lua (no Alucard check: no character field; modifiers updated once per
  update; no status-screen numbers; the net announce's own tags, so compiled and Lua machines don't replay each
  other). Offline test `work\behaviour_dev\test_bh_game_srmod.inc` (real .dat: 139640 quads, 29650 ticks; Fire
  peaks ~76k of the 200k handler budget). Game-test driver: `bh_proof.py sr-setup`, `run sr-compiled|sr-lua [s]`,
  `sr-equip [shield]`, `sr-summary`, `--dry-run`.
- Dev DLL after the strike cap 768: `b98f6f39` (check_proxy passes; also has the hidden-warp rows; no boot check yet: needs the game).
- Not tried in game: everything above. To check there: the sprite preload of P_ARSH (open question in the plan),
  the bank queue, strikes' damage and the leech, guard_box values, whether the cast hook sees the sender's own
  spawn event.

## CotM enemies on the behaviour API: plan and part A (2026-11-30)

- Plan: `docs/research/behaviour_api/COTM_ENEMIES_BEHAVIOUR_PLAN.md` (parts A-G, open questions). Static facts with
  file:line refs: the session notes folder's `COTM_BEHAVIOUR_FACTS.md` (not kept). Key finding: a boot-time
  SetFunction on module addresses would be overwritten when the module loads, so the route is the stand-in
  constructor 82250B78 (hub row "behaviour", order 50, `when` = any enemy declared) + a vtable copy per declaration
  (hub block "behaviour-enemies", 48 x 1236 bytes) with s7 = hub thunk "behaviour"/"enemy_think".
- Part A: `bh_enemies.h` (declarations, ≤16 per mod, ≤48 in all, slots 86000000-87F00000), loader `enemy` lines,
  `EV_THINK` (Lua only; `{enemy = id}` filter = the handler's findex; only the declaring mod; a busy lock skips the
  frame), `ev_enemy_think`, enemy fields EF_* (stand-in +88/+92/+128/+132/+120/+152/+156/+466/+96/+100) for
  `hod.get` / `e.<field>`, `hod.enemy_move` (module +0xAC/+0xB0), `hod.enemy_kill` (module +64). Hubmasks: 59.
- Tests: `work/behaviour_dev/test_bh_game_enemy.inc` (game suite 334); all 14 suites, check_proxy (dev DLL
  `beb7bb2e`), test_hub (20) and test_hubmasks pass. Reviewed: Sonnet high, rounds 1 and 2 clean.
- Owed game checks (user's OK + the lock): the boot check of the dev DLL; the plan's open questions 1, 2, 4, 5 (the
  stand-in's r3 and +62424, the copy taking effect, the velocity pull under `instead`, reloads) with a small Lua mod
  on a CotM clone slot.

## Minor proxy follow-ups (2026-11-30, after the CotM part A)

- `bh_budget.h`: the engine-wide frame cost in one 64-bit atomic (frame << 32 | saturating total); a late charge of
  an older frame is dropped (test_bh_budget 31).
- `collshapes.h`: the wall trace labels name the 4 or 8 px row; `patch_entries` counts pages whose protection
  restore failed, logged as `collshapes: warning: N code page(s) stay writable ...` (a new line; the others unchanged).
- `tools/build_exe.py`: `build_proxy` keeps tools/bin/hodproxy/dxgi.dll when `dxgi.dll.sources` next to it holds the
  hash of tools/hodproxy + tools/enemyai/*.h + tools/vsenv.cmd and the dll's size and mtime; `--rebuild-proxy`.
- Left: the object paths in the boot self-check (needs the game's image; a later check point needs a game test).
- Owed game checks: a boot check of the next release-flag proxy (collshapes.h and hodproxy.cpp changed).

## Character slots S5 (2026-11-30, the third proxy session)

- `hodproxy.cpp` `read_modules`: `kExtra` gains `data/player/dlltest13.dll`..`dlltest15.dll` (same rules as Nathan's
  dlltest12 line: PE in lower case, library compared in any case, refused when the exe registers the path). No address
  checks (the runtime refuses overlaps). Marks: `kMarkPlayerModule` kept, `kMarkPlayerSeats`
  ("hodplayermodule dlltest12-15") added; both logged at start so they stay linked.
- `cardicon.h`: `character_1`..`character_5` (any subset; 1 Soma ignored; older two-key files unchanged).
- Tests: `work/proxy_dev/test_cardicon` 23 (five-character cases added), glyphs 99, shieldrod 52, familiars 28,
  nathan 73 (with `out\nathan_art_test.dat`), test_hub 20; both marks found in the dev DLL. No modules.txt harness
  exists (boot check owed). Reviewed: Sonnet high, rounds 1 and 2 clean. Mark and names sent to the S4 session.

## CotM enemies on the behaviour API: parts B + F (2026-11-30, the third proxy session)

- B: event `dying(e)` -> `{sequence_ticks = n}` (0..1800, the declaring mod only, at the first think after +466 or
  +64); the think thunk holds the template's think n frames and runs the mod's think (`e.death_ticks`,
  `hod.enemy_move` allowed); hurt `{absorb = true}` (declaring mod only) marks the object and the next think clears
  the template's hit flag (Bat +0x44D2). Named `dying`, not `death`: `death` stays the queued notice for everyone.
- F: `option <enemy id> <name> [value]` (bh_enemies.h `enemy_option_parse`): template bat|legion (checked against
  the clone's s7 offset), poison_touch, floor_walker [sensor] (bat), no_collision_dying, hide_layers a-b (legion),
  no_corpses (legion), bank <name>. Copy thunks s2/s3/s32/s103 only where needed; setup/activation also at the first
  think. Bank names in the "behaviour-enemies" block after the copies (60,864 bytes).
- Tests: all 14 suites (game 383: `test_bh_game_enemy_bf.inc`), check_proxy (dev DLL 6c4be29c), test_hub, build_dev.
  Reviewed: Sonnet high, rounds 1 and 2 clean. Open for the game test: plan §5 questions 6-7. Mod Loader writes the
  option lines in part G (not built).

## CotM enemies parts C + D (2026-11-30, a fresh proxy session)

- Plan `docs/research/behaviour_api/COTM_ENEMIES_BEHAVIOUR_PLAN.md` parts C + D, built offline (no game launch):
  - C: `hod.enemy_shot(e, {...})` writes one 60-byte request at the end of the module object's list +0x1C8, grown
    with the allocator / free the game writes into the template's module globals (Bat +0x314A4, Legion +0x31564), filled
    as `cotm_common.h` FillShot; allowed only while that enemy's own think/dying handlers run on the worker
    (`ThreadState::thinking`, set by `ev_enemy_think` / `ev_enemy_dying`). `preload <enemy id> <category> <shot id>`
    lines: the stand-in hook calls 8248A690 for each new object after the copy is given. `hod.ceiling_push`
    (GF_CEILING_PUSH 823C29C8, stage needed).
  - D: `shot <id> <slot> beside|instead` lines share the enemy table; hub row "DLL shot made (shots)" after 8248DB90
    (size 0x2650, fingerprint 0x0D68523B433C24AD; hubmasks.h regenerated, 60 functions); the copy's s9 (+36) is the
    thunk `shot_think`; per-object map module object -> wrapper (1024 entries); `shot_end` for template
    `legion_body` (update +0x11D40): velocity 0, +0x324 = 4, its update, then only its update.
  - Tests: test_bh_game 449 (`test_bh_game_enemy_cd.inc`), all 14 suites, check_proxy, test_hub, test_hubmasks (60).

## Compiled WASM tier C3 and release packaging (2026-12-01; moved 2026-12-02)

- **Before (2026-12-01, Opus, proxy + release-packaging writer):** the compiled WASM tier is release-ready (no
  release built): `tools/hodproxy/build.cmd` links WAMR's AOT runtime (vendored in `behaviour/wamr/src`),
  `build_exe.py` fills `tools/bin/wamr` (wamrc rebuilt path-free by `build_wamrc.cmd`, hodwasmprep, notices),
  `make_package.py` requires it (+23 MB zipped). Checks `work/behaviour_dev/check_release_proxy.ps1`; doc
  WASM_LOADTIME_COMPILE.md section 12. **Next:** the manifest `compile` key, C4; boot check of the release proxy.
- **Before (2026-12-01, Opus, proxy writer body_override palette_of, later):** WASM C3: in-game B5 met (math 8.47x,
  array 15.63x; wamrc ships next release). `tools/hodlib/aotcache.py` + `start_aot` (modloader.py): each Start preps +
  compiles WASM scripts (hodwasmprep, wamrc) into `tools\modloader\loader_data\aotcache`, sets HOD_WASM_AOT_DIR;
  index reuse, failures remembered, 120 s budget, 30-day prune; `hodmod.Patch` refuses .aot/.o/.exe (.dll under
  files/behaviour/). Doc WASM_LOADTIME_COMPILE.md §11; `test_aotcache.py`. **Next:** release packaging of the tools
  (tools\bin\wamr) + the AOT proxy build, the manifest `compile` key, C4.

## WASM compile key, C4 blocked (2026-12-02; moved 2026-12-02 when G1/P/C4 were built)

- **WASM `compile` key built; C4 blocked (2026-12-02, Opus, proxy writer):** a wasm script's `"compile": "never"`
  -> behaviour.txt `nocompile <id>` -> `bh_loader.h` loads it with `wm_load(..., aot=false)` (wasm3 whatever the
  cache holds, logged "compile never"); `aotcache.start_scripts` skips it. C4 not built: the pure pool (Stage P) and
  G1 don't exist, and gas differs by tier, so pure answers would differ by machine. Order G1 -> P1 -> P2 (tier-aware
  pool) -> C4: WASM_LOADTIME_COMPILE.md section 13. **Owed (game, user's OK):** boot check, then a never + an auto mod.

## G1, Stage P and C4 (2026-12-02; moved 2026-12-03 when stat_curve went live)

- **G1, Stage P and C4 built (2026-12-02, Opus, proxy writer):** pure functions: `behaviour.pure` -> behaviour.txt `pure` lines -> `bh_pure.h` (16-instance pool, injected gas + depth on both tiers, CAS claim, fail-closed drain); `damage_formula` live in `ev_hurt`, other kinds refused "not yet"; the pool on AOT from `hodwasmprep --pure` + aotcache, all-or-nothing fallback. WASM_LOADTIME_COMPILE.md section 14. **Owed:** boot check, then a doubling damage_formula on a hit, a trapping one (no stall, mod off), the AOT pool log line; `tools/bin/wamr/hodwasmprep.exe` rebuilt at the next release (`--pure`).
