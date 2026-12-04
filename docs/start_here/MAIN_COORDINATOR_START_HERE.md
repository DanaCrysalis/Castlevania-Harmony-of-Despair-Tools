# HoD Map Editor: start here (main coordinator)

**2026-12-04 ~14:00 KST, coordinator 13 -> handing off.** Since 0.7.1 (all on main, NOT pushed, next release):
air_jumps fix 3dc5a26 + game cases e331dfd (room change untested: test-level warp mirror didn't warp, unexplored);
Dana's requests: old familiar cards remap a55d286 (game PASS 79a1cf9), select_voice + select-confirm e33c2ff (game PASS),
rom-icon AAME/PC98-RUSTY + item-icon-art x8 262d20d, seat-12 pin dropped d882f40/ee857a3 (user OK), item_slots
characters for sub-weapons 9f30696, Julius host own whip art 38d7478. Replies for Dana were given to the user.
GAME TESTS WAITING FOR THE USER'S OK (overnight OK ended 07:00; ask, never assume): icons (Reserve 4 local_063f26d8),
seat 12 (Reserve 8 local_ea3e8d10), sub-weapon mask (Reserve 10 local_a8b02949), Julius whip (Reserve 7 local_33d5116b);
each has its harness ready. Defender flags HoD Tools.exe as Wacatac.H!ml (false positive, local scan clean): user
submits to Microsoft; user said NO note on the release page; VirusTotal not checked (Chrome not connected).

**2026-12-04 ~06:00 KST, coordinator 13: 0.7.1-SUPERALPHA RELEASED** (GitHub prerelease v0.7.1-SUPERALPHA, snapshot
6c2a19e; release/0.7.1-superalpha f787d68; main 102b83d/b1b8930; 7z sha256 30c1c8a5...8700). Opus max review 69354b2:
3 MAJOR fixed (97f9d50 host check, d252657 patrol caps 1024/4096, 18a74f2 one-way stairs only in opted-in stages), all
game-checked. Discord text in dist/DISCORD_0.7.1-SUPERALPHA.md, NOT posted; not installed. Owed (two players): enemy
sync 285-288, EG-6, statuses online, patrol 277, R9-5, music online, Catacombs 278-283; also 302/303, Character Viewer
G2. Shared git index is stale: never commit from it.

**2026-12-04 ~03:40 KST, coordinator 13 (local_de363c0a): NEXT RELEASE APPROVED.** User (2026-12-04 ~01:00): once
everything is game-tested and fixed as far as possible, run the Opus max review over every change since 0.7.0, fix
MAJOR/CRITICAL, bump, build (no Dana .hodmods), publish via publish/publish_snapshot.py, push + GitHub release (memory
`release-0-7-1-plan`). Drafts: docs/release_drafts/RELEASE_NOTES_NEXT.md + DISCORD_NEXT.md (4edaad1). Done tonight on
main: one-way collision set (df5dcf9, game PASS 2c8540f, enemy walker a799341), enemy-switch groups/mirrors (563c379,
EG-1..5 PASS), boss_rules.txt write fix c4d75de + hub decoder fix 0017435, patrol paths 57f79fc (game PASS), scripted
enemies online 1ec1604, statuses 9ecc64f/f4c3e3f, equipment abilities 8d648e0/359a918, DoS/PoR ROM art b6bc0ef/385c1b9,
Alucard host fix 2358694, suite fixes 0d33eed/4f62288. In flight (reserves renamed): patrol phase 2 + bosses
local_438c6566, Fuma host hit #298 local_8cb4737d, Axe Armor modifiers #299 local_33d5116b, cast_fire #300
local_a8b02949, music zones local_c09625fc, stone seconds local_ea3e8d10, Thief Ring drop read local_063f26d8, chest
open #301 local_3408a64c. Owed online (two players): enemy sync, gates EG-6, statuses, patrol 277. Shared git index is
stale (old staged copies): never commit from it.

**Status 2026-12-02 late (coordinator 10, id in `CLAUDE.local.md`): latest release 0.6.1-SUPERALPHA** (not pushed;
the user cancelled the push/release). Since then on main: **all 12 characters are hosts** (templates da5eaac Julius,
805435d, aeac840, 7a95736, e8a4a06, 55f6688, 8a97444; proxy rows ca9e277 + b81ad8a); **Dana's five mods no longer ship**
(72559a4; changes to them go to Dana as patches/PRs, builders write to `tools/dana_mods`); Dana's requests 4-6 (5ffe649),
7a/7b (75082ee, 7c designed, 2 needs a capture), 8 (ca031e2, script art retried all stage); .hodmod cap 256 (a2994fc);
PC-98 Rusty source, scaling, draw places, animation tables (c7f9860..2179ffc); weapon-index caps only Shanoa's (a5b09cb).
Nathan player report: cause found (Simon's whip row), generic part f9c66cd, Nathan patch B + v10 in notes waiting on the
user's call: left to Dana; patches sent as PR DanaCrysalis/CVHDmods#1 (gh signed in as diabloterrorgf). Music zones
(f52e050: editor layer 9, built-in music-zones mod, hod.music). Player log (91371e2; proxy checks the game's guest code, 21d56b5). Dana 7c (3f80a47: remote copies keep held attacks), 9 (30b0664: cast_fire, Lua sub-weapons).
2026-12-03 (coordinator 10 handing over to 11): guides + changelog PDFs (f71f607, 6bca799; `tools/make_changelog_pdfs.py`);
PR #1 also carries 7c + request 9 notes; WASM `compile` key (5c8511e), G1/pure pool/C4 being committed by wasm-compile-c4;
Enemy Maker finish = card task_cd48bc19 (user asked). Owed too: compile-never vs auto log check.
**2026-12-03 ~00:30 KST, coordinator 11 (local_a372b2e4):** done: WASM G1/pure pool/C4 c84667a, Enemy Maker own-enemy
boss 796c6d3, test fix f9a2956. **User asleep: game tests allowed until they say stop** (one runner: runner22
local_9f63a6e3); running: equip-move-scripts local_1410ea91 (Dana: jump/dive kick/backdash API), wasm-pure-kinds
local_d33fc59b. Reserves (idle, brief by SendMessage + rename): r1 local_8f524c7f, r2 local_94fb0c1f, r3 local_57109f14,
r4 local_c85f117c, r5 local_bb58c486, r6 local_de761f81, r7 local_ef242d47, r8 local_f45921e0, r9 local_976a5ffc,
r10 local_c34f2f71, r11 local_a17900ea, r12 local_a6bd8bea, r13 local_5be0d865, r14 local_e4eaad87, r15 local_dfcdd7ac,
r16 local_205b3069, r17 local_cfbe9ef0, r18 local_15240e10, r19 local_fdcc581f, r20 local_de363c0a. Reserves start on
Opus: set_session_model to Sonnet before briefing Sonnet-grade work (checklists, docs, builds, inventories).
Night of 12-03 so far: dce38b8 equip moves (Dana answer in coordinator notes, not sent), 70a03f0/fa01275/6104b54 pure
kinds (stat_curve, shot_path live; cell_height designed, live later in 6f50e98), 7fb472c+cdb21ca K10 v2, 79c106e+5731f51 examples/script_features,
45de71e runner22 results (no FAILs; 233 boss bar/stage clear unverified). Reserves used: r1 (retired), r2 K10 (done),
r3 K10 proxy, r4 examples (done), r5 Dana PR review, r6 pure kinds 2, r7 runner 23 (only game runner now).
Later: cdb21ca K10 proxy (r3 done), 01075e0 Dana PR #1 rebased to her main (head 10dbbd8, open), f9eec8d can_kick +
air_backdash, f17c690 yoko-dive-kick built-in mod (equip-move-scripts local_1410ea91, done). Working: r6 local_de761f81
(cell_height, hit_filter on census, shot_path test mod), r7 runner 23 local_ef242d47 (queue: 233 retry, EM1-15, YK1-6,
K10-G1..7, census, pure kinds), r8 local_f45921e0 Character Viewer tab in the Mod Loader (user; future Character Maker),
r9 local_976a5ffc hitbox/hurtbox/collision overlay mod with key toggles (user: SHIPS next version). Free reserves:
r11-r20 (r10 became coordinator 12). Deletable: r1, r2, r3, r4, runner22, ai-limit-check, wasm-compile-c4. Queue empty -> one Opus max review since 0.6.1, fix MAJORs.
**2026-12-03 ~03:40 KST, coordinator 12 (local_c34f2f71) hands over to coordinator 13 (r20 local_de363c0a).** Details
of the night: `MAIN_COORDINATOR_HISTORY.md` "Coordinator 12". User asleep-ish (answers over Remote Control now and then);
game tests allowed until they say stop, ONE runner. Done and on main tonight: cell_height 6f50e98, hit_filter 8b452a9,
EM2 fde7c57 + EM7 60e9c8e + EM13 525cd3f (all game PASS), K10-G2 fef5edd (game PASS), Character Viewer 426b963/adfac08,
equipment effects + tint + "Prismatic Plodders" example 1cf56f1, hitbox overlay mod bbdde37 (SHIPS next version), Fuma
trio warning cbe34d7, Fuma trio clones 65315e9 + Fixed Clones (boss/mini-boss) 9969f85, packages 21-99 5acbfe8.
Finding: custom variants of the Fuma trio never activate outside their stage (wait for partners at fixed points); Legend
of Fuma has ONE real boss (Ryukotsuki), the trio are optional mini-bosses (docs/research/MULTI_BOSS.md, r18).
**Working:** RUNNER 25 r19 local_fdcc581f (Sonnet; queue in runner24_HANDOVER.md: H1, C1, 7d, FT1-3/6, 238, K10 G5/G6,
TINT-1..5, hitbox overlay, CV-G1..3, EM 237/163/236, YK2 close-up/YK3-6); r11 local_a17900ea fixing FAIL H2 (hit_filter
nosub: census shows class (6,3) is the whip hit, not the sub-weapon); r18 local_15240e10 (Opus, user asked) false boss
tags + multiple real final bosses: proxy kind boss_rules + editor checkboxes, replaces r16's fuma_hold (FT5 waits on
it); r16 local_205b3069 waits for FT results / boss_rules. Idle and finished (reply to their testers only): r3 K10,
r8 Character Viewer (waits on the user: add Dana's upstream Nathan v8 from work/dana_nathan_upstream/?), r9 overlay,
r12 equipment, r13 moves, r17 packages. Free reserves: none (r20 = coordinator 13). Deletable: r1, r2, r4, r6, runner22,
runner 23, runner 24, ai-limit-check, wasm-compile-c4, equip-move-scripts, wasm-pure-kinds. Open: shield-guard census
tuple; EM11 (2nd local player); EM5 (triple-jump mod). Queue empty -> one Opus max review since 0.6.1 (main 9c7d782),
fix MAJORs. No release, push or deletions.
**Coordinator 13 (r20 local_de363c0a) from ~03:45 KST.** H2 fixed cd58e4e (classes 4/6 swapped in names only; proxy
proxy_8b452a9 still valid); r11 owes game reruns via runner 25: H2 (nosub md5 36043b17), H1, C1, 7d; results go to r11.
Boss rules 5cf44c8 (r18: Target tag / Must be beaten / More boss rooms, proxy kind boss_rules; round-3 fixes unreviewed
after the cap); game checks MB-0..7 queued with runner 25; r16 drops fuma_hold, sends FT5. Release: rebuild the
collision-shapes .hodmod.
Fuma trio (r16): 74d66a9 boss form on boss rules, ecc7e51 partner-search freeze (FT1.1 FAIL) + duplicate mini-boss
entries fixed; runner 25 reruns FT1.1, FT2/3, FT6 kills, FT5. r16 also asked to add a ReadScope to apply_gravity (same
slow readable() pattern): done 902c22d, game check GC1 queued with runner 25.
User 2026-12-03: Dana's upstream Nathan v8 stays OUT of the Mod Loader (r8 told).
User: convert own mods to WASM where AOT helps -> r13 local_5be0d865 (not Dana's mods; checks via runner 25).
Secret bosses 8f1ae84 (r18, user asked; last fix after the review cap); MB-8 queued with runner 25.
r13: no user mod worth converting (overlay ~200 us/frame, revisit); user told r13 "All calls should be available in both
lua and wasm" -> Lua/WASM API parity in 3 stages (debug view+set/grounded/ceiling_push; charhost calls+events; enemy/shot
calls+think events).
Level Editor Guide + PDF: Fuma trio Fixed Clones section fd0c02d (r16, user asked).
**User ~04:00 KST: RELEASE + PUSH APPROVED** once every task is done and the Opus max review (since 0.6.1, main
9c7d782) and its MAJOR fixes are complete: build **0.7.0** (user; -SUPERALPHA suffix as before) (RELEASES_START_HERE recipe), push its snapshot to
the USER's GitHub (diabloterrorgf/Castlevania-Harmony-of-Despair-Tools, publish_snapshot.py) and make the GitHub
release. Never Dana's repo. Memory: github-publish.
**~07:30 KST: queue nearly empty.** OPUS MAX REVIEW running: r1 local_8f524c7f (max effort) -> findings file
opus_max_review_0.7.0.md in the coordinator notes folder; coordinator routes MAJOR fixes, then 0.7.0 build + push.
MB-4 PASS (runner 26): boss rules fully game-checked. Runner 26 queue empty (idle).
**Opus max review DONE (r1): 5 MAJOR, 0 CRITICAL** (opus_max_review_0.7.0.md). Fixing: #1 solo/co-op-only must-beat
never clears + #3 l-boss-more listener -> r18; #2 wasm examples lack builds + package check, #5 publish_snapshot
excludes Dana's code (decided: exclude by prefix) -> r12; #4 resizeLevel skips music zones -> r9. Then 0.7.0 build+push.
#2 + #5 DONE 0b77494 (r12). #4 DONE 9578563 (r9). #1 + #3 DONE a3c5068 (r18: solo/co-op-only must-beat refused at build). ALL 5 FIXED.
**RELEASE 0.7.0-SUPERALPHA PUBLISHED (r12):** release/0.7.0-superalpha e95f7f8, main c1755c4; 7z 50,085,950 B md5
c8b7ca1f, zip md5 73e9793d; snapshot 04534d8 pushed to diabloterrorgf/Castlevania-Harmony-of-Despair-Tools; GitHub
pre-release v0.7.0-SUPERALPHA (7z+zip). Not installed. Worktree work/release070 still there (junctions inside). User 2026-12-03: Dana's code may stay in GitHub history as an old example, but no release carries her .hodmods: the 0.6.1 release 7z/zip (which had all five by mistake) were replaced with repacks without them (originals in dist/original_0.6.1_assets/). NOTE for the release: work/publish holds a TEST snapshot 1ba53f3 (from 55df854) on top of
origin/main 71c8f7d: drop it (reset work/publish to origin/main) before the real --ref release/0.7.0 --push. The
0.6.1 snapshot already on GitHub contains Dana's folders (shipped with her OK then); 0.7.0 removes them going forward.
Unchecked-in-game release risks: music zones, six newer host templates, boss rules online. Minor shot_path note (r6): a right-moving pathed shot outlives the room
(game cull only left/top?); mods should end it (hod.shot_end / bounded path); mention in the spec when next touched. Blocked on the user/2 PCs: 236 JP + loopback, YK6, net delivery, online.
Runner 25 (a67fe63): Fuma rounds 1+2, H2 rerun/H1/C1, GC1 done; next hit census, MB-0..8, 238, K10 G5/G6, TINT, overlay,
CV-G, EM 237/163/236, YK. TRAP: play_chapter fast start overwrites the copy's dxgi.dll with tools\bin's BF240EF3; copy
the test proxy in after it (runner 25 auditing tonight's PASSes for this). Fix of play_chapter -> r12 local_a6bd8bea (Sonnet).
Fuma round 2 (r16): FT1.1/1.2/2/3/6/5 + GC1 PASS; open: third kill (Decapiclops unhittable after y writes; base point).
Proxy audit (runner 25): behaviour runs VALID; em_boss.py runs INVALID (233, 234, 236 x3, boss1/2/3/normal of runners
22-24 ran BF240EF3) -> requeued; FT5 to rerun with MB (Fuma ran BF240EF3). Fixed 7a4cac4: play_chapter --proxy <file> / --keep-proxy, md5 logged
(default still replaces, for Play; r12 done, idle).
Lua/WASM parity (r13): e0e3618, 71365db, ed4daf1 (debug view, charhost, enemy/shot calls, object/char events to WASM);
483deb0 no mod converted. Boot check out_par3 f821883e queued. r13 doing stage 5 (input, net receive, answered events)
+ an in-game WASM test mod for the owed WASM-call checks.
Fuma trio DONE (r16, idle): all game checks PASS incl. FT5 on boss_rules proxy; 9e550e0 guide note (Decapiclops needs a
reachable room). Unchecked: boss chest appearing, online. Release: make sure test clone rt4jf / zz_test_* levels don't ship.
Runner 25 (6e0ce32, 645022c): par3 boot PASS (f821883e, AOT tier live); MB-0..3,5..8 + FT5 PASS; open MB-4 (no DLC
placement, r18), boss chest not visible in strips, H2r whip FAIL not reproduced (r11). Owed: WASM-call checks (r13 mod).
Pure kinds (r11, cb14d98): H2 nosub PASS, C1 PASS, H1 partly (no enemy shot reached the player). Owed: noshot vs a
real enemy shot, shield-guard census tuple, 7d shot_path (runner 25 queue).
**RUNNER 26 = r17 local_cfbe9ef0 (Sonnet)** takes the queue from runner25_HANDOVER.md (coordinator notes folder);
runner 25 local_fdcc581f hands it the lock, then retires. H2 rerun PASS x2; MB-8c: Puppet Master face close-up still
plays (to r18).
Boss rules game checks DONE (r18 ddcdf36): MB-0..3,5..8,8c + FT5 PASS; empty-slot experiment reverted (Puppet Master
close-up is its own entrance, can't be fully secret). r18 now looks at: no boss chest on clear in the test level (even
unflagged). MB-4 owed (runner 26).
Parity stage 5 b0ffb97 (r13): answered events via answer() import, input, draw_body, net_on; proof mods wasm-parity +
wasm-host queued with runner 26 (out_par5 CFF84713). r13 adding a WASM enemy proof mod; net delivery owed (2 PCs). Done fcac5d3 (zz-wasm-enemy, queued with runner 26;
start via Loader Start/Play for HOD_BEHAVIOUR). r13 finished, idle.
Boss chest: not a bug (gimmick x whole px vs enemy x half px; runner looked at the wrong spot); MB-CH PASS e92d729.
r18 done apart from MB-4 (runner 26).
Runner 26 (e9d1905..73b06eb): EM 233/234/238 PASS, 236+237 PARTIAL, 163 FAIL (walls-off clones fall through floor) ->
r16; WASM parity/host PASS, wasm-enemy PASS to kill, dying INVALID (clone art path missing) + debug view n=0 -> r13.
r16: 163 = designed (walls off + gravity on falls; doc 8f43670, recheck with gravity off queued); 237 harness offset
(recheck queued); 236 only recorder gap. No engine bug.
r13 3db08e6: module-clone "art": "template" (Bat sheets copied from player's DLC 04) fixes wasm-enemy's invisible bat;
rerun queued. Debug view n=0 is by design (500 ms arm; README fix 53f8b9c) = PASS. r13 done; wasm-enemy rerun PASS 5ca555f (parity fully game-checked except net delivery, 2 PCs).
EM rechecks 9be9c0c: 237 PASS; 163 (walls+gravity off) matches the landing-wait warning, nothing to fix. Owed: Glasya
state 4/5 near the player, 236 recording + JP twin. r16 idle.
Hitbox overlay (r9 local_976a5ffc): F9/F1 FAILs fixed 968c9a8 (hod.key counts quick taps; pad toggle = 1 s left-stick
hold); recheck ALL PASS (runner 26). Owed: F2 frame time, shield guard box; hurtboxes now drawn over the fill 890dab0: ALL PASS incl. F2 (no cost) + shield guard box. Overlay DONE (r9 idle).
Character Viewer CV-G1..3 results 0fe3126 (r8). Open: game draws a hurtbox on 365/415 Soma frames with no art box ->
RE of 8244A450 by r3 local_57109f14 (Opus): solved d14da54 (per-character default box entity+0x980, ctrl entry 164,
standing/crouched); viewer draws it 2a60740 (all 12 incl. Richter, r8); runner 26 size check queued.
Yoko dive kick (f17c690; owner equip-move-scripts, retired): YK2-5 PASS 0ac0e91, YK6 needs 2 PCs. Nothing to fix.
CV-G2 partial, G3 skipped (r8). Runner 26 left: hurtbox size check, H1 enemy shot, 7d, MB-4, 236 loopback/JP.
Runner 26 (03a3f00, f8ac28b, cb81b61): H1 noshot PASS, default hurtbox idle/crouch PASS. **7d shot_path "sine" CRASHES
the game (2/2, exe+0x224EE3 / +0x1AE81CD) FIXED fb15572 by r11 (wrapper vs module object offsets); 7d rerun ALL PASS on proxy_e35a94c (421da9eb)**; also hitfilter-noshot.hodmod has an empty builds list.
Runner 26: TINT-1..5 PASS 0bc643b, K10 G5/G6 PASS, overlay b085aef PASS. To r12: prismatic-plodders manifest lacks
"builds" (Loader refuses it); play_chapter.py:536 sets HARMONY_MNK_MODE=true (breaks the no-mnk rule). Fixed 152b436 + 736a6db (builds lists in 9
examples, pack_hodmod default; play_chapter --no-mnk, test launches must pass it). r12 done. Pre-existing: test_cotm_enemies_mod 1 FAIL from an uncommitted
make_hodmods.py version bump (someone else's).
**Game tests need the user's
OK:** boot check of toolsin proxy bf240ef3 (b81ad8a), host checks per `HOD_PROXY_START_HERE.md`, D7-1..5, guest-code boot on game_setup_v060, 7c two-PC online, R9-1..6, Ch6 art, music zones (MUSIC_SWITCH.md),
solid cells, glyphs/nathan v9. History: `MAIN_COORDINATOR_HISTORY.md`.

This is the entry point for any AI that picks up this project. Read the area handover for your task (section 3).

## 1. The project in one paragraph

An editor suite for **Castlevania: Harmony of Despair**, played on PC through **Wrexxial's HarmonyRecomp v0.6.0**
(the only supported runtime; **Dojutsu's build is unsupported since 2026-11-22**: never target or mention it as
supported). One window, **HoD Tools.exe**, has four tabs:
- **Level Editor:** new stages, installed as new DLC chapters;
- **Enemy Maker:** clones of base-game enemies, and enemies made from scratch;
- **Music Packs:** `.hodmusic` files;
- **Mod Loader:** chapters, music packs, `.hodmod` game mods, the official DLC's health, and starting the game.

Native code that runs in the game ships only as the **HoD proxy** (`dxgi.dll`, `tools/hodproxy`) and as clone modules
compiled on the player's PC. The game exe and runtime are never patched. No game files are in the repo: everything
is built from the player's own copy.

## 2. Current state

- **Releases:** 0.6.1-SUPERALPHA (2026-12-02, branch `release/0.6.1-superalpha` 1d70318, worktree `work/release061`;
  main 9c7d782) and 0.6.0-SUPERALPHA (2026-12-01, branch 37e0760; main 1af2bc0). Outputs in `dist/` (zip, 7z,
  `github-release-*`, `RELEASE_NOTES_*`, `DISCORD_*`). Details and the recipe: `RELEASES_START_HERE.md`.
  0.6.0 was built from main (the whole Unreleased list); 0.6.1 is 0.6.0 plus cherry-picks.
- **Nothing pushed.** GitHub gets a cleaned snapshot per release (`publish/publish_snapshot.py`) only when the user
  says to push.
- **License: GNU GPLv3 or later** for code (since 2026-11-29); docs and research data CC BY-SA 4.0 (`LICENSE-docs`);
  releases up to 0.5.5 stay 0BSD. `NOTICE.md`: Dana's (danacrysalis) ported parts are under Dana's MIT License. The
  GitHub release leaves Dana's five ported `.hodmod` files out (`tools/make_github_release.py`).
- **Working tree:** `projects/test_level.json` is a local test level; leave it. `projects/ch1_remake.json`, the
  `zz_test_*` / `feat_test_*` projects and `tilesets/collision_shapes/`, `tilesets/zz_layout_test/` are local test
  files, never committed.
- **Test lock:** `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md`.
- **Shared index:** private-index commits leave git's shared index stale ("MM"/"D " in `git status`); ignore it and
  always build a private index from HEAD.

## 3. Area handovers (read the one for your task)

| File | Area | State |
|---|---|---|
| `RELEASES_START_HERE.md` | how releases are built, 0.5.x fixes, worktrees | releases up to 0.6.1 and the recipe; 0.5.0-0.5.2 investigation log in `releases/` |
| `CVHDMODS_START_HERE.md` | Dana's mods ported into the Mod Loader; the **Lua/WebAssembly behaviour API** spec | spec v0.2-v0.17 settled; v0.18-v0.20 pending v0.21 (majors listed at the spec's end), in `docs/research/behaviour_api/` |
| `HOD_PROXY_START_HERE.md` | `dxgi.dll`: redirects, feature hub, Nathan/glyph/rod/familiar features, behaviour engine | engine, WASM AOT tier, character host; release proxy boot check owed (its status block) |
| `EDITOR_MUSIC_AND_PLAY_START_HERE.md` | the save's per-chapter music key, Mod Loader "to update", Play's start setup, the "plain mod" rule | done; 4 game tests owed |
| `LEVEL_EDITOR_START_HERE.md` | the editor itself, Extended collision, Hard strength | done; accepted limits listed |
| `ENEMY_MAKER_START_HERE.md` | clones, from-scratch enemies, the clone kit | M5 (own projectiles, sounds, bosses) open |
| `MUSIC_PACKS_START_HERE.md` | the Music tab, .hodmusic, XACT/xma2encode, ffmpeg | edits after import not heard in game; xma2encode untested |
| `SOUND_MEMORY_START_HERE.md` | the Bigger sound memory mod | release-build test pending |
| `CHARLOTTE_MODS_START_HERE.md` | triple jump and jump kick mods | the two mods together never tried |
| `MODLOADER_DLC_START_HERE.md` | DLC codes DLC-0..10, names over 42 chars, the content-folder box | upstream Wrexxial issue drafted; dropped by the user 2026-11-30 (not filed) |
| `DANA_REQUESTS_START_HERE.md` | Dana's notes after 0.6.0: bug A and item B done (0.6.1), open requests 1-7 | answers not sent yet |
| `TIME_LIMIT_START_HERE.md` | the Custom time limit mod | see its file |

The guides for mod makers ship in the package's `docs\` folder: `docs/HODMOD_REFERENCE_FOR_AI.md` (every field, rule
and error of a `.hodmod`) and `docs/MARKUP_AND_BUILD.md`. Dana's hand-back is `docs/research/DANA_HANDBACK.md`
(section 3: what we fixed in each of Dana's mods). Other research notes are in `docs/research/`.

## 4. Open tasks, in rough priority order

1. **Dana's requests** (`DANA_REQUESTS_START_HERE.md`): all built except 2 (Defensive Gear card slot: needs a game
   capture, D7-5), 3 (Nathan's per-frame whip boxes: Dana's mod, left to her) and 7's Charm crash (waiting for Dana's
   log). Fixes for her mods go to PR DanaCrysalis/CVHDmods#1; `answers_for_dana.md` not sent yet.
2. **Game tests owed** (each needs the user's OK and the test lock): the 0.6.x release proxy's boot check first (every
   proxy build gets one); then the lists in local_b0e9c068's runner19 handover and local_876cf27e's
   `release_game_check_2026-12-01.md`; built-in mod updates with Dana's v8 files; scripted CotM v4.
3. **WASM step C4** and the manifest `compile` key: session wasm-compile-c4 started 2026-12-02.
4. **CotM enemies to the Enemy Maker** (later; they ship scripted and untested in game).
5. **Online:** a real two-PC test over Steam with the user and a friend (`MODLOADER_DLC_START_HERE.md` section 8).
6. **Known bugs listed for players:** Nathan's Tackle stops dashing after an MP refusal; Nathan's shots near slopes and
   walls; the proxy's collision lock isn't proven deadlock-free (`docs/research/proxy_notes/KNOWN_BUGS.md`).
7. **Catacombs stage:** not recreated (user's choice); the deliverable is the mod enemies and items in the editor.

## 5. Standing rules (from the user; Claude Code also keeps these in its project memory)

- **No pushing.** Commit locally only, and only when the task calls for it or the user asks.
- **Dana's mods are no longer shipped (user, 2026-12-02):** nathan, cotm-enemies, glyphs, shield-rod, familiars. A
  change they need goes as a PR to `github.com/DanaCrysalis/CVHDmods`; generic engine/loader features stay ours.
- **Shared checkout, partial commits:** use a private index (`GIT_INDEX_FILE=<temp>`, `git read-tree HEAD`, stage only
  your files or hunks, a plain `git commit`, then `git restore --staged -- <paths>`). Never `git commit -- paths`,
  never amend or reset the shared index.
- **Line endings:** CHANGELOG.md is CRLF; everything else is LF. Keep each file's endings.
- **Changelog:** every change goes under `## Unreleased` in CHANGELOG.md, which ships as CHANGELOG.txt. Dana's mods
  are credited **first** in every entry: "By Dana (danacrysalis), ported with permission: ..."; for the triple
  jump, "Idea: Dana (danacrysalis)".
- **Local tool servers without asking (user, 2026-11-30):** start the Level Editor, Enemy Maker, Music and Mod Loader
  servers (and headless browser checks) for offline tests without asking the user; stop them by your own PID right
  after. Start them from the shell (`run_in_background`) and check with HTTP requests or headless Edge, never with
  the Browser pane (`preview_start`, `mcp__Claude_Browser__*`): those prompt the user. Put this rule in every brief.
- **Game launches only with the user's OK in chat.** Use the shared test lock (take it **before** writing into a game
  copy), test only on game **copies** under `recomps/wrexxial/` (never `game_fresh_v060`, the user's own install),
  close the game and any servers you started right after, and kill only your own PIDs (never by image name).
- **No exe/runtime changes.** Native code goes in the proxy or in clone modules only. Proxy rule: no `thread_local`
  (it crashed the game at boot). Every proxy build gets an in-game boot check.
- **Base-game enemies and AI are never edited or hooked**; reading them, cloning them and normal gameplay interactions
  are fine.
- **No online mod restrictions:** HoD's netcode doesn't need everyone on the same mods.
- **Reviews (since 2026-11-28):**
  - Each code change that ships gets **one high reviewer on Sonnet**, looking at the diff only. Rounds repeat until
    two in a row are clean, with **at most 3 rounds**; then note what's left.
  - The **Opus max reviewer runs only when reviewing to ship an actual build** (release or package). It reviews
    **every change since the last release** (the whole release diff), never after each change.
  - Docs, specs and notes get **one** Sonnet reviewer, one round.
  - Only MAJOR/CRITICAL findings count; wording and rare edge cases are minor.
  - Reviewers get ~5 minutes.
- **Token budget (user, 2026-11-28; the reasons are in `MAIN_COORDINATOR_HISTORY.md`):**
  - helper agents (search, research, inventories) run on Sonnet. The project's `.claude/settings.json` sets
    `CLAUDE_CODE_SUBAGENT_MODEL=sonnet`, so agents without their own model use Sonnet;
  - **deep reasoning needs at least Opus 5.5 at medium effort** (user, 2026-11-28). This covers design decisions, hard
    debugging or analysis, and especially questions you'd ask the user while they're away. Spawn such agents with
    `model: "opus"` and `effort: "medium"` or higher, never Sonnet or Haiku. These always start on Opus medium, so we
    don't spend several Sonnet passes on them:
    1. native and proxy code: `tools/hodproxy`, clone modules, the behaviour engine;
    2. reverse engineering the game: decompiled PowerPC, game functions to call, struct fields and collision bits;
    3. working out why a game test failed (Sonnet may still take the captures and memory reads);
    4. spec and design work: the behaviour API spec, and any plan that other sessions build from;
    5. fixing a MAJOR or CRITICAL review finding (the per-change reviewer stays Sonnet);
    6. escalation: if a Sonnet agent fails or comes back wrong once, the retry goes to Opus medium, never a second
       Sonnet try. Escalate before the first try when the task needs a game fact that isn't written down yet;
    7. logic that depends on how the game treats things, such as which entity counts as source, owner or target,
       timing, or state;
    8. shared helpers used by many parts (for example the clone kit, `make_hodmods.py` and the package builders);
    9. drawing conclusions from crashes, hangs or engine limits, such as a bisect (Sonnet may run the steps);
    10. the build or release review (the Opus max reviewer above).

    Sonnet keeps searches, inventories, file reading, changelog and doc edits, simple UI or Python tool fixes,
    applying an already-decided pattern part by part, following a written test checklist (failures go to Opus),
    build, packaging and install runs, and the per-change reviews (ideas 7-10 from the Playable Creatures session,
    2026-11-28);
  - sub-sessions report only when finished, blocked or needing the user;
  - **sessions start without asking** (user, 2026-11-28): every task the coordinator hands off is started at once as a
    fresh session whose brief points at its area's start-here file. When the coordinator gets long, it updates this
    file, starts a fresh coordinator from it, and tells the user to delete the old one;
  - start a fresh session per task from these start-here files, rather than running one session for days. After an
    idle pause of over an hour, start fresh rather than resuming: the prompt cache has expired, and the whole history
    is re-sent at the higher price;
  - **start-here files stay short:** current status in 3-5 lines at the top, and history goes into a
    `<AREA>_HISTORY.md` file next to it. Every session and agent brief reads these files. When you update an area's
    file, move its finished history out;
  - **never read a whole large file** (notes, logs, generated data, the spec): search for the section, then read only
    those lines. Cut long command output down with tail or grep;
  - **screenshots for tests** at about scale 0.5; zoom only where text has to be read;
  - **the rea MCP server is off for this project** (2026-11-28, in `~/.claude.json`, `disabledMcpServers`), because its
    ~250 tool names were listed on every turn. Turn it back on with `/mcp` (or `claude mcp` in a terminal) only for
    reverse-engineering work. It can't analyse the game's PowerPC code anyway.
- **Releases are rebuilt only when the user asks.** `make_package.py` refuses if any `tools/` source changed since
  `build_exe.py`, and it clears `dist/HoD Editor` first.
- **Don't ask "should I do the next step?":** do the planned next step. Ask only for real decisions, using the
  question UI.
- Write scripts with a file-writing tool, not long shell heredocs (they get cut and backslashes get mangled). Run
  Python as `.venv/Scripts/python.exe -I`.
