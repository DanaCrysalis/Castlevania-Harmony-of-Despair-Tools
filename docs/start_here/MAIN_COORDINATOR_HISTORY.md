# Main coordinator: history (moved out of MAIN_COORDINATOR_START_HERE.md on 2026-11-28)

Read this only when a task needs the background. The start-here file keeps the current state.

## Coordinator 8 (2026-12-01, 08:05 to evening)

Done: K7 C1-C3 retired + game PASS (old save too); Shield Rod leech v7 2423405; build.cmd engine 6ff374b; frame counts
059d036; G8/G9; C4 prep; hod.equip, AV fix d87acfc, G5-G7, DSS engine gaps f861948; Nathan DSS 2-3 ef9dbfc; WASM C1/B1-B3
7d9b8f2 + C2 c991ed6; user rule no in-place writes (f6a0558 ML, 553be5d proxy; loader_data stays portable); lost-file
fixes 0badc67/5354e3f (no give-original picker); save backups + Play put-back 038476a. User: release not yet; wamrc
ships if in-game B5 >= 2x; merged feature branches deleted.

**Coordinator now (2026-12-01): coordinator 8, local_b0e9c068-7024-4ac9-8554-6566ed8f764f.** Log: coordinator5_queue.md.
Done today: K7 C1-C3 retired + game PASS incl. old save (08b5594 1fffab6 27107d2 0de8377; leech fix 2423405 v7), build.cmd
with engine 6ff374b, frame counts 059d036, G8/G9 host Nathan, C4 prep 3d3edf4, hod.equip cb9cf05, AV fix d87acfc, G5 da0f5dd,
G6 a6b5342 (newest DLL history_proxy md5 1451d27d), WASM C1+B1-B3 7d9b8f2. Reserves used up and replaced (12-01 pm);
from those briefs: proxy writer local_d002e528 + runner 13 local_8e277657 running. Reserves: Opus r16 local_ad90aa05, r17 local_c5037ea0, r18 local_3fb61d14; Sonnet r19 local_c49734c7, r20 local_4344f93b. Release: not yet.

## Coordinator 7 status block (2026-11-30 22:10 to 2026-12-01 08:00, moved by coordinator 8)

**Coordinator now (2026-11-30, ~22:10 KST): coordinator 7, local_44920cc0-4f71-4341-acb7-174a33f95e0b** (coordinators
5 local_876cf27e and 6 local_d0fecc61 were deleted by accident; log continues in coordinator5_queue.md). Running:
runner 5 (local_552005a1: motionend_proxy checks, then its handover queue), host packages (local_d74afab8: weapon art,
Nathan body pages, re-seat, Nathan builder held/whip_spin), proxy writer (local_91d9e751: K2-K4, then Familiars gaps).
Shared notes: side-session-notes\local_876cf27e-....
**~23:30 KST:** game tests stopped by the user ("we will test later"); runner 5 results 770b57d (motionend boot,
h5b, Tackle, double jump on flat PASS; held whip spin FAIL -> Opus diagnosis held_spin_fail_diagnosis.md). Owed to the
next runner: held-spin re-run after its fix, boots checks (speed_boots_checks; Speed Boots + instant Jump Boots
3e54498, aura bfca9b2), host cards 3-5, host files A/B, kinds rows A, M5 5, test13/Soma rest, Shield Rod, bench, CotM
souls/Orb, C3/C7/H1 (list in runner 5's 770b57d section); seat-14 Soma B2 re-run after b9c0906 (per-seat body
names; expect 1.1 s swing, 1.13 s stand loop); kinds_proxy checks (4c6cd2c, hodproxy_kinds_checks) and heldfix_a1_proxy (3122ede, md5 a74be2fa, replaces kinds_proxy:
held-spin re-run + GC1 Catacombs shots, hodproxy_heldfix_a1_checks_2026-12-01), now inside g1_g2_g9_proxy (ec06885,
md5 2116120f: body_sprite, draw depth/lists, global tick; hodproxy_g1_g2_g9_checks_2026-12-01), now inside
g3_g5_g11_proxy (ce0c377, md5 6e7e09fd: enemy_boxes, owned, strike target; hodproxy_g3_g5_g11_checks_2026-12-01),
now inside g6_g8_proxy (58dcd25, md5 5bddb7a8: has_status, cure_status, cast_skill, soul_orb, exists; spawn handle fix;
hodproxy_g6_g8_checks_2026-12-01). Also owed: familiars_lua_checks, own-sounds-game-check, speed_boots_checks.
**~07:00 KST 12-01 (overnight done; game tests still allowed, no runner active):** newest DLL vtcopy_proxy md5
aa37e93b (all fixes, A5, 5 host templates, full shot vtables). PASS overnight: held spin, seat-14 Soma, boots B3/B3b/
B5/B7 aura, GC1, GC2 (scripted CotM, no crash, 9 bombs), A5 GC3, Familiars Lua (heal, cure with real poison, soul
steal, Sword Brothers within tolerance), K7 C1 glyphs (Refectio + Arma), K7 C2 Fire Shield, Maria/Charlotte/Shanoa
hosts seats 13+14, added-mod shot pool. Results: game-test-results.md runner 6-10 sections.
**Waiting on the user:** own enemy sounds test (clone kit setup = downloads); K7 deletions of compiled glyphs/shield-rod/
familiars (checks passed; deleting = switching the built-in mods to behaviour packages: tie to the release switches?);
release / wamrc / old worktrees. Open minor: Charlotte C7, other spell shields, shot-pool clean close, Charlotte
effects sprite, frame-count RE for body_override frames.
Idle reserves (brief by SendMessage, rename): r1 local_78253806 (proxy writer context), r2 local_1e875d51, r3
local_64bdb614, r5 local_3d22a024 (Opus); r8 local_4b4794e3, r10 local_a65135aa (Sonnet). Long, don't reuse: r4, r6,
r7, r9.
For the user: the proxy writer overwrote tools\bin\hodproxy\dxgi.dll with a build of current source (rebuilt at release).
**Running (12-01, later):** proxy writer local_75ff0f98 (rest of A2, A5, K7, K8), ROM recipes part 2 local_ddf2fe35
(rom-sound, A4/A7/A8), Mod Loader generic part 2 local_f481d2f2 (Shield Rod, A5/A6 fields, A1, A9). Card: Familiars
Lua part 2. Done today: 3122ede ec06885 ce0c377 df59267 58dcd25 (proxy), f4e24d7 (v0.30), f6d5b54 (start path),
cc337ef 71ce5a1 (ML generic), 6991a83 (rom-sprite), d801233 (Familiars Lua 1), 028dfdb (own sounds), 0a27d4e (HoD Mods
external), e7881e2 (fixes). Owed by the user: release, wamrc, old worktree/branch cleanup, reopening game tests. Queued mod side (no session): cotmkit/enemyproxy check "hodshotmodules 2" before K8.
Since: HoD Mods tab (8b97559, fe27e4b, 4e89525), proxy audit 0bb15c5 (next proxy writer = card, audit order).
**Shared index:** private-index commits leave `.git/index` stale (files show as staged deletions); the coordinator
runs `git read-tree HEAD` after each batch of commits. Never `git commit` from the shared index.

## The 0.5 line

- 0.5.0: Dana's CVHDmods ports, the music-reinstall fix, Play's game-mod start, simple mods everywhere, and the
  release proxy with redirects and the feature hub.
- 0.5.1: the module sources the package was missing, and the proxy's masked fingerprints.
- 0.5.2: chest chances divided by 10, the Sword Card arrows, the familiar card icon.
- 0.5.3: XMA music import in the editor, and a re-exported level replaces its older export.
- 0.5.4: Cerberus plays the level's boss music.
- 0.5.5: clone building maps 8.3 folder names, which fixed a player's privacy leak in a clone module.
- Details are in `RELEASES_START_HERE.md` and CHANGELOG.md.

## Closed tasks

- **Mod enemy's old art in installed levels** (found 2026-11-25): fixed in d352b51 (in 0.5.5). Installed levels pick
  up a mod enemy's changed art without a reinstall.
- **Housekeeping, done 2026-11-28 (user's choice):**
  - the worktrees `release051`, `release053`, `release055`, `fix052` and `fixleak` were removed (their branches stay);
  - the test game copies (`game_nathandss`, `game_nathanspike`, `game_nathanmod`, `game_catacombs`, `game_itemtest`,
    `game_release`) were deleted. A new game test makes a fresh copy of `recomps/wrexxial/game`;
  - the old builds in `dist/` (0.3.1 to 0.5.2) and old test folders in `work/` were deleted; 0.5.5 was kept.
  - Worktrees hold junctions: delete each junction with `[System.IO.Directory]::Delete` before `git worktree remove`.

## How the earlier sessions were organised (all deleted)

The main session coordinated sub-sessions per area: CVHDmods plan, HoD proxy owner, the 0.5.0 release fix, and the
editor music bug. Earlier there were also Level Editor, Enemy Maker, Music Packs, Sound memory, Charlotte mods and
Mod Loader DLC sessions. Each wrote its `<AREA>_START_HERE.md` before stopping. A new AI doesn't need to recreate that
structure: pick the area, read its handover, work in a fresh session.

## Why the token rules exist (2026-11-28)

The token tally showed long-lived main threads re-reading 420k-525k tokens of context on every call, about half of all
use. Uncapped Opus review rounds came to about 280M tokens. The main session also spent a full turn on every one-line
relay of a child's progress note. The extra rules from the BG3 / Playable Creatures project (same day) target the same
costs: start-here files every session reads, whole-file reads, full-size screenshots, unused MCP tool lists, and
resuming after the prompt cache has expired.

## Coordinator start-here before the 2026-12-02 refresh (moved by coordinator 9)

### Status blocks

**Coordinator now (2026-12-01 evening): coordinator 9, local_28304885-065c-4688-a7fe-cfb75c2d0232** (started by coordinator 8 local_b0e9c068, which the user retires).
**0.6.0-SUPERALPHA built 2026-12-01** (branch release/0.6.0-superalpha = 37e0760; dist/ zip + 7z f89a7015, notes, Discord, GitHub folder).
Not pushed, not installed; final game check skipped by the user. Running: none. Game tests stopped (quick checks only with the user's OK).
Owed tests: local_b0e9c068/runner19 handover + local_876cf27e/release_game_check_2026-12-01.md. Next: C4, CotM to Enemy Maker (later). Log: coordinator5_queue.md.


**Status (2026-11-30, ~03:15 KST, coordinator 5, local_876cf27e-ebd5-4c7b-8e8d-b693e9271d95, takes over):** latest release 0.5.5-SUPERALPHA; main carries much
Unreleased work (2b, 2c). Nothing pushed. **Game tests need the user's OK in chat** (one runner, the
lock). Start new jobs as fresh sessions; if a start is refused (event turn, Remote Control, 5-working cap) message a
free reserve the full brief and rename it, or put up a card when the user is at the desktop. Sessions report to the
coordinator by SendMessage themselves (`CLAUDE.local.md`). History: `MAIN_COORDINATOR_HISTORY.md`.

**State at ~22:30 KST (coordinator 5):** user at the desktop; game tests allowed this evening (one runner, the lock).
Coordinator log: `coordinator5_queue.md` in side-session-notes\local_5827b28d-...; check notes and diagnoses in
side-session-notes\local_876cf27e-.... Since 19:30: hub 256 + CotM D2/E (e2c5c23, c15745b, 9db8b15), item events
(72cdaae, v0.27), speed/jump fix (3320c0a: walk + jump PASS in game, double jump not scaled), compiled mods plan +
spec v0.28 with per-room custom collision shapes (e68f834, 2cd01db, 1a85e32, c9c7b9e), Mod Loader kinds (bc23450,
a315903), Level Editor shapes (0858f1b, 9ba8784), host cards (55e7afa), H6 host Nathan gated (7d24b2e, 0b492d8),
Familiars plan (6152e6a), CotM Lua enemies off (04a7f1f), Jump Boots off (7f25535), benchmark (a34d06c),
WASM load-time compile design (ee3e2ab, ccc5ecb). **Running:** runner 5 (local_552005a1), proxy writer
(local_4630bb55: motion-end loop, loop flag + held attack, double jump, kinds K2-K4, Familiars gaps), host package
files (local_d74afab8: weapon art, Nathan body pages, seat-14 swing), CotM follow-ups (own_shots_only, s103,
soul/Orb scripts). **Release switches** (flipped on main 2026-12-01, shipped in 0.6.0-SUPERALPHA): JUMP_BOOTS_IN_MOD,
NATHAN_HOST_IN_MOD, KINDS_IN_MOD, cotmkit.SCRIPTED. **Owed by the user:** a release when wanted (Opus max review over
all changes since 0.5.5); the wamrc ship-or-dev-only decision before WASM step C3.

### Old section 2 (current state, 2b, 2c)

- **Latest release: 0.5.5-SUPERALPHA** (2026-11-27).
  - Release branch `release/0.5.5-superalpha` (c97b2f6); on main, 553acb9.
  - Outputs in `dist/`: `HoD-Editor-0.5.5-SUPERALPHA.zip/.7z`, `github-release-0.5.5-SUPERALPHA/` (ready to drag onto
    GitHub's release page: zip without Dana's five ported mods, the two .hodmod guides, `RELEASE_DESCRIPTION.md`,
    `HOW_TO_UPLOAD.md`), `DISCORD_` and `RELEASE_NOTES_0.5.5-SUPERALPHA.md`.
  - Releases since 0.5.4 are built from a branch cut from the **previous release's tree**, not from main. Main
    carries dev-only work under `## Unreleased`, which includes the behaviour engine.
- **License: GNU GPLv3 or later** since 2026-11-29 (user: anyone using our code must open-source their project).
  Docs and research data (`docs/`, `tools/hodlib/ai_originals/`) are CC BY-SA 4.0 (`LICENSE-docs`); the two `.hodmod`
  guides' examples are free to copy. Releases up to 0.5.5 stay 0BSD. Content made with the tools isn't covered. `NOTICE.md`:
  the parts ported from Dana's (danacrysalis) CVHDmods are under Dana's MIT License (added 2026-11-25). The GitHub
  release leaves Dana's five ported `.hodmod` files out (nathan, cotm-enemies, glyphs, shield-rod, familiars); the
  Charlotte triple jump (our code, Dana's idea) stays. `tools/make_github_release.py` does this.
- **Working tree:** `projects/test_level.json` is a local test level; leave it.
- **Test lock:** `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md`.

## 2b. Work since 2026-11-28 (all committed locally, nothing pushed)

- **License:** GPLv3-or-later for code (450e685); docs and research data CC BY-SA 4.0 (afb1ae8); Dana's ports MIT
  (cb03eff). Mod Loader **Credits & License** button with `tools/modloader/static/credits.json` (ec55f4e, e2c3487).
- **GitHub publishing:** `publish/publish_snapshot.py` (6703e87, 3f66ac3: AI license notice files); repo
  `github.com/diabloterrorgf/Castlevania-Harmony-of-Despair-Tools`; push only at the next release, when the user says.
- **New built-in mods:** More object memory (`object-heap`, c2ed335, game-tested), Custom time limit (`time-limit`,
  8d43e52, with a Level Editor setting and Mod Loader checks). Mod Loader warns for Bigger sound memory (b70ab31).
- **Bosses:** Legion copies fixed, DLC mini-boss clones, copies don't count toward the one-DLC-boss rule (367e32c,
  c8804f9, 6e358e8, 39535fd); boss settings for every custom enemy and base-game boss copies (5c73896, 34ae575).
  Findings: `docs/research/BOSS_STAGE_DEPENDENCIES.md`.
- **Enemy Maker AI copies:** every "its own AI" rewritten, engine 3, bytecode format 2, the Imp with its own attacks
  (2150dc1).
- **Online:** research `NETPLAY_WREXXIAL_VS_DOJUTSU.md`, `LOCAL_COOP.md`, `ONLINE_SYNC_AND_DESYNC.md`; Steam tunnel
  (App ID 480, SDK 1.65 downloaded; spec `STEAM_TUNNEL_SPEC.md`, handover `MODLOADER_DLC_START_HERE.md` section 8);
  Mod Loader Online: desync check, setup differences shown as information only, steadier Steam rooms (41284e2,
  da87582, f870fe9). Still owed: a real two-PC test over Steam with the user and a friend. User decisions: steadiness
  through Steam only, never touching Wrexxial's server; automatic resync researched, not built.

## 2c. Night of 2026-11-29/30 (coordinator 3; all committed locally)

- **Done:** boss copies Astarte/Dracula (475af40); custom enemy sounds + attack own for 18 classes (0577b24); Mod
  Loader behaviour groundwork + budget meter (1a41713); mod list import with the player's own files and per-player
  missing / "not fully configured for play" lists in online rooms (421963c); behaviour proofs 2-3 (4002681, 1220962);
  Shield Rod on the behaviour API (3240fcc, ae305f2, ac11f15); item slots (f7740f4, game-tested c1cc43c); Start-wait
  and Skeleton Bomber bomb fixes (30eeda8); hidden warp mirror in "Enhanced Level Editor Features" (fcc9283);
  Survival arenas: game mod (04aafe5), Level Editor Survival layer + Mod Loader arena picker (1ce6955, 7d9e952);
  offline leftovers: Level Editor (2469cc8), Music/Play (6875585), Enemy Maker (76bca78); re-save asks for a new UUID
  + randomness audit (df68550).
- **Designs/research:** mod save data (af23197, 9a59b4d; R1-R7 76f0b9e, open point §9 item 6 for the user); UUID
  identity (a2e7b84; D1-D5 settled); Survival stages (4f066ba); character slots (3f8db06, 163581f, CS-1..CS-4 settled);
  save number-keyed fields (9d9c3a5).
- **UUID build:** A1 0d1faea, P0 9d9c3a5, B1 0c92204, B2 ef3eb97, B3+B4 f5813c0, C1 c7ca43d.
- **Running at hand-over (S0+S1 since done, 674d814):** UUID C2 save remap (local_f89f5ea3, in `modloader.py` Start hook + `saveremap.py`);
  UUID C5 level references (local_25e8e960); character slots S0+S1 (local_46483cc2, commits plan task 10's text
  too); behaviour engine next step (local_844c9283: CotM enemies on the behaviour API, then the proxy minors; the
  only proxy writer).
- **Queue (start each when its dependency is committed):** Mod Loader offline fixes after C2 releases `modloader.py`
  (Cancel for a waiting Start, longer first CotM build wait, content-folder wording, pane headers under 650 px,
  icon-sheet note, `status()` with a placed library, `resrecipes.VERSION`, Music/Play items 4 and 7 in
  `EDITOR_MUSIC_AND_PLAY_START_HERE.md`, Charlotte water-flag clamp in `make_hodmods.py`); C3 mod lists after C2;
  mod save data build after the location rewrite (proxy part after the behaviour session releases the proxy), then
  C4; character slots S8 (Nathan's souls/whip on item slots + the triple jump's online text) after S2 (both edit
  `make_hodmods.py`); S6 after C2; S7 last. S5 + CotM parts B, F: a fresh proxy session (card; the behaviour session finished 842946a, 5b67e61 and is gone).
- **Reserves** (idle, for when the user is away and a start is refused; message the full brief, then rename):
  reserve-2 local_7a532fa4, reserve-3 local_9a0114b8, reserve-4 local_aa54afd4, reserve-5 local_9b386e7c.
- **Settled 2026-11-30:** mod save §9 item 6: stores go next to the game save (content root), see §9 item 1; the
  Wrexxial long-names issue is dropped (not filed); the old worktrees were already removed on 2026-11-28.
- **Coordinator 4** (local_5827b28d) from 2026-11-30 ~01:00 KST. Started: S1 hooks + S2 (local_230a4687), S3
  (local_8e0801b3, Sonnet), S4 (local_adf113df), mod save location rewrite (local_11bf90ba, docs).
- **Night 2026-11-30 01:00-07:00 (user asleep):** decisions without the user go to Opus medium+ and are written in
  the area docs for the morning report; no game tests (BG3 "Playable Creatures" holds the lock from 01:00 and
  messages the coordinator on release). Also started: S8 (local_81a6e23b; `make_hodmods.py` after S2), Mod Loader
  offline fixes (local_92c18bef, Sonnet; `modloader.py` after C2), proxy S5 + CotM B/F (local_73ad8900). S3 done
  499a1fb. Extra reserves were refused (5 working at once); when reserves 2-5 are used, finished sessions take the
  next piece (C3 to the C2 session first). Proxy: S5 9c75e06, CotM B+F ceaec0e; proxy session continues with CotM
  C+D, then the mod save proxy part (brief from the mod save build, local_20c30e60). Queued: CotM part G (Mod Loader
  writes the `behaviour.txt` option lines) after the Mod Loader fixes and C2 release `modloader.py`.
- **By 01:10 KST committed:** C2 7b98a79, C5 31d4e3a, C4 (inside the store build), S2+hooks 5e01d34, S4 a731d3a,
  S5 9c75e06, CotM B+F ceaec0e, Mod Loader fixes bd256f4/fd2ab4e, mod save Loader side 106b1a7/7b0ee60 (stores stay
  off until a proxy build carries `hodstores 1`). Running: S8 (local_81a6e23b, review), proxy CotM C+D then mod save
  proxy part (reserve-2 local_7a532fa4), C3 then CotM part G (reserve-3 local_9a0114b8), S6 after C3 (reserve-4
  local_aa54afd4). Left: S7 after S6 (reserve-5 or a finished session). Sessions done and deletable: S2, S3, S4,
  Mod Loader fixes, mod save design, mod save build, old proxy (local_73ad8900).
- **01:45 KST:** S8 done (7f0b74e, 46c0e63). S10 designed: `docs/research/CHARACTER_HOST_DESIGN.md` (752d3eb; user
  settled CH-1..CH-6: Simon template, Nathan = H6 on the host, S9 dropped); H1 Simon RE running (reserve-10
  local_60fab038); H0 waits for v0.22's merge. Game tests allowed tonight (user, 01:40): one runner, reserve-9
  local_ea5f3362. Also running: S7 + test store (local_9b386e7c), behaviour Loader items (local_3a582bc7), Nathan
  bugs analysis (local_e2ca2a93). Free reserves: 11 local_a4276ab6, 12 local_89295f19, 14 local_e8ccd010.
- **02:30 KST:** Enemy Maker M5 built (82e9a24; its session deleted). Waiting: the runner's M5 attack-box result
  (to the coordinator, notes file `m5_attack_box_results.md`; checks 2/4 failing = box flag bits wrong, fallback in
  FROM_SCRATCH_ENEMY_DESIGN "M5"); after the proxy commits the `dll/shot/dllshot<5>` modules.txt rule, start a
  fresh Enemy Maker session for M5's shot game checks (same M5 section + ENEMY_MAKER §5). Character host: H2
  1d7007a; H3 (local_508a8e90) and H4 (local_16850e84) running; H5 queued in the proxy session (local_e6efd4ab).
- **Branches:** old `release/0.4.1`, `0.5.1`, `0.5.3` and `fix/*` deleted, kept as `archive/*` tags (user OK,
  2026-11-30). The `feature/*` and `preview/all-features` branches remain.
- **Shared index:** private-index commits leave git's shared index stale ("MM"/"D " in `git status`); ignore it and
  always build a private index from HEAD.

### Old section 4 (open tasks)

1. **Behaviour engine (proxy):** the 3 MAJORs are fixed (484e7ec), spec v0.21 is settled with icon-sheet merging
   (ad93e0a), and step 2 (mod loading, `hod.*` API, events, deferred calls, snapshots, budgets) is committed up to
   235f107 / 905f827. Next steps are in `HOD_PROXY_START_HERE.md` (status block and section 8). The Mod Loader side
   is task 5.
2. **Game tests owed** (each needs the user's OK to launch; section 5):
   - 0.5.2's Sword Card arrows, familiar card icon and chest rates;
   - a Nathan clone build from a packaged install, and on a PC with a long user name (0.5.5);
   - the music-reinstall fix with a save that used the music menu;
   - Play with a level using mod enemies;
   - the triple jump + jump kick together;
   - Music Packs edits after import;
   - Sound memory's release-build test;
   - from 2026-11-29/30: Shield Rod compiled vs Lua; hidden warp boot check + in-game; Survival arena (solo,
     two-arena pick, swap back to co-op Chapter 1, online, under 6 starts); glyphs at their numbers after C1;
     Skeleton Bomber bomb and Start-wait; Ectoplasm rows 7/8 look; mod save R1-R7's five checks (§8b.9);
     character slots G1-G5; behaviour proofs' open checks (Lua plume quads, stage-end budget lines, body override).
3. **Known bugs listed for players** (CHANGELOG, Known bugs):
   - Nathan's Tackle stops dashing after an MP refusal (probably in Dana's original too);
   - Nathan's shots near slopes and walls;
   - (fixed in 30eeda8, game checks owed: the Skeleton Bomber's thrown bomb 8 px low; Start waiting for a build
     dropped if HoD Tools closes).

   The proxy's collision lock isn't proven deadlock-free (watch for a hang, not a crash: `docs/research/proxy_notes/KNOWN_BUGS.md`).
4. **Small leftovers:**
   - the triple jump's description still says "Everyone playing online together needs this mod", which contradicts
     the no-online-restriction rule (fix the text in `tools/make_hodmods.py` and rebuild that mod);
   - minor items in each area handover's open list.
5. **Mod Loader side of the behaviour engine** (whenever the Mod Loader or `.hodmod` build work runs next): two
   contract additions from the engine (34c3a8f, 235f107) are written up in
   `docs/research/behaviour_api/LOADER_CONTRACT_2026-11-29.md`. The start build must write `row` lines into
   `behaviour.txt`, and the Mod Loader should show a budget meter parsed from the `budget` lines in `hodproxy.log`.
6. **Mod save data (user, 2026-11-29: add to the plan):** the game's `savedata.dat` is a fixed 15,104 bytes with
   fixed arrays (32 chapters, kill counters, one inventory byte per item id) and no free room, and behaviour mods can
   only read it (`hod.save_slot`). Mods that keep their own progress need a separate per-save, per-mod file kept by
   the Mod Loader or the proxy. Needs a design first (Opus): where it lives, which save slot it follows, size caps,
   the `hod.*` calls (a spec addition after v0.21), what happens online and when a mod is removed.
   **Design done** (`docs/research/behaviour_api/MOD_SAVE_DATA_DESIGN.md`; stores next to the game save at
   `<content root>\hodmods\<uuid32>-SAVES\<xuid>\` since 4db4736, user 2026-11-30). **Mod Loader side built**
   (106b1a7, 7b0ee60; off until a proxy build has `hodstores 1`). Left: the proxy part (brief
   `mod_save_proxy_brief.md` in the coordinator's notes folder, proxy session), C2's `numbers.json` move under
   `store.lock` (given to the S6 session), Debug mode's "Use a test store", game checks §8b.9 1-6.
7. **Housekeeping:** done 2026-11-30 (old branches kept as `archive/*` tags; ~10 GB of old captures and test game copies deleted).
8. **Catacombs stage:** the level was not recreated (user's choice). The deliverable is the mod enemies and items in
   the editor. The stage is REDRUM's, who allows his compiled maps, but the file hasn't been obtained.
9. **UUID identity (user, 2026-11-29):** every thing a creator makes (mods, items of every kind, characters, levels,
   custom and library enemies, music packs, lists) gets a UUID minted by its tool; code keys everything by UUID and
   names are display text only; the tools map UUIDs to the game's numbers per install and remap the save when a
   number moves. **Design done:** `docs/research/UUID_IDENTITY_DESIGN.md` (build plan §13: A1 identity core first,
   then B1-B4, C1 item slots' name keys -> UUIDs, C2 save remap, C3-C5). D1-D4 accepted as recommended (user, 2026-11-29). **All mods
   change to UUIDs** (user, 2026-11-29): old name ids are accepted as legacy in the next release only, then dropped.
   Done: A1 0d1faea, P0 9d9c3a5, B1 0c92204, B2 ef3eb97, B3+B4 f5813c0. Next: C1 (card proposed), then C2 and C5,
   then C3/C4. C5 also takes ITEM_SLOTS_SPEC §10b (the Level Editor places item-slot items, by UUID not name).
   ITEM_SLOTS and MOD_SAVE_DATA changes are listed in §11 for their owners.
10. **Character slots** (from the item-slots session, 2026-11-29): a second new character beside Nathan, per
    `docs/research/ITEM_SLOTS_SPEC.md` §10c: character ids 12-16 handed out by a registry (by UUID), more than one
    player module per start, Nathan's souls and whip onto item slots, martial arts as a kind. Needs Opus (proxy,
    player modules). **Design done:** `docs/research/CHARACTER_SLOTS_DESIGN.md` (seats are 12-15, not 12-16: id 16
    is the base game's hidden Axe Armor; select list holds 16 rows; build plan S0-S8 §8; decisions CS-1..CS-4 §9
    settled by the user 2026-11-30: seats per start, save move yes, Nathan treated like the others (pinned 12 for
    the next release only, then per start: S9), mods never bring a module: a built-in character host runs Lua/WASM
    characters (S10); owed game checks G1-G5).

## Coordinator 9 status block (2026-12-02, moved when coordinator 10 started)

**Status 2026-12-02 (coordinator 9, local_28304885-065c-4688-a7fe-cfb75c2d0232): latest release 0.6.1-SUPERALPHA**
(hotfix on 0.6.0: Shanoa leaf-function lookup, built-in mod updates, modding docs + examples/wasm in the package).
Built, not pushed, not installed; no game check and no Opus max review (user). The 0.6.x release proxy has never
booted in the game. Running: none. Game tests stopped until the user's OK. Next: Dana's open requests
(`DANA_REQUESTS_START_HERE.md`), WASM step C4, CotM to the Enemy Maker later. History: `MAIN_COORDINATOR_HISTORY.md`.

## Coordinator 12 (2026-12-03 ~01:20-03:40 KST), status lines moved from the start-here

**Coordinator 12 = local_c34f2f71-5687-4da0-83f4-cb57c2dd6e8e** (took over ~01:20 KST 12-03; r6/runner 23/r8/r9 told to
report here). `CLAUDE.local.md` names coordinator 12 (coordinator 11 edited it at hand-over).
r6 done (6f50e98 cell_height live, 70b1092 hit_filter design §18; dev proxy md5 ebaa6139 queued with runner 23); r11
local_a17900ea pure kinds 3 DONE: 8b452a9 hit_filter live (all five pure kinds built), 85816ac docs; dev proxy
proxy_8b452a9 md5 1052d479; game checks B1/H1/H2/C1 queued with runner 23 (replies to r11); FAIL H2 (nosub has no effect; census d045cf8: class (6,3) is the whip hit, not the sub-weapon) -> r11; open: shield-guard census
tuple. r8 local_f45921e0 Character Viewer DONE (426b963 + adfac08, Mod Loader /characters; CHARACTER_VIEWER_START_HERE.md;
CV-G1..G3 queued with runner 23; Sonnet re-check of adfac08 running; also packed Dana's upstream Nathan v8 to
work/dana_nathan_upstream/ for the user). r12 local_a6bd8bea = equipment
effects API + Soma rainbow example in examples/ (user asked coordinator 11; not a Mod Loader default). r13 local_5be0d865 = FAIL EM2 fix (TU2 .dllp base-player
fingerprints: air_jumps/can_kick/air_backdash dead for the 6 .dllp characters) + FAIL EM7 (kick scale lasts 1 frame: shared 480 max-fall clamp; rewrite vy each
frame in behaviour_move_after). EM2 FIXED fde7c57 (TU2 fingerprints accepted, log line per vtable; dev proxy
proxy_em2_fde7c57 md5 CA618B9A; recheck queued with runner 23); EM7 next on r13.
ai-limit-check DONE (deletable): user's Church "enemies doing nothing" = layout, not an AI cap (Chimyriad inside a
jump-through ledge; Oxocutioner in the lower boss-door gap). User fix: move Chimyriad to the bottom band, wall off the
floor door gap. AI1 memory read DONE (user OK, 01:45-01:50): CORRECTION, cause is NOT layout: Fuma trio (DLL_FuKyokotsu/FuRyukibi/
FuDokugan) wait forever in setup for partners at the Fuma stage's fixed points. USER FIX: use Enemy Maker clones.
r15 Level Editor warning DONE cbe34d7 (clones not flagged); r16 local_205b3069 (Opus, user asked) completes
the Fuma trio clones (souls, pillars, shots, eye/sweep, partner absorb) and ships ready-made "(Fixed Clone)" entries in the
Level Editor + Enemy Maker library with a use-outside-Fuma note; warnings point to them; boss + mini-boss forms like the 0.6.x boss copies (user). Part 1 DONE 65315e9: clones run their
base AI, new engine step fuma_link finds partners anywhere or fights alone (game checks queued with runner 24);
Part 2 DONE 9969f85: 6 Fixed Clone entries (boss/mini-boss) in Custom enemies, warnings name them,
fuma_hold boss rule; FT1-FT6 queued with runner 24 (FT5 checks the dead slot holder keeps thinking); r17 local_cfbe9ef0 (Opus, user said yes) allows
custom enemies in packages 21-99: DONE 5acbfe8 (old six tried first; 21-99 minus 31; name case-flips limit a
n-letter name to 2^n-1 packages; Compendium shows "never defeated" above 20; game check 238 queued with runner 24). Notes: ai_limit_check_2026-12-03.md.
Runner 23 (5ecf112): EM2 recheck PASS (Soma, Jonathan); K10 G1/G3/G4 PASS, G6/G7 data, G5 not run; FAIL K10-G2 (stand
height follows stock stand-in: ground-class check sub_82454AA8) -> r3 FIXED fef5edd (stand-in = quantised code, empty above first body row, half-empty body rows take the
other half; walk check kept; dev proxy k10_g2fix_proxy md5 BA9165B4; G2 + G4 ledge recheck PASS on fef5edd; G5/G6 not run).
Runner 23 retired (runner23_HANDOVER.md); Runner 24 retired (1e2daa5, runner24_HANDOVER.md); RUNNER 25 = r19 local_fdcc581f (Sonnet; Opus subagent
diagnoses FAILs). r18 local_15240e10 (Opus, user asked): decode Fuma multi-boss, then false boss tags
+ multiple real final bosses (docs/research/MULTI_BOSS.md). Phase 1: Fuma has ONE boss (Ryukotsuki); the trio are
optional mini-bosses. Phase 2 building: proxy kind boss_rules (clear held until every "must be beaten" placement
dies; intro re-run per "tag" placement), editor checkboxes, replaces fuma_hold. Free: r20.
r9 hitbox overlay DONE bbdde37 (built-in Lua mod hitbox-overlay: F8/F5/F9/F1 keys, 8 options incl. fill; generic
hod.key, hod.collision_boxes, hod.cells; dev proxy out\hitbox_overlay_proxy md5 f413ab32; boot + overlay checks queued
with runner 24; not tried in game). SHIPS next version (user).
EM2 game recheck PASS; EM7 FIXED 60e9c8e (kick holds k x entry vy under the 480 cap; dev proxy proxy_em7_60e9c8e md5
C7033266); EM7 game recheck PASS (Simon/Soma/Jonathan 675 held, diagonal, 0.5, 4 no fall-through). Runner 24: EM9/EM10/EM12/YK1 PASS, YK2 partial (lunge not seen), EM11 needs a 2nd local
player; FAIL EM13 air_backdash (mode == 2 misses falling mode 3) -> r13 FIXED 525cd3f (air = mode 2 or 3, not in the kick; dev proxy proxy_em13_525cd3f md5 626EF330 has
EM2+EM7+EM13; EM13 + EM14 game PASS; r13 DONE).
r12 equipment effects DONE 1cf56f1 (USER ANSWER: yes, equipment can do stats/MP/movement/damage rules/on-hit/looks/
sounds via a worn-check script; new hod.body_override tint; example examples/silly_soma_item "Prismatic Plodders", not
an ML default); TINT-1..5 queued with runner 24 (proxy_1cf56f1 md5 41c2859d, replies to r12). EM6 PASS (4 chars), EM5 skipped (needs triple-jump mod). Runner 23 so far: HEAD boots PASS,
233-235 PASS (no HUD boss bar in base HoD), 236 partial, census, stat_curve, EM3/EM4 PASS. Free: r14-r20.
