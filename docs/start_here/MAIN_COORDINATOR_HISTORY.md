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
