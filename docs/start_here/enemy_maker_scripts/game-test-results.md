# Game test results 2026-12-01 18:27-18:45 KST: scripted CotM quick check, runner 20

One launch, Catacombs variant (zz_test_catacombs with the enemies moved to x 420 / 900 / 1500, worm at y 1040), Alucard, `cotm-enemies` built `--cotm-scripted` in a fresh kit at HEAD 153ac70 (clean loader_data, only cotm-enemies on; no "soul 116 is given twice" note). DLL drawbody_filter_proxy md5 ea0810ef (checked). **The user played this session and killed the enemies themselves** (the HP drops of the enemies and their deaths are the user's play, not my pad). Logs in the coordinator's notes folder, `runner20\R1.txt`, `R1.proxy.log`, `R1.runtime.log`.

| Check | Result | Evidence |
| --- | --- | --- |
| 1. Boot + Catacombs, three scripted enemies, no crash 3 min | **PASS** | run alive 199 s after the player appeared, game killed by me at the end; 0 FATAL/critical lines in the proxy log and the runtime log; no crash through the enemies' deaths (`first death`, `first dying` logged). |
| 2. Each enemy spawns, moves, attacks | **PASS** (spawn/move), attacks partly | all three registered with think thunks; Worm, Bomber and Cerberus all moved (bomber walked 407 -> 589, Cerberus 750 -> 591/886, worm followed the player at y 1040); `first shot_think` with `pworm-small` and `sbomb-bomb`, `first hurt`/`first hit`/`first remove` logged. Cerberus shots and bomb ending not individually seen. |
| 3. Poison Worm poisons the player | **PASS** (probable) | standing under the worm: HP 300 -> 297 -> 294 -> 291 -> 288, exactly -3 each 1.0 s (48.6-52.8 s) after a refill; the status word at body +0x130 stayed 0 (not the poison flag here). |
| 4. Kills and soul drops | **killed by the user**; soul pickup seen only for the Poison Worm | enemies died (Cerberus HP 300 -> 3, Bomber and Worm gone) while the user played; the 175 s capture shows the "Poison Worm" soul message at the bottom left (picked up). Bomber and Cerberus soul drops/pickups not seen by me (user may confirm). I did not repeat the kills. |
| 5. Equip and use a CotM soul | NOT RUN | time; game closed. |

# Game test results 2026-12-01 17:50-18:30 KST: dss-text, palette (partial), Nathan step 5 redo (PARTIAL), runner 19

Kit `work/r16_kit` (`git archive HEAD tools` at 6070fe8) + copy `game_r16`, DLL `drawbody_filter_proxy` md5 ea0810ef (checked in the copy at every run; no dss.lua workaround), `nathan.hodmod` built `--nathan-host` (fresh cotm-nathan-art run), flat test stage stage31_99, ViGEm pad (own PID), test lock. Evidence + scripts: side-session-notes `local_b0e9c068-...unner19\`. Host Nathan loads on HEAD now (draw_body filter fix works).

| Check | Result | Evidence |
| --- | --- | --- |
| dss-text (offline, loader output) | **PASS (1-4)** | `dss-text.json` = `{"pair_text_first": 4228775956}`; `nathan-dss.txt` `pair_text_first 4228775956`; N = 0xFC0E0014 = (63 x 4 << 24) | 0x0E0014 and Nathan's package is HoDGameMod_63; `behaviour.txt` lists `dss-text`. Check 5 (pause-menu text) waits for step 7. |
| Palette 1 boot + old draws | **PASS** | Host Nathan boots, plays batch D (Pluto + Golem / Salamander / Serpent / Black Dog) without a crash. |
| Palette 5/7 Skeleton colours | **FAIL (known)** | Host Skeleton keeps Nathan's costume colours, compiled is white/grey (cmp_d18_plu_bd.png, zoom_d18_plu_bd.png); log "body_override ... palette_of resource is not loaded yet" 8 lines in the host run, 0 in compiled = p_wpf0 never loads for host Nathan (fix pending). |
| Palette 2 / 3 / 4 | **NOT JUDGED** | The Pluto + Golem echo crops are unusable: the host Nathan was being attacked and set on fire and the echo drew offset beside a block (user's reading). Palette 3 (p_wpf0 effect layer) and 4 (stage change) depend on the p_wpf0 fix. |
| Step 5 redo with every enemy cleared (new driver op `clearon axe_am`: HP 0 on all other enemies, rescanned every 0.4 s; target pinned) | **MP + heal PASS, damage NOT MEASURABLE** | MP min identical on both seats (Sal 60, Gol/Thb/Bd/Uni 75/50/75/75; hp.py). Heal: Uranus + Unicorn 200 -> 248 on both seats. Host section HP is clean until the summon ends (then two 7 HP hits, st=28, after ~51 s = outside the check); compiled u1_sal still lost 6 HP three times (st=26, every ~4.5 s: something outside the pen still hits, source not found) so that section is INVALID. Compiled enemy HP reads 5000 throughout although crops show damage numbers (19/22/23) on both seats (cmp_s5v.png): the E HP read does not work for the compiled seat (wrong object), so host/compiled damage ratios cannot be compared this way. |
| Not run | | palette 3/4, Nathan steps 6-8, runner-16 leftovers, weapon_clip, G6.2/Japanese/re-seat, migration 5.3, second AOT mod, C3, item 12. |


# Game test results 2026-12-01 17:37-18:20 KST: gaps2 mastery + character filter, palette (Skeleton), Nathan step 5 (PARTIAL), runner 18

Kit `work16_kit` (`git archive HEAD tools` at d0ca764) + game copy `game_r16`, DLL `body_palette_proxy` md5 60a0a1f7 (checked in the copy at every run), `nathan.hodmod` built `--nathan-host` (fresh cotm-nathan-art run), flat test stage as stage31_99, ViGEm pad, test lock. **Blocker found: host Nathan does not load on HEAD + this DLL** (dss.lua:1711 `hod.on("draw_body", ..., BY_CHARACTER)`: "filter key 'character' is not one this event reads"; bh_api.h filter_key_ok has no EV_DRAW_BODY). Kit-only workaround (BY_CHARACTER removed there, never committed). Evidence + scripts + RESULTS.md: side-session-notes `local_b0e9c068-...unner18\`.

| Check | Result | Evidence |
| --- | --- | --- |
| gaps2 F1 character filter | **PASS** | `attack` and `mastery` handlers with `{filter = {character = "nathan"}}` inside the nathan mod fire for host Nathan; a filter `simon` (not a host character of the mod) is refused at load, as is any character filter in a mod with no host characters. |
| gaps2 M1 mastery event | **PASS (event); 10x rate not read** | Sub-weapon throws (B, Pluto + Salamander): log `mastery kind 2 index 5 points 1` once per throw (3/3). The status page is not reachable in a stage, so the x10 rate was not read. |
| Palette 5 + 7 (Pluto + Black Dog Skeleton) | **FAIL** | Host Skeleton draws pink (costume colours), compiled white/grey (cmp_d18_plu_bd.png). Log: "body_override frame N drawn as the game's: its palette_of resource is not loaded yet" doubling to 128+ in one run (p_wpf0 never loads with host Nathan here); compiled run: 0 lines. |
| Step 5 Uranus RB, 5 pairs, MP | **PASS** | MP minima identical on both seats (Sal 60, Gol 75, Thb 50, Bd 75, Uni 75); Uranus + Unicorn heal HP 200 -> 248 on both. |
| Step 5 damage rows | **INVALID, not measured** | Host HP dropped in 3 sections (an enemy touched him), compiled enemy HP not readable with penr. Redo with a pinned enemy and crops. |
| Not run | | Palette 1-4, dss-text, Nathan steps 6-8, runner 16 leftovers, weapon_clip reach, G6.2 / Japanese / re-seat 14, migration 5.3, second AOT mod, C3, item 12. |

# Game test results 2026-12-01 17:04-17:50 KST: in-game B5 timing, DSS gaps 2 (partial), runner 17

Game copy `game_bhproof` (runner 15's), DLL `dss_palette_aot_proxy` md5 b781ad78 (8bffaa9; matches its check note), test lock, own ViGEm pad (stopped by PID), no kit, no `crash_*.txt`. Evidence (logs, timeline txt, proxy logs, scripts b5run.py / g2run.py / mkmods.py) in side-session-notes `local_b0e9c068-...\runner17\`.

| Check | Result | Evidence |
| --- | --- | --- |
| **B5 in game** (`stage_bench.py --go --set reps=4 --set window_frames=600 --timing 30`; wasm3 vs AOT with `HOD_WASM_AOT_DIR` = c2_aot_dir, log "compiled tier (key 2509e77c3ab0eb77)") | **PASS: ship rule MET** | timing_report: median us/frame wasm3 -> aot: math 323.83 -> 40.09, array 135.55 -> 10.88, calls 527.56 -> 594.81, div 17.45 -> 3.71, all 899.38 -> 625.69, idle 6.22 -> 2.60. Speed-up (cycles/frame net of idle): **math 8.47x (met), array 15.63x (met)**, calls 0.88x, div 10.14x, all 1.43x. 19 lines per window, 4.00 calls/frame both, no WARNING, checksums equal (math 348478387, array 3447874, calls 1565000). Files `b5_report.txt`, `b5_wasm3.log`, `b5_aot.log`. "Off is free" run (no `--timing`) and the bench-lua column: NOT run. |
| Gaps2 1 boot | **PASS** | hub row list has `mastery award 8245D008`, "30 hooks ... self-check passed" in every run, no refusal, no crash file. |
| Gaps2 5 speed limits (Simon, 2.5 s walk right, penned level = chapter 1 start) | **PASS** | no modifier 206 px; `at_least = 200` 397 px (1.93x); `at_most = 50` 110 px (0.53x). Needs a `hod.players()` loop for the local player in a `frame` handler (the global `frame` gets p = nil; `hod.local_player` does not exist). |
| Gaps2 3 attack `scale`, whip (Simon, chapter 1 enemies) | **PASS** | whip hit on an enemy: baseline 22.8 HP; `scale = 2` 45.6 (exactly 2x); `scale = 0.01` 1.2 (floor to 1, plus 0.2 of other math). Player-damage hits (5, 7) unchanged. |
| Gaps2 4 attack `scale`, other weapons | **PASS (scaled, path not told)** | Soma: baseline 9.9, `scale = 2` 20.9; Alucard: 4.4 -> 9.9 (attack/enemy mix not controlled, so the ratio is not exact). Damage rose ~2x on both: one of the two paths applies; which one is not distinguished. |
| Gaps2 2 mastery (M1) | **NOT RUN** | no sub-weapon/soul/glyph cast could be made: with a plain dev save no `cast` event fired for Simon, Soma or Shanoa on B / RB; needs equipment set through the save/equipment record (ids unknown to this runner). |
| Gaps2 6 character filter (F1, host Nathan) | **NOT RUN** | needs the Nathan kit (kit_setup.py + mlstart.py); not built this session. |

| Step 4 W1 `p.weapon_atk` (Simon, starting weapon) | **PASS** | `p.atk` 19.01, `p.weapon_atk` 15.56 (>0, below atk), steady for 5+ s. Empty slot 0 -> nil: not run. |
| Step 4 D1 `hod.drain_hp(p, 10)` once a second (Simon, idle) | **PASS (HP and floor); popup/hurt not looked at** | returns true; HP falls about 10 a second (150 -> 120 -> 90 -> 60 -> 30 -> 1 at 3.2 s samples) and stops at 1, Simon stays alive 25 s more. The first 2 s lost ~90 more HP than the drain explains (an enemy hit at the chapter start is likely; not separated). No damage number / reaction check by eye. |
| Step 4 C1 `hod.clear_enemy_shots(p, 32, 0, -26)` every update, and radius 200 | **PASS for boot/call (no shooter in the room)** | both return true every update for 25 s in chapter 1, no crash file, no hub warning; whether shots vanish was NOT checked (no shooting enemy was penned in chapter 1). Remote-copy C2 not run. |

Not reached (still owed, brief items 4-11): hod.draw palette, host Nathan dss-text, Nathan DSS steps 5-8, runner 16 leftovers, weapon_clip reach, G6.2 draw / Japanese / seat 14, migration 5.3, second WASM mod on AOT.

# Game test results 2026-12-01 16:15-17:50 KST: Nathan host vs compiled rows 3/5/6/7/15 and step-4 shots (PARTIAL), runner 16

Kit `work\r16_kit` (`git archive HEAD tools` at bed579d, DLL `dss_step4_proxy` 41b755a3, `nathan.hodmod` built with `--nathan-host`, loader_data identity/hodmods/mods + RESOURCES copied) + game copy `game_r16`, Wrexxial dev save (cards 0x6CE/0x6CF/0x6D0/0x6D1/0x6D3/0x6D4/0x6D5/0x6D9 written to 9 copies in savedata.dat), one ViGEm pad, test lock. **Seat naming:** `play_chapter --character N` is the 0-based list position, so the compiled Nathan (seat 12) is `--character 11` and the host Nathan (seat 13) is `--character 12` (`--character 13` = "Seat 14 (host)" is not in the game). Driver: runner 15's drv14.py + new gen4.py/rr.sh/cmp.py (side-session-notes `local_b0e9c068-...\runner16\`, evidence PNGs and logs there too). No crash_*.txt in any run. Kit, copy, pad removed; lock released. Not run (context ran out): items 3-7 of the brief (gaps2, step-4 proxy calls, G6.2/Japanese/re-seat 14, migration 5.3, second WASM mod).

| Check | Result | Evidence |
| --- | --- | --- |
| Row 5 Venus + Salamander, 9 copies each | **PASS (host only read)** | hodproxy.log: "STR total of player 0: game 7.00, with modifiers 8.68" = +24 %. Compiled seat logs nothing; its status page was not opened. |
| Row 7 Venus + Mandragora (LCK) / Griffin (INT) | **PASS for LCK (host), INT not read** | LCK game 4.00, with modifiers 6.00 (x1.5 at 9 copies: bonus doubles at max level). INT is not queried during play (status page only). **Note:** the check table says Serpent/Mandragora = INT/LCK, dss.lua has LCK = Mandragora (attribute index 2) and INT = Griffin (index 6). Compiled seat not read. |
| Row 6 Venus + Manticore heart pickup (candle drops a small heart) | **PASS** | MP 26->36 (host) and 25->35, 38->48 (compiled) = +10 per heart; without the pair +5 (MP 30->35). |
| Row 15 Neptune + Salamander vs Fire Demon (frdm, free, 20 s windows) | **PASS (fire halved), ice not run** | no pair: hits of 12, 12, 12 (every window); Neptune+Salamander: host 5, 5, 12, 5; compiled 12, 12, 5 (Fire Demon has two attacks, only one is fire-element in both seats). No ice enemy used. |
| Row 3 Mercury + Manticore / Griffin, hold swing (spin) | **NOT MEASURABLE** | hold X gives one swing then the whip stays out (state 23 held); no damage to the pinned enemy on either seat at dx -100..120 with Manticore, so the x.63 / x.01 spin scale cannot be read. |
| Step 4 row 1 Apollo + Salamander (cast) | **PASS** | MP -5 on both; 6-frame crops (cmp_a1_apollo_sal.png): bomb arcs, bursts on the floor, same on both seats. |
| Step 4 rows 2, 3 Apollo + Golem / Thunderbird / Unicorn / Black Dog / Serpent | **MP PASS, art differs** | MP -8 / -20 / -20 / -30 / -5 identical on both seats. Serpent crops (cmp_a3_apollo_ser.png): both lob an orb that bursts into 8 shards; host orb is a small pale ball with white shards and a pink ring, compiled a dark blue swirl with blue shards (art difference). |
| Step 4 rows 4, 5, 6 Diana (swing, X pressed 1.5 s after RB) | **MP PASS** | Serpent -45, Mandragora -69, Cockatrice -9, Thunderbird hold -20 (lowest MP in the window, regen included), identical on both seats. Salamander: a separate run with 1.5 s waits gave -8 per swing x3 on both; in the batch run (first section after start) host -13 vs compiled -21, not reproduced (see next row). Shot art not compared. |
| Cast pose timing | **DIFFERENCE (minor)** | X pressed 0.7 s after RB: compiled swings and pays (3 swings -21), host (still in the cast pose) pays for fewer. With 1.5 s after RB both are identical (-8 x3). |
| Step 4 rows 7, 8, 9 Mars + Salamander / Golem / Thunderbird | **MP PASS** | -3 / -1 / -4 on both. Shot/shockwave art not compared. |
| Step 4 row 10 Mars + Griffin, hold attack and release | **DIFFERENCE (look at)** | compiled: held whip (state 23), white charge flash, MP -4; host: state 26 only, no MP cost, no charge flash, and a green snake-like projectile in the crops (cmp_b10_mars_gri.png). Needs the Opus diagnosis if it matters. |
| Step 4 rows 11, 12 Jupiter + Salamander / others | **PASS (Salamander), MP PASS** | two orbiting pink flames on both seats (cmp_c11_jup_sal.png); MP unchanged (0 cost) on both for Serpent / Manticore / Unicorn / Black Dog; orbit counts not counted. |
| Step 4 row 13 Jupiter + Mandragora heal | **PASS** | HP 200 -> 210 in 3.5 s on both seats. |
| Step 4 rows 14, 15 Saturn | **MP PASS** | -1 MP on both (Salamander, Serpent, Griffin); familiar attacks not compared (enemy pinned out of reach). |
| Step 4 rows 16, 18, 19, 20 Pluto | **MP PASS** | Salamander RB (Item Crash): host 100->70 (min 68), compiled 100->68 (min 67); Serpent sub-weapon throw 74 on both; Black Dog survived one run (host died once when a hit landed while the DSS was on, as row 12 expects); Golem no MP. Bone / second-hit visuals not compared. |
| Step 4 rows 17 (axe / cross / holy water on B) | NOT RUN | needs the sub-weapons equipped. |

Method note: the pinned enemy turned out to stand on the player's left while the player faced right, so the enemy-HP column of the logs is NOT a reliable hit measure for shots; MP and the crops are what these rows rest on. Whip reach is a narrow band (hits at dx 95 only with Mercury + Salamander, 2 of 2 taps on compiled).

# Game test results 2026-12-01 15:24-16:20 KST: Nathan host vs compiled (DSS steps 2-3), weapon_clip reach, WASM AOT tier, no in-place writes, save backups / Play put-back (runner 15)

Kit `work\r15_kit` made from `git archive HEAD tools` (HEAD 038476a) + game copy `game_r15` (real copy of `assets` for the write checks), Nathan `--nathan-host` built in the kit, Wrexxial dev save copy, one ViGEm pad, test lock. DLLs: `redirects_long_proxy` 09f50af1 for the Nathan rows and the loader checks' first steps, `c2_aot_proxy` a77549b7 in `game_bhproof` for the AOT checks, `dss_step4_proxy` 41b755a3 for the later loader checks (the new DLLs of coordinator 9 arrived mid-run; the Nathan rows were NOT re-run on them). Evidence (driver logs, bench logs, hash lists) in side-session-notes `local_b0e9c068-...\runner15\`. No crash_*.txt in any run. **Found: HEAD's `tools/modloader/modloader.py` (038476a) has a SyntaxError at `state()` (try without except, ~line 1150); the working tree has the fix (uncommitted), used in the kit.** Kit also needs `loader_data` ROM extraction folders + `identity.json`, else Nathan reads "needs files" / "seat 13 gets two player modules".

| Check | Result | Evidence |
| --- | --- | --- |
| Nathan rows 1, 2, 16, 17 (MP numbers) | **PASS** (same on 12 and 13) | regen 1 per 0.5 s DSS off; Mercury+Salamander swing -2 MP x3; Mercury+Unicorn -5 per swing and +3 HP per swing (1 % of 274 max HP); Uranus+Salamander RB 100 -> 60. |
| Row 4 Venus + Black Dog idle 10 s | **PASS (same), differs from the note** | MP stays 100 on both seats (the drain equals the regen, regen also runs with DSS on); DEF x.5 seen on the host in hodproxy.log ("DEF total ... modifiers 2.75"); compiled has no such log, status page not opened. |
| Rows 8, 9, 11, 12 (contact hits, pinned axe_am, RB on) | **PASS** (same on both) | baseline 3 hits/6 s; Jupiter+Golem 1 hit; Jupiter+Thunderbird hits of 1-2 instead of 6; Pluto+Unicorn no HP loss (MP drains ~3/s); Pluto+Black Dog dies at the 2nd hit (4.0 s / 4.5 s). |
| Rows 10, 13 walk | **PASS** | base 91/92 px/s, Jupiter+Cockatrice 46/47, Pluto+Griffin 191 (host, cut short by a wall at x 635) / 187. |
| Row 14 Pluto+Manticore sub-weapon (B) | **PASS** | cost 15 -> 100 to 85; with the pair: compiled 100 -> 92, host 100 -> 85 then +7 in the same update (net 92). |
| Rows 3, 5, 6, 7, 15 | **NOT RUN** | 3 known engine gap; 5/7 need the status page, 6 a heart pickup, 15 an elemental enemy. |
| Row 18 + weapon_clip visible | **PARTIAL** | Enemies pinned at +60/+90/+120: no whip hit at any distance with the plain Hunter Whip (both seats, 6 swings). Mercury+Salamander (fire clip 2): host hits +90 3 of 6 swings (86 dmg), compiled 0 of 6 (an earlier run: 1 of 3 at +85) = **difference, noted**. Mars sword (clip 32): host 5/6, compiled 6/6 at +90. So `hod.weapon_clip` visibly changes the hit reach; the swing PICTURE was not judged (crops too small, `cmp_clip.png`). |
| G6.2 draw, Japanese, re-seat host to 14 | NOT RUN | |
| WASM C2 boot, tier off | **PASS** | c2_aot_proxy, no AOT_DIR: bench-wasm loads, no AOT lines, no crash. |
| WASM C2 boot, empty AOT dir | **PASS** | "AOT (dev): no .aot for this module (key 2509e77c3ab0eb77); runs on wasm3", `2509e77c3ab0eb77.wasm` appears in the folder, mod works. |
| B5 in game (reps=4, window 600 frames) | **NOT MEASURABLE (60 fps cap)** | Lua, wasm3 and compiled ("AOT (dev): compiled tier (key 2509e77c3ab0eb77)") all show every window = 10.00 s (600 frames at the cap, also the idle gaps 2.00 s): the load is below the frame slack, the limit of raising it is the op budget. Checksums equal in all three runs: math 348478387, array 3447874, calls 1565000, div 106813, all 353491261. The user's >= 2x ship rule cannot be read from the log timestamps at allowed loads; offline numbers stand (math 9.1x, array 18x). No budget/stopped line (game was killed at DONE, `budget peak` is written at stage end: not read). |
| Compiled tier stability | **PASS (partial)** | 400 s idle after the bench finished (compiled): process alive (651 s CPU), 0 crash files. A second WASM mod with its own .aot: NOT RUN. |
| No in-place writes 1.1-1.3 | **PASS** | hash list (2170 files under assets): A (fresh) == B (Nathan on, applied) == C (after a Start from the loader's start_setup + game run); hodproxy.log "redirects: on (36 files: 35 replaced, 1 new, 1 new folders; 0 skipped; hodredirects new-folders)". Card icons screenshot: not taken. |
| 1.4 Level Editor Play, Nathan on | **PASS** | Play (POST /api/play, game_r15): redirects line again, assets hash D == A. |
| 1.5 direct start (no loader env) | **PASS** | no redirects line, assets == A. The stock-art screenshot not taken. |
| 2 Nathan off restores nothing | **PASS** | off + apply: hash == A; `loader_data\hodmod_backups` never created. |
| 3 migration of an old modded file (a, b, c) | NOT RUN | |
| Save backups 6.1 (keep 3, 4 starts via start_save_backup, save changed between) | **PASS** | exactly 3 automatic folders left (`..._start_*`), each with `<XUID>\58410A7A\00000001\dchd_savedata` and `_mod_save_data`; older `_nathan_` folders untouched. (Automatic count includes Play backups, they are pruned in the same pool.) In-process call, not the Start button. |
| 6.2 Play leaves the save as it was | **PASS** | Play, save changed on disk while the game ran (stands in for the game saving), game killed: save md5 back to before in ~5 s, play_pending.json gone, `<time>_play_<id>\_after_play` holds the modified save + mod save data. Only non-save markers differed (fastplay.used, store.lock.info). The game itself earned nothing to save. |
| 6.3 kill mid-Play | **PASS** | editor server killed (PID) while the game ran with a changed save, then the game: play_pending.json stays, save still modified; editor restarted: save back, pending gone, status note "The level editor's last Play ended without putting the save back ... kept in ...\_after_play". |

Not run (queue from coordinator 9): the dss_step4_proxy checks, the dss_gaps2 checks (mastery event, attack scale, modifier at_least/at_most, character filter), `hodproxy_dss_step4_checks`, `nathan_dss_host_vs_compiled_checks_step4.md`. Copy, kit, pad, editor server removed; game_bhproof dxgi.dll put back (aa37e93b); lock released.

# Game test results 2026-12-01 12:06-13:00 KST: DSS G7 martial row, anchor, input.suppress, item_text, menu_footer, weapon_clip, two-pad heal (runner 14)

DLL `work\behaviour_dev\out\dss_engine_proxy\dxgi.dll` md5 ec5f4eea (f861948), checked in the copy. Fresh copy `game_r14` + kit `work\r14_kit` (Nathan + `--nathan-host` built in the kit only), Wrexxial dev save copy (Tackle item 0x8B8 written into savedata.dat), test lock, one ViGEm pad (a second one plugged for the last check only). Probe mods `zzg7`, `zzpl` (Lua; copies in side-session-notes `local_b0e9c068-...\runner14\`), test stage = `flat_en.json` exported as stage31_99. No crash_*.txt in any run. Evidence (screens, logs, sample files) in the same notes folder.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot (G7 / engine DLL) | **PASS** | engine + `features: rows of behaviour ... Martial Arts page (G7) 823ED2E0 ... item description (item_text) 823C90C0 ... menu footer 823E4AB0 ...`, `behaviour: first stage_start`, no crash files. |
| Nathan's own Lua mod on this DLL | **blocked: WIP DSS script (not a proxy FAIL; coordinator 8)** | `nathan: dss:348: hod.on('input'): filter key 'character' is not one this event reads` -> `not loaded: a Lua script failed at load` (also `attack` dss:478 and `hurt` dss:514 after the first is removed); `filter_key_ok` (bh_api.h) accepts `character` only for the player events. history_proxy (r13) had no such line. The kit build picked up r18's uncommitted dss.lua from the working tree; build from HEAD (or after r18 commits). Workaround used: kit-only copy of dss.lua with the filter removed from the input / attack / hurt hooks (never commit). |
| G7.1 Tackle row | **PASS** | Martial Arts page (lobby Main Menu > Martial Arts, Tackle owned): the probe's `hod.menu_text("martial.11", "6{attack}{attack}")` row shows an arrow glyph + two X glyphs, not the compiled `345X` (q3.png, zoom). Compiled Nathan DSS was on too: the probe, later in load order, wins. |
| G7.2 `martial` event | **PASS** | Log "martial menu" once when the page opens (tick 613); still 1 after 5 s idle. How often on a row change: not measured (one row only). |
| G7.3 button remap | **PASS** | Controller Settings: Attack 1 set to RB; reopening the page shows RB RB glyphs (q8.png); Attack 1 set back to X afterwards. |
| G7.5 other pages | **PASS** | Offensive Gear / controller settings / main menu look as before. G7.4 (base art 0): not run. |
| anchor | **PASS** (3 s hold, release) | `hod.anchor(p, nil, nil, 3)` in the air at x 612.47 y 698.19: the same x/y at every 20-tick log from tick 780 to 960 (3 s) while holding a direction; then it fell to 727.5 and walked normally. Early release `anchor(p, nil)` and the remote copy: not run. |
| input.suppress | **PASS** | `hod.input.suppress(p, <A mask 16>, 120)`: jump presses at ticks +29 and +58 did nothing (y 720.5 flat in the log), the press at +153 (after the 120 reads) and one more jumped (y 702.9 / 696.8). The `input` handler still sees the suppressed presses (as the spec says). |
| item_text | **PASS** | `hod.item_text(0x610, 0)`: Axe's description reads "Death Scythe" (was "Throwing weapon that is especially effective ..."); `item_text(0x611, 5)`: Holy Water reads "Axe"; Bible and Cross unchanged (v_all.png). Text ids used as plain table indexes of the item's own text bank; a full category/table id not tried. |
| menu_footer | **PASS** | `hod.menu_footer(0x60F + k, 3 + k, 25 + k)` for k 0-11: Bible LV. 8 MP 30, Axe LV. 4 MP 26, Holy Water LV. 5 MP 27, Cross LV. 6 MP 28 (native "LV. 1 MP 15"). `(item, lv, nil)` (LV only) not run. |
| weapon_clip | **PARTIAL** | On host Nathan (seat 13, kit-only dss.lua workaround): `hod.weapon_clip(p, 5, 0x91)` in `before_update` returns true; `weapon_clip(p, nil, 0x91)` true; clip 900 true and the game kept running, no crash. The visible change of the swing (clip 5 geometry, hits) was NOT confirmed: the 12-frame strips (w_base / w_c5 / w_nat / w_c900.png) were too busy to judge. |
| G5.2 second-player heal (two ViGEm pads) | **NOT POSSIBLE in this build** | Both pads plugged before the game started; the probe saw ONE player only (`0/true`, char 13) and either pad moves it (pad 2 L: x 635 -> 530; pad 1 L: -> 421). One local player per game (merge_controllers, docs/research/LOCAL_COOP.md), so a second local player to heal does not exist; the two-machine case stays a later check. |
| G6.2 draw, Japanese, re-seat to 14, remote copy | NOT RUN | not reached (draw needs the sprite API for the body; the others need more setup). |

# Game test results 2026-12-01 11:17-13:00 KST: G5 ally strikes + G6 body_history, equip after a cleared stage, host Nathan cards 3-5 / G9 pages, voices (runner 13)

DLL `work\behaviour_dev\out\history_proxy\dxgi.dll` md5 1451d27d (a6b5342), checked in the copy at every run. Fresh copy `game_r13` + kit `work\r13_kit` (Nathan `--nathan-host` built in the kit only), Wrexxial dev save copy, one ViGEm pad, the test lock. Probe mods (`zzprobe`, `zzeq`, `zzeq2`, Lua) saved in side-session-notes `local_44920cc0-...\runner13_probes\`. New test level `projects/zz_test_clear.json` (Brauner boss + boss chest, boss room 3: clears the stage). No crash_*.txt files in any run; hodproxy.log had no error lines.

| Check | Result | Evidence |
| --- | --- | --- |
| G5.0 / G6.0 boot | **PASS** | `behaviour: zzprobe loaded`, 1 of 1 mods, no crash files. |
| G5.1 enemies take nothing from an ally strike | **PASS** | `hod.strike{power = -500, team = "ally", ...}` returned a strike; the enemy's HP read 20 before and 20 one second after (also the player's HP). The `hit` event was not instrumented. |
| G5.2 a second player is healed | **NOT RUN** | needs a second local player (second pad on its own slot); the paddaemon plugs one pad. |
| G5.3 refusals | **PASS** | team ally + power 5: "power must be a number from -1e+06 to -1e-06"; team ally + elements: "elements must be hod.elements bits"; team enemy: `team must be "player" or "ally"`; mod stayed loaded (pcall). |
| G5.4 normal strikes unchanged | **PASS** | `hod.strike{power = 50}` over three enemies: HP 20,20,20 -> 12,8,15. |
| G6.1 echo trail | **PASS** | Walking right: n 0 = p.x/p.y every sample; n 8 lags (679.8 vs 691.7, 724.8 vs 737.1, 770.0 vs 782.1: 12 px at walk speed), equal when standing; facing -1 walking left with n 8 on the other side (788.0 vs 775.9); frame close to p.body.frame. |
| G6.2 draw it | NOT RUN | optional. |
| G6.3 new stage | **PASS (first update)** | first update after the stage start: n 47 = n 0 (640.0, 715.5 both). A second stage change in one session was not run. |
| Equip kept after a CLEARED stage | **PASS** | Soma, soul 1675 owned in the save: `hod.equip(p, 8, 1675)` -> true, event, `equip.8` 1675. Brauner killed (strikes 100000 after walking into room 3), boss chest opened with RT (`stage_end` logged), Results > A through the screens to the lobby: savedata.dat (written 11:47:45) holds 1675 in word 8 of Soma (was 1674 before). |
| G9 host Nathan name + biography (seat 13) | **PASS** | Character list "Nathan Graves" twice (12 and 13), host selected shows Nathan's whip portrait; Y page: title "Nathan Graves", "Morris Baldwin's student, a vampire hunter armed with the Hunter Whip." (not Simon). |
| G9 compiled Nathan (12), Simon, others | **PASS** | Seat 12's page is the same Nathan Graves text; Simon's page "Simon Belmont", Shanoa, Charlotte Aulin, Yoko Belnades, Maria Renard, Getsu Fuma unchanged. |
| G9 Japanese, re-seat to 14 | NOT RUN | language not switched; a second host mod is needed for 14. |
| G8-3 cards list and stay after stage start (host 13) | **PASS** (seat 13; re-seat to 14 not run) | at tick 90 `equip.12/13` = 1741/1742 (the start items); `hod.equip` 12 -> 1753, 13 -> 1743 with both events; 3 s later 1753, 1743. |
| G8-4 compiled Nathan equips cards at 12 | **PASS** (host not turned off) | char 12: same words and the same equips; "nobody else lists the cards" not checked. |
| G8-5 Simon / Soma / Alucard equipment unchanged | **PASS** (memory words, not the screens) | words at stage start equal the save's: Soma 56,56,0,753,..,1675; Alucard 98,172,0,747,...,1852,..,8321 (familiar card in 12); Simon 164,0,0,747,...,2161,2163,2161,2162. |
| motion_map pose look | **NOT RUN (feature absent)** | this Nathan build's lua has no motion_map/k7c4 (no such line in hodproxy.log; grep none). Whip swing frames in the first 30 s and after 33 s looked the same (12-frame strips at 0.05 s). |
| Voices (peak meter) | **PASS (probable)** | audio_meter 50 ms, same timeline (3 whips, 3 jumps, Tackle, whip) for host 13 and compiled 12: bursts above the ~0.13 music floor at the same times (16.5, 18.0, 19.7, 26.0, 28.7 s; peaks .18-.24 vs .17-.25). Japanese voices NOT RUN. |
| Old save with compiled Nathan | **PARTIAL** | played as 12 on the save copy (the same save as above): stage plays, cards equip, no crash. Play-time growth after a save not checked. |
| Remote copy (two machines) | NOT RUN | needs two machines. |

# Game test results 2026-12-01 09:31-09:45 KST: wr_image AV fix on equip_av_proxy (runner 12 group 5, only item 1)

DLL `work\behaviour_dev\out\equip_av_proxy\dxgi.dll` md5 df701601 (d87acfc), fresh copy + kit, Nathan v6 `--nathan-host` built in the kit, Nathan mod on, host Nathan (seat 13) in flat_en: whip, Tackle (37/193, MP 100 -> 85), 25 s.

| Check | Result | Evidence |
| --- | --- | --- |
| Host Nathan spawn: no crash files | **PASS** | `logs\crash_*.txt`: 0 files (equip_proxy runs wrote three per spawn). |
| Install read-backs in hodproxy.log | **PARTIAL** | `seat 13: held rules: 2, setState word 85702A40 -> thunk 828CC8FC (read back 828CC8FC, stock 85714690)` is there, plus the first-call and held-rule lines. No command/martial-query or voice-cue read-back line was found (greps for read back, command, martial, voice, cue, VX_ matched nothing else). |

Not run (hand-over `runner12_handover_2026-12-01.md` in side-session-notes `local_44920cc0-...`): equip kept after a cleared stage, G8 cards 3-5, biography/Japanese/re-seat, voices, motion_map look, old-save replay, remote copy. Stopped at a clean point because of context length; runner 13 takes them.

# Game test results 2026-12-01 09:16-09:45 KST: hod.equip (DSS G2) on equip_proxy, G9 status page (runner 12 group 4)

DLL `work\behaviour_dev\out\equip_proxy\dxgi.dll` md5 90cfd1ce (cb9cf05). Fresh copy `game_r12` + kit `work\r12_kit` (working tree at HEAD 5470ab1; Nathan v6 `--nathan-host` built in the kit only), only the Nathan mod on (seat 12 compiled, seat 13 host). Probe code appended to the kit's `behaviour\nathan\nathan.lua` (host Nathan, `character_spawn`, p.character = 13) and a throwaway mod `zzprobe` (`after_update`, for Soma; `character_spawn` only reaches host characters). Cards and souls for the checks were written into the inventory bytes of `savedata.dat` BEFORE launch: the driver's memory writes to the live inventory (`inv`) are NOT counted as owned by the game's equip check (8245A000 refused owned-by-memory cards; the same ids pass once they are in the save). One ViGEm pad. Everything removed afterwards, lock released. Logs: side-session-notes `local_44920cc0-...\runner12g4_*`.

| Check | Result | Evidence |
| --- | --- | --- |
| 0. Boot | **PASS** | `nathan loaded`, `zzprobe loaded`, no new errors (also the group's other runs). |
| 1. Equip a card (host Nathan, cards owned in the save) | **PASS** | `hod.equip(p, 13, 0x6CF)` (Serpent, attribute) -> true; `equip.13` = 1743 one second later (was 1742 Salamander); `equip event slot 13 item 1743` 19 ms after the call; `hod.equip(p, 12, 0x6D9)` (Venus, action) -> `equip.12` 1741 -> 1753 with its event. Not seen: the pause menu page (no equipment page in a round). |
| 2. Refused | **PASS** | An unowned attribute card (0x6D0 = 1744) -> true (queued), slot 13 unchanged, one log line `hod.equip: item 1744 not equipped in slot 13 (the game refused it: not owned, not that slot's kind, or not this character's; 1 time(s) this run)`; a weapon (196) into 13 -> refused the same way (second, logged at power of two). |
| 3. Remove (item 0) | **PASS** | Host Nathan slot 13 -> 0 (an empty slot) with `equip event slot 13 item 0`; Soma `hod.equip(p, 1, 0)`: `equip.1` 56 -> 172 (the default), events `slot 0 item 172` and `slot 1 item 172`, no crash, no refusal. |
| 4. Kept after the stage | **NOT KEPT as observed** | After the host run set slot 12 = Venus (1753) and slot 13 = empty, I left through pause > Exit Game > Yes, title, lobby, Main Menu > Offensive Gear of the host Nathan: RB shows Mercury and the diamond row Salamander (the loadout the save had), i.e. not the changed one. Exit Game is not a save and no stage was cleared, so this is not a clean test of "the setter writes the save model, saved at the next save"; a clear-and-save run is still owed. |
| 5. Remote copy | not run | needs two machines. |
| 6. Skill preload | **PASS** | Soma: `hod.equip(p, 8, 1675)` (a soul owned in the save) -> `equip.8` 1674 -> 1675 with the event; B then casts (state 23 / motion 239) and the MP cost differs from before (100 -> 92 instead of 100 -> 88), so the new soul is in effect; no missing-resource line in the log. A soul id (1557) the character could not use was refused. The effect art was not looked at. |
| G9 status page (host Nathan) | **PASS** | Lobby Main Menu page: "Nathan Graves" with his portrait (ATK 19, STR 7, INT 7); the character list shows "Nathan Graves" twice. Biography page, Japanese and re-seat to 14 not checked. |
| Host Nathan crash files | known case, not a FAIL | Three `crash_*_1..3.txt` per run at the host's spawn (dxgi.dll+0x20E10, writes to 0x85702A40 / 0x85702D18 / 0x85702D38), game running on; r12's diagnosis (first plain store to read-only module pages). Saved in `runner12g4_crash\`. |

Not run: remote copy, a clear-and-save run for check 4, G8 host cards 3-5, G9 biography / Japanese / re-seat, motion_map pose look, voices, an in-game replay of the old save with the compiled Nathan.

# Game test results 2026-12-01 09:01-09:25 KST: leech round 3, host Nathan vs compiled Nathan, K7 C4 calls, shot-pool close (runner 12 group 3)

Fresh copy `game_r12` + kit `work\r12_kit` (tools from the working tree at HEAD aafc562; shield-rod v7 from 2423405, Nathan v6 built in the kit with `--nathan-host` only, never committed), DLL `work\behaviour_dev\out\frames_proxy\dxgi.dll` md5 80994bd2, all built-ins + cotm-enemies + Nathan on (seat 12 compiled, seat 13 host), the k7c4 snippet appended to the installed `behaviour\nathan\nathan.lua` (the script file is nathan.lua, not main.lua). One ViGEm pad, no mnk mode. Driver drv14 (adds `penr` = pinned relative to the player's live x, `regen`, `fcount`). Game, pad, kit, copy removed; lock released. Logs: side-session-notes `local_44920cc0-...\runner12g3_*`.

| Check | Result | Evidence |
| --- | --- | --- |
| Leech round 3 (shield-rod v7) | **PASS** | Needs two setup rules (they were the cause of rounds 1-2's FAIL as seen from the game): the rod/shield must be equipped natively (equipment words written into savedata.dat before launch; memory-written hand words never set the guard hand, so no box is learned), and the pinned enemies must follow the player's x (Alucard is knocked about; a fixed-x pen ends up behind him). Then: `leech: guard box learned (-18,-19)-(5,6) from the player`, `first strike over (589,694)-(612,720)`, `first contact (40 HP taken): +8 HP, +1 MP`; the enemy at -18 loses ~40 HP every ~0.1 s (5000 -> 3260 in 6 s); HP 44 -> 148+ in +8 steps about every 0.1 s (the heal repeats at every strike, not once per 96 frames); the enemies at +18, -45, +45 never lose HP. |
| Host Nathan boot | **PASS** | `nathan loaded (Lua yes, 0 WebAssembly, 4 data)`, `seat 13: held rules: 2, setState word 85702A40 -> thunk 828CC8FC`, no `scripts stopped`, no `seat 13 ... off:`. |
| Step 1 side by side (host idx 12 vs compiled idx 11, same timeline) | **PASS** | Whip 23/187, crouch whip 24/188, held spin 23/191 (host also shows the held-rule lines for 23->191, 24->192), Tackle 37/193 with MP 100 -> 85 once (both), jump / double jump / land states identical (11-18). Voice, DSS, drawing not judged (no ears / captures). |
| K7 C4 calls on the host | **PASS** | `k7c4: regen userdata: ..., motion_map true, playtime 0`; `k7c4: withdrawn, map cleared` 29.9 s later; mp_regen float (ctrl+88 -> +0x2C) 2.00 at 3 s and 31 s... 2.00 twice before the withdraw, 1.00 after. The standing swing's changed pose (anim 28) was not looked at. |
| G9 name | **PASS** (list) | The lobby character list shows "Nathan Graves" twice (compiled and host, the host last), not Simon. The status/biography pages were not opened. |
| Shot-pool clean close (cotm-enemies shot modules registered, stage09_99 as the host Nathan, quit through the game's own menu: pause > Exit Game > Yes, title, Single Player page, B, B > Yes, Exit Game > Yes) | **PASS** (exit); see crash files | Process gone within 1 s of the last Yes, no new entry in %LOCALAPPDATA%\CrashDumps. |
| Soma frame count read | **PASS** | 425 with frames_proxy. |
| Old save with compiled Nathan | **PARTIAL** | Nathan off -> on: Start notes ("progress kept in its mod's save folder"), save backed up, savedata.dat unchanged (md5 same before and after both starts). Not played as 12 in game; play-time growth not checked. |
| **Crash handler files with host Nathan** | **FAIL (possible)** | Twice `logs\crash_*_1..3.txt`: 09:06:24 about 1.3 s before the host-Nathan run was killed (idle after its timeline) and 09:08:22 while leaving the cat_near stage as host Nathan (pause > Exit Game > Yes). Each time three files: `exception 0xC0000005 at dxgi.dll+0x20E10`, write to guest 0x185702D18 / 0x185702A40 / 0x185702D38 (seat 13's host def words; setState word 85702A40), rsi 828CC8F8. The game kept running and later exited normally. None for compiled Nathan, Alucard, Shanoa, Soma or the Charlotte host. Files in `runner12g3_crash\`. |

Not run: G8 host cards 3-5 (re-seat to 14, compiled Nathan alone, Simon/Soma/Alucard screens), G9 status/biography pages and Japanese, the motion_map pose capture, voices, Nathan played as 12 on the old save.

# Game test results 2026-12-01 08:46-10:00 KST: leech re-check, Charlotte C7, spell shields, glyph list, Nathan, frame counts (runner 12 group 2)

Fresh copy `game_r12` + kit `work\r12_kit` again (tools from the working tree at HEAD 3d3edf4, `tools/hodlib/hodmod.py` still carrying reserve 8's uncommitted edit), DLL k7_retired_proxy md5 e45f9377, built-ins glyphs v7 / familiars v8 / shield-rod v6 (+ cotm-enemies, nathan for the multi-mod env), one ViGEm pad, no mnk mode, driver drv13 (samples HP, MP and penned enemies' HP every ~3 ms). Logs: side-session-notes `local_44920cc0-...\runner12g2_*`. Game, pad, kit and copy removed by PID/path (junctions first); lock released.

| Check | Result | Evidence |
| --- | --- | --- |
| 1. Alucard Shield leech re-check (hpset 50, MP 100, rod X, Alucard Shield 0x8F Y, cast, hold Y 9.5 s; run G1 enemies at +18, -18, +45, -45; run G2 at +-30, +-65, 95) | **FAIL** (strikes never land) | The leech runs: MP falls 1 per ~0.11 s (8 frames) from ~3 s after the cast (80 -> 37 by 13 s). No enemy loses HP after the cast: the -18 (G1) and -30 (G2) enemies take one 36-37 hit at the CAST only; the others never change; HP never rises (only -2 hits by the pinned enemies). Also: the cast-time -36 is probably not a spell hit but Alucard's own rod swing from the X press (the Herald/Iron/... casts hit the nearest enemy for 36 too). Logs `runner12g2_G1.*`, `runner12_...leech...`. |
| 2. Charlotte C7: host with native_off spell,spell_charge (`charhost-charlotte13-nativeoff.hodmod`, seat 13, slot 8 = 0x74D) | **PASS** | Log: `charhost-charlotte13: on the Charlotte host, seat 13, native_off spell,spell_charge`. B, Up+B, crouch B, air B: states only 1/2, 33/6, 7/20, 9/22, 11/28.. (never 23/239..25), MP stays 100. RB standing, D+RB, air RB, RB held 2 s: never 37-39, MP 100. Book: X 23/73 -> 1/77, crouch X 24/74 (twice), air X 16/75; walk, jump, double jump states 3/5/11-18 normal. No crash, no `turned off`, no FATAL. |
| 2b. Control: plain `charhost-charlotte13` | **PASS** | B and Up+B 23/239, crouch B 23/239, MP 100 -> 92; RB 37/258, D+RB 38/259, air RB 39/260, MP drops with each charge. |
| 3. Other spell shields (Alucard, penned enemies +-60, +-150, 300; 8 s apart, MP 100 each) | **PASS** (hits); effects not read | Casts: Herald (alone, 10 MP), Iron, Axe Knight, Dark (`Dark area at (524,714), 854x480`), Medusa, Skull, Fire, Goddess, Shaman, Knight, Leather, each with the right MP. Enemy HP: Iron 5 steps 54-55 apart within 1.4 s (5000 -> 4783 / 4730); Axe Knight 4 more steps of 33-36; Dark hits 3 enemies (about 40-45 each, several); Medusa hits (beams homing: 4 steps of 28-70 on the near and the 150 px enemy); Skull 28-point steps; Fire hit (4394). Not read: Herald/Goddess resistance halving, Leather/Knight/Shaman numbers, notice sprites, the Axe Knight's floor-walking. |
| 4. Shanoa lobby glyph list (old save with Refectio and Arma Custos x1) | **PASS** | Lobby Main Menu > Offensive Gear > B slot list: Arma Custos x1 ("The third head of Cerberus raises STR for 60 s, more at low HP. LV. 1, MP 80"), Ignis x0, Refectio x1. |
| 5. Nathan in a stage (seat 12, id 12, character index 11, flat_en) | **PASS** | Starts, `nathan-dss: character 12 ... whip item 196, cards 1741/1753/1742`; walked, jumped (states 1/5/11/14/16/17/23/26), whip attacks; no crash or FATAL over 20 s. Whip damage on the pinned test enemies not verified (only one far enemy changed, 5000 -> 4966). |
| 6. Refectio heal, damage-free | **PASS** (by sum) | A damage-free run was not needed: summing only the upward HP steps of run A3 over the 20 s after the cast gives exactly +64 (with 14 HP lost separately). |
| 7. Frame count be16 at `*(*(*(player+0x2C)+0x0C)+0x38)` | Soma **425**, Shanoa **338** (as expected); Alucard **386** | Alucard reads 386, not 284, with Familiars on (the mod appends frames to his body file); not read without the mod. |

Not run: C4 effects close-up capture; Herald/Goddess resistance halving; Axe Knight walking and no-floor line; Alucard without Familiars (284).

# Game test results 2026-12-01 08:15-09:20 KST: K7 built-ins without compiled code (runner 12)

DLL `work\behaviour_dev\out\k7_retired_proxy\dxgi.dll` (md5 e45f9377, from 27107d2). Fresh copy `game_r12` + kit `work\r12_kit` (tools from the working tree on top of HEAD 64945c8: `tools/hodlib/hodmod.py` carried reserve 8's uncommitted phase-2 edit; built-in mods glyphs v7, familiars v8, shield-rod v6, plus cotm-enemies v3 and nathan v5 built in the kit, SotN disc + OoE ROM resources taken in the kit). One ViGEm pad (paddaemon, port 47615), no mnk mode; enemies penned (`pen`), HP/MP written by memory. Start env: `HOD_BEHAVIOUR=familiars,glyphs,shield-rod`, `HOD_FEATURES=menu-icons` (+ `card-icon,nathan-dss` with Nathan on); no hub row for refectio, arma-custos, shield-rod or familiars. Drivers were runner 9's drv11 + an `mpw` op (MP = body+8). Logs: side-session-notes `local_44920cc0-...\runner12_*.hodproxy.log`. Game, pad and kit/copy closed or deleted by PID/path; lock released.

| Check | Result | Evidence |
| --- | --- | --- |
| 1. Boot with all built-ins on (`bh_boot` with this DLL; every real run) | **PASS** | bh_boot "BOOT CHECK PASSED", 15 samples, none unresponsive. Real runs: `behaviour: familiars/glyphs/shield-rod loaded`, `3 of 3 mods loaded`, `features: on (behaviour: 37 hooks ... menu-icons: 6 hooks; self-check passed)`; with Nathan: `50 hooked functions`, card-icon and menu-icons both on the same six icon rows, no error. |
| 2.1 Refectio (Shanoa, HP 100, enemies penned) | **PASS** (log); HP rise partly masked | `refectio: cast at level 1: 64.1 HP over 20 ticks` (3 runs). HP 100 -> 150 in 20 s while something unpenned still hit her for about 7 every few seconds (net +50); a damage-free +64 was not captured. |
| 2.2 Arma Custos | **PASS** | `arma-custos: cast at level 1: STR +18.9 now, 60 s` and `buff ended (time)` 59.85 s later (in another run, with Shanoa killed, `buff ended (HP 0)`). STR value differs from runner 9's +17.5 (+21.4 and +18.9 here: depends on her stats, not compared). |
| 3. Shield Rod, Alucard, rod item 0xD3 in X, shield in Y, `hold Y` then `Y+X` | **PASS** (12 of 13 spells; buff blocking as designed) | Fire (50 MP, 50 left); Iron, Axe Knight, Dark (+ `Dark area at (606,714), 854x480`), Medusa, Skull, Goddess, Alucart, Leather, Knight, Shaman each `cast the <name> Shield spell for N MP`. **MP refusal:** MP 5 + Fire: `Fire Shield spell: 50 MP needed, 5 left`. Herald right after Shaman: `not cast (another is still active); no MP spent`. Buff effects (ATK/DEF/INT numbers) not read; only the log. Herald (alone) not cast separately. |
| 3b. Alucard Shield leech | **FAIL (possible)** | Alucard Shield cast ok (`for 20 MP (80 left)`), enemies pinned at +-45, hold Y 8 s: one enemy took 36 HP once (5000 -> 4964) at the cast, no heal of +8 (HP 100 stayed 100, then -2 steps at 7.9, 10.1, 13.5 s), no later enemy HP drop. No compiled reference left, so unknown if a regression. Evidence `runner12_shieldrod_leech_FAIL.*`; coordinator told. |
| 4.1 Familiars Faerie Heal, copies | **PASS** | 1 card: `Faerie cast Heal (level 1)`, HP 60 -> 91; 9 cards: `(level 9)`. A second Heal 4 s after the first did not come (cooldown, not checked). |
| 4.2 Faerie cure, REAL poison (cat_poison, compiled CotM Poison Worm from cotm-enemies v3) | **PASS** | `Faerie on ... 9 card(s)`, then `Faerie cured status 0` nine times, 27.7 s .. 65.6 s (every ~4.7 s). |
| 4.3 Soul Steal (Ghost, 9 cards) | **PASS** | `Ghost on`, `Ghost attack ...: 44 power` every 0.72 s; HP 150 -> 215 in +8/+9 steps as orbs arrive. |
| 4.4 Bat, Demon (9 cards) | **PASS** | Bat attacks 33 power; Demon casts 53 power with elements 100/200/400 in turn. |
| 4.5 Sword Brothers combo (D, D+R, R, U+R, U, D, then a later D+X press; MP 100) | **PASS** | `Sword Brothers cast for 30 MP (70 left)`, `10 sword hits sent, 10 took HP, 0 dropped`; pinned enemies lost 59-190 HP. (Pressing D+X in the same frame as the last D does not cast: the script needs X pressed one frame after the final Down, as written.) |
| 5. Enchanted-row card icon (menu-icons), lobby Main Menu > Offensive Gear (Alucard) | **PASS** | Enchantment Soul list: Bat, Demon, Faerie, Ghost, Sword Card x9, each with the orange card icon beside its description; equipped Faerie Card shows it in the slot panel. Screens m1/L14-L16 (scratchpad, not kept). |
| 6. Nathan (card-icon + nathan-dss on) | **PASS** | Starts as id 12, selectable last in the list; Offensive Gear: Hunter Whip, Card Swap, Mercury (blue card icon), Salamander; both icon features hook the same rows without error. CotM enemies (Poison Worm) started too. In a stage Nathan was not walked this run. |
| 7. OLD SAVE (the Nov 11 save plus Refectio 0x815, Arma Custos 0x816, Shield Rod 0xD3 x1 and the five cards x9 written into the inventory bytes; loader Start run on it) | **PASS** | The loader's remap left savedata.dat byte for byte unchanged (md5 same before and after); item numbers are the old ones (registry: glyph 8/9, weapon 160, souls 119-123). In the lobby: Shield Rod x1 in Alucard's Attack list, five Card x9 in the Enchantment Soul list. Shanoa's glyph list not opened (Refectio/Arma worked by equipment-word write, check 2). |

Not run: Shanoa's lobby glyph list; Nathan in a stage; real Faerie cure with curse/stone; a damage-free Refectio 20 s heal.

# Game test results 2026-12-01 07:45-07:56 KST: own enemy sounds, commit 028dfdb (runner 11)

Clone kit set up first (user's OK in chat for the two downloads): `work\clonekit\wrexxial-v0.6.0`, 227 MB, Wrexxial's v0.6.0 package + toolchain zips (SHA-256 checked), Visual Studio's installed C++ tools (nothing from Microsoft); match same-api. Test enemy: own (from scratch) `asbhr` "R11 Sound Test" (DLL_ASBHR, Spikelet's art), sounds Roar (440 Hz) / Hiss (880 Hz, 0.4 s each), hurt = Roar, death = game 40, shot "spit" with Hiss, script `sound "Roar"; wait 2; sound 12; shoot "spit" speed 3; wait 2`; built for Wrexxial, copied into `work\r6_kit\projects`. Level: flat_en (stage09_99, HoDEditor_09), 3 copies at x 1060/1150/1500 (`move stop`), Alucard. DLL `vtcopy_proxy` (aa37e93b), copy `game_r6`, mods as runner 10 left them. Scripts and logs: runner 11's scratchpad `r11` (mon.py, peek.py, meter1.txt, mon2.txt).

| Check | Result | Evidence |
| --- | --- | --- |
| 1. One load | **PASS** | run 2 (bank lists read at array + 0x1000): at stage start the sound-bank list holds `DLC13:\data\sound\VX_ENEMY_O_ASBHR.xsb` once (with SE_Presets, BGM_1_1, VX_ALUCARD) and the wave-bank list `VX_ENEMY_O_ASBHR.xwb` once; unchanged for 56 s; live requests `*0x82902840` = 0 throughout. (Run 1's monitor read the lists without the +0x1000 and saw nothing: a reader fault, not the game.) |
| 2. Heard | **PASS** (probable: peak meter only, music on) | run 1 Core Audio peak meter of the game (0.1 s): from 7.4 s on, 0.4-0.5 s plateaus every 2.0 s (34 in a row, e.g. 21.5/23.5/25.5/27.5 ... 68.0 s), alternating peak ~0.5 and ~0.37 over the music floor ~0.14: the script's cadence (Roar, then sound 12 + the spit's Hiss). Extra bursts during the X hits (9.9-17.7 s). Hurt Roar and death sound 40 not told apart from the rest; enemy deaths not confirmed (my enemy scan found no objects). |
| 3. Japanese voices | NOT RUN | voice flag 0x8291CB84 = 0 in both runs. |
| 4. Next stage / retry | NOT RUN (partly) | run 2 was a new game start: the bank loaded again. Run 1's stage ended by itself at 07:49:43 (~93 s, modules unregistered, no FATAL); after it the lists hold only presets + BGM (bank unloaded). No same-session restart tried. |
| 5. Own enemy without sounds | NOT RUN | |
| No crash | **PASS** | both runs: no FATAL/critical lines in the game log or hodproxy.log; run 2 still in its stage after 60 s. |

Finding (editor, not the game): the level editor's `ceFromLib` (tools/editor/static/editor.js) gives an own enemy's level entry `own: {name, image_base}` without `shots`, while `enemylib.to_level` (Python) adds them; a level with a library own enemy that shoots then fails to export ("no projectiles yet"). My level used the Python form.

# Game test results 2026-12-01 05:45-07:10 KST: real poison + Faerie cure, Shanoa/Maria/Charlotte hosts (runner 10)

DLC-free flat_en (stage31_99) and cat_poison (stage09_99); DLL `work\behaviour_dev\out\vtcopy_proxy` (md5 aa37e93b), copy `game_r6`, kit `work\r6_kit` (Host12-15 added to the kit's dev_unlock_lib CHARACTERS so play_chapter --character 12/13 works; kit only). Mods rebuilt from HEAD e3ed6ca. One pad daemon (runner 9's, stopped at the end), no mnk mode. Runner 9's scripts (drv11.py = drv10 + `wpos`, `rdw`, `eqd`) are in its scratchpad `r8`.

| Check | Result | Evidence |
| --- | --- | --- |
| Faerie cure with REAL poison (cat_poison: only the Poison Worm, moved to y 1040, Alucard at x ~182, 9 Faerie cards 0x6EC, probe10 logs `hurt` status and has_status poison) | **PASS** | `hurt amount=2.0 elements=0x40 status=0x4000` 22.209 -> `poison changed -> true` 22.362 -> `Faerie cured status 0` 23.077 -> false 23.111; again 23.445 / 23.611 / cured 27.711 (false 27.96), 28.61 hurt + true, cured 32.644 and 37.428. Poison ticks `hurt amount=3.0 status=0x0` each 1.0 s between. Poison tint not captured. Only the SMALL worms poison (the worm drops them only while the player is within |dx| 96 and 0 < dy <= 156 below it; in cat_near the ceiling worm sat 384 px above the floor). |
| Shanoa host seat 13 and 14 (rebuilt charhost-shanoa13, imm16 + art publish) | **PASS** | memory words at the six rvas (0x11700,0x11750,0x119B4,0x11A04,0x11BFC,0x11C48) = 2B0B0097 at 0x85711700.. (seat 13) and 0x85911700.. (seat 14); crouch X (D+X) 9/22 -> 23/109 -> 1/113 (0.42 s) twice at each seat, identical to stock Shanoa (0.40 s). |
| Maria host seat 13 vs stock Maria | **PASS** | sub-weapon B 23/222 and Up+B 23/239 both; beast RB ground 38/234 both, air 39/235 both; equipment slots 8-12 identical (beasts 0x8A7,8A4,8A3,8A5,8A6). Air sub-weapon (240) never cast with my timings in stock or host. |
| Charlotte host C2/C3/C5/C6 vs stock Charlotte | **PASS** | C5 seat 13: 0x857030DC = 85711218, 0x85711218 = 3860000D 4E800020, 0x857030EC = 85715090 (38600001 4E800020); C6 seat 14 (test13 + charlotte13, id 14): 0x859030DC = 85911218, 0x85911218 = 3860000E 4E800020, 0x859030EC = 85915090. C2 spell (slot 8 = 0x74D): B 23/239, Up+B 23/239, crouch X 23/73 then B 23/239 (no 24/25 seen in stock or host). C3 charge: RB ground 37/258, D+RB 37/258, air 39/260 -> 37/258, host = stock. C4: a yellow shot is drawn beside the seat-14 host in a 0.5-scale capture (no close zoom). C7 (native_off spell groups) NOT run (needs a mod that turns them off); C5 package listing / def size / log open lines not checked. |
| Worm kill with a ranged hit (cat_poison, Alucard's slot-8 sub-weapon 0x73C, Up+B under the worm) | **PASS** (probable) | worm HP 6 in `wpos`, enemy list empty after the first throw (state 23 / motion 8); no kill line in the log, no visual capture. |

# Game test results 2026-12-01 06:08-06:20 KST: scripted CotM bombs counted (runner 9, part 4)

| Check | Result | Evidence |
| --- | --- | --- |
| Scripted CotM, cat_near, bomber alive (no familiar), probe10 logging `spawn`/`remove` | **PASS** (bombs) | 9 bomb-class shot handles (type 04) spawned between 10.6 s and 39.3 s of the run, each removed 1.8-2.0 s later (e.g. spawn 10.63 / remove 12.58, 14.00 / 15.83, 18.10 / 19.95 ... 39.30 / 41.15); alive past 40 s, no crash, no FATAL. Worm kill still not observed. |

# Game test results 2026-12-01 05:37-06:05 KST: debug_no_wheel_strikes, scripted CotM GC2 on the module object (runner 9, part 3)

| Check | Result | Evidence |
| --- | --- | --- |
| Sword Brothers with `debug_no_wheel_strikes` (e0a7a2c; key in the kit's settings.json only, removed and package rebuilt after), penned run x3 | wheel strikes off; **one 59-HP drop on the near enemy each run** | log: `debug_no_wheel_strikes: this Sword Brothers wheel makes no strikes`, `0 sword hits sent`. The 59 lands ~7.7 s after the combo's X, long after the wheel ended: not a wheel strike (a Sword familiar attack or Alucard's own swing). Middle and far enemy: no drop. |
| GC2 on the scripted Skeleton Bomber, fields on its MODULE OBJECT (entity +0xF3D8; vtable +0 = the proxy's copy 40BA02F4 as logged) | **PASS** (one deviation) | +0x229 = 1 alive, 0 at death; +0x268.. = 01010101; sensors 12.0, 0, -34.0, -8.0, -14.0, 8.0, -14.0; +0x44A0 = 0x24012, +0x44A4 = 0; sprite (+0x2B8) +0x66 = 1. **+0x1DC = 0x40000029: bit 0x4000 NOT set on the bomber** (the Poison Worm's is 0x40004029); the check note's "bit 0x4000" for the bomber may be wrong. |
| GC2 Cerberus (module object) | **PASS** | layer 0 shown, layers 1-30 hidden through life; at death the same, corpse mask +0x44C4 = 0x1FF. Killed by 9 Ghost cards (HP 300 -> -8). |
| Scripted CotM + Lua Familiars (Ghost) in cat_near, 41.5 s | no crash | Ghost killed the bomber at 4.4 s (before it threw anything I could see) and Cerberus; the worm (ceiling, HP reading 6) not hit. "3 bombs ending" and "worm killed" still not observed (the object table count stays 4096, so bombs can't be counted from it). |

# Game test results 2026-12-01 05:10-05:55 KST: vtcopy proxy, scripted CotM, Lua Brothers from HEAD, poison probe, shot pool (runner 9, part 2)

DLL `work\behaviour_dev\out\vtcopy_proxy` (md5 aa37e93b; the kit's `tools\bin\hodproxy\dxgi.dll` replaced, because the loader copies that one into the game at each start; the old one kept as `work\r6_kit\dxgi.hosts5.r9`). Kit tools refreshed from HEAD 9fe3d47.

| Check | Result | Evidence |
| --- | --- | --- |
| Scripted CotM (`--cotm-scripted`) on vtcopy, cat_near, Alucard | **PASS** (no crash) | alive 92.7 s (and 42-48 s twice), no FATAL/critical; `shot sbomb-bomb (slot 87E00000) gets the shot think thunk (vtable 87E01D88, 356 slots, copied to 40BEC0F0)`, also `cerbs-orb` and `cerbs-shot` with 356 slots; think thunks for pworm/sbomb/cerbs. Start after the off/on switch worked without editing the registry (8836b50). Cerberus took damage (300 -> 252). **Not seen:** 3 bombs ending, a worm killed (writing HP 0 into +0x98 does not kill: dead byte +0x17 stays 0). |
| GC2 memory reads on a live Skeleton Bomber | partial | only +0x229 = 1 reads as expected from the entity base; the other offsets (+0x1DC bit 0x4000, +0x23C.., +0x44A0, sprite +0x66) read pointers/zeros: the note's offsets are for another object. |
| Lua Sword Brothers from HEAD (d81b2fa), penned run x3 | near enemy **9 / 680, 9 / 680, 10 / 740** HP; middle **3 / 292** x3 | compiled: near 8 / 621, middle 3 / 292. One extra 59-HP hit on the near enemy (first and last strike both land); per-hit damage identical; no one-hit shortfall left. |
| Poison probe (probe9 mod, cat_near, no Faerie, standing at x 624 for 35 s) | hits carry **no poison** | `hurt` status bits 0x0 on all 8 hits (5 at 24.0 s with elements 0x20, then 20 each ~1.23 s); `has_status` poison/curse/stone false in 65 of 65 samples, never nil; no poison tint in the 0.5-scale capture. (The source of the 20-damage hits not logged.) |
| Added shot pool check (zz_shot_pool test mod, vtcopy, enemy DLL_ZzTst) | **PASS** (steps 1-4 except a clean close) | status OK, `modules.txt` has `module dll/shot/dllshotzztest.dll|...|0x86F00000`, module file present; `hodproxy.log` registers `dll/shot/dllshotzztest.dll` and `dll/enemy/dll_zztst.dll`, no refused/clone slot/pool full lines; level exported with the mod enemy, game alive 63 s, the bat flew (x 1000 -> 543). Closed with the kit's kill (by PID), so the clean-close step was not tested. |

# Game test results 2026-12-01 04:33-05:15 KST: seat 14 hosts, Familiars soul steal/cure, Sword Brothers, Arma Custos, K7 C2 (runner 9)

Copy `recomps\wrexxial\game_r6` + kit `work\r6_kit` (DLL `hosts5_proxy`, md5 5a07931a), K7 copy `game_bhproof`. Kit fix: the kit's `item_slots.json` held the scripted-CotM uuids at soul 116-118 / spell 26, which clash with the seeds ("soul 116 is given twice": no start worked); those four entries were removed (backup `item_slots.json.runner9_backup`), compiled cotm-enemies rebuilt in the kit, left ON. Tools in my scratchpad (`drv9.py`/`drv10.py` add `inv`, `pen`, enemy HP logging).

| Check | Result | Evidence |
| --- | --- | --- |
| Maria host seat 14 (test13 = id 13, Maria = id 14, flat_en) | **PASS** | X 23/73 for 0.30 s (stock 0.30); crouch X 24/74 -> 8/21 -> 9/22; air X 16/75, 23/73 on landing; only `_idx/_uv` fallbacks fail for `chost14\p_ch14`. |
| Charlotte host seat 14 | **PASS** | X 23/73 -> 1/77 (0.59 s), crouch 24/74 -> 8/78 -> 9/22, air 16/75 -> 17/35 (same as seat 13). |
| Shanoa host seat 14 | **PASS** (core) | X 23/109 -> 1/113 (0.42 s), air 16/111 -> 17/35; `p_wp0b.opd` in the package (only `_idx/_uv` fallbacks fail). Crouch X, memory words 2B0B0097 and C5 vtable reads not captured. |
| Familiars Lua: soul steal (Ghost, 9 cards by inventory byte, free enemies) | **PASS** (HP only) | `Ghost on ... 9 card(s)`, `Ghost attack: 44 power`; HP 86 -> 87 -> 95 -> 88 (+8 = ghost_steal_max). No orb/green number captured, no dedicated log line. |
| Familiars Lua: Faerie Heal | **PASS** | `Faerie cast Heal (level 9)`, HP 63 -> 94. |
| Familiars Lua: Faerie cure | **FAIL** | Catacombs level (compiled cotm + Lua familiars), Alucard beside the Poison Worm, 9 Faerie cards: HP -18 every 1.25 s from 12.3 s to 29.6 s (300 -> 40), no `Faerie cured status` line, one Heal at proxy 45.4. Status itself not read. Log + samples in the coordinator's notes folder (`runner9_familiars_cure_hodproxy.log`, `runner9_cu3_samples.txt`). |
| Sword Brothers controlled re-run (3 enemies pinned at +120 axe_am, +250 ya_skl, -400 eye, HP 5000, enemy +0x98 read each ~4 ms, 9 Sword cards) | **no G10** (Lua within ~1 hit) | Compiled x3 (identical): axe_am 8 hits / 621 HP, ya_skl 3 / 292, eye 0 (once 1 / 65). Lua x3: axe_am 7 / 541, 7 / 562, 7 / 541; ya_skl 2 / 195, 3 / 292; eye 1 / 65 once. Per-hit damage identical. Both several hits per enemy; Lua varies by about one hit. |
| K7 C1 Arma Custos, compiled glyphs (Arma in slot 8 = 0x816, HP 150 of 300, B) | **PASS** | `arma-custos: cast at level 1: STR +17.5 now, 60 s`. Slot 12 is not a cast slot for B/Y/X/RB/LB/LT/RT/RS (nothing happens; U+B only cast the slot-8 glyph). |
| K7 C1 Arma Custos, package `glyphs-behaviour` (slot 8 = 0x818) | **PASS** | same line `cast at level 1: STR +17.5 now, 60 s`, `buff ended (time)` 59.9 s later. |
| K7 C2 Shield Rod casts, Fire Shield (0x96 in Y, rod in X, hold Y then Y+X), compiled vs package | **PASS** | both: `shield-rod: cast the Fire Shield spell for 50 MP (50 left)`; compiled second cast `(11 left)`. Other shields, MP-refused case, buffs, leech: not run. |

# Game test results 2026-12-01 03:43- KST: seat-14 Soma, held spin, shot pool/GC1, Familiars Lua (runner 8)

Copy `recomps\wrexxial\game_r6` + kit `work\r6_kit` (kit tools refreshed from HEAD 4b07291, dev_unlock_lib.py kept). DLL `work\behaviour_dev\out\heldfix3_proxy` (md5 a13dbcba) for the seat-14 run, then `heldfix3b_proxy` (md5 232eafe5, 2d0d7cf: the checks file's newer DLL) for everything else. Mods built in the kit (charhost test13/soma13, nathan `--nathan-host`, cotm-enemies, familiars `--familiars-lua`). One ViGEm pad (paddaemon). Scripts: runner 8 scratchpad `...\917c7e8f-...\scratchpad\r8`.

| Check | Result | Evidence |
| --- | --- | --- |
| Seat-14 Soma swing (a82824c), both charhost mods on, Soma = id 14 | **PASS** | packages: test13 `chost13\p_ch13.opd`, soma `ch14\p_ch14.opd`, def +0x7C `ch14/p_ch14`, no `p_body.opd`. X: state 23 motion 145 for 1.13 s; Y: 23/145 1.12 s; crouch X: 24/146 1.11 s. Runtime log: only `p_ch13`/`p_ch14` `_idx.dds/_uv.uvb` fallbacks (opd opened), no `D:\...\ch14` line. Not seen: the 1.13 s idle loop (idle t568 climbs to 2.2 s without wrapping); memory word 0x8590309C not read. |
| Boot check heldfix3b | **PASS** | alive 40 s, 13/13 responding, WANT lines, marks `hodshotmodules cotm, 2, 3, hodshotpool 32`. |
| Held whip spin, host Nathan seat 13 | **PASS** | stand: state 23 motion 187 (0.6 s) then 191 held until X released (2.54 -> 4.52 s); crouch: 24/188 then 192 until release. Log: `seat 13: held rules: 2, setState word 85702A40 -> thunk 828CC8FC (read back 828CC8FC, stock 85714690)`, thunk's first call at the first swing, no `WRITE DID NOT LAND`, no `could not be written`. |
| Shot pool GC1 (Catacombs + cotm-enemies) | **PASS** | seven `dll/shot/dllshot*.dll` and three enemy modules registered; no `refused line`, `offered by two different lines`, `clone slot`; player HP 300 -> 291 in 20 s. Spit/Worm soul not individually seen. |
| GC2 (A2 field lines) | **NOT JUDGED** | no `its think ...` lines (nothing logged for the enemy templates); that run had HOD_BEHAVIOUR empty (cotm-enemies compiled path), so the template path was probably not exercised; no memory reads on a Skeleton Bomber object. |
| Familiars Lua: load (check 2) | **PASS** | `familiars: cards 1771 1770 1772 1773 1774 (ghost, bat, faerie, demon, sword); 76 Faerie steps`. |
| Familiars Lua: Ghost / Bat / Demon (cards written into equipment word 13 = E+52, raw item id) | **PASS** (log) | `Ghost on for player 0 (local), 1 card(s)`, `Ghost attack ...: 12 power`; `Bat attack: 9 power, element 0`; `Demon attack: 16 power, element 100/200/400`; a green orb beside Alucard in the capture (small, not judged closely). Hurt-box skip line for one part. |
| Familiars Lua: Sword, Faerie | partial | `Sword on` / `Faerie on` logged; no sword attack line in 9 s (enemies probably dead); Faerie heal/cure not tested (full HP). Sword Brothers, soul steal, G5 copies, budget: NOT RUN. |
| Familiars Lua: Sword Brothers (combo down, down-fwd, fwd, up-fwd, up, down, X; pad holds 120 ms each; flat_en level with enemies), compiled vs Lua | **PASS** (numbers differ) | both: `Sword on`, `Sword Brothers cast for 30 MP (70 left)`. Compiled: `27 sword hits sent, 3 took HP, 0 dropped`. Lua: `7 sword hits sent, 4 took HP, 0 dropped` (G10 question: Lua sends fewer hits; enemies/timing not identical between runs). The second combo (Y) logged no cast in either run. |
| Familiars Lua: Faerie heal (card 0x6EC, HP written to 60 of 300) | **PASS** | `Faerie on`, `Faerie cast Heal (level 1)` 0.9 s after the write; no "no Heal object" fallback line; HP 52 -> 83 next second. Cure and soul steal: NOT RUN. |
| Shanoa host re-check (e3ed6ca: weapon index patch + art publish), seat 13, flat_en level | **PASS** (partial) | package `data\opd\weapon\wp\` holds `p_wp0b.opd`, `f_rap0b.csr`, `c_rap0b.col`; X 23/109 for 0.4 s, Y 23/115, crouch X 24/110; no FAILED line for `p_wp0b`/`rap0b`. Not read: memory words 2B0B0097, air X 111/117 (enemies hit the player in that level), art look. |
| K7 C1 Glyphs re-check after the claim fix | **PASS** (Refectio) | `refectio: cast at level 1: 64.1 HP over 20 ticks`, HP 100 -> 164 over 20 s (same as compiled). Arma Custos not triggered: slot 12 = 0x818 written, buttons Y, X, RB did nothing (cast button unknown). |
| GC2 / scripted CotM (`--cotm-scripted`, 5e4f7ce), Catacombs as Alucard | **FAIL (game crash)** | twice, ~6-7 s after the player appears: `[critical] FATAL Call to invalid or unregistered function at guest address 0x00000000`. Before it: `cotm-enemies: 10 enemies and shots declared, 21 field lines (hodfields 1)`, think thunks for pworm/sbomb/cerbs, `sbomb-bomb shot think thunk`, no `think is at`/`code is not template` line. The compiled build on the same level did not crash. Loader note: `soul 116 is given twice`. Logs in the coordinator's notes folder (`runner8_cs1_hodproxy.log`, `runner8_cs_crash_runtime_tail.log`). |
| Boots B3b (a13e805: a second pickup refreshes the 10 s), Speed Boots at x740 and x1500 | **PASS** | walking right: 181 px/s from 1.9 s and still 181 px/s at 12.0-12.9 s (unrefreshed it would end ~11.6 s); the wall at x 2798 hid the real end; `first pickup`, no error lines. (An earlier pair at x740/800, 0.3 s apart, ended at ~11.8 s as expected.) |
| Own enemy sounds (own-sounds-game-check.md) | **NOT RUN (blocked)** | needs an own enemy built in the Enemy Maker; the kit's clone building is not set up (`kit_plan` ready false: no `work\clonekit\wrexxial-v0.6.0`; setup downloads Wrexxial's package + MSVC). `projects/zz_test_snd.json` (untracked) has no built module; its WAVs `snd_zzsnd_1/2.wav` were missing (made two sine tones into the kit's projects/assets). Asked the coordinator. |
| K7 C1 Glyphs, side by side (`bh_proof.py` game_bhproof, k7_pkg.py) | **FAIL** (behaviour package) | compiled: Shanoa slot 8 = 0x815, pad B: cast 23/73 0.6 s, `refectio: cast at level 1: 64.1 HP over 20 ticks`, HP 100 -> 164 in 20 ticks. Package `glyphs-behaviour` (ids 2071/2072, slot 8 = 0x817): same cast animation, HP stays 100 for 25 s; log has `glyphs-behaviour loaded (Lua yes, 0 WebAssembly, 2 data)`, `behaviour-art: art ... p_rfx00.opd (106 frames)`, `no art (p_acx00.opd is not there)`, no error/panic/budget/`turned off` line. Log tail + samples in the coordinator's notes folder (`runner8_k7_glyphs_*`). Arma Custos not run. |
| K7 C2 Shield Rod, side by side | partial **PASS** | compiled and package both log `rod item 211 (weapon 160); 139640 quads, 29650 ticks, 158 children, 241 sounds`; sound bank `SE_SHIELDROD.xsb` queued in both; package: no `turned off`/budget/panic, spells.bin 9127 KB loaded. Casts (needs a spell shield equipped: item id not known to me), MP, ATK, buffs, leech: NOT RUN. |
| (DLL from here: `hosts5_proxy` md5 5a07931a, all fixes + A5 + five host templates) | | |
| Boots aura B7 palette probe, psweep mod (`hod.body_override palette = N`, N = 0..18, 1 s each, Soma, 18 frames at 1 s) | **PASS** (palette fix works) | a different costume colour per N: pink, green, red, blue, orange, dark/near black (several seconds in the 6-9 range), silver, bright green, silver-blue ...; no error line, no crash. (Mapping second -> N is approximate: no per-frame marker.) |
| Speed Boots aura (collision-shapes level, Soma, 20 frames at 0.2 s) | **PASS** (alternates) | the body alternates between its normal blue-grey and a pink-red every 0.2-0.4 s while the boost runs; the "Speed Boots" popup shows; which palette number the red is was not read. |
| A5 GC3 regression, host Nathan, hold X 2 s | **PASS** | 23/187 then 191 held (3.145 -> 4.53 s) until release, then state 1; ctrl+612 cycles 0/1/2 during the spin (written by the game, no forced 2/3); log `held rules: 2, setState word 85702A40 -> thunk 828CC8FC (read back 828CC8FC)`, no `WRITE DID NOT LAND`, no `phase` refusal. |
| Maria host seat 13 (alone), vs stock Maria in the same stage | **PASS** (core) | X 23/73 0.32 s (stock 0.30), crouch X 24/74 -> 8/21 -> 9/22 (same as stock), air X 16/75 then 23/73 on landing (same as stock); body drawn (red/orange at close zoom, `chost13/p_ch13.opd`; only the `_idx.dds/_uv.uvb` fallbacks fail); `charhost-maria13: on the Maria host, seat 13`. Not run: walk/jump compare, sub-weapon, beast, id memory reads, seat 14, M7-M11. |
| Charlotte host seat 13 (alone), vs stock Charlotte | **PASS** (core) | identical state/motion sequence and timings to stock for X (23/73 -> 1/77), crouch X (24/74, 8/78, 9/22), air X (16/75, 17/35). Not run: C2-C4 (spells), C5 memory reads, C6 seat 14, C7. |
| Shanoa host seat 13 (alone), vs stock Shanoa | **PASS** (core, known gaps not judged) | identical sequence to stock: X 23/109 -> 1/113 (0.4 s), crouch 24/110 -> 8/114, air 16/111 -> 17/35. Weapon pose and weapon art (`DLC14:\...\wp\p_wp0b` fallbacks only) not looked at closely. |

# Game test results 2026-12-01 03:20- KST: held-spin cause, boots B3/B5/B7 (runner 7)

Copy `recomps\wrexxial\game_r6` + kit `work\r6_kit` of runner 6, DLL `g6_g8_proxy` (md5 5bddb7a8), host Nathan seat 13 and
the kit's collision-shapes mod (boots). One ViGEm pad (paddaemon). Scripts and logs: the session scratchpad `...\ba17df36-...\scratchpad\r7`
(drv.py has the extra P lines; psweep mod in gdata\behaviour\psweep).

| Check | Result | Evidence |
| --- | --- | --- |
| Held-spin cause (memory reads, host Nathan seat 13, hold X 2 s) | **CAUSE CONFIRMED** | ctrl+0 = 857028E8; the setState word at 85702A40 reads **85714690 (stock)** the whole time (before, during and after the swing) although the install line says thunk 828CC8FC; state-23 object vtable 85702D68; ctrl vtable entry 144 = 85711150, first instruction 3860000D; ctrl+556 = 1; input word 0x20 bit set while X held. Unpatched: 23/187 for 0.62 s, then state 1 with X held. |
| Same, after writing 828CC8FC into 85702A40 (VirtualProtectEx first: the page is read-only) | **PASS (spins)** | hold X 2 s: state 23 for 2.0 s, motion 187 then 191 (153 / 350 samples), ctrl+612 toggles 1/2 per loop, state 1 when X is let go. So the thunk works once installed; the word is never set (or reset) in the real run. |
| B3 second pair while on | **PASS** | speed pair at x740/800 both eaten (popup twice); 90 -> 180 px/s from 5.3 s; ~87 px/s again at 12.2 s (first pickup ~2.3 s + 10 s, not extended). Jump pair afterwards works: `vy -279.2 -> -399.4 (k 1.41)`, rise 146 px (stock 75). |
| B5 chest holding Jump Boots | **PASS** | `first pickup` fires, `jump of player 0 ... vy -281.7 -> -401.9 (k 1.41)`, rise 147 px; equipment record E+56 (consumable slot) empty: nothing in the inventory. |
| B7 aura palette | **FAIL (no visible effect)** | `hod.body_override(p, {palette=N})` N = 0..18, 1 s each, player at 280x100 crop: mean player colour constant (133-138/121-125/127-130); the same in the first 1.6 s of the Speed Boots aura (palette 2); returning {palette=k} from a `draw_body` handler (palette arg 0): no change either. No Lua error in hodproxy.log. |
| Shield Rod v5, chest (shield-rod mod on, SotN CHD extracted into its resources in the kit) | **FAIL / unclear (reported, no diagnosis)** | log `shield-rod: rod item 211 (weapon 160); 139640 quads ...`, 14 hooks 2 thunks, redirects 63 files. Flat level, two treasureBox (style 2): ref 0x000300A0 (rod, weapon index 160) -> popup "2000G"; ref 0x00030069 (Leather Shield in the editor index) -> popup "Cinquedea". No rod item reached, so equip/attack not run. The editor's item index (kit server /api/index) lists no mod item for the rod. |
| Held spin on a2_held_proxy (44f7142c), host Nathan seat 13 | **FAIL** | 23/187 for 162 samples, never 191. Log: `setState word 85702A40 -> thunk 828CC8FC (read back 85714690, stock 85714690)`, then `reads 85714690 (stock), not thunk 828CC8FC: re-installed (read back 85714690; N time(s) ...)` N = 1, 2, 4 ... 512: the proxy's write never lands (the page is read-only; my external write after VirtualProtectEx did). No `neither thunk`, no first-call or exit lines. |
| Familiars Lua package, own enemy sounds, older owed items, K7 side-by-side | NOT RUN | stopped at a clean point (session long); the kit's tools lack `--familiars-lua` (copy from HEAD first). |

# Game test results 2026-12-01 02:55-03:30 KST: g6_g8 proxy (58dcd25): boot, held spin, seat-14 Soma, Catacombs, Familiars engine calls, Boots (runner 6)

Copy `recomps\wrexxial\game_r6` + kit `work\r6_kit` (junctions: library, toolchain, external, HarmonyRecomp, rexglue-sdk,
work\cvhdmods_dl; kit-only patch: dev_unlock_lib CHARACTERS + "Nathan", "Nathan host", "Seat14"). DLL
`work\behaviour_dev\out\g6_g8_proxy\dxgi.dll` (md5 5bddb7a8) for every run. Mods built in the kit only (nathan v6
`--nathan-host`, collision-shapes `--jump-boots --speed-boots` with kinds, charhost test13/soma13). One ViGEm pad
(paddaemon). The game, editor server (8895) and pad are closed; the copy and kit are left in place for the next runner;
lock released. Scripts, logs, captures: side-session-notes `local_876cf27e-...\runner6_logs\`.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot check (g6_g8) | **PASS** | alive 40 s, 13/13 responding, all WANT lines; `hodshotmodules cotm, hodshotmodules 2`; `hodkinds 1` is in the DLL (log shows no line). |
| Held whip spin, host Nathan seat 13 | **FAIL** | install lines present (`2 held rule(s) (23 -> 191, 24 -> 192)`; `seat 13: held rules: 2, setState word 85702A40 -> thunk 828CC8FC (stock 85714690)`), no `held rule N: setState` line. Hold X 2 s: state 23 motion 187 for 0.62 s, then state 1 with X held; no 191. Crouch (D then D+X): 7/20, 8/21, 24/188 0.62 s, 8/21; no 192. Same as runner 5. |
| Seat-14 Soma swing (B2) | **FAIL** | both charhost mods on, Soma = id 14: X, Y, crouch X = state 23/24 motion 145/146 for 0.01-0.02 s (expect 1.1 s); idle t568 never loops. Runtime log: FAILED opens `DLC14:\...\chost13\p_body.opd`, `D:\...\ch14\p_ch14.opd`, `DLC15:\...\p_wp08_idx.dds/_uv.uvb` (may be root-search misses). |
| Simon host seat 13 alone (A) | **PASS** swings | stand X state 23/187 0.33 s, crouch 24/188 0.34 s, air 16/189 0.30 s. Chain art and an enemy hit not judged. |
| Catacombs (GC1 part) | **PASS** partly | `zz_test_catacombs` + cotm-enemies: seven `dll/shot/dllshot*.dll` and three enemy modules registered, no `modules: refused line`; Cerberus alive, player HP 303 -> 300 (15.5 s) -> 297 (19.1 s) with enemies moved to x 450-900; source of the hits not identified, Worm soul / Cerberus spit not seen. |
| G1 body_sprite draw | likely **PASS** | test mod (runner6_logs\gprobe_mod): translucent copy of Alucard's pose drawn right of the body (gpb_z.png, overlapping at +40 px); `p.character` = 2. Not judged: frame 65535. |
| G3 enemy_boxes | **PASS** | 4 enemies: count 1 -> 4 as they come in, rect boxes 8-34 px wide following the enemies, `part` stable per enemy per second, guard false. |
| G5 owned | partial | `hod.owned(p, "consumable", 0)` = 0 (Alucard has no Potion); not compared after a purchase. |
| G6 has_status | partial | false, no poison source; cure_status not run. |
| G7 cast_skill spell 2 | **PASS** (no crash) | returned a handle on a stage with no Charlotte; nothing logged wrong. Heal object not seen. |
| G8 soul_orb / exists | **PASS** | orb handle returned, `exists` true for 1.4 s, false from 1.5 s. |
| A4 skill_power(spell, 2, 0) | **PASS** | -31.09 (negative). |
| G11 targeted strike | inconclusive | 14-28 strikes made, none nil; hit events with a strike argument: 0 (the probe counted only those; no enemy HP read). |
| Jump Boots pickup (B1) | **PASS** | `first pickup`, `jump ... vy -279.9 -> -400.0 (k 1.41)` twice while on, stock jump after ~10 s; popup "Jump Boots" with icon shown. |
| Speed Boots pickup (B2), both together (B4) | **PASS** | walk 88 px/s -> 172-180 px/s after the touch at x 900, jump boosted at the same time, stock again 10 s later (86 px/s). Speed popup not captured. |
| B3 second pair, B5 chest, B7 aura palettes | NOT RUN / not judged | aura captures missed the player (framing); no palette numbers to report. |
| Familiars Lua package, own sounds, Shield Rod v5, older owed items, K7 | NOT RUN | stopped at a clean point because the session got long. |

# Game test results 2026-11-30 22:02-22:35 KST: motionend proxy, double jump, host Nathan, Jump Boots P2, shop, host cards (runner 5, slot 2)

Copy `recomps\wrexxial\game_r5` + kit `work\r5_kit`, made again (same setup as runner 5's first slot; kit tools brought up
to HEAD 315c991/3e54498 for the host checks; kit-only patch: play_chapter/dev_unlock_lib accept character 12 = id 13).
DLL `work\behaviour_dev\out\motionend_proxy\dxgi.dll` (md5 03c97fd6, fd43cd0). One ViGEm pad for the slot
(paddaemon.py). Menus driven from screenshots: lobby equipment = **Main Menu**; leave a stage = Start -> Exit Game ->
**mouse-click Yes** on the confirm box (pad A doesn't answer it) -> title. Mods built in the kit only (nathan v6
`--nathan-host`, charhost-test13, collision-shapes `--jump-boots`, a shop test mod). Game, editor server (8895) and pad
closed by PID; kit and copy deleted; lock released. Stopped on the user's word. Logs: side-session-notes
`local_876cf27e-...\runner5_logs\`.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot check, motionend 03c97fd6 | **PASS** | alive 40 s, 13/13 responding, all WANT lines; `features: rows of behaviour: player update 8244FFF8, module update (speed, jump) 82447D40, ...`, no "off". |
| Regression S1/J1/attack_speed | **PASS** | walk 174-181 px/s at speed 2 (90 stock); ground jump 115.2 px (74.9); whip state 23 0.12 s, sprite+32 2.0. |
| Double jump at jump 1.25 (flat level, headroom) | **PASS** | rise above take-off 43.7/43.9 px stock, 62.1/61.4 px at k 1.25 (x1.41); state 12 0.40 -> 0.48 s, ends with vy +17..+20; `jump of player 0 (state 12, +36): vy -195.5 -> -246.2 (k 1.25)`. (The earlier stage00_00 FAIL was the corridor ceiling: Opus diagnosis.) |
| h5b named motion (charhost-test13, seat 13) | **PASS** | one `enter from=1 motion=193` per push, `update n=10 motion=193`, `update n=30 leaving`, `exit to=1`; 8 pushes 4 s apart; state 37 for 0.50 s, +56 px, x stops after; a push off a ledge logged one `exit to=15`. |
| Host Nathan Tackle (nathan v6, seat 13) | **PASS** | clean Tackle: state 37 1.08 s, dash +238 px, back to 1 by itself, input works after; two Tackles hit mid-dash: one knockback (26) each, then normal. |
| Held whip spin (315c991 held rules) | **FAIL** | hold X 2 s: 23/187 for 0.63 s (as a tap), then 1/2 with X held; no motion 191. Crouch + X held: stand swing, then crouch 7/20 -> 8/21; no 24/192. Loaded characters.json has both held rules; hodproxy.log has no held-rule line. |
| Host files C (host Nathan visible) | **PASS** (C1, C4), C3 likely, C2 not judged | chost13\ 84 files + wp\ 9 Simon files, no chost\ left; body drawn at close zoom (hn_view.png); swing shows a whip arc; no NtCreateFile FAILED for chost13/nath/wpa. |
| Jump Boots P2 (next stage) | **PASS** | boosted 138.6 px in the test stage; after Exit Game and a new stage (Simon, chapter 1): 74.9 / 75.0, no jump line. (Boots since changed to instant pickups, 3e54498.) |
| Shop 1: mod consumable sold | **PASS** listing | "Shop Pot" first in the Item tab at 120, its name and text; buying not tried (0 gold). |
| Shop 2: mod weapon by mask | **PASS** | "Shop Blade" (copy of base row 4 Battle Axe, mask 1) at 1000 for Soma; absent for Alucard. |
| Shop 3: not sold without the key | **PASS** | "Unsold Blade" (same row, no shop key) never listed. Placeholder-slot part, checks 4-6: not run. |
| Host cards 1 (Main Menu > Offensive Gear, host Nathan seat 13) | **PASS** partly | RB row "Mercury" and the Enchanted row "Salamander" pre-equipped; RB list ("Personal Skill") shows only Mercury, Enchanted list ("Enchantment Soul") only Salamander, with the card icon. The save owns no other cards, so the 10-card lists weren't seen. The page shows Simon's name (known) and a Soma-like portrait. |
| Host cards 2 (stage-start keep) | **PASS** | in the stage: equipment word 12 = 0x6CD, word 13 = 0x6CE. |
| Host cards 3-5, host files A/B, modloader rows A, M5 5, test13 rest, Soma, Shield Rod, bench, CotM souls/Orb | NOT RUN | stopped (user). |

# Game test results 2026-11-30 21:24-21:59 KST: speedfix proxy boot, S1/J1 re-run, S3, C3, Jump Boots P1/U1 (runner 5)

Copy `recomps\wrexxial\game_r5` (assets and HoD Editor Files junctioned) + kit `work\r5_kit` (tools copied, its
paths.json on the copy; library, HarmonyRecomp, rexglue-sdk, work\cvhdmods_dl junctioned; the DLL under test also at the
kit's `tools\bin\hodproxy\dxgi.dll`). DLL `work\behaviour_dev\out\speedfix_proxy\dxgi.dll` (md5 af223413) for every run.
Starts: `play_chapter --launch` (no mnk mode) after `gamepaths.keep_listed` (without it the first start prunes the
exported HoDEditor_31). Test levels exported through the kit editor (stage31_99). **Pad: one ViGEm pad per slot**
(paddaemon.py, plugged before the first start and never re-plugged; the driver sends it button states). The first
probe walks after the stage start still don't move the player (~4-6 s), so the game ignores early input; re-plugging
was never the fix. **Item button on the 360 build: hold LT, press RT** (RT alone opens chests). Mods built in the kit
only (ELEF `--jump-boots`). Games, editor server (8895) and pad closed by PID; kit and copy deleted; lock taken and
released. Scripts, logs and captures: side-session-notes `local_876cf27e-...\runner5_logs\`.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot check, speedfix af223413 | **PASS** | alive 40 s, 13/13 responding; engine api 1, self-check passed; `features: on (behaviour: 27 hooks ...)` (26 on items_proxy; the log doesn't name hub rows), no "off". |
| S1 speed 2 (Simon, stage00_00) | **PASS** | walk R 90.7 -> 180.5 px/s, L -92.1 -> -179.9. |
| J1 jump 1.25 | **PASS** | held-A peak 74.9 -> 115.2 px; `jump of player 0 (state 11, +28): vy -281.5 -> -354.0 (k 1.25)`. |
| J1 double jump | **FAIL** | state 16 -> 12 peak 46.0 before, 43.0 after; no `+36` jump line. Same with Jump Boots (43.4 / 46.6 px). |
| attack_speed with this DLL | **PASS** | whip state 23 0.12-0.14 s, sprite+32 2.0 while attacking. |
| S3 water and slope (test level: 0x08 pool, 0x41 45-degree hill) | **PASS** | water walk 44.6 -> 89.2 px/s (slowdowns multiply); slope 62.7 -> 124.9 px/s, no stall, y follows the hill 736 -> 611 to the plateau; dry 89.1 -> 178.2. |
| S3 jump in water | note | not scaled: peak 111.9 (k 1) vs 111.3 (k 1.25), no jump line. |
| C3 Simon state 53 | NOT REACHED | X/Y standing, up, crouch, air, after a backdash, repeated: states 23/33/8/16 only; Y does nothing with the default equipment (53 needs ctrl entry 42's condition, not known). |
| C7, H1 | NOT RUN | C7 needs a weapon with a 1-tick hit frame and a penned enemy (not set up); H1 needs a host with a `motions` speed entry. |
| Jump Boots: boot with ELEF v6 `--jump-boots` | **PASS** | collision-shapes loaded (1 data), `features: on (behaviour: 34 hooks ...)`, no "off". |
| P1 field pickup (setItem, two pairs) | **PASS** | `first pickup` + `first item_use`; held jump 75.0 -> 138.5 px, `jump of player 0 ... vy -279.9 -> -400.1 (k 1.41)`; second pair: 140.2 (no change). |
| Chest (treasureBox type 2, boots 0x000D0040) | **PASS** | RT opens it, `first pickup`, no boost (goes to the inventory, as the script says). It did not fill the equipped consumable slot (E word 14 stayed 0). |
| U1 use from the slot | **PASS** | slot written by memory (E+56 = global id 0x951 from the loader's items.json, E+76 count); hold LT + RT: `first item_use`, held jump 74.9 -> 140.0, count -1. Second use with the boost on: refused, count kept. |
| P2 next stage, shop items, host cards, modloader rows, M5 check 5, test13 rest, Soma, Shield Rod fight, bench | NOT RUN | handed back (coordinator session gone; runner stopped at a clean point). |

# Game test results 2026-11-30 20:32-21:20 KST: items proxy boot, speed/jump/attack speed, item events, charhost R1-R3, H5 part 2 motion, H6 host Nathan (runner 4)

Copy `recomps\wrexxial\game_r4` (assets and HoD Editor Files junctioned) + kit `work\r4_kit` (tools copied 20:32, its
paths.json on the copy; library, HarmonyRecomp, rexglue-sdk, work\cvhdmods_dl junctioned; the DLL under test also put
at the kit's `tools\bin\hodproxy\dxgi.dll`, since Play's fast start replaces the copy's dxgi.dll with that one). DLL
`work\behaviour_dev\out\items_proxy\dxgi.dll` (md5 384f3ca6) for every run. Starts: `play_chapter --launch` (no mnk
mode) with the kit Mod Loader's `start_setup` env run in-process; ViGEm pad (py -3.12) + memory log every ~4 ms. Test
mod builds (ELEF `--jump-boots`, nathan `--nathan-host`, charhost-test13 / soma13) made in the kit only, never in the
checkout. Games closed by PID, editor server (8891) stopped by PID, kit and copy deleted, lock taken and released.
Logs, scripts and captures: side-session-notes `local_876cf27e-...\runner4_logs\`.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot check, items_proxy 384f3ca6 | **PASS** | alive 40 s, 13/13 responding; `engine api 1 (Lua 5.4.9, wasm3 28ecb9af)`, `self-check passed (Lua ok, WebAssembly ok)`, demo mod loaded. bh_boot.py prints FAILED only because its expected "event hooks ... player update ok" now reads "update ok (the player update: the hub's "behaviour")". |
| C1/C2 attack_speed 2 | **PASS** | Simon whip state 23 0.31 -> 0.14 s, sub-weapon 0.25 -> 0.13, crouch 0.33 -> 0.18; body sprite+32 = 2.0 only while attacking. |
| C4 no leak | **PASS** | sprite+32 1.0 while walking/jumping at k = 2. |
| C6 other characters | **PASS** | Soma X/Y 1.08 -> 0.52 s, B 0.61 -> 0.29; Alucard X 0.39 -> 0.19, B 1.27 -> 0.63; Charlotte X 0.53 -> 0.27, B 0.43 -> 0.19 (ctrl+608 0/1/2). |
| S1 speed 2 | **FAIL** | walk 90 px/s before and after on Simon, Soma, Alucard, Charlotte. |
| J1 jump 1.25 | **FAIL** | held jump peak 74.5 px before and after (all four); no `jump of player` line in hodproxy.log. |
| S3, C3, C7, H1 | NOT RUN | |
| Item events: boot with ELEF v6 (`--jump-boots`) | **PASS** | collision-shapes loaded (1 data), hooks 26 -> 33, no "off" line; the hub rows are not named in the log. |
| P1 field pickup (Jump Boots = consumable 13/64) | **PASS** pickup / **FAIL** boost | popup "Jump Boots" with its icon, both pairs taken; `first pickup` and `first item_use` (as a315903's script does); jump peak 74.6 / 73.9 px after the boots (no boost, as J1). |
| N1 ordinary consumable | **PASS** | Popcorn popup, taken as normal. |
| U1, P2 | NOT RUN | |
| Kit finding | note | with `--jump-boots`, the editor's Play export refuses any level holding Jump Boots: `collision_build_problem()` calls `hodmod.check(..., game_data=None)` and v6's item-icon-art overlay needs the data folder ("the game's data folder was not found (it holds data/gimmick/icon/icon00_item.dds)"). Patched in the kit only. |
| R1 test13 (Simon host, seat 13) attacks | **PASS** | X state 23 0.33 s (608 0), crouch, air, B throws (608 2). Seat 13 had no save row in this copy (nothing to clear). |
| R1 memory E = [entity+2504] | **PASS** | E[0] = 0xC6, E[3] = 0x2CA, E[20] = 0x10D. |
| R1 whip art | **FAIL** | zoomed captures: swing pose, no whip chain; stock Simon in the same copy shows the chain (whip_zoom.png vs whipctl_sheet.png). |
| R2 soma13 (seat 13) | **PASS** swings | X/Y 1.08 s (608 0/1), crouch, air, B casts; E[0] = E[1] = 0xC7; a purple slash arc beside the body (low confidence). |
| R3 re-seat (both on) | **FAIL** at seat 14 | Soma test character got id 14 (dlltest14 registered, E[0] = 0xC7): X/Y enter state 23 for ~0.02 s then idle; B works. |
| R1.1/R1.5, Soma gaps C1 (lobby menus) | NOT RUN | C2 skipped (free-motion header regen not in this DLL). |
| H5 part 2 named motion (h5b_motion_test13.lua) | **FAIL** | spawn `mute=true atk=19.006944656372`; then 439 x `enter from=1 motion=193` + `exit to=nil` in the same frame, 0 `update`; meanwhile ctrl+572 = 37 for seconds, x +120 px/s until a wall. No crash. |
| H6 host Nathan: setup / boot | **PASS** | `Nathan Graves (host) plays as id 13`, `nathan loaded (Lua yes, 0 WebAssembly, 4 data)`, dlltest13 registered, no "scripts stopped". |
| H6 body | **FAIL** | invisible at close zoom from the stage start (nbody_sheet.png); HUD shows Nathan's face. |
| H6 Tackle | **FAIL** | state 37 entered (slow input), dash 276 -> 522 px, then stuck in 37 for good (state time 44 s), input ignored, MP 100 -> 100. Held X: no spin. Y nothing, B throws. |
| Shop items, M5 check 5, test13 rest, Soma S2/S3/S5, Shield Rod fight | NOT RUN | handed back (runner long). |

# Game test results 2026-11-30 18:48-19:05 KST: M5 own shots after a2f44df (owner filter), user's "Check it now"

Copy `recomps\wrexxial\game_m5s` (assets junctioned) + kit `work\m5s_kit` (tools copied at a2f44df, its paths.json on
the copy; recomp checkout and rexglue SDK junctioned for the module build); DLL_M5sht rebuilt in the kit
(`m5_test_enemies.py ... shots`, the lob changed to `speed 12 angle 0` for the cap check), Play's copy exported by the
kit's editor server (stage09_99) and listed (`keep_listed`), started with `play_chapter --launch` (no mnk mode), ViGEm
pad + memory reads every ~10 ms (`drive.py`). Game closed by PID, server stopped by PID, kit and copy deleted (junctions
removed first), lock taken and released. Logs and scripts: side-session-notes
`local_876cf27e-...\m5_owner_filter_game_logs\` (run1-run4 + summaries).

| Check | Result | Evidence |
| --- | --- | --- |
| 0. The spit leaves the mouth and flies | **PASS** | run 1: the pen biter's spit starts at x 312.5 (mouth), v = -180, +0x2D5..7 = 1,0,1, flies to 288.4. run 2: the open biter's spit flies 829.4 -> 718.4 (59 samples). |
| 1. Hits end | **PASS** | run 2: spit `bca040` ends (k = 1, attack 0, v 0) at x 718.4 with the player at 698.6; HP 219 -> 207 on the next sample, object removed. |
| 2. Pass shots pass | **PASS** | the lob (walls pass, hits pass, speed 12) flies through the pen wall and the player (HP 231 -> 219) and ends by life at x ~2800. |
| 3. Walls end | **PASS** | spits end at x 288.3-288.4 (pen wall at x 256-272, the shot's box half-width 16), or at once when fired with the mouth against a wall (264.7, 275.7, 381.6). |
| 4. 600 px/s cap | **PASS** | speed 12: +0x64 reads -720 for one sample, then -600; +0x5C moves ~10 px a frame (244.6 -> 234.6 -> 225.6 -> 214.0 -> 204.1). |
| 5. Hit on the attack box | NOT RUN | |
| Control A: no filter (+0x2D5..7 = 0), mouth 24 px ahead | flies, ends at the player | run 3: 830.1 -> 719.2, HP 267 -> 255. |
| Control B: no filter, spit spawned at the body's centre (`at` 0) | **flies** (no death at spawn) | run 4: starts at 854.4 with the shooter at ~857, flies to 743 and on to the player. So the shooter's own body does NOT end the spit through s17, filter or not. |

**Conclusion.** Runner 3's "dead at the mouth (288,993)" was the pen's wall: that biter paces between two 2-tile walls
(x 256-272 and 384-400) and its mouth was against the left one, so "walls end" killed the spit at once. 595014d's s17
fix works (check 1). The owner filter of a2f44df is harmless (checks 0-4 pass with it) but was not needed: own-body
contact does not reach s17 in game (control B). Whether to keep or drop it is for the user / Enemy Maker session.

# Game test results 2026-11-30 04:33-05:29 KST: proxy boots, Shield Rod hang, axe/Dead Warrior, charhost seat 13 + H5 smoke, Soma reads and host S6, Clear Save group 4, M5 shots (runner 3)

Copy `recomps\wrexxial\game_r3` driven by a kit `work\r3_kit` (runner 2's kit_setup/drive scripts; kit tools copied at
04:34; drive.py and every kit script under the checkout's `.venv` Python 3.15, ViGEm pads under py -3.12). Proxies:
the dev build `work\behaviour_dev\out\proxy\dxgi.dll` (md5 f5141115, 03:27) for items 1-4, the release build
`tools\bin\hodproxy\dxgi.dll` (03:23, sha256 5C43776E, md5 a46829d5) for its boot, and the H5 build
`work\behaviour_dev\out\h5_proxy\dxgi.dll` (md5 8e88b772) for everything with the character host. Games closed by
PID, the kit's editor server (8861) stopped by PID, kit and copy deleted; `recomps\wrexxial\game` untouched (its
dxgi.dll is a46829d5, put there by another session). Captures and logs: the runner's scratchpad.

| Check | Result | Evidence |
| --- | --- | --- |
| Proxy boot, dev f5141115 (33dcef4 + 766d954 + 20e42d3) | **PASS** | features self-check passed (shield-rod 14 hooks), extra lists `dlltest12-15`, chapter 1 in 10.6 s. |
| Proxy boot, release 03:23 (tools\bin) | **PASS** | chapter 1 in 10.4 s, responding at 35 s, log clean. |
| Shield Rod hang test (COLLISION_LOCK_ANALYSIS §8) | **PASS (no hang), low stress** | compiled shield-rod mod, Alucard with rod on X and Leather Shield on Y (runner 2's save), 10 min pad loop: responding at every 15 s check for 640 s, frames changing, 65 casts logged; 0 `state lock busy`, 0 `collision lock was held 20 ms`. The camera stayed on the overview and Alucard took 1 hit, so few hit callbacks ran: a zoomed-in fight among enemies (two players) is still owed. |
| Mod save boot (MOD_SAVE §8b.9 check 6) | **PASS (boot, exit)** | the start made `user\hodmods\_profiles` + `store.lock`; the game booted and ran with them, left alone at exit; `store: on (hodstores 1 ...)` with the H5 build. No save commit in that run. |
| Axe Knight copy's thrown axe (766d954) | **PASS** | `axe of axe_am.090 draws from DLC13:data/opd/enemy/axe_am_090/2iaxe_am.opd`; hue-180 copy beside a stock Axe Knight, full-res crops: the copy's axe has cream edges and a teal haft, the stock one blue-silver edges and a red haft. |
| Dead Warrior vy_keep (766d954) | **PASS** | copy beside its own AI, `every 2: jump 48`, 60 s: 27 jumps, every rise 48.1-49.9 px (before: 28/39/46/24), 23 with state 2 inside the air time. The skid not looked at. |
| H5 boot (8e88b772) | **PASS** | `behaviour: engine api 1 (Lua 5.4.9, wasm3 28ecb9af)`, `self-check passed (Lua ok, WebAssembly ok)`, store on. |
| Charhost test13, seat 13 Simon host (Mod Loader Start built and placed the host) | **PASS** boot, stage, movement, hits; **FAIL** attack | `registered data/player/dlltest13.dll`, `1 host character(s)`, the script's `on the Simon host, seat 13`; chapter 1 as character 12, Simon's art, HUD 300/100; jump 11/14/16, double 12/13/15, landing 17/18; HP 300 -> 288 from zombies. **X, Y and B give no whip and no attack** (ctrl+572 stays 1), while stock Simon in the same copy whips on X. Death/revive, select-list walk, status page, save/reload, seat-14 re-seat: NOT RUN. |
| H5 smoke (h5_smoke_test13.lua) | **mostly PASS** | spawn line `character=test13 seat=13 walk_base=90.0 atk=nil grounded=true local=true`; 12 enters (`update n=1 vx=120.0`, `strike ok`), ctrl+572 = 37 in the slides, +54 px each; only 2 `exit to=1` against 9 `exit to=nil`: zombies kept hitting (HP 282), so most slides were cut by a hit (item 6's case); re-entered 15-100 ms after a nil exit. No `seat 13 ... off`, no `scripts stopped`. |
| Soma S1 (layout) | **PASS** | ctrl+0 0x83092E50, +528 0x83, +344 9, +348 0, +340 1, +596 1, body+316 90.0, jump+28 -290.0, ctrl+708 580.0; zero slot ids exactly 0, 29, 40-52. |
| Soma S11 (states) | **PASS** (ledge, water NOT RUN) | crouch 7/8/9 (+308 1), jump 11/14/16, double 12/13/15 (+598 1), jump-kick 22 (+308 3), landing 17/18. |
| Soma S9 (movement fields) | **PASS** (persistence NOT RUN) | 180.0: walk 61 -> 153 px/s; -400: peak 75 -> 119 px; 1160: peak 39 px, air 1.25 -> 0.52 s. |
| Soma S4 (hurt kind) | short sample | 2 hits, both kind 1 -> state 26; no 13. S2, S3, S5 NOT RUN (souls/weapons). |
| Soma host S6 (he81044bd) | **PASS** 1-3, movement; **FAIL** attack | registered; listed last in the select list as "Soma Cruz" with the placeholder art; ctrl+0 0x85702E50, entries 143/144 0x85721468, stub 3860000D 4E800020; the shared `li r3,1` is at **0x8571CC10** (the note's 0x8570CC10 is zeros), unchanged. Movement as stock. **X standing / crouching / in the air gives no 23/24/25** (memory-set start and a real lobby start); stock Soma gives 24 and 23. Its Offensive Gear is not empty (Axe on X/Y, Skeleton, Tailcoat). Hits/death NOT RUN. |
| Clear Save group 4 (Nathan) | **PASS** | `act: ['nathan']`; lobby: Nathan's second colour + Mercury unequipped, saved on leaving the Main Menu; options list `id 12 (Nathan Graves): equipment, mastery points, play time, counters and colour reset`; `clear seat:12` changed 16 bytes (703-755, 9779, 13012), backup written; after it: default colour, Mercury on RB again; Soma kept (kills 2, 0:04:33); start as character 0 fine. The "unsaved data" Yes/No box ignores pad and keyboard: a mouse click on Yes works. |
| M5 own shots after 595014d, check 2 (pass shots pass) | **PASS** | DLL_M5sht rebuilt from the kit; the slow lob hit the player (303 -> 291) and flew on to x 31. |
| M5 check 1 (hits end) | **FAIL (new symptom)** | every spit object is dead from its first read: at the mouth (288,993), +0x1F0 = 1, +0x208 = 0, velocity 0: it never flies (before the fix it flew on past the player). Checks 3-5 NOT RUN. |


# Warp mirrors: automatic one-way and "Enter" door (2026-11-30 04:18-04:33 KST, the warp-mirror session)

Copy `recomps\wrexxial\game_hw` + kit `work\hw_kit` (copy deleted after), dev hub proxy from d61ea47's tree
(work\hiddenwarp_dev, md5 792dd20d...), `HOD_FEATURES=hidden-warp`, no mnk, ViGEm pad, memory reads of both mirrors
(vtable 821E7908). Level: test_level without enemies, an AUTO mirror at 400,735 -> 1000 (mode 1) and a DOOR mirror at
1600,735 -> 2200 (mode 1). Script: side-session-notes local_5827b28d...\warp_mirror_check\hw_game.py.

| Check | Result | Evidence |
| --- | --- | --- |
| Boot (d61ea47 hooks 82461BF8, 825A0E88) | **PASS** | Log `features: on (hidden-warp: 4 hooks; 4 hooked functions ...; self-check passed)`, `hidden-warp: a hidden warp mirror was set up`. |
| Automatic mirror warps on entry, no button | **PASS** | Walking right only: the AUTO mirror left idle 3.5 s in (+0xE4 2 -> 4 -> 5 -> 6 -> 2, +0x1B4 2 -> 3 -> 0), no RT pressed, no prompt in the frame mid-warp; log `an automatic warp mirror started a warp`; camera at the destination. |
| One way | **PASS** | At the destination (1000) and later at 2200: both mirrors idle with +0x1A4 = -1, no prompt, nothing starts. |
| Door prompt reads "Enter" | **PASS** | Frame at x 1600: prompt "[RT] Enter" (not "Enter mirror"); log `a door warp mirror's prompt reads Enter`; RT -> warp states 4/5/6, back to idle 1.3 s later at 2200. |
| Neither drawn | **PASS** | No mirror picture at 400, 1000, 1600 or 2200 in the frames (scratchpad hw_1..hw_5.png). |

# M5 attack box and own shots (2026-11-30 03:32-03:54 KST, the M5 fix session)

Copy `recomps\wrexxial\game_m5` + kit `work\m5_kit` (both deleted after), release proxy from HEAD (with 07c6b60), Play
of zz_test_m5_attack.json / a shots variant through the kit's editor server; memory reads (m5_bite_walk.py,
m5_shots.py), ViGEm pad. Details: FROM_SCRATCH_ENEMY_DESIGN.md "Game test 2026-11-30".

| Check | Result |
| --- | --- |
| Attack box registered during the bite | **PASS**: 0x40000001, power 14, mirrored with the facing |
| 3. a bite hurts in front of its mouth | old test enemy **FAIL (geometry)**: box 825..843, player hurt box 846.6..854.6 (8 px wide); player stepped into it: −12 per bite. Rebuilt with a box reaching into the body's front: **PASS**, −12 every bite with the player standing still (279 → 183) |
| Touch off / body hit | PASS (no hurt between bites) |
| Own shots boot | **FAIL → fixed**: crash at boot (the staged `data/enemy/own/…/dllshot<5>.xex` loaded by the "dllshot" boot scan); after `ownkind.staged_name` the game boots and registers `dll/shot/dllshot<5>.dll` |
| Shots fly / draw / mirror / speed / angle | PASS: (−180, 0) for speed 3; (−56, −21) for speed 1 at 20°; mirrored when flying right |
| Shot hurts | PASS: −12 from a ranged spit |
| Ends at life | PASS (1.5 s, 4 s) |
| Ends at a wall | likely PASS (ended within 0.2 s at the pen's pillar) |
| "hits end" | **FAIL**: the spit hurt the player and flew on to its life's end |
| "pass" | PASS (lobs flew through the player) |
| 600 px/s cap, a hit on the attack box | not run |

# Game-test queue update (2026-11-30 03:40 KST, runner 2 stopping: long session)

Lock order now: M5 attack-box fix (reserve-16, until ~04:22), then BG3 "Monday test window" (~60 min, coordinator 5);
the warp-mirror session (local_95fef033) runs its own d61ea47 boot + in-game check in its own slot. New requests,
added before the list below:
1. Proxy boot, tools\bin build 03:23 (33dcef4 collision-lock fix + 766d954 axe part): alive ~25 s; neither
   "bcx: the Axe Knight's thrown axe is not as the tools know it" nor "bcx: halfh's skid is not as the tools know it".
2. Shield Rod hang test (COLLISION_LOCK_ANALYSIS.md §8): unblocked by 33dcef4. Equip from the lobby menu (recipe
   below), ~10 min against enemies; grep "shield-rod: state lock busy in" and "hubcore: the collision lock was held 20 ms".
3. Mod save 20e42d3 boot (dev proxy work\behaviour_dev\out\proxy\dxgi.dll, 03:27 md5 f5141115, marks `hodstores 1`
   and `hodplayermodule dlltest12-15` present): plain boot with a behaviour mod listed -> "store: no stores.txt: mod
   save data off"; with the Mod Loader's stores.txt -> "store: on (hodstores 1; root ...)", "store: profile
   B13EBABEBABEBABE" after Start, <root>\hodmods\store.lock(+.info), save loads/saves, clean exit.
4. Charhost seat-13 test character G1 + H3 steps 2-4 (`charhost_test13_g1_h3_steps_2026-11-30.md`; Start now places
   the host, c26a196: no place_host by hand) + the seat-14 re-seat check (local_715b2896's note: a second host mod
   whose UUIDs sort first -> test character on id 14, dlltest14, `character test13 14 simon`). After BG3's slot.
5. Axe Knight copy colours + Dead Warrior `every 2: jump 48` (axe_part_proxy_brief.md).
6. H8 Soma S1-S5 reads (charhost_h8_soma_checks_2026-11-30.md), not urgent.
Results of 1/2/5 go to coordinator 5 (local_876cf27e), not the archived proxy session.

# Game tests still queued (2026-11-30 03:35 KST, after runner 2's slot)

Still to run, by the coordinator's priority:
1. Clear Save Data Options, the other groups: 1-3 (custom chapter records / cleared marks / music: needs an
   installed custom chapter with a record; the save had records only at 12 and 30, neither installed), 4 (Nathan:
   the kit's `drive.py start nathan` gave `act: []` and "Nathan is not in this game": find out why first), 6 (kills),
   7 (store). Group 5 and the "game running" refusal PASS (below).
2. H2 C5 (a) persistence of body+316 over a room change, an equipment change, a hurt and a death/revive; C7 walking
   off a ledge; C2's select menu walked by hand (play_chapter set the character in memory).
3. Survival arena solo + two-arena pick; Ectoplasm rows 7/8 look; behaviour proofs' open checks; Tackle step 4.
4. After the proxy's collision-lock fix: the Shield Rod hang test (COLLISION_LOCK_ANALYSIS.md §8).
5. M5 bite retest after the fix session's change (local_09a13234).
How the runners did it: a kit = a copy of tools\ whose Mod Loader and editor point at a game copy;
`play_chapter --launch '[exe, --user_data_root=...]'`, **never `--mnk_mode`**, ViGEm pads with the game window
focused first (wait ~2.5 s after plugging the virtual pad or the first press is lost; system message boxes sometimes
need A twice); level checks: the editor only for `/api/export`. Lobby menus by pad: pause > Exit Game > Yes goes to
the title; Single Player > Main Menu > Offensive Gear is the equipment list; lobby equipment changes are saved to
savedata.dat at once (memory-only inventory writes are lost when the round is left).
Runner 4 (2026-11-30): Play's fast start copies the kit's `tools\bin\hodproxy\dxgi.dll` over the game copy's
dxgi.dll, so put the proxy under test there in the kit too; RS cycles the camera zoom (medium, close, whole map); the
first virtual pad often reaches nothing: plug it again until a short walk moves the player.

# Game test results 2026-11-30 03:05-03:32 KST: H2 Simon checks, Shield Rod from the menu, proxy 07c6b60, Clear Save (runner 2)

Copies `game_gt` (kit `work\gt_kit`, release-flag proxy built from HEAD d9a655e's tools/hodproxy via `git archive`,
md5 6d11d6be..., so 07c6b60 inside) and `game_bhproof` (`bh_proof.py setup`, the dev proxy
`work\behaviour_dev\out\proxy\dxgi.dll` md5 68c1103e as found, built 03:09 from the working tree). Games, the kit's
editor server (8851) and a Mod Loader server (8852) closed by PID; both copies and the kit deleted; `game` untouched
(dxgi md5 ef9420b9). The user was at the PC and took focus a few times.

| Check | Result | Evidence |
| --- | --- | --- |
| H2 C7 states (stock Simon, ch 1) | **PASS** (ledge NOT RUN) | ctrl+572 / ctrl+308 every 10 ms: stand 1 (0); walk start 2/5, walk 3, stop 4 (0); Down 7 -> 8 crouch, up 9 (+308 1); jump 11 (2) -> 14 -> 16 (3); double jump 12 (2) -> 13 -> 15 (3); kick (Down+A late in the double jump) **22 (3)**; landing 17 / 18 (0); landing with Down held 19 (1); pushing a step 26; landing in water 21. Walking off a ledge not done (no ledge found near the start). |
| H2 C5 movement fields | **PASS (a, b, c)**; one stock value differs | Stock: body+316 = **90.0** OK, [jump]+28 = **-290.0** OK, ctrl+708 = **580.0** (template says 313.6). (a) 180.0: walk distance in the same 1.4 s press 116 -> 203 px and 107 -> 210 px (1.75-1.97x; steady speed ~70 -> ~130 px/s); still 180.0 after ~2 min of walking and jumps (room change, equipment, hurt, death NOT RUN; a new stage starts at 90). (b) -400.0: peak 75 -> 129 px. (c) 1160.0 (2x stock): peak 75 -> 39 px, air time 1.22 -> 0.67 s: gravity. |
| H2 C8 in_water | **PASS** | Level `zz_test_triple_water` (water column x 2144-2431) via the kit editor's `/api/export`: ctrl+724 = 1 exactly from x 2144.3 to 2144.0 on the way back, 0 elsewhere; in water jump + **two** air jumps with ctrl+598 staying 0 (free); out of water +598 = 1 after the air jump. Walking in water ~45 px/s. |
| H2 C2 def model folder | **PASS (unused)** for lobby + stage | player_simon.def +0x7C `simon/p_simon` -> `simon/p_nobody` on the copy: boot, lobby (Simon's name card) and stage fine; Simon draws exactly as with the stock def (same sprite, compared side by side, scratchpad c2_jump.png / c2_base.png); states run. The select menu was not walked by hand (play_chapter sets the character in memory); there is no status screen in a round (user). Def restored after. |
| Shield Rod compiled, rod + shield equipped **from the lobby menu** | **PASS** | `run sr-compiled`, left the round, Alucard > Main Menu > Offensive Gear: Shield Rod on X (ATK 4 -> 19), Leather Shield on Y. In the stage, hold Y + tap X / hold X + tap Y: `shield-rod: cast the Leather Shield spell for 10 MP (90 left)` x3 (of 4 tries), HUD MP 90, spell flash at Alucard (scratchpad sr_cast.png). So the 02:49 failure was the memory-written equipment. |
| Shield Rod Lua (`run sr-lua`), same equipment | **PASS** | `proof-shield-rod ... main:464: shield-rod: cast the Leather Shield spell for 10 MP (90 left)` x2 (of 3 tries), the same text as the compiled one; sound bank queued; budget peak lua 473/1000000. `sr-summary` saved both logs (out\sr_log_sr-*.log). |
| Proxy 07c6b60 boot (own shot module line) | **PASS** | No M5 shot module is built yet, so a stand-in: harmonyrecomp_dllshotCerbs.dll copied as `modules\harmonyrecomp_dllshotm5tst.dll`, line `module dll/shot/dllshotm5tst.dll|dllshotm5tst.dll|modules\harmonyrecomp_dllshotm5tst.dll` (not a CotM kExtra name), direct start: `hook ... (1 module(s) to add)`, `modules: registered dll/shot/dllshotm5tst.dll -> ...harmonyrecomp_dllshotm5tst`, no refusal, responding at 45 s. (Through drive.py/play_chapter the start re-synced modules.txt and dropped the line, as the last runner noted.) |
| Clear Save Data Options, group 5 (mod items) | **PASS** | Save from the lobby equip above (Shield Rod owned + on X). The loader's own `clear_options` (kit code, direct call): "Shield Rod (Alucard): items taken out of the inventory (weapon 160); 1 equipped slot emptied, and their mastery points reset"; `clear_selected` changed exactly 2 bytes (0x4BB = 0x3E8+211: 0x13 -> 0, 0x67 hand slot 0xD3 -> 0), backup written. In game (with the shield-rod feature on): the list shows Alucard Sword x1 and Leather Shield (still equipped on Y), no Shield Rod; X slot empty (Bare Knuckles). |
| Clear Save: game running | **PASS** | with the copy's game up: `game_running: true`, and the clear refused: "close the game first (it keeps its packages open)". |
| Clear Save groups 1-4, 6, 7 | **NOT RUN** | see the queue above. |

# Game test results 2026-11-30 02:49-03:20 KST: Enemy Maker M5 attack box, Shield Rod compiled (user watching)

| Check | Result | Evidence |
| --- | --- | --- |
| Enemy Maker M5 Biter (own attack box, touch off) | **FAIL (step 3)**; steps 1, 2, 4 (body), 5 PASS | Full table: side-session-notes `local_5827b28d-...\m5_attack_box_results.md`. DLL object +476 = 0x40000000, byte +17432 = 1; touching its body never hurt (HP 303 for 20 s at a time); hits on its body did damage and it died (user confirmed); **the bite plays but never damages the player**, also with the player in front of the mouth (user tried it by hand too). The M5 session (reserve-12) was gone, so the result is in the notes for the coordinator. |
| Shield Rod compiled (`bh_proof.py run sr-compiled`) | **INCONCLUSIVE** | Feature on (`shield-rod: 14 hooks, 2 thunks ... self-check passed`, rod item 211, sound bank queued). Rod 211 and shield 154 written into Alucard's live hand words (0xD3, 0x9A); held Y + tapped X, held X + tapped Y (the user: "Usually X and Y on pad"), then B/RB/LB pairs: **no cast line**. Likely the equipment: written to memory, not equipped from the menu (the feature shipped and worked in 0.5.0). Lua side not run. Next try: equip rod + shield from the in-game menu with the pad. |
| Clear Save Data Options (098e753) | **NOT RUN** | needs a save built up by playing first (custom chapter records, Nathan played, mod items, custom enemy kills); left for a longer slot. |
| Character host H2 Simon checks (C7, C5, C8, C2) | **NOT RUN** | queued (low priority). |
| Shield Rod hang test | waiting | for the proxy session's collision-lock fix. |

Rule from the user during this slot: no keyboard/mouse mode (`--mnk_mode=true`, which the editor's Play adds) for
test launches; ViGEm pads only, the game window focused first.


# Game test results 2026-11-30 02:31-02:50 KST: glyphs after C1, Skeleton Bomber bomb height, hidden warp mirror

Same proxies as above (dev behaviour build for glyphs via `bh_proof.py`, copy `game_bhproof`; release-flag build in the
test kit `work\gt_kit` -> copy `game_gt` for the rest; editor server of the kit on port 8834). All closed by PID and
deleted afterwards.

| Check | Result | Evidence |
| --- | --- | --- |
| Glyphs at their numbers after C1 | **PASS** | `bh_proof.py setup`: the Mod Loader's own numbers `glyphs/refectio 8`, `glyphs/arma-custos 9`; `run compiled`, Shanoa, HP set to 150, B: `refectio: cast at level 1: 64.1 HP over 20 ticks`, HP 150 -> 175 in 8 s, MP 100 -> 77. (`arma-custos: no art (data/opd/skill/acx/p_acx00.opd is not there)` as at the boot check; not cast here.) |
| Skeleton Bomber bomb height (30eeda8) | **PASS** | Play of `zz_test_catacombs.json` with cotm-enemies on. The bomber stand-in (object +0x30 = its module vtable 0x87D01D84): position +0x58/+0x5C = 771.9, 1184 (feet on the floor), the player as it sees it +0x60/+0x64. Two throws read from memory: bomb object +0x2C/+0x30 first at 80.0, 1160.0 and 81.4, 1160.0 with the bomber's feet at 94.0/95.4, 1184.0: 14 px in front and **24 px above the feet** (feet - 24 as the fixed code; before the fix 1168), then rising (1157, 1155). (Our position writes to the player don't stick: the bomber walked up to the player by itself.) |
| Start-wait note (30eeda8, Mod Loader) | not a game check | covered offline by `test_start_wait.py` check 12. |
| Hidden warp mirror in game (fcc9283) | **PASS** | Level: test_level without enemies, a hidden warpMirror at 300,735 (to 900, mode 1, word 3 "HIDE") and a normal one at 600,735 (to 1100). Log `hidden-warp: a hidden warp mirror was set up`, features self-check passed. Frame: pictures at x 600 and 1100 only, none at 300 or 900. The prompt is **"RT Enter mirror"** (right trigger, not Up). RT at the normal mirror: pulled in; RT at the hidden mirror (x 310): player at **900** 0.4 s later. Scratchpad warp2.png, warp_prompt.png. |
| Shield Rod compiled vs Lua, CotM behaviour API §5, Survival arena, Ectoplasm rows, behaviour proofs, Tackle step 4 | **NOT RUN** | CotM on the API needs plan part G (the three behaviour mods), not built yet. Shield Rod: driver ready (`bh_proof.py sr-setup`, `run sr-compiled` / `sr-lua`; rod 211 in hand 0 = X, a shield in hand 1 = Y, hold Y + press X; shields 143-155 in shield-rod.dat), not run in this slot. |


# Game test results 2026-11-30 02:17-02:50 KST: Nathan's Tackle fix, G2 boot, music edit after import (user at the console)

Main at 1d560e0, release-flag proxy built from 7e32aee's unchanged tools/hodproxy (md5 281b93ef). Copy `game_gt` driven
by a test kit `work\gt_kit` (a copy of tools\ whose Mod Loader and editor point at the copy; scratchpad kit_setup.py,
drive.py, tackle.py, bootmods.py, music.py). Both were deleted afterwards; `recomps\wrexxial\game` untouched. Game and
the kit's editor server (port 8833) closed by PID.

| Check | Result | Evidence |
| --- | --- | --- |
| Nathan at seat 12 (S2-S8) into a stage | **PASS** | Mod Loader start of `nathan` (the host library rebuilt by the start), play_chapter character 12, chapter 1 in 10.8 s; HUD with Nathan's portrait (scratchpad nathan_stage.png); `nathan-dss: character 12 ... cards 1741/1753/1742`; walking, crouch, attack, dash all reacted to a virtual pad. |
| Tackle after an MP refusal (74b5431), NATHAN_KNOWN_BUGS_ANALYSIS §1 steps 1-3 | **PASS** | Input down, down-forward, forward + X on a ViGEm pad; MP (stats +8) and state (player +572) read every ~15 ms. MP 25 -> 10.4, state 37, dash 245 px (before the fix: 30 MP and no dash). MP 14 -> refused (state 23, no MP taken). MP 25 right after that refusal -> dash again (211 px). From 100: three Tackles 15 MP each (100 -> 85, 90 -> 76, 81 -> 67; those three at the left wall, so no travel). Step 4 (Pluto + Manticore / Serpent) NOT RUN. |
| Character slots G2, boot half: a module at 0x85700000 | **PASS** | Seat-13 host library built from Alucard's official module (1d560e0: official_clone + find_id_vtable; id 2 -> 13); its `modules.txt` line added after the start setup, direct start: `hook ... (2 module(s) to add)`, `registered data/player/dlltest12.dll` and `registered data/player/dlltest13.dll`, features self-check passed, alive 35 s, all responding. Note: the Play path's package sync rewrites modules.txt and drops a library no installed package brings, so this needs the direct start. |
| G2, stage-load half | **NOT RUN** | the game loads dllTest13 only for a character whose def names Test13 (a seat-13 def-clone character: G1). |
| Music pack edit heard after the Mod Loader's Update (315ec75) | **PASS (volume), PASS (loop)** | `edit_test_packs.py base` -> Add + Install = HoDMusic_62, verify 7.80 -> 38.40 s, sound byte 90; the editor's Play of test_level with Stage music BGM_U_EDIT_TEST (stage31_99). Meter 50 s: median peak 0.075 (max 0.147), envelope period ~30.4 s (autocorrelation r 0.60; the meter's real step is 0.262 s). `edited` -> the list showed `changed: true`, Update (music_install of the same entry) kept package 62, verify 2.00 -> 12.00 s, sound byte 45. Second run: median 0.014 (max 0.034), 0.19 x the base (about -14.5 dB; -12 dB expected, the two loops play different parts of the track), envelope period ~9.95 s (r 0.81, harmonics at 19.9 / 29.9 s). Meter files: scratchpad meter_base.txt / meter_edited.txt. loaded_banks.py printed the job table without names. |
| Skeleton Bomber, hidden warp mirror in game, glyph casting after C1, CotM behaviour API, Shield Rod compiled vs Lua, Survival arena, Ectoplasm rows, behaviour proofs, Tackle step 4 | **NOT RUN** | each needs its own level or mod setup; left for the next slot. |


# Game test results 2026-11-30 01:38-02:00 KST: owed checks after the night's offline work, Wrexxial v0.6.0 (user's OK in chat ~01:40, relayed by the coordinator)

Main at 7e32aee. Both proxies rebuilt from that tree (tools/hodproxy clean): the dev build with the behaviour engine
(`work\behaviour_dev\build_proxy.cmd`, md5 3e69b684...) and the release flags (REDIRECTS + HUB, built into the
scratchpad, md5 281b93ef...). Copies `game_bhboot`, `game_relboot`, `game_gt` (and a test kit `work\gt_kit`: a copy
of tools\ whose Mod Loader points at `game_gt`) were all deleted afterwards; `recomps\wrexxial\game` untouched.

**The Windows session was disconnected** (`quser`: state `Disc`, no foreground window, LogonUI running). The game
starts, runs its guest code and answers `Responding`, and the proxy's fast start skipped the logos and pressed Start on
the title ("Start pressed on the title (after 171 updates)"), but the lobby screen byte stayed 0 (title) for 90 s and
PrintWindow grabs were black. play_chapter then needs window focus for its keys, which a disconnected session can't
give. So **nothing that needs a stage could run tonight**; only boot-level checks did.

| Check | Result | Evidence |
| --- | --- | --- |
| Dev proxy boot (behaviour engine, S5 + CotM A-D + upkeep) | **PASS** | `bh_boot.py 45`: engine api 1 (Lua 5.4.9, wasm3 28ecb9af), self-check passed, demo Lua + WASM loaded, 1 of 1 mods, `features: on (behaviour: 23 hooks, 8 thunks; ... self-check passed)`, 15 samples all responding. The script printed FAILED only because its expected line `... update ok, player update ok` is stale: hodproxy.cpp:4252 now logs `... update ok (the player update: the hub's "behaviour")` (moved to the hub on purpose). `bh_boot.py`'s WANT list needs that line updated (not changed here). |
| Release proxy boot (no mods) | **PASS** | direct start, 40 s: `extra lists: hodplayermodule dlltest12, hodplayermodule dlltest12-15, hodshotmodules cotm`, runtime 6AF3B5DA match, 13 samples all responding. |
| Release proxy boot with every tool mod on (Mod Loader start setup of nathan, glyphs, familiars, shield-rod, cotm-enemies, collision-shapes, both Charlotte mods, time-limit) | **PASS** | 40 s alive, 13/13 responding. `features: on (refectio 3, arma-custos 4, familiars 8 + 2 thunks, collision-guard 3, nathan-dss 22, card-icon 6, hidden-warp 2 hooks; 33 hooked functions; self-check passed)`; Extended collision self-check 1,596,036 comparisons equal; redirects 63 files; 8 modules registered (7 CotM shots + `data/player/dlltest12.dll`); `nathan-dss: character 12, player vtable 836C28E8, whip item 196, cards 1741/1753/1742`; `card-icon: frames 180/181 for characters 12, 2, 0, 0, 0`; glyphs at 8 / 9 (`refectio: glyph 8`, `arma-custos: glyph 9`). Notes: shield-rod was on but not in the start's act list (no "off"/"also" entry printed: probably left out by a conflict with familiars; not checked); `arma-custos: no art (data/opd/skill/acx/p_acx00.opd is not there)`. |
| Hidden warp mirror boot | **PASS (boot only)** | hidden-warp's 2 hooks in the features line above, self-check passed. In-game: NOT RUN (session). |
| Glyphs at their numbers after C1 | **boot only** | the start gave 8 / 9 and the proxy read them; casting in a stage NOT RUN. |
| Nathan at seat 12 after S2-S8 | **boot only** | his host library was rebuilt by the start (cache key changed) and registered; nathan-dss / card-icon settings read as above. Playing him (cards on item slots, triple jump v5, jump kick v4): NOT RUN (session). |
| Character slots G2 (module at 0x85700000) | **NOT RUN: no seat-13 module can be made yet** | `playerhost.build(seat=13)` needs a plain XEX whose id function is `li r3,<id>; blr` at the template's vtable entries 143/144: the only such template is Nathan's Simon clone (xexclone + Dana's patches, fixed 0x836C.... addresses, S9). An official module (dllAlucard.dll) is a compressed XEX ("the module's PE image is not plain") and enemyclone.clone refuses its 0x90000 image (MAX_IMAGE 0x80000). G2 needs a seat-13 test module recipe first (S10 / G1 work). |
| Nathan's Tackle after an MP refusal (74b5431) | **NOT RUN** | added at 02:00; the session showed `Active` (RDP) for a moment, so the lock was taken again 02:00-02:08 and the kit rebuilt, but it was `Disc` again by the time the game window came up (same "never got the focus" stop). Check as written in NATHAN_KNOWN_BUGS_ANALYSIS.md "Game test that confirms it". Note for whoever runs it: the Tackle's command input isn't written down anywhere I found (the row in martialartsset holds it); the doc's steps assume it is known. |
| Skeleton Bomber bomb height + Start-wait (30eeda8); CotM behaviour API §5; Shield Rod compiled vs Lua; Survival arena; Ectoplasm rows 7/8; behaviour proofs' open checks | **NOT RUN** | all need a stage (session disconnected). |

# Game test results 2026-11-29: custom enemy sounds + `attack own` entries, Wrexxial v0.6.0 (20:56-21:15 KST, user's OK)

Dev proxy from the scratchpad (bp.cmd), copies recomps\wrexxial\game_snd / game_atk (removed after), scripts run_snd.py
and run_atk.py here. Two bugs found and fixed during the runs (both in code the reviews had passed):
- the cue-play gate words: the research gave 825993B0's three words as consecutive; there is a null test between them
  (+0x18, +0x24, +0x28): the proxy turned own sounds off ("not as the tools know them"). Fixed in hodai_sound.h.
- the game's sound lists live above 0xE0000000, which the SDK maps 0x1000 further on (REX_PHYS_HOST_OFFSET, as
  collshapes.h GA): the "ready" test never matched. hodai_sound.h host(); the module's mount read through REX_LOAD_U8.

**Own sounds, base-game copy (Imp, only my AI, two 0.4 s tones every 1 s): PASS.** Proxy log: bank asked for once
(`DLC13:\data\sound\VX_ENEMY_B_imp_090`), "ready", each play a handle (001A0001...). Memory: the sound-bank list holds
`DLC13:\data\sound\VX_ENEMY_B_imp_090.xsb` and the wave-bank list the .xwb (names as hodai_sound.h expects). Audio peak
meter (8-16 s): 46 % of samples above 0.2 (max 0.33) vs the control run without the sound lines 0 % (max 0.147).
**Own sounds, DLC clone (DLL_FCzombi clone DLL_ZSnd1, module engine c16286acf1d3): PASS.** Banks VX(J)_ENEMY_C_ZsNd1 in
the package (the per-package case flip of its game name), meter 46 % above 0.2, max 0.33 (same pattern).

**`attack own`, all 18 classes: code words PASS** (no "not as the tools know it" line in 5 runs). Behaviour, from each
copy's state field read every frame against the script's request times (wait 3, then every 6 s):
- PASS (the attack state entered at the request): frdm 1 (0x8231EE40) / 2 (0x8231E478); sedm 1 (0x823503F0, back to
  hover); troop 1 (0x823651A8) / 2 (0x82365880); oferia 2 (state 4); boosk 1 (sub 1-2-3-0; needs Spit on); syoku 1 / 2
  (+0xF3F5 / +0xF3F6 set and taken); snip0 1 (state 3); succ 1 (state 3); wdrag 1 (3) / 2 (4); disk00 1 (3); cyupa 1 (6)
  / 3 (7); grasha 1 (6); majo 1 (3) / 2 (2); maze 4 (cast, state 3); amala 1 (8) / 2 (9); minoHD 1 (3) / 2 (4) / 4 (6).
- Refused as designed: harpy 2 (not carrying), maze 1-3 (its part bytes read 0), boosk without Spit.
- Not reached in these runs: sakyu 1 (she unmasks only when hit), snip0 2 (needs its wary state 4), cyupa 2 (requests
  fell where its start condition was off), majo 3 (unclear), minoHD 3 (both requests fell inside its own attacks).

Restored: recomps\wrexxial\game untouched (copies only); the test module DLL_ZSnd1 and its approval entry removed;
game closed by PID, editor servers were in the test processes.

# Game test results 2026-11-22: part 34, 0.4.0-ALPHA rebuilt proxy 789e31c6 boot check, Wrexxial v0.6.0 (20:34-20:38 KST; stopped on the user's word)

- **Collision OFF (editor's Play of a plain level): PASS.** Stage reached ("started stage31_99 in 10.6 s"); the game's dxgi after Play = 789e31c6674f7f1c5dbc0ff8f4e6e7f5; proxy log: hodproxy 2, "modules: ... match", "RegisterRecompiledModule hooked", "baseclones: stage hook in place"; **no "collshapes" line**. (My runner first watched a short-lived harmonyrecomp PID 25392 and reported "alive: False"; the real game, PID 37496 from recomps\wrexxial\game, kept running until I closed it by its PID.)
- **Collision ON (run_coll short): partial PASS.** dxgi after Play 789e31c6; "collshapes: on (self-check: 1596036 comparisons equal in 281 ms; ...)"; standing on 0x15: feet (546.5, **2344.0**). The game then closed itself in an orderly way at 20:36:46, about 29 s into the run (the runtime log ends with modules unregistered; no crash or exception line), before the 0x13 and 0x14 checks. No harmonyrecomp from game_fresh_v060 was running then or after. Not repeated (user: stop re-doing the collision test). 0x13 / 0x14 on this exact build: not measured (bd4ff976 and 6a78ff05, same source, passed them in parts 31-32).

Restored: recomps\wrexxial\game with no packages, hodmods and dlc_packages.txt byte-identical, dxgi 932d8ea9 as found. Server stopped, no game running.

# Game test results 2026-11-22: part 33, 168 retest (engine 1b48d0cdce10) + two-installs Play test, Wrexxial v0.6.0 (20:17-20:22 KST)

**Both PASS.** No crash.

- **168 (DLC clone gravity), PASS:** Grave Ghoul u4g7s rebuilt through the editor server's build (both recomps built; module JSON "engine": "1b48d0cdce10"). Gravity 0.5: stand-in +232 = 0.5, jumps rise 47.9-49.5 px, 0.54-0.56 s to the apex, 1.10-1.12 s in the air. Gravity 2.0: +232 = 2.0, rises 47.7-49.6 px, 0.26-0.27 s to the apex, 0.54-0.56 s in the air. The stock DLC zombie placed beside it was not read (my scan finds only the clone module's objects).
- **Two installs, PASS:** a game started from recomps\wrexxial\game_v060_tag with its own launch command (PID 39456), then an editor Play in recomps\wrexxial\game ("started stage31_99 in 10.5 s", its game PID 12092). The game_v060_tag game stayed alive through the Play and 5 s after it; both were then closed by their own PIDs. No game_fresh_v060 game was running before either start. Not covered: Play closing its own earlier game (none was running).

Restored: recomps\wrexxial\game (no packages, hodmods and dlc_packages.txt byte-identical, dxgi 932d8ea9) and game_v060_tag (hodmods, dlc_packages.txt, dxgi as found).

# Game test results 2026-11-22: part 32, 0.4.0-ALPHA release proxy check, Wrexxial v0.6.0 (20:03-20:07 KST)

**PASS.** Release proxy tools/bin/hodproxy/dxgi.dll md5 6a78ff05cfc35e26d070b550497d5b79 (Play's sync put it next to the game;
the game's dxgi read 6a78ff05 after each Play). No crash. Evidence: scratchpad gt15\slot1 (play_*), gt15\rel_coll.

| Check | Result |
| --- | --- |
| Extended collision OFF: editor's Play of a plain level (slot1.py run 1) | Stage reached ("started stage31_99 in 10.6 s"), alive 15 s more. hodproxy.log: hodproxy 2, fastplay armed, "modules: ... rexruntime.dll 6AF3B5DA 00D40000: match", "RegisterRecompiledModule hooked", "baseclones: stage hook in place", the fastplay hook lines; **no "collshapes" line**. |
| Extended collision ON: run_coll.py short on zz_test_collshapes | "collshapes: on (self-check: 1596036 comparisons equal in 281 ms; the cell read and the four probes run the ports; 0 of the 5 jumps span two pages)". Standing on 0x15: feet (546.6, **2344.0**). Right into 0x13: feet **635.22** (body 639.2, the quarter's edge 640). Landing on 0x14: feet (700.3, **2336.0**). |

Restored: no editor packages; hodmods and dlc_packages.txt byte-identical; dxgi.dll back to 932d8ea9 as found at 20:03.
Server stopped, no game running. Only recomps\wrexxial\game was used (the user's game_fresh_v060 and its HoD Tools untouched).

# Game test results 2026-11-22: part 31, slot 9 on Wrexxial v0.6.0: collision retests (Extended collision), 229, owed AI items (19:16-19:55 KST)

No crash in any run. Every run: backup (slot1.py) before, restore after (editor packages, hodmods, dlc_packages.txt and dxgi
put back byte for byte). Games started through the editor's Play (for collision levels the server adds --collision-shapes)
or play_chapter --launch with gamepaths.launch_command; never run-game.ps1. Evidence: scratchpad gt15\coll5, coll6,
coll_trace, coll7, t229b, t229c, s9_*.

## Collision (projects/zz_test_collshapes.json; player feet obj+2260/2264, local-player u32 obj+2352 == 1)

| Proxy | Result |
| --- | --- |
| 932d8ea9 (coll5) | "collshapes: on (self-check: 1596036 comparisons equal ...)". Left into 0x11: feet 460.05 (body 456 = cell x + 8) PASS; left into 0x15: 556.86 PASS; standing on 0x15: y 2344 PASS; right/left into 0x12 499.1/516.7, right into 0x15 539.4, 0x16 595.0/612.7 PASS; landing on 0x12: 2336 PASS. **FAIL: the top quarters 0x13/0x14 on the floor row are walked through both ways.** Slope joints cols 52-57: smooth up and down, stopped only by the facing half block (883.5 going right, 860.2 going left). |
| fec3bacf (coll6) | The top quarters are still walked through. A landing on 0x14 is pushed sideways to x 708.8 at y 2339 and falls to the floor. Standing on 0x16: 2344.3 PASS; the regression is the same. |
| fec3bacf trace (coll_trace, HOD_COLLSHAPES_TRACE=1 via the editor server) | No wall-probe calls at all on 0x13/0x14; only floor probes and cell reads at y 2351 / 2344, plus 82458F14 at y 2343 (-8 inside the part) and 8244BD28 at y 2338 (0x35 inside the part). The wall callers 8245640C / 82456468 appear on 0x11, 0x12 and 0x16. The trace filled at 3000 lines before the landing. |
| **bd4ff976 (coll7)** | **All PASS.** Right into 0x13: 635.00 (body 639); left: 652.97. Right into 0x14: 691.92; left: 708.11. Landings on top, no sideways push: 0x13 (643.4, 2336), 0x14 (701.5, 2336), 0x12 (507.3, 2336). Standing on 0x15: 2344 (x 547.1); on 0x16: 2344 (x 604.7). Left into 0x11: 460.30; into 0x15: 556.98. 0x12: 499.4 / 516.9. 0x15: 539.9. 0x16: 595.9 / 612.3. Slope joints as before. Trace (cap 20000) in coll7\hodproxy.log. |

## 229: walking base-game copies (Skeleton, mode replace, `move patrol 0.6`) in a copy of zz_test_collshapes

On 932d8ea9 (t229b) and bd4ff976 (t229c): y constant 2333-2334 (feet 2352), so no float or sink. They turn at every block by
its solid part:
- between 0x11 and 0x12 at 462 / 498;
- between the bottom quarters 0x15 and 0x16 at 558 / 594;
- between 0x16 and the top quarter 0x13 at 614 / 634;
- between 0x13 and 0x14 at 654 / 690.

No quarter is treated as empty or one-way. Not covered: stepping up onto or landing on a quarter (the patrol turns first). PASS.

## Owed AI items (proxy 932d8ea9; one copy each, near the player at col 58 unless penned)

| Item | Result |
| --- | --- |
| 154 Axe Knight mode 1 `every 0.5: anim 0` | PASS: state (+0xF3A4) 2 -> 3 (attack) 9 times in 35 s; state 2 lasts 1.1-4.5 s, never stuck. The walk frame field was not readable in my part reads (unchecked). |
| 155 `every 0.25: anim 0` + `every 0.5: anim 3` | It attacks repeatedly (8 times). In state 2, anim 3 shows in about 10% of samples (205 of ~2100), so state 2 does not fully ignore it. Partial. |
| 156 Frozen Shade `every 0.5: anim 0` | At 140 px away and 135 px above: stays in state 1, no attack. Close (80 px, same height, a156b): 1 -> 3 (shot, 5.1 s) -> 1 -> 4 (dash: anim 1, 0, 2, 0, 3) -> back to 1 at 22.8 s, and again at 33 s. The dash completes. Anim 0 also shows inside state 4, between its animations (the item says only states 0/3). Mostly PASS. |
| 157 Nova Skeleton | PASS: +0xF444 cycles 3 -> 4 -> 5 -> 6 -> 7 -> 3 every ~7.3 s (beam states 4-6), 5 full cycles, none stuck. Anim 0 is also seen in state 3 (its walk), not only in states 0/7. |
| 157 Amalaric Sniper | PASS: +0xF3A4 cycles 5 -> 8 -> 5 every ~5.3 s (6 cycles) while it moves left on a ledge; state 9 not seen. |
| 158 Malachi | Casts in a loop: 0 -> 3 (+0xF3AC sub 4, 5, 6, 7) -> 0 every ~4.2 s, 8 cycles, none stuck. No hop or melee at 140 px (x constant). Partial (melee and landing not triggered). |
| 159 Skeleton mode 2 `every 0.2: anim 0` | PASS: anim 0 loops with its natural cycle end every ~0.48 s (play/cycle flags), not restarted every 0.2 s. (It did not walk: the script has no move.) |
| 160 | Dead Warrior `walls off + gravity off`: sinks from y 700 to 739.6 between 5.9 and 10 s (about 40 px into the floor), then stays there; it does not fall through. Moldy Corpse with the same script: stays at 736, PASS. Dead Warrior with `move stop` added: stays at 699-700, PASS. |
| 161 | Moldy Corpse `jump 48`: rises 46.2-48.3 px each time, PASS. Axe Knight `every 2: jump 48` while approaching: rises 47.7-49.0 px, PASS (some jumps that land during its attack are only 6-7 px hops). **Dead Warrior `jump 48`: rises 28 / 39 / 46.3 / 24.8 px plus 3-5 px hops**: its own glide (anim 2) sets vy to about +15 mid-jump and cuts the rise. Partial. |
| 165 Moldy Corpse `walls off + gravity on + jump 48` | The first jump rises 46.8 px (PASS); then, with walls off, it falls through the floor and out of the level (y 19211 at the end). |
| 166 `attack 1` then `anim 1` (mode 2) | PASS. Skeleton: anim 1 with loop 0 (plays once, ends after ~1.3 s), then `anim 1` again -> loop 1 (loops), each cycle. Axe Knight: anim 1 stays a one-shot (loop 0) each time. |
| 129 `attack own` (mode 1, every 3) | The request bytes are set every 3 s and taken the next frame, for all three: Skeleton Gunman +0xF3BD, Nova Skeleton +0xF494, Man-eating Plant +0xF3F5 (13 times each). The Nova Skeleton's beam shows clearly in the frames; the Gunman's bullet and the Plant's seed are too small to confirm at this capture size. No crash. |
| 168 DLC clone gravity (Grave Ghoul u4g7s, modules rebuilt 18:15) | **FAIL for gravity.** Gravity 0.5 and 2.0 both read +232 = 1.0 on the stand-ins (found via +62424), and the jumps are identical (rise 47.5-49.5 px, 0.38 s to the apex, 0.78 s in the air) for 0.5 and 2.0. The jump height itself is right (~48 px). The no-AI variant never left the floor, so there was no fall to compare. |
| 207 | Not run (no stage clear). |

Restored after slot 9: no editor packages, hodmods and dlc_packages.txt byte-identical to the 19:16 backup, dxgi.dll 932d8ea9
(as found at the start of the slot). Servers stopped, no game running, the slot's test levels deleted.

# Game test results 2026-11-22: part 30, slot 1 baseline boot of the combined tree on Wrexxial v0.6.0 (18:15-18:20 KST)

**PASS, no boot problem.** All new game mods off (loader list: charlotte-jump-kick, charlotte-triple-jump, collision-shapes,
sound-heap, none on), HOD_COLLSHAPES unset in every start, standard proxy dxgi.dll md5 39234e43 left in place (not swapped).
Backed up first (no editor packages installed, hodmods, dlc_packages.txt, dxgi.dll) and restored byte for byte. Runner:
scratchpad gt15\slot1.py; logs and screens in gt15\slot1.

| Start | Result | Evidence |
| --- | --- | --- |
| 1. Editor's Play of a plain level (no custom enemies, no Extended collision) | PASS | Exported as Play's copy (HoDEditor_31, stage31_99, needs_hodmods []), POST /api/play: status code 0 "started stage31_99 in 10.7 s"; the stage is on screen (slot1_screens.png); alive 15 s more, then closed. hodproxy.log: "hodproxy 2 ...", "fastplay: armed by Play", "modules: built for rexruntime.dll 6AF3B5DA 00D40000; running ... match", "hook: rexruntime.dll!RegisterRecompiledModule hooked (0 module(s) to add)", "baseclones: stage hook in place", "bcx: no hodmods\baseclones.txt at start ...", "fastplay: hooks in place (logos, title)", "(menus)". **No "collshapes" line.** |
| 2. Mod Loader start, every new mod off (modloader.py on port 8821, POST /api/launch) | PASS (boot) | "starting the game: your chapters are checked once it reaches its main menu"; the game reached its title screen ("Press the START button"), alive 30 s, then closed. hodproxy.log: the same hook lines, stage hook in place, **no "collshapes"**. Note: the loader's chapter check reported "not in the game's chapter list: zz_test_slot1_plain (stage31_99) ... (the game did not list 5 official DLC chapters: stage00_03, 00_04, 00_09, 00_10, 00_11)" 20 s after the start, while the game sat on its title. That is my run-1 Play copy, still installed then, and a list read before the save loaded; nothing to do with the boot. |
| 3. Plain game start (gamepaths.launch_command: harmonyrecomp.exe --mnk_mode=true, game/update/user data roots) | PASS | Title screen, alive 30 s, then closed; hodproxy.log as above, **no "collshapes"**. Runtime logs of all three: no error/exception lines. |

Owed item 224 (boot without HOD_COLLSHAPES): PASS on all three starts.

Restored: Play copy HoDEditor_31 + header removed (none were there before); hodmods and dlc_packages.txt byte-identical;
dxgi.dll 39234e43. Servers stopped (editor 8811, loader 8821), no game running.

# Game test results 2026-11-16: part 29, 0.3.0 package: clone kit setup + Build modules for M4 Spikelet on Wrexxial (18:48-18:58 KST)

**All PASS.** A fresh copy of dist\HoD-Editor-0.3.0-ALPHA.zip in the scratchpad, set to recomps\wrexxial\game with its
own `hodtools.exe use-game` (paths.json in the package). Library built with `hodtools.exe extract-library`
(2 min 33 s, from Wrexxial's assets). Compiled server `hodtools.exe editor-server --port 8811`, driven through the
package's enemies.html in the desktop app's browser pane. Spikelet imported as in part 28 (POST /api/enemylib/import with a
.hodenemy exported from the checkout library).

| Step | Result | Key lines |
| --- | --- | --- |
| Build modules **before** the kit (as asked) | **PASS for the art + XEX + store part (the capstone path)**; no module built (expected) | build log (2 s): **"DLL_APD3Z: art 6 frames on 1 page(s), XEX 200704 bytes, 369 functions"**; result `store` = the package's own projects\enemymods\DLL_APD3Z\own, `xex` 200704, `functions` 369, `box` (-8,-22,8,1), art {frames 6, pages 1, rows 1}, no warnings. **The package's store was rewritten** (own\DLL_APD3Z.xex, own.json, portrait.dds, sprites\c/f/p_apd3z.* from 18:51:39 at import to 18:52:05). No "No module named capstone", no DLL error. skipped: dojutsu "codegen is missing (...\HoD Editor Files\external\rexglue-sdk\out\win-amd64\rexgluerd.exe)", wrexxial "clone building is not set up for Wrexxial's v0.6.0 (Enemy Maker: Set up clone building…)". |
| Set up clone building… (package's own dialog) | **PASS** | The dialog lists the steps: harmonyrecomp-package.zip (24 MB) and harmonyrecomp-toolchain.zip (140 MB) "asks first", from https://github.com/Wrexxial/HarmonyRecomp/releases/download/v0.6.0/..., and **"done Microsoft C++ components: Visual Studio's C++ build tools 14.44.35207 and a Windows SDK are installed (C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools)"**. So **no Microsoft license question appeared** and nothing system-wide was installed. Start, then two questions: "Download harmonyrecomp-package.zip (24 MB) from Wrexxial's official v0.6.0 release on GitHub (...)?" -> Download (24 MB); "Download harmonyrecomp-toolchain.zip (140 MB) ...?" -> Download (140 MB). Both are covered by your yes; there were no other prompts. Log: "harmonyrecomp-package.v0.6.0.zip: 25338203 bytes, SHA-256 75a7a427... (the release's)", "harmonyrecomp-toolchain.v0.6.0.zip: 147199338 bytes, SHA-256 8ecb630d... (the release's)", unpack, build.py [1/5]..[4/5] (codegen with the release's rexglue.exe), cmake --preset win-amd64-release, "Kept 30 items (227 MB), removed 52 (390 MB)", **"Clone kit ready: 227 MB (617 MB at most while it was made), 29 s"**. |
| Build modules with the kit (Wrexxial) | **PASS** | 20 s: "DLL_APD3Z: art 6 frames on 1 page(s), XEX 200704 bytes, 369 functions", "Wrexxial's HarmonyRecomp: building", "codegen (Wrexxial's HarmonyRecomp, clone kit v0.6.0)…", "compiling 3 sources…", "linking…"; result built ["wrexxial"] (dojutsu still skipped: codegen missing, which a Dojutsu release can't have). New wrexxial\harmonyrecomp_DLL_APD3Z.dll (130 048 bytes, md5 1b5f21d8, 18:54:39) and DLL_APD3Z.wrexxial.json. No capstone or DLL errors. |
| Test in game (Wrexxial) with the fresh module (lock 18:55-18:58) | **PASS** | The tools deployed the new module (hodmods\modules\harmonyrecomp_DLL_APD3Z.dll md5 1b5f21d8); hodproxy.log "modules: registered dll/enemy/dll_apd3z.dll"; runtime log "Registered recompiled module: pe='dll_apd3z.dll' ...", "Registering module: dll/enemy/dll_apd3z.dll (code_base=87410000)". Two Spikelets (x 384 / 544, y 1039) walk, then bite (state 3 for 0.69 s -> 4 with say +1 "done" -> 1 s rest), repeating. |

**Kept for reuse (as asked):** the package copy with the kit in
C:\Users\<you>\AppData\Local\Temp\claude\5884175b14474b45\6a38c08c-66fc-47a5-a678-60e05e914204\scratchpad\pkg030kit
(665 MB in all; the kit at HoD Editor Files\work\clonekit\wrexxial-v0.6.0 is 231 MB, and the downloaded release zips in
HoD Editor Files\work\clonekit\downloads are 165 MB). It is set to Wrexxial and has its own library and the imported
Spikelet.

Restored: Wrexxial hodmods (the package's module gone), dlc_packages.txt and dxgi.dll (md5 78f69047, as found at 18:55:
newer than earlier today, so another session updated it) are byte-identical to the 18:55 backup; HoDEditor_09 + header
removed. Dojutsu was not touched (HoDEditor_31 in place). Server stopped, no game running, browser tab closed.

# Game test results 2026-11-16: part 28, the 0.3.0-ALPHA package's Enemy Maker buttons (release layout) + Fire Demon copy (17:17-17:41 KST)

**Package:** dist\HoD-Editor-0.3.0-ALPHA.zip, unzipped into a fresh scratchpad folder (deleted afterwards). I set it to the
release Dojutsu install with its own compiled `hodtools.exe use-game runtime\release\HarmonyRecomp-windows-amd64\harmonyrecomp.exe`
(it wrote the package's own paths.json, layout "release"). The library was built with `hodtools.exe extract-library`
(1 min 59 s: 86 enemies, 54 gimmicks). The compiled server ran as `hodtools.exe editor-server --port 8811` (the server
HoD Tools.exe starts on 8765, put on a spare port as the test rules ask) and was driven in the desktop app's browser pane
(enemies.html), clicking the package's own buttons. The checkout's server.py was not used.

| Step | Result | Details |
| --- | --- | --- |
| 1. Import M4 Spikelet | **PASS** | Exported from the checkout library (enemylib.export_pack -> M4_Spikelet-apd3z.hodenemy: enemy.json, 6 PNGs, own/ XEX + sprites, modules/dojutsu + modules/wrexxial). Imported through the package's import call (POST /api/enemylib/import with the file as a data URL, what the Import button sends): "ok", id apd3z, notes "brought its build (its XEX...)", "brought its module for dojutsu...", "brought its module for wrexxial...". It lists as "M4 Spikelet · made from scratch". |
| 2. Build modules | **FAIL (not built) on both recomps**. The capstone path was not reached | Dojutsu: "Modules built for nothing; not built: dojutsu (codegen is missing (...\HoD Editor Files\external\rexglue-sdk\out\win-amd64\rexgluerd.exe)); wrexxial (the kit is for Wrexxial's HarmonyRecomp; Dojutsu's release has no build files to make one from (its clones are built from a checkout of its sources))". With the package switched to Wrexxial v0.6.0: "...not built: dojutsu (codegen is missing (...rexgluerd.exe)); wrexxial (clone building is not set up for Wrexxial's v0.6.0 (Enemy Maker: Set up clone building…))". Setting the kit up downloads ~170 MB (+ MS C++ components), which needs your OK, so I didn't run it. The imported .hodenemy's prebuilt modules stayed and were used below. |
| 3. Test in game, **Dojutsu release** | **FAIL** | The page: "Starting the game straight into the test room (about 11-13 s)..." then "Play could not start the stage: game window not found"; package work\play_chapter.log "fast start asked of the HoD proxy", "game window not found"; no harmonyrecomp process in 4 min. The package's Play passes `--launch [powershell ... -File runtime\release\...\Setup-Harmony.ps1]` (the release layout). **Cause found:** started on its own, Setup-Harmony.ps1 opens a "**HarmonyRecomp Player Name**" dialog ("Choose a player name"), because %LOCALAPPDATA%\HarmonyRecomp\launcher-profile.cfg has HARMONY_USER_NAME empty. The game starts only after that dialog is answered. I closed the dialog without entering anything. With HARMONY_USER_NAME set in the process environment, the same command started the game in 1 s. A second package try with that variable in the server's environment still ended "game window not found"; not explained (the launcher is started detached). |
| 3b. Test in game, **Wrexxial v0.6.0** (package switched with use-game) | **PASS** | The game started in 2.5 s; play log "window 0.4 s, main menu 7.7 s, lobby set 9.3 s, single player 9.9 s, started by the HoD proxy 10.5 s"; page "In the game: M4 Spikelet's test room (chapter 32). Walk right to meet it." Memory: two Spikelets (vtable 0x8740124C) at x 384 / 544, y 1039, walk (state 1), bite (2 -> 3 for 0.68 s -> 4 with say +1 "done", rest 1 s) repeatedly when the player is near. |
| 4. Preview in game, **Wrexxial** (Behaviour tab, layout "Same level", 240 px, toward, character **Maria**) | **PASS** | The button's confirm ("Start the game in a "Same level" room with M4 Spikelet, playing as Maria? ... the level editor's Play copy (chapter 32) is replaced") answered yes; play log as above (10.5 s); the HUD shows Maria; one Spikelet at x 440 walks to her and bites (state 3 0.68 s, say 1..7, rest 1 s) repeatedly. |
| 4b. Preview in game, Dojutsu | NOT RUN | It uses the same launch as 3. |
| 5. Wrexxial | done as 3b / 4 | |

**Fire Demon (optional):** checkout tools on Dojutsu: frdm copy 'tfd', rows 0-15 all magenta, placed alone (x 560). hodproxy.log
"frdm.090: sprite file 2ifrdm00.opd", "draws from DLC01:data/opd/enemy/frdm_090/2ifrdm00.opd". All parts are shown and
animated in every frame (body, head flames, flapping wings, legs); nothing is missing after the rename. The wings are
magenta. Body, head and flames keep the stock red/orange, which is expected if those parts draw from other rows or a
fixed path. No crash (frdm_zoom.png).

Restored:
- Dojutsu: the editor session's HoDEditor_31 + header and runtime\release hodmods are byte-identical to the 17:20 backup;
  dxgi ef4a5011; HoDEditor_09 removed.
- Wrexxial: hodmods (the package's Spikelet module removed), dlc_packages.txt and dxgi ef4a5011 are byte-identical to the
  17:36 backup; HoDEditor_09 + header removed.
- launcher-profile.cfg untouched (the name is still empty).
- The package copy and the .hodenemy export are deleted; servers stopped, no game running, browser tab closed, checkout
  tools on --default.

# Game test results 2026-11-16: part 27, the Axe Knight copy's thrown axe with every palette row recoloured (Dojutsu, 16:50-16:57 KST)

1 start, no crash. Copy 'tac' of axe_am with **all 256 rows x colours 1-15 = #ff00ff** (3 840 entries: the whole
C_AXE_AM.COL bank), placed **alone** (x 400, no stock Axe Knight), 30 s of frames every ~0.08 s. Installed through
Play's export, with the per-copy names: "bcx: axe_am.090: sprite file 2iaxe_am.opd", "draws from
DLC01:data/opd/enemy/axe_am_090/2iaxe_am.opd". Evidence: scratchpad gt15\ax_all, ax_all_sheet.png.

- **Body:** fully magenta in every frame (walk, guard, throw pose).
- **Thrown axe: still silver with red** (the stock colours) in every throw seen (about 12, 14 and 22 s). It flies and
  hits the player (the player's hurt flash at about 13 s). It is not magenta, black or missing.
- So the thrown axe does not take its colours from the copy's palette bank at all, even with every row changed and no
  stock Axe Knight in the stage. It must be drawn from another sprite set with its own palette. Candidates: the stock
  data\opd\enemy\axe_am folder under its fixed stock name, or a shared common set such as data\opd\common p_com00/01
  with c_com00/01.col.
- **The runtime log can't say which:** it records only failed opens. There is no line for any axe or common opd file
  in this run (the stock HD files exist, so they open without a log line), and no failed open for the copy's folder
  either.

Restored: Dojutsu Play slot = the editor session's HoDEditor_31 ("own wall picture test") + header, byte-identical to the
16:51 backup; my HoDEditor_09 removed; hodmods byte-identical; dxgi.dll ef4a5011 as found. Server stopped, no game
running, zz_test_col.json deleted, tools on --default.

# Game test results 2026-11-16: part 26, Enemy Maker "Test in game" / "Preview in game" (214/215) and the Axe Knight throw (Dojutsu, 16:11-16:27 KST)

## 214 / 215: the Enemy Maker's buttons for "M4 Spikelet": NOT REACHED (the game never started in this checkout)

I opened the Enemy Maker page (http://127.0.0.1:8811/enemies.html, editor server on 8811) in the desktop app's browser
pane and selected "M4 Spikelet" ("made from scratch · DLL_APD3Z").
- **Status / refusals:** both buttons are enabled with no refusal: "Test in game" (title "Start the game in a small test
  room with this enemy (saves first)") and "Preview in game" (in the AI preview). The AI status reads "OK: 5 states, 109
  bytes of code of 61440."
- **Test in game**, tried 3 times with the server started three ways (hidden, normal console, and in the foreground of
  a PowerShell tool job). Each time the page said "Starting the game straight into the test room (about 11-13 s)...",
  the server ran /api/enemylib/arena, /api/game/stop, /api/export and /api/play?stage=stage09_99, and play_chapter.log
  read "fast start asked of the HoD proxy" then "game window not found". **No harmonyrecomp process ever appeared**
  (polled every 0.5 s for 4 minutes). The page ended with "Play could not start the stage: game window not found".
- **Why:** in this checkout (`library.PATHS["layout"] == "dev"`, no paths.json) the server does not pass `--launch` to
  play_chapter.py (server.py: "the checkout runs its own run-game.ps1"). play_chapter then starts
  `run-game.ps1 -Exe build\runtime\harmonyrecomp.exe` (the checkout's own build), and that never started a game from
  here. My own runs pass `--launch` with gamepaths.launch_command and work. The same Dojutsu "game window not found"
  was noted for the editor's preview_in_game earlier. It is specific to the dev checkout: a release layout passes
  --launch.
- **Side effect:** the button's install step put the current proxy and the Spikelet module next to the checkout's build:
  build\runtime\dxgi.dll (ef4a5011, 16:13), hodmods\modules\harmonyrecomp_DLL_APD3Z.dll, a "module ..." line in
  hodmods\modules.txt, and hodmods\fastplay.json. I removed the module, its modules.txt line and fastplay.json. I had no
  backup of build\runtime's earlier dxgi.dll, so it stays at the current proxy.
- **Preview in game** was not tried: it uses the same launch path.

## Axe Knight throw (stock axe_am x 360 + magenta copy 'tac' x 440, row 0 magenta; 30 s, frames every ~0.07 s)

Both throw their axes at the player (stock: 11.0-11.6 s, the axe flies left and comes back; the copy: about 12.0-12.7 s). **Both
thrown axes are drawn, silver with red, the stock colours, for the copy too** (ax_throw_zoom.png). They are not black or
missing. The copy's body is magenta. The axe's colours don't come from palette row 0 (the only row this copy changes),
or the axe uses the stock set. A copy with every row recoloured would tell which. No crash.

Restored: Dojutsu Play slot = the editor session's HoDEditor_31 ("own wall picture test") + header, byte-identical to the
16:12 backup; my HoDEditor_09 removed; runtime\release hodmods byte-identical; dxgi.dll ef4a5011 as found. build\runtime
as above. Server stopped, no game running, browser tab closed, zz_test_col.json deleted, tools on --default.

# Game test results 2026-11-16: part 25, old-proxy fallback and an older (pre-rename) package (Dojutsu, 15:43-15:49 KST)

3 starts on Dojutsu, **no crash**. Zombie levels from part 24's specs (stock zombi x 520, magenta copy 'tzc' x 720, or the
copy alone). Evidence in scratchpad gt15\old_z, old_za, p223 (logs, frames) and old_z_zoom.png, old_za_full.png,
p223_zoom.png.

## 1. Old proxy with a renamed package (reviewers' open point)

Installed with the current tools (export + gamepaths.keep_listed): baseclones.txt = "clone zombi.090 0 1 -" plus
"opd zombi.090 2izombi.opd"; the copy's folder holds 2izombi.opd / .col / .csr. Then I put the old proxy
(scratchpad dxgi_before.dll, md5 4c81b12e, the pre-fix build) in place of dxgi.dll. I started with `play_chapter
--no-proxy-start`, so nothing synced the current proxy back.

| Run | Result |
| --- | --- |
| stock + copy (old_z) | **No crash**, alive 12 s. hodproxy.log: "bcx: line 4 refused: unknown" (the opd line), then "zombi.090 draws from DLC01:data/opd/enemy/zombi_090/p_zombi.opd". Both zombies are visible, **both in the stock colours**: the copy shares the stock set, not invisible. |
| **copy alone (old_za)** | No crash, but **the copy is invisible**: the runtime log has "[NtCreateFile] FAILED: path='DLC01:\data\opd\enemy\zombi_090\p_zombi.opd'", and no zombie appears in 11 s of frames (only the player). With no stock zombie in the stage there is no shared set to fall back on. |

So with the old proxy, a renamed copy beside a stock one falls back to the stock look. **A renamed copy with no stock
enemy of its class in the stage is invisible.** That only happens if the old proxy stays in place: Play and
keep_listed put the current proxy next to the game on every install, and the fast start syncs too.

## 2. Item 223: an older package (stock file names, no opd key) with the current proxy

I made the package by hand from a fresh export: in HoDEditor_09\data\opd\enemy\zombi_090 I replaced 2izombi.opd with the
stock p_zombi.opd and renamed 2izombi.col -> c_zombi.col (the recoloured palette) and 2izombi.csr -> f_zombi.csr
(byte-equal to stock). I removed the "opd" key from data\enemy\custom_enemies.json "installed". This is the state a
pre-fix install left.

- `enemyproxy.sync` (current tools): notes/problems = "zombi.090 (HoDEditor_09): its sprite files have the stock names,
  so it shares one look with the stock enemy in a stage that has both: install its level again so it keeps its own look
  beside stock enemies". baseclones.txt = "clone zombi.090 0 1 -" with **no opd line**. Proxy ef4a5011.
- In game (p223): hodproxy.log "bcx: zombi.090: sprite file p_<stem>.opd (shared with the stock enemy)", "draws from
  DLC01:data/opd/enemy/zombi_090/p_zombi.opd". Both zombies are **stock-coloured** (the shared look, as item 205). No
  crash, alive 11 s. **PASS.**
- I didn't run "install it again", since part 24 already covers a fresh install.

Restored: Dojutsu Play slot = the editor session's HoDEditor_31 ("own wall picture test") + header, byte-identical to the
15:44 backup; my HoDEditor_09 removed; hodmods byte-identical; dxgi.dll = the current proxy ef4a5011 (as found). Server
stopped, no game running, zz_test_col.json deleted, tools on --default. Wrexxial not touched.

# Game test results 2026-11-16: part 24, per-copy sprite names ("fix 1") with the new proxy (14:38-14:47 KST)

**All PASS: a recoloured copy and a stock enemy of the same class now show their own looks together, in both placement
orders, on both recomps.** 12 starts (2 boot checks + 10 Play installs), no crash. The levels were installed through
Play's export with the new finalize (renamed sprite files + the "opd" line in baseclones.txt) and the new proxy
(tools\bin\hodproxy\dxgi.dll, md5 ef4a5011, 2026-11-16 14:31).

| Item | Result | Evidence (scratchpad gt15\sn_*, snw_*; sheets sn_z_zoom.png, sn_ax_zoom.png, snw_zoom.png) |
| --- | --- | --- |
| 216 boot check, Dojutsu | PASS | `boot.py 25`: alive after 25 s; hodproxy.log "hodproxy 2 ...", "modules: ... rexruntimerd.dll 6AD44AE7 00EB7000: match", "hook: ... RegisterRecompiledModule hooked", "baseclones: stage hook in place". Dojutsu already had ef4a5011 when I arrived. |
| 216 boot check, Wrexxial v0.6.0 | PASS | deployed by the tools (gamepaths.keep_listed -> enemyproxy.sync, f202a70c -> ef4a5011), then `boot.py 25 wrexxial`: alive after 25 s; "modules: ... rexruntime.dll 6AF3B5DA 00D40000: match", hook and stage hook lines. |
| 217 zombie, stock first | PASS (both) | a normal zombie (x 520) and a magenta one (x 720) on screen together. hodproxy.log "bcx: zombi.090: sprite file 2izombi.opd", "draws from DLC01:data/opd/enemy/zombi_090/2izombi.opd" (Wrexxial: DLC13:). Runtime log opens both D:\data\opd\enemy\zombi\p_zombi_* and DLC..:\data\opd\enemy\zombi_090\2izombi_* (item 205 before: only the stock folder). |
| 218 zombie, copy first | PASS (both) | the copy (x 520) magenta, the stock (x 720) stays stock; both folders opened. |
| 219 zombie, copy alone | PASS | magenta, rises and walks like a stock zombie; no missing frames; only the copy's folder opened; no "refused" line. |
| 220 two copies + stock | PASS | magenta (x 420), stock (x 600) and green (x 780) together. Two names: "zombi.090: sprite file 2izombi.opd", "zombi.091: sprite file 2jzombi.opd"; folders zombi_090\2izombi_* and zombi_091\2jzombi_* plus the stock folder. |
| 221 Axe Knight pair | PASS (both orders; Wrexxial stock-first too) | a stock Axe Knight (blue, red plume) and a magenta one together in both orders; alone: magenta. "axe_am.090: sprite file 2iaxe_am.opd". No black or missing parts in the frames. The axe throw was not seen: no throw happened in 10 s without the player near. |
| 222 Wrexxial | PASS for 216, 217, 218, 221 (stock first) | as above |
| 223 old package | NOT RUN | optional |

Note: the code is "2i"/"2j" for the Play slot (package 9, slots 0/1), as sprite_code gives (base 36 of 9 x 10 + k = 90 -> "2i").

Restored: Dojutsu Play slot = the editor session's HoDEditor_31 ("own wall picture test") + header byte-identical to the
14:39 backup; my HoDEditor_09 removed; hodmods byte-identical; dxgi.dll ef4a5011 as found. Wrexxial: HoDEditor_09 +
header removed; hodmods and dlc_packages.txt byte-identical to the 14:39 backup. **Its dxgi.dll is now the new proxy
ef4a5011** (was f202a70c): it passed the boot check and all runs, and the tools would deploy it on the next Play
anyway. Tools on --default, my servers stopped, no game running, the run level zz_test_col.json deleted.

# Game test results 2026-11-16: part 23, M4 Spikelet on both recomps, 205 (copy colours vs stock), 206 (Ectoplasm rows) (14:02-14:13 KST)

10 starts (6 Dojutsu, 4 Wrexxial), **no crash**. Installed through Play's export (Play slot HoDEditor_09). Before
installing I backed up each game's state as found (Dojutsu: the editor session's HoDEditor_31 "own wall picture test" + header +
hodmods + dxgi; Wrexxial: dxgi, hodmods, dlc_packages.txt), and I put it back afterwards (diff/cmp identical). Memory
reads every frame (scratchpad gt15\run_m4.py: the DLL_APD3Z vtable is found at run time as **0x8740124C**, the AI fields
as item 202: state +17740, say count +17780) plus frame captures. Evidence in gt15\m4k, m4n, m4kw, m4nw, c205_*, c206 and
the sheets m4k_zoom.png, m4n_hp.png, c205_zoom.png, c206_zoom.png.

## M4 Spikelet (208-213)

| Item | Result | Evidence |
| --- | --- | --- |
| 208 install / load | PASS (both) | Played through the export (the editor's Play path, not the editor UI). modules.txt "module dll/enemy/dll_apd3z.dll\|dll_apd3z.dll\|modules\harmonyrecomp_DLL_APD3Z.dll"; runtime log "Registering module: dll/enemy/dll_apd3z.dll (code_base=87410000)", "registered 369 functions" (both); no trap. |
| 209 look and patrol | PASS | Purple body, yellow back spikes, white eye (m4k_zoom.png); y 1007.0 throughout; walk vx +/-30 (0.5 px/frame = 30 px/s); P paced to its block, A patrolled 410..900 (Dojutsu pen run). Mirroring: the side field flips -1/+1 with direction; frames show it facing its walk direction. |
| 210 anim_done on the non-looping bite | **PASS (both)** | State sequence per bite: 2 (bite) -> 3 (biting) for **0.68-0.70 s** -> 4 (rest) with the say count +1 ("done") exactly at the switch -> 1.03-1.04 s rest -> 0/1 (walk) -> bite again. Dojutsu A: bites at 8.45, 10.21, 11.97, 13.76, 19.06, 20.81, 22.57, 24.34 s, say 1..8, each biting phase 0.68 s. P in the pen: the same. Wrexxial: identical timings (biting 0.69-0.70 s). Never looped, never "done" early, always left the bite. The lunge frame shows the body pushed forward (m4k_zoom.png, 7.35 s). The "done" speech text was not checked in the frames (memory only). |
| 211 touch damage via box 0 | PASS (both) | Player HP drops by 10 each time (attack 12 vs Soma's defence): Dojutsu at 9.50 (A resting), 19.40 (during the lunge, 0.34 s into biting), 20.68, 21.91, 25.57 (resting), 24.35 (bite start): 303 -> 293 -> ... -> 253. Wrexxial: 9.46, 10.69, 19.28 (lunge), 20.54, 23.00, 24.23, 25.49. So contact hurts while resting and during the lunge. A pure walking contact was not isolated (the Spikelet bites first whenever the player is within 56 px). |
| 212 pen kill | PASS (both) | P bites at the block between rests while Soma hits it: HP 30 -> 21 -> 12 -> 3 -> -6 (4 hits, 9 each; Dojutsu 8.34-12.39 s, Wrexxial 8.29-12.36 s). It vanishes, **drops nothing** (as recorded), no hits land after. Points: the heap diff found a 0 -> 200 word, not 150, so the points were not confirmed. |
| 213 Wrexxial | PASS for 208, 210, 211, 212 | as above |
| 214 / 215 Enemy Maker "Test in game" / "Preview in game" | NOT RUN | these need the editor UI |

## 205: a recoloured copy beside a stock enemy of the same class (zombi)

Copy "tzc" of zombi, rows 0-9 all #ff00ff; placements at x 520 and x 720 on the floor.

| Run | Placement order | Seen | Folder the game opened (runtime log) |
| --- | --- | --- | --- |
| stock first | zombi (520), copy (720) | **both stock-coloured** (the copy too) | only D:\data\opd\enemy\zombi\ |
| copy first | copy (520), zombi (720) | **both magenta** (the stock zombie too) | only DLC01:\data\opd\enemy\zombi_090\ |
| copy alone | copy (720) | magenta | DLC01:\data\opd\enemy\zombi_090\ |

**General, not only the Ectoplasm:** the game loads one sprite set per class per stage, from whichever instance of
that class is placed first. Every instance of the class then draws with it, stock or copy alike. The proxy logs "zombi.090
draws from DLC01:data/opd/enemy/zombi_090/p_zombi.opd" in all three runs, but that only takes effect when the copy is the
first of its class. Copies with own colours therefore look right only when no stock enemy of that class is placed
before them. If the copy comes first, the stock ones take the copy's colours.

## 206: which palette rows the Ectoplasm blob uses

fu_he copy alone, rows 2 red, 3 green, 4 blue, 5 yellow, 6 magenta, 7 cyan, 8 white, 9 orange, 10 grey; frames every
~0.06 s for 11 s, the blob's colour classified per frame.

- Only **row 7 (cyan) and row 8 (white)** ever appear. Rows 2-6, 9 and 10 never showed in 11 s.
- The sequence from the first visible frame (4.70 s): cyan 4.70-5.66 (~1.0 s), white 5.73-5.99, cyan 6.05-6.11,
  white 6.17, cyan 6.23-6.60, white 6.66-6.92, cyan 6.98, white 7.04, cyan 7.10-7.54, white 7.60-7.85,
  cyan 7.91-8.47, white 8.53-8.89, ... then mostly white from 10.18 on. It alternates in roughly 0.3-0.6 s holds, with
  single-frame flickers between them.
- With part 22 (row 8 green: green 37% of frames, red otherwise), this shows the blob alternates between row 8 (the
  shifted row of opd row 7) and row 7 itself. Recolouring both rows 7 and 8 should colour it fully. Rows 2-6 (the
  stock's rotating reds/blues) are not the blob's idle/float palette here, maybe its hit or death effect (not seen).
- The draw-row field in memory was not looked for.

Restored: Dojutsu Play slot = the editor session's HoDEditor_31 + header byte-identical; my HoDEditor_09 removed;
hodmods byte-identical to the 14:02 backup; dxgi 4c81b12e unchanged. Wrexxial: HoDEditor_09 + header removed, hodmods
and dlc_packages.txt byte-identical to the 14:11 backup, dxgi f202a70c. Tools on --default; my servers stopped; no
game running. Test levels zz_test_m4_near and zz_test_col_* deleted (zz_test_m4_ui.json kept: it is yours).

# Game test results 2026-11-16: part 22, Ectoplasm (fu_he) palette shift check (Dojutsu, 08:55-09:01 KST)

**Row 8 is read: the shift of +1 is right for part of the blob's animation, but not for all of it.** I also found two
other effects. 3 starts on Dojutsu, no crash.

Setup: a test level (projects\zz_test_ecto.json, deleted afterwards) built from test_level_bosses. It holds a base-game
copy of fu_he, "tfh", with art colors {8:1..8:15 = #00ff00} (later 7:1..7:15), in the level's custom_enemies (the same
backend the Enemy Maker uses). Placements: a stock fu_he at x 520 and the copy at x 720, both at y 620, player at x 160.
Installed through Play's export (Play slot HoDEditor_09). Before installing, I backed up the editor session's Play slot
(HoDEditor_31 "own wall picture test", exported 08:51) exactly as found.

| Run | What | Result |
| --- | --- | --- |
| ec8 | stock + copy, copy row 8 green | **Both blobs look the same**: red/pink, cycling, no green in any frame (ec8_zoom.png). The package is right: data/opd/enemy/fu_he_090/c_fu_he.col has row 8 = all 001F00 (green) and every other row = the stock bank; hodproxy.log: "bcx: fu_he.090: no AI, own sprites", "draws from DLC01:data/opd/enemy/fu_he_090/p_fu_he.opd". But the runtime log shows only the stock folder (D:\data\opd\enemy\fu_he\...) being opened, never fu_he_090. |
| ec7 | stock + copy, copy row 7 green | the same: both look stock, no green (ec7_zoom.png) |
| ec8c | **the copy alone**, row 8 green | the runtime log now opens DLC01:\data\opd\enemy\fu_he_090\... and **the blob turns bright green in 31 of 84 frames**, red in the other 53. It flips between green and red over time (ec8c_zoom.png). |

Findings:
1. **The +1 shift is right for row 8**: whatever frame shows green is drawing palette row 8, which the .opd calls 7.
   The stock row 8 is 1F0000 (blue) then reds/oranges ("orange with a blue edge").
2. **The blob cycles through palette rows.** The red frames (about 60%) use other rows. Stock rows 2-6 are rotations of the
   same five reds/blues (a palette-cycling animation), and row 7 is close. So recolouring only row 8 recolours the
   blob only part of the time. To recolour it fully, all the cycled rows (2-8?) need the colour. Animation 6 (row 9 -> 10)
   was not seen separately in these 14 s captures.
3. **A copy placed beside a stock Ectoplasm shows the stock look**: with both in the level, the game loads the sprite
   set once (the stock folder) and the copy uses it. Its own recoloured folder is never opened. Alone, the copy loads
   its own folder.

Restored: the editor session's Play slot HoDEditor_31 and its header are back byte for byte (diff -r identical). My
HoDEditor_09 and its header are removed. hodmods is identical to the 08:57 backup (modules empty, no baseclones.txt).
dxgi.dll unchanged (4c81b12e). Test level deleted, server on 8811 stopped, no game running, tools on --default.
Wrexxial not run (no time).

# Game test results 2026-11-16: part 21, why a from-scratch kill seems not to count (Dojutsu, 08:32-08:36 KST)

**Short answer: the kill does count, in memory, at the moment of death. None of the three hypotheses holds.** The count
is lost because nothing writes the save afterwards: Exit Game ("Any unsaved data will be lost") reloads the save
from disk, and killing the process writes nothing. Also, the count goes to the **Play slot's** index (package 9 ->
kills[136]), not package 19's kills[236].

Setup: projects\zz_test_scratch_m3.json installed through Play's export (Play slot HoDEditor_09, package 9,
chapter 32); penned P killed with L (5 hits). Reads every frame (scratchpad gt15\run_kc.py, logs in gt15\kc1 and
gt15\kc2). The stand-ins were found as heap words equal to each DLL object's address, at stand-in + 62424 (stand-in vtable
0x821E1960). 2 starts, no crash.

| Read | Value |
| --- | --- |
| kills[] base | guest 0x829345A0 + 14080 = 0x82937CA0 is right: at the start it holds the save's counts [2]=1, [4]=1, [226]=2, and our kill changed it. (0x82933588 itself starts 00000000 00000000 B13EBABE BABEBABE, not a pointer.) |
| stand-in +0xC0 (record ptr) | **non-null**: 0x43F0704C (kc1) / 0x43F0724C (kc2), the same for all three Snorts. record+0x40.. = 00000000 00000000 000003E8 0000FFFF 0001005D "DLL_SNOrt" (Potion 1000 per mille, the finalized name). |
| stand-in +0x1C4 (box id) | FFFFFFFF before the AI's first frame. 0x40400000 for P from its first frame through the killing frame (the other two: 0x40400000 / 0x40400001). Back to FFFFFFFF one frame after death. It did not change from frame to frame. |
| stand-in +0x1C0 | 0 until the first hit, then 0x44774767 |
| stand-in +0xF3A1 ("counted") | 0 until death; **1 in the death frame** (t 7.875 s, HP 4 -> -5); stays 1. The other two stay 0. |
| stand-in +466 (dead) | 0 -> 1 in the same frame |
| kills[] at death | **kills[136] 0 -> 1 in the death frame** (both runs). 136 = 56 + (9 - 1) x 10 + 0: the Play slot's package 9, first enemy. sub_82247990 ran and passed all three checks (record non-null, counted byte 0, index < 256). |
| after Exit Game -> main menu (kc2) | within 1 s of the main menu kills[136] was **0 again** (array back to [2]=1, [4]=1, [226]=2) and stayed so for 12 s: the save was reloaded, so the in-memory kill was dropped. The next start (kc2 after kc1) also began with kills[136] = 0: a process kill doesn't save either. |

Hypotheses: 1 (box id differs) no, the id matched and the kill counted. 3 (+0xC0 null) no. 2 (save written later)
is the closest: the in-memory count is right, but it only reaches the save if the game saves after the kill
(presumably at a stage result / clear, sub_82479998, not tested). Quitting through Exit Game discards it. The earlier
"kill-count array unchanged" reads (parts 17-18) compared the start against after Exit/kill, or read index 236.

Not done: a base-game comparison kill (not needed: the array changes at the package formula's index), the compendium
screen itself, and a save after a stage clear.

Restored: Dojutsu Play slot re-exported with the plain level (HoDEditor_31), hodmods\modules emptied (modules.txt
lists none). dxgi.dll left at the current proxy 4c81b12e (= tools\bin\hodproxy). Server stopped, no game running.
Wrexxial not touched.

# Game test results 2026-11-16: part 20, Wrexxial "second stage and back" retest (08:22-08:30 KST)

**PASS.** Setup as part 19 (projects\zz_test_scratch_m3.json installed through Play's export into the Play slot
HoDEditor_09 on Wrexxial). 2 starts (one aborted by me, see below). No crash.

**Why the box would not confirm before:** the "Any unsaved data will be lost. Are you sure?" box on Wrexxial is not
the game's own menu. It is the runtime's XamShowMessageBoxUI, drawn as an ImGui modal ("Message Box", buttons
**Yes** / **No**) in rexglue-sdk src/kernel/xam/xam_ui.cpp (MessageBoxDialog). It does not read the game pad that the mnk
key bindings feed, so Space, Shift, Return and the arrows never reach it. Wrexxial's key bindings (rexglue-sdk
src/input/mnk/mnk_input_driver.cpp defaults; harmonyrecomp.toml sets none) are: A = Space, B = Shift, X = R, Y = E,
Start = Escape, Back = Tab, d-pad = arrow keys, left stick = WASD, LB/RB = Q/F, LT/RT = right/left mouse. **A mouse click on
"Yes" works**, at (563, 378) in the 1280x720 client area: the box's green title bar + (20, 41). A click on the title
bar does nothing (the aborted first run). This is the same box as the "Create save data now?" one the fast start
already clicks.

| Step | Result | Evidence (scratchpad gt15\m3s6w\log.txt, frames, box*.png) |
| --- | --- | --- |
| Stage start | the 3 Snorts (0x40B94660 / 0x40BA8020 / 0x40BBB9E0) | 13.7 s |
| Leave the stage | Escape, Down x5 (Exit Game), Space, then a click on Yes: the box closed, the title -> main menu | 29.4-32.5 s; after_yes shot has no box |
| Another stage | `play_chapter --no-launch --stage stage00_00` -> **Chapter 1** started (the castle in the frames), no Snort objects in memory | 51.5 s, 57.6 s |
| Leave Chapter 1 | the first try clicked the wrong spot (the menu/box sat elsewhere in Chapter 1's frame), so play_chapter refused ("already in a stage"); the retry's box was at the usual place and Yes worked | 65-83 s |
| Back to the test level | `--stage stage09_99` started it again | 103.0 s |
| Snort present and acting | **new** objects 0x40B91120 / 0x40BA4AE0 / 0x40BBB320, HP 40, AI clock restarted at 0, all states 0 -> 1 (pacing): A 829-900+, B 1909-2089 on its platform, P in its pen | 106-120 s |
| No crash | process alive at 120 s, then I closed it | |

Restored: Wrexxial dxgi.dll f202a70c, hodmods files from backup, modules emptied, HoDEditor_09 + header removed,
dlc_packages.txt line removed (CRLF, 13 lines). Tools on --default; my server on 8811 stopped; no game running.
Dojutsu was not touched in this slot. Its dxgi.dll is now md5 4c81b12e (not the b89d4bd9 backup I restored at
02:3x), so another session changed it in the meantime. I left it alone.

# Game test results 2026-11-16: part 19, M3 leftovers (give-up branches, second stage and back) (02:19-02:40 KST)

Same setup as part 18 (Play slot HoDEditor_09, memory reads of the Snort objects, frame captures, keys timed from the AI
clock's start). Test copies of zz_test_scratch_m3.json, deleted afterwards: **_away** (a 2-cell block at cols 44-45,
player starts at x 770 right of it) and **_ledge** (a 3-cell step at cols 70-71 and a 6-cell ledge at cols 72-79,
player starts at x 1040). 9 starts (5 Dojutsu, 4 Wrexxial). **No crash** in any. Evidence: scratchpad gt15\m3a, m3l,
m3lw, m3s3, m3s4w (logs, mem.jsonl, frames) and the sheets m3a_strip.png, m3l_strip.png, m3s2_sheet.png,
m3s3_sheet.png, m3s3w_sheet.png.

| Check | Result | Evidence |
| --- | --- | --- |
| 1. Walk-away give-up (> 260 px) | NOT REACHABLE by walking; the escape gives up through the "> 64 px up" rule instead (PASS for that) | Soma walks at about 100 px/s and Snort runs at 96 px/s (1.6 px/frame), so walking away never opens a 260 px gap. Run m3a (Dojutsu): A noticed (say 1) and ran; the player walked left and jumped (a double jump) over the 2-cell block. While the player was high in the air, A stopped at x 828.6 (st 6 rest, 1.03 s), decided, then trotted home (st 8/9, vx +48) and paced again at 9.65 s. The player then landed ~370 px away. The leash branch (320 px from home) was PASS in part 18. |
| 2. Ledge give-up | PASS (both) | Run m3l (Dojutsu): A noticed and ran toward the player, who jumped onto the step (48 px up, below the ledge). A stopped at x 1018 while the player was in the air (st 6 rest 1.01 s at 7.56 s), then st 7, then st 8/9 home (vx -48), and paced again at 11.03 s. It never went to the base of the step: no freeze or jitter there (one rest, then home, no state flapping). Wrexxial (m3lw): the same sequence (rest at x 1014.6 at 7.57 s, home at 8.62 s, pacing at 10.97 s). Note: the player stayed on the 3-cell step and did not reach the 6-cell ledge, so the give-up came from the jump's height. A did not re-notice the player standing 48 px up on the step ~150 px away. |
| 3. Second stage and back | PASS (Dojutsu); NOT DONE (Wrexxial) | Dojutsu m3s3: pause (Return) -> Exit Game -> "unsaved data will be lost" box confirmed -> title -> main menu; then `play_chapter --no-launch --stage stage00_00` started **Chapter 1** (the frames show its castle, no Snort objects in memory); exit again, then `--stage stage09_99` brought our level back. **New Snort objects** (0x40B93FA0 / 0x40BA7960 / 0x40BBB320), the AI clock restarted from 0, all three paced (A 829-990, B 1909-2090, P at its pen), HP 40, process alive after 115 s, no crash. (An earlier run, m3s2, re-entered our own stage after an exit: also fresh objects, all acting.) Wrexxial: Escape opens the pause menu and Exit Game opens the confirm box, but my keys (Space; A then Space; Return) never confirmed it. The game stayed in the stage (the same objects, AI clock 146 s), so no second stage there. |
| 4. Compendium | SKIPPED | Cost: the bestiary is not in the pause menu (Resume, Help & Options, Achievements, Leaderboards, Download Content, Exit Game) or on the main menu page shown (Single Player, Multiplayer, Leaderboards, Replays, Achievements, Help & Options, Storage Device, Download Content, Exit Game). It probably sits behind the Single Player lobby; not explored. |
| Contact damage while pacing / trotting home | NOT RUN | Not cheap: Snort notices the player before contact while pacing. |

Restored: Dojutsu Play slot re-exported with the plain level (HoDEditor_31), dxgi.dll b89d4bd9, hodmods files from
backup, modules emptied. Wrexxial dxgi.dll f202a70c, hodmods files from backup, modules emptied, HoDEditor_09 + header
removed, its dlc_packages.txt line removed (CRLF, 13 lines). Tools on --default. My servers stopped, no game running,
both test copies deleted.

# Game test results 2026-11-16: part 18, M3 from-scratch enemy "Snort" (compiled HoD Script AI) + Fungo re-check (01:38-01:54 KST)

Installed through the normal Play path (Play slot HoDEditor_09, chapter 32; no refusal, no warnings). 8 starts: 4 Dojutsu
(m3k, m3k2, m3c, m2s), 4 Wrexxial (m3kw, m3cw, m3sw x2). **No crash** in any. Memory reads every frame (Snort objects by
vtable 0x87C012B0; AI fields per item 202) + frame captures. Keys are timed from the moment the AI clock (+17632)
starts, which is the real stage start (~5.8 s after launch; the first run m3k pressed keys too early). Chase runs use a
copy with the player at x 560 (projects\zz_test_scratch_m3_chase.json, deleted afterwards). Evidence in the scratchpad
gt15\m3k2, m3c, m3kw, m3cw, m3sw, m2s and the sheets m3k2_zoom.png, m3c_full.png, m3kw_zoom.png, m3cw_hp.png.

| Item | Result | Evidence |
| --- | --- | --- |
| 193 module loads | PASS (both) | runtime log "Registering module: dll/enemy/dll_snort.dll (code_base=87C10000)", "Module 'dll/enemy/dll_snort.dll' registered 369 functions" on both; AI clock runs from the stage's first frame; no trap. |
| 194 stand and pace | PASS | Brown boar, pink snout, pale tusk (frames). y stays 1007.0 (P, A) / 943.0 (B) in every run. A paces 803.5..~997 around home 900 (state 1, vx +/-36, move 5) until the player comes; B paces 1903.5..2096.5 on its platform (home 2000: ~96 px each way). |
| 195 notice and chase | PASS (both) | A: state 2 (notice) at 33.6 s, say count 0 -> 1, "!" over its head in the frames (P shows it too, m3k2_zoom.png); 0.5 s later state 3/4 (run), vx -96 (1.6 px/frame). P: notice at the stage start (player 70-90 px away), runs to the pen block (x 281.9) and stops there. |
| 196 bite | PASS (both) | A reached the player: state 5 (bite) 34.60-35.24 s (0.64 s), then state 6 (rest) 1.03 s, state 7 (decide), then ran again (player still near). Player HP 303 -> 291 at the bite on both recomps (m3c_full.png, m3cw_hp.png). |
| 197 give up and go home | PASS (leash case) | Second chase ran to x 1222 (322 px from home) -> rest 1.02 s -> decide -> state 8/9 trot home, vx -48 (0.8 px/frame), reached ~904 and paced again (state 0 -> 1) at 47.4 s. Same timings on Wrexxial. The "player walks away > 260 px" and "player jumps onto a ledge" branches were not separately driven. B never left its platform (y 943 throughout, x within 1903-2097) while the player walked by below. |
| 198 pen kill | PASS (both); points probable | P at the block: HP 40 -> 31 -> 22 -> 13 -> 4 -> -5 (5 hits, 9 each; Dojutsu 8.31-13.69 s, Wrexxial 8.31-13.71 s). It vanished and **a Potion lay in its place** (both); the player kept swinging ~3 s more with no damage numbers (no box left); x frozen 281.9; the AI clock froze at 7.90 (no thinking after death). **Points:** a 32 MB heap diff (0x40000000-0x42000000) between the stage start and after the kill found exactly two u32s going 0 -> 200 (0x40B1C200 and 0x40BC2788, Wrexxial m3sw): very likely the 200 points; the score isn't on the HUD. |
| 199 touch hurts | PASS (bite / run contact) | -12 on both recomps when A reached the player. Contact in each separate state (pace, rest, trot) was not driven. |
| 200 compendium | NOT RUN | Needs menu navigation (no time). Memory: the save kill-count array (save+14080, all 256 entries) did not change during any kill on Dojutsu; on Wrexxial that 1 MB block couldn't be read in one piece, and index 236 stayed 0. Either the count is written later (stage end) or the Play-slot package (9) counts elsewhere. |
| 201 Wrexxial | PASS for 193-198 | Same state sequence and timings within 0.02 s; attack R with a focus click works. |
| 202 memory | PASS | vtable 0x87C012B0; box (-9,-24,9,1); +17632 time rising 1/60 a frame (frozen after death); +17656 home x = placement x; +17740 state values 0-9 as listed; +17748 move 5 pacing / 1 toward / 0 stop / 4 home; +17780 say +1 per notice; +17600 side -1/+1 s32; +172 = +/-36 pacing, -96 running, -48 trotting home, 0 resting. |
| 203 Fungo slope foot | PASS | Reinstalled zz_test_scratch_m2.json (m2s, Dojutsu, 50 s). D's pauses: x 1831.6 y 1007.5 (on the floor, past the slope foot), 1649.8/1007.5, 2058.1/960.5, 2070.9/960.5, 2585.7/991.6, 2697.2/991.6: **none perched at the slope foot**. Going down (left) D's y is still ~9 px higher than going up at the same x (1848-1878, the trailing foot on the slope), but it never stops there. Resting y 1007.5 / 960.5 / 991.6 as the item allows. |
| 204 Xenia | NOT RUN | Optional. |
| M1/M2 second stage and back | NOT RUN | 8 fresh starts loaded the modules each time, no crash; no stage change in one session. |

Restored: Wrexxial dxgi.dll f202a70c, hodmods files from backup, modules emptied (harmonyrecomp_DLL_Snort.dll removed),
HoDEditor_09 package + header removed, its dlc_packages.txt line removed (CRLF, 13 lines). Dojutsu: Play slot
re-exported with the plain level (HoDEditor_31), dxgi.dll b89d4bd9, hodmods files from backup, modules emptied. Tools on
--default. My servers stopped, no game running, the chase copy deleted.

# Game test results 2026-11-16: part 17, M2 from-scratch walking enemy "Fungo" (00:40-01:07 KST)

Installed through the normal Play path (/api/export as Play's copy -> Play slot HoDEditor_09, chapter 32; no refusal, no
warnings). 5 starts: 3 Dojutsu (m2d/m2k/m2b), 2 Wrexxial (m2kw/m2bw). **No crash** in any. Memory reads every frame
(guest base found by "MZ" at guest 0x82000000 = host 0x100000000; Fungo objects by vtable 0x87D01160) plus 2-per-frame
captures. Kill pen (the user's tip): projects\zz_test_scratch_m2_kill.json = the M2 level with only Fungo A (x 400) and
solid blocks at cols 23 and 26 (rows 61-62), player at col 21; deleted afterwards. Evidence in the scratchpad gt15\m2k,
m2b, m2kw, m2bw (mem.jsonl, frames, runtime.log) and the sheets m2k_zoom.png, m2b_zoom.png, m2b_slope2.png, m2kw_zoom.png.

| Item | Result | Evidence |
| --- | --- | --- |
| 181 module loads | PASS (both) | modules.txt "module dll/enemy/dll_fungo.dll\|dll_fungo.dll\|modules\harmonyrecomp_DLL_Fungo.dll"; hodproxy.log "modules: registered dll/enemy/dll_fungo.dll"; runtime log "Function table initialized for module: code=87D10000-87D123CC, image=87D00000-87D30000", "Registering module: dll/enemy/dll_fungo.dll (code_base=87D10000)", "registered 326 functions". Same lines on Wrexxial. Only p_fungo_idx.dds / _uv.uvb missing (derived files, as for every enemy). No trap. |
| 182 stands, walks, mirrored | PASS, one minor | y stays exactly on the floor: A/C 1007.0, B 943.0 (platform) the whole run; box (-9,-35,9,1), +553 gravity 1. Frames: red cap / white spots / cream stem, feet on the floor, feet alternate between frames (stepping), eyes/face turn to the walking side (walking left vs right differ, m2b_zoom.png). **Minor:** D at the foot of the first (left-going) 45-degree slope stood ~10-15 px above the floor for ~2 s (8.3-9.9 s, y 995.4 while its centre was already past the slope foot; it was pausing there), then dropped to 1007.5 (m2b_slope2.png). After the slopes D sits at 1007.5 / 960.5 instead of 1007.0 / 959.0 (half-pixel offsets). |
| 183 walls and edges | PASS | Turn points from the +17620 counter: A at x 10 (room's left edge) and x 725 (the wall), never inside it; B at 1203-1204 and 748-749 (both platform edges, y stays 943: never fell); C at 1459-1460 (pit edge) and 1226-1227 (platform side), 8 turns in 60 s. Wrexxial: same ranges (A 10.., B ..1204, C 1226..1460). Note: the facing field +188 reads -1.0 always; the turn counter is reliable. |
| 184 pauses | PASS | vx goes 40 -> 0 -> 40: pause lengths 0.49-1.42 s (A 1.13/1.42/1.40/0.50; B 0.53/0.52/0.81/1.41; C 0.83..1.42 x10; D 0.80..1.40 x7). The first 2.75 s stop is the stage start. |
| 185 slopes | PASS for the first loop half (60 s run) | D: 1950/959 down the 45-degree slope (y 970 -> 995 -> 1007.5), on to the pit's far edge, turned at x 1564 (y 1007), back up the slope to 960.5, over the plateau with pauses, down the two-cell slope (973.8 -> 989.2 -> 991.2) and was still walking right at x 3056 when the run ended; only one turn, never on a slope. The closing wall was not reached in 60 s. |
| 186 touch hurts | PASS (both) | Dojutsu: player HP 303 -> 293 walking into A (~8.5 s), later 273. Wrexxial: 303 -> 293 between 7 and 8 s (HUD crops m2bw_hp.png). |
| 187 full kill | PASS (both), points not checked | Dojutsu (m2k, L): HP 30 -> 21 (8.51 s) -> 12 (9.88) -> 3 (11.23) -> -6 (12.56) = 9 per hit. Wrexxial (m2kw, R; key input reached the window after a focus click): 30 -> 21 (8.47) -> 12 (9.84) -> 3 (11.17) -> -6 (12.53). On the kill frame it vanishes and **a Potion lies in its place** on both (m2k_zoom.png, m2kw_zoom.png); it never came back, did not slide or fall (x/y frozen at 400.9/1007 and 404.3/1007). The player kept swinging on the spot for ~8 s more: no new damage numbers, so no hittable box left (the object's +668 box ints still read (-9,-35,9,1) in memory, but nothing hits). Memory says 4 hits; the user watching counted about 3. **Points (150) not checked**: the score is not on this HUD. |
| 188 compendium | NOT RUN | No time in the slot (menu navigation). |
| 189 second stage and back | NOT RUN | Each of the 5 fresh starts loaded the module again with no crash, but no stage change within one session. |
| 190 Wrexxial | PASS for 181, 183, 186, 187 | See above. Wrexxial key input works: SetForegroundWindow + a mouse click at the window centre, then keybd_event. |
| 191 memory | PARTIAL | vtable 0x87D01160 PASS; box (-9,-35,9,1), +688 = 0, +553 = 1 PASS; +17620 / +17624 counters rise PASS; +172 = +/-40 walking, 0 pausing PASS. **+17600 "dir" is not a float**: it reads 1.4e-45 (int 1) or NaN, so it is an int / flag, not +/-1.0f as the item says. +188 facing reads -1.0 even when walking right. |
| 192 Xenia | NOT RUN | Optional. |

Restored: Wrexxial dxgi.dll (md5 f202a70c), hodmods files from backup, hodmods\modules emptied, HoDEditor_09 package +
header removed, its dlc_packages.txt line removed (CRLF, 13 lines). Dojutsu: Play slot re-exported with the plain level
(HoDEditor_31), dxgi.dll md5 b89d4bd9, hodmods files from backup, modules emptied. Tools back on --default (Dojutsu).
My servers on 8811 stopped; no game running. No test library enemies were made.

# Game test results 2026-11-15/16: part 16, M1 from-scratch enemy "Gloop" (23:45-00:02 KST)

Installed through the normal Play path (/api/export of projects\zz_test_scratch_m1.json as Play's copy). The export
put it in the Play slot (HoDEditor_09, package 9, chapter 32), not package 20. **No refusal for the new "own" kind**:
the export answered ok with no warnings. Proxy in the game folders: the tools/bin build of the day (cd40ddcc).
6 starts: 5 on Dojutsu, 1 on Wrexxial. **No crash** in any (no Application Error).

| Item | Result | Evidence |
| --- | --- | --- |
| 172 module loads | PASS (both) | Dojutsu: modules.txt has "module dll/enemy/dll_gloop.dll\|dll_gloop.dll\|modules\harmonyrecomp_DLL_Gloop.dll"; hodproxy.log "modules: registered dll/enemy/dll_gloop.dll"; runtime log "Function table initialized for module: code=87F10000-87F11A44, image=87F00000-87F30000", "Registering module: dll/enemy/dll_gloop.dll (code_base=87F10000)", "registered 315 functions". The sprite loads from DLC01:\data\enemy\DLL_Gloop (only the derived _idx.dds / _uv.uvb are missing, as for every enemy). Wrexxial: the same registration lines, image 87F00000-87F30000, 315 functions. One VFS line asked for '\Device\Content\15\dll\enemy\DLL_GLOop.dllp' (a name-case probe) before loading it. No trap at the stage start. |
| 173 stands and animates | PASS (Dojutsu) | Three green one-eyed horned slimes stand on the floor at x 825 / 880 / 1125 (the placements) at the floor line: no float or sink visible at this zoom. They animate: the eye closes (a blink) in some frames, and the bob / squash shows (m1_sheet.png, m1k_sheet.png). Wrexxial: visible only as small green shapes on the floor in the zoomed-out whole-stage view (its window is small; the view never zoomed in during my run). |
| 174 touch hurts | PASS (Dojutsu) | Walking into a Gloop shows a red "10" damage number over the player (its attack 12 against Soma's defence) and the hurt knockback flash (m1_sheet.png, bottom row). |
| 175 hits, death, drop | PASS with HP 1 / partial at HP 30 | Hits land: the player's swing shows a "9" damage number on a Gloop (m1d at 9.5 s). With a copy of the level where the Gloops have **HP 1** (projects\zz_test_gt15_m1hp1.json, deleted afterwards), one hit killed the Gloop next to the player: it vanished and **a Potion lay on the floor in its place** (m1h_sheet.png, 8.7 -> 9.9 s), and it never came back in the remaining 30 s. **The full-HP kill (30 HP) was not completed:** I could not pin down the keyboard attack key in time (J / K appear to toggle the whole-stage zoom; X / U / I did nothing visible). Points and "no leftover box after death" were not checked. |
| 176 compendium | NOT RUN | It needs the menu (Monster Compendium) after a kill; there was no time. |
| 177 reload / another stage / back | NOT RUN | Five fresh starts of the level on Dojutsu each loaded the module again with no crash, but a second stage in one session was not done. |
| 178 other recomp | Partial | Wrexxial: the module loads (as above), the stage runs 42 s, and green slimes are on the floor in the overview. Keys did not reach the game there (the view never zoomed), so touch and kill were not tested. |
| 179 memory reads | NOT RUN | |
| 180 Xenia | NOT RUN (optional) | |

State after part 16 (00:02):
- Both recomps restored (dxgi.dll to the 11-14 builds, hodmods restored, Wrexxial's Play copy and dlc_packages.txt line removed).
- Dojutsu's Play slot holds the plain level again, so the Gloop test package is gone.
- The HP-1 test copy of the level was deleted.
- The Gloop modules in projects\enemymods\DLL_Gloop are untouched.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 15, release checks for 0.2.0-ALPHA (22:28-22:50 KST)

Proxy builds used (md5 recorded per run):
- 730959c6 (22:14): the first gravity run, rg.
- cd40ddcc (22:36, the gravity fix): the quick checks rq, the gravity re-run rg2, the Wrexxial soak rqw and the previews.

Each build booted in its first run; there was no crash or hang in any run and no Application Error. The logs had no
"not the one" / "can't be read" / "refused" lines.

## Per-enemy gravity (items 167-171), run rg2 on cd40ddcc (rg on 730959c6 gave the same numbers)

| Item | Result | Evidence |
| --- | --- | --- |
| 167 base-game Zombie `jump 48`, Gravity 0.5 / 2.0 | PASS | +232 reads 0.5 / 2.0 after activation (1.0 before). k 0.5: rise 46.5-48.0 px, 1.07-1.12 s in the air. k 2.0: rise 47.1-47.8 px, 0.52-0.57 s in the air. The k 1 reference from earlier rounds is about 0.78 s. |
| 169 fall speed, Skeleton k 0.5 / 1 / 2 (walls off off a platform, then walls on in the air) | PASS (roughly) | vy 0.3 s into the fall: 110 / 220 / 461 px/s (0.5 : 1 : 2.1). Time to land (about 100 px): 0.83 / 0.57 / 0.45 s = 1.46 : 1 : 0.79, against the expected k^-1/2 = 1.41 : 1 : 0.71. k 2 is slower than the model at the end of its fall: likely the 8 px a frame step cap (480 px/s), which a k 2 fall reaches. |
| 170 Persephone / Cave Troll | PASS | Persephone at Gravity 2.0: +232 = 1.0 (her own 0.5 x 2), her own `jump 48` hops rise 47-48 px. At 0.5: +232 = 0.25, hops 46 px with 1.5 s in the air (floaty). Cave Troll at 0.5: +232 reads **0.35** in memory (its own 0.7 x 0.5). But the log line says "a cyupa clone's gravity scale: 0.5 (its own 1 x 0.50)": **a log text mismatch** (the log assumes its own 1.0). |
| 171 log lines | PASS | "bcx: zombi.090: gravity x0.50", "zombi.091: gravity x2.00", ya_skl / pros / cyupa likewise, and one "a <class> clone's gravity scale: ..." per class. No refused lines. |
| 168 DLC clone (Zombie) Gravity 0.5 / 2.0 | NOT SEEN | Both modules were built with the gravity (42 s each, both recomps) and registered in the game, but the two DLC zombies never showed in the frames of their pens (probably still underground: a DLC zombie rises only when a player comes near; the player stood about 500 px away). Module objects can't be read from memory. |

## Preview in game (item 121)

- **Dojutsu: FAILS from this session.** With the editor server started through the PowerShell tool, preview_in_game made
  the room and installed it, but Play's start ended with "game window not found" and **no game process started at all**
  (no new game log). That is the same as last time; it is this session's launch context.
- **Wrexxial: WORKS.** With the server started the same way and the tools switched to Wrexxial:
  - flat / Maria: the game started straight into the room in 10.7 s, with Maria on the floor at the left (her portrait in the HUD).
  - pit / Soma: Soma on the floor, a pit, and the Wickwalker standing beyond the pit (prev23.png, top).
  - above / Maria: Maria on the floor and the Wickwalker on a platform above to the right (prev23.png, bottom).
  - The room's background is plain black (no far layer); the floor tiles are drawn. Slope layouts were not run.
- Preview warns that the Wickwalker module "was built with different AI rules than these tools: rebuild it in the Enemy
  Maker". The shipped example's build is older than the current engine, so a rebuild may be needed before the release.

## Quick checks of the newest behaviour (run rq, cd40ddcc, 60 s Dojutsu; Wrexxial soak rqw the same layout)

- **Skeleton `attack own`:** state 3 + animation 1, bone (+0xF3B9 1) every 2 s. PASS.
- **Axe Knight `attack own` 1 / 2 / 3:** animation 1 / 2 / 2, throw flag +0xF3EA 1 each call, state back each time. PASS.
- **Merman "its own AI" copy, next to the player:** 13 attack cycles in 60 s, every state-2 run 1.82-1.88 s with animation 1. No freeze. PASS.
- **Walls-off Skeleton:** falls through the floor with no throw. Its pose while falling stays animation 2 (the walk / standing pose, not a fall pose) all the way down.
- **Walls-on patrols** (zombie with hops, Axe Knight turns, fm68 forward, Disc Armor patrol): turn at walls as before.
- **Soak: 60 s on each recomp, 10 clones, no crash.** Dojutsu rq; Wrexxial rqw, every object read to 60.0 s.

## Wickwalker example (item 5 of the request), projects\zz_test_new_enemy.json, Dojutsu

The level installs (with the same "built with different AI rules" warning) and starts ("Normal, Chapter 32, Wickwalker
test"), no crash. The level is tall (270 x 152), so the Play view is zoomed far out and the Wickwalker can't be told
apart in my frames there. In the Wrexxial previews it shows with its candle colours (orange flame, cream wax), standing
on its floor. Walking, attacking and the bestiary entry were **not verified**.

State after part 15 (22:50):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- The two gravity test DLC enemies (abdky, fxv5w) were deleted and their module folders removed. tta9x is untouched (version 4).
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 14 (18:37-18:45 KST; proxy round 54, md5 F9CC12AA, unreviewed)

## Boot and soak

**No crash or hang.** Each recomp ran the same 8-clone stage for 60 s (Dojutsu r54, Wrexxial r54w), read to 60.0 s. No
Application Error; both dlls synced with md5 F9CC12AA. No "not the one" / "can't be read" lines.

## Items (Dojutsu r54)

| Item | Result | Evidence |
| --- | --- | --- |
| 150 Axe Knight "No shield" (placement flags 1), mode 1, `every 0.5: anim 0`, near the player | **NOT EXERCISED / suspicious** | Both the no-shield and the shielded knight (flags 0, for comparison) went 0 -> 1 -> 2 at 5.8 s and then **stayed in state 2 with animation 0 for the remaining 54 s**. They walked about (x 783..1137) but never reached state 3 or 4, so no lunge and no charge to judge. Possibly the every-0.5 `anim 0` keeps its state-2 picker from moving on; that is a guess. (On Wrexxial the no-shield knight also only showed states 0 / 1 / 2.) |
| 151 mid-air `walls on`, mode 2 Skeleton and Axe Knight | Air part PASS; afterwards **FAIL** | From a platform (y 590): walls off at 5.78 s, falling (vy +10 ... +264). `walls on` at about 6.19 s while airborne (+293 1, +294 1): **no rise, no attack, no "landed" said** (0 lines), and it kept falling and landed on the floor at 6.42 (y 719 / 713). But its next state (`wait 3 / jump 48 / attack own`, on the ground) **never acted**: no jump (y stayed 719) and no attack (state stayed 0) for the remaining 53 s, for both enemies. |
| 152 Enemy Maker sinking warning | PASS (backend) | /api/enemylib/ai with `walls off / gravity off` in "plus mine": the warning "...own AI pulls it down with a gravity of its own whenever it finds no floor ... beside its own AI, walls off makes it sink ..." appears for the Axe Knight, Minotaur, Succubus and Mimic by name. The Axe Knight in "only my AI": no warning. In game, the mode 1 minoHD with `walls off / gravity off` sank through the floor (y 696 -> 3986), as the Axe Knight did. |
| 153 walls off + gravity off + `jump`, mode 2 Axe Knight | PASS | `walls off / gravity off / wait 0.5 / jump 48 / wait 2`: y stayed 711 the whole run: **no jump, no endless rise**. The Skeleton variant with `gravity on` and the same 0.5 s wait had already fallen through the floor before the jump (walls off with gravity on), so its jump came in the air and was (rightly) refused. That version doesn't test the rise; round 53 showed the rise with the jump right after walls off. |
| 145 again, mode 2 | PASS | Axe Knight `walls off / gravity off / wait 0.5 / attack own / wait 3`: y constant, state 3 + animation 1 at each call, the throw at +0.7 s (+0xF3EA 1), back at +1.2 s, every 3.6 s. |

State after part 14 (18:45):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 13 (17:36-17:43 KST; proxy round 53, md5 d51cad5e, unreviewed)

## Boot and soak

**No crash or hang.** Each recomp ran the same 10-clone stage for 60 s (Dojutsu r53a, Wrexxial r53aw); every object was
read to 60.0 s. No Application Error; both dlls synced with md5 D51CAD5E; no "not the one" / "can't be read" lines.
Wrexxial gave the same results (for example 19 "G landed", the walls-off Skeleton rising to y 670 with no throw).

## Items (Dojutsu r53a)

| Item | Result | Evidence |
| --- | --- | --- |
| 144 / 142 walls off + jump + `attack own`, mode 2 Skeleton | PASS | Both the `wait 0.3` and the `wait 1.0` versions: the jump now **rises** (y 718 -> 670, 48 px), then it falls through the floor. +0xF3A4 never 3 and +0xF3B9 stays 0 the whole run: **no throw at any point**. Same on Wrexxial. |
| 145 Axe Knight walls off on solid ground, mode 2 | PASS | `walls off / gravity off / wait 0.5 / attack own / wait 3`: y constant (711), and at each call state 3 + animation 1, +0xF3EA 1 at +0.8 s (the throw), back at +1.3 s, every 3.5 s. |
| 145 the same beside its own AI (mode 1) | **FAIL** | `walls off / gravity off`, then `every 4: attack own`: it **fell through the floor** (y 711 -> 9432) and never attacked (state stayed 1). The class's own think seems to put gravity back on in mode 1, and with walls off it then falls. |
| 146 busy mask with `every 0.5: anim 0` | Merman PASS; Frozen Shade / Imp NOT EXERCISED | Merman: its states 2 / 4 kept animations 1 / 2 in every read (0 reads with animation 0) and it cycled 2 -> 3 -> 4 -> 0 every about 4.5 s (no freeze). Animation 0 showed only in state 3. The Frozen Shade stayed in states 0 / 1 and the Imp in state 0: neither reached its attack, so the rest / state 7 cases were not seen. |
| 147 on_ground after a jump | PASS | `jump 48 / goto b`; b: `if on_ground == 1: say "G landed" / goto c`; c: `wait 2 / goto a`: 19 "G landed" lines in 60 s, one per hop. The hops are 2.86 s apart = 0.78 s in the air + the 2 s wait, so the reaction came only at the landing, never on the think right after the take-off (that would give about 2.0 s cycles). |
| 149 timer turn at a take-off | NOT SEEN | Mode 1 Axe Knight with `while 1: move forward 1 / jump 48 / wait 1`: it went right to the far wall (1440 -> 2707), back left to the other wall, and right again, turning only at walls. No own 5 s timer turn happened in 60 s, so the take-off case never came up. |
| Walls ON regression | PASS | The zombie (mode 2, `move patrol 1` + `every 3: jump 48`) turned at both pen walls (1143 / 1303) every about 2.7 s, and its hops rose 48 px (y 736 -> 688). The Axe Knight hop loop is as in the last rounds (walls only). The Skeleton on_ground jumps are clean. |

State after part 13 (17:43):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 12 (16:26-16:38 KST; proxy round 52, md5 1627b459, unreviewed)

## Boot and soak

**No crash or hang.**
- Dojutsu run r52a: 60 s, 9 clones, read to 60.0 s.
- Dojutsu soak r52s: 62 s, 10 clones (the earlier soak layout, minus 3 clones to stay within the 10-custom-enemy limit, plus the two holds and the Merman copy), read to 62.0 s.
- Wrexxial soak r52sw: 62 s, the same 10, read to 62.0 s.
- No Application Error; both dlls synced with md5 1627B459. No "not the one" / "can't be read" lines.
- The log header still says "AI engine 2".

## Items

| Item | Result | Evidence |
| --- | --- | --- |
| 137 / 134 hold through jumps, two-state version | PASS | Player far left, `face right / goto b` + `while 1: move forward 1 / jump 48 / wait 1`: it walked right through every hop at about 62 px a second, 1616 -> 2774 (the wall), in 20 s, **no mid-floor turn**. Then it turned at the wall, walked left to the other wall, and right again: it turns only at walls. |
| 137 hold through jumps, one-state version | PASS | `face right / while 1: ...`: right 1952 -> 2775 (the wall) in about 13 s, back to the left wall, right again; walls only. |
| 138 hold without jumps | Hold ends as documented; see the note | `face right / move forward 1 / wait 1000` on a long shelf: it walked right; at 10.9 s its own timer turned it (+0xF3C0 -1) and it walked left. **But it then kept turning every 5.0 s** (+0xF3C0 +1 at 15.9, -1 at 20.9, ... 51.0), back and forth (x 1959..2252), not "left for good". That is its own walk timer after the hold ended. The item's "for good" is not met if read strictly. |
| 139 Axe Knight `attack own 2` / `3`, mode 2 | PASS | Both: state 3, animation 2, +0xF3EA 0 -> 1 about 0.3 s in (about 20 frames), state back about 0.9 s after the call, every 3 s. Frames (follow crop): with 2 **one axe flies straight and level** toward the player (r52a\own2_r52.png); with 3 **one axe is lobbed up in an arc** and comes down (r52a\own3_r52.png). (+0xF3D4 read 0 at its first byte, as before: the sub-state was not seen in that byte.) `attack own 1` again: animation 1, the throw at +0.7 s, back at +1.3 s. |
| 140 the same in mode 1 | PASS (memory) | `every 4: attack own 2` / `3` far from the player: state 3 + animation 2, +0xF3EA 1, then its own state 2, every 4 s. Frames not reviewed for mode 1. Near the player not run. |
| 141 Merman "its own AI" copy | PASS | Re-fetched script (no `anim` lines), "plus mine", next to the player (r52s): 60 s of attack cycles 0 -> 1 -> 2 -> 3 -> 4 -> 0 every about 4 s. All 14 state-2 runs lasted 1.81-1.87 s with animation 1, with **0 reads in state 2 with another animation: no freeze**. The `every 0.5: anim 0` variant (r52a) never entered its wind-up because a wall stood between it and the player (not exercised). |
| 142 refusal with walls off | **FAIL** | Mode 2 Skeleton `walls off / gravity on / jump 48 / wait 0.3 / attack own / wait 2`: with walls off the jump gave no rise; it fell through the floor at once. While falling (vy +235, y 762) the attack started: state 3 + animation 1 at 6.16, and **the bone was thrown at 6.64 while falling at y 944** (+0xF3B9 1). Its airborne flag +294 reads 0 with collision off, so the refusal probably doesn't see the fall. |

State after part 12 (16:38):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 11 (15:16-15:28 KST; proxy round 51 built 15:09, md5 18b62e6f, unreviewed)

## Boot and crashes

**No crash or hang.**
- Dojutsu, run r51a: 30 s, 7 clones, read to 30.0 s.
- Dojutsu, run r51b2: 32 s, 5 clones, read to 32.0 s.
- Wrexxial, run r51aw: 30 s, the r51a set, read to 30.0 s.
- No Application Error; both dlls synced with md5 18B62E6F. No "not the one" / "can't be read" lines.
- The log header still says "AI engine 2".
- One start (r51b) stalled at the main menu: the fast start stopped after "Start pressed on the title" and never reached the stage. No crash. The rerun (r51b2) went straight in (11.3 s). Most likely a one-off fast-start or focus hiccup; noted, not reproduced.

## Items

| Item | Result | Evidence |
| --- | --- | --- |
| 132 Axe Knight, mode 2 | PASS | `face player / attack own / wait 3`: state 3 + animation 1 at each call. +0xF3EA 0 -> 1 about 0.7 s later (the throw). State back to 0 about 1.23 s after the call, every 3 s. The follow crop shows **one axe** flying out toward the player and on (r51a\axe2_r51.png). Wrexxial: +0xF3EA set at 6.4, 9.4, 12.5 ... every 3 s. (+0xF3D4 read 0 at its first byte: the item's "+0xF3D4 1" was not seen; the field may sit at another byte.) |
| 132 Axe Knight, mode 1 | PASS | Far from the player (its walk): state 3 + animation 1, the throw at +0.7 s, then its own state 2; the crop shows **one axe** (r51a\axe1_r51.png). Near the player: the calls at 5.55 / 9.54 gave animation 1 + throw each, then state 2. |
| 133 airborne refusal | PASS | Mode 2 Skeleton `jump 48 / attack own / wait 2`, and `jump 48 / wait 0.3 / attack own / wait 2`: through 24 s of hops the state stayed 0, animation 2, +0xF3B9 0 (no throw in the air, ever). |
| 133 `attack own / wait 0.2 / anim 0` | PASS | Each call: state 3 + animation 1, then 0.2 s later state 0 + animation 0, no bone (+0xF3B9 0). It walked on at once (x 608 -> 735): no 5 s stand. |
| 133 Merman `every 4: attack own` + `every 1: anim 0` | PASS | Its sequence 2 (animation 1, about 1.8 s) -> 3 -> 4 -> 0 ran every 4 s, uncut by the `anim 0` calls. |
| 134 hold through jumps | **Partial / FAIL** | Player far on its left, `face right` + `goto b` / `while 1: move forward 1 / jump 48 / wait 1`: it moved RIGHT through the hops at about 60 px a second (1248 -> 1671, 6.4-12.7 s), then **turned round at 1671 (not a wall) and walked left** back to the left wall (1207), staying there to the end. 326 ground reads with flip 0 against 93 with flip 2. The hold held about 6 s, then was lost. |
| 135 Malachi | PASS | `move toward` + `every 4: attack own`: state 3 (animations 2 / 3) every 4 s, not moving during it (vx 0). Frames: it casts its spell (the skull portal) standing (r51b2\evil_r51.png). |
| 135 Frozen Shade | PASS | State 3 at the call, standing (vx / vy 0) through it, then state 1. Frames: the ice shots fly to the right, toward the player (r51b2\oferia_r51.png). |
| 135 Amalaric Sniper | PASS | From its state 5, each call gave state 8 + animation 2 at once (18.0, 22.0, 26.0, 30.0), back to 5. The frames show it drawing and loosing an arrow (r51b2\amala_r51.png). Its earlier calls landed while it was in its other states (2 / 3 / 7 / 9) and were not taken. |
| Merman's "its own AI" copy | **FAIL (freeze)** | The /api/enemylib/ai_original script for fm68, in "plus mine": it went wander -> approach -> its attack (states 2 -> 3 -> 4 -> 0) twice (16.3-19.5, 20.0-23.2). Then at 24.1 it **stayed in state 2 with animation 0 for the remaining 8 s** (no wind-up animation, no spit). Data: r51b2\mem.jsonl, object 40BB7680. |

State after part 11 (15:28):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 10 (13:29-13:43 KST; proxy built 13:11, md5 91fc2d96, unreviewed: `attack own`)

## Boot and crashes

- Dojutsu: 3 runs (r50a, r50b, r50c), each 30 s with 7-10 clones.
- Wrexxial: 1 run (r50aw), 30 s, the attack-own set.
- No crash or hang: every object was read to the end, there was no Application Error, and both dlls synced with md5 91FC2D96.
- No "own attack is not as the tools know it" / "not the one" / "can't be read" lines.

**But the log header says "base clones with AI engine 2"**, not 3 as the item asks, on both recomps. Either the header
isn't updated, or the dll isn't the engine-3 build; `attack own` does run, though.

## `attack own`

| Item | Result | Evidence |
| --- | --- | --- |
| 127 Skeleton, mode 2 | PASS | `face player / attack own / wait 2`: state +0xF3A4 0 -> 3 with animation 1 at each call. +0xF3B9 0 -> 1 about 0.6 s later (the throw). State back to 0 after about 1.3 s, repeated every 2 s. The follow crop shows ONE bone leaving its hand (r50a\skel_atk.png, about 6.6 s). |
| 127 Skeleton, mode 1 | PASS | r50c, walking near the player (state 2): each `attack own` gave state 3 + animation 1, then its own think went back to 2 (6.7 -> 8.0, 8.9 -> 10.2, ...), and +0xF3B9 reached 1 (one bone each time). In r50a, standing still in state 0 far from the player, it did nothing, as expected for a refused state. |
| 128 Axe Knight, mode 2 | **FAIL** | `face player / attack own / wait 3`: state 3 with animation 8 (the wind-up) at each call. After 0.24 s the state is back to 0, but animation 8 keeps looping, and **no axe is ever thrown**: +0xF3D4 and +0xF3EA stay 0. The follow crop over 6.0-9.2 s shows only the wind-up swing (r50a\axe_atk.png, axe_atk2.png). The same with `attack own` twice in a row. |
| 128 Axe Knight, mode 1 | **FAIL** | `every 4: attack own` (r50a far from the player; r50c near it): state 3 at the first call and then **stuck in state 3 for the rest of the run** (25 s), animation 0, not moving (x constant), no axe (+0xF3D4 0). |
| 129 request classes, mode 1 | Partial | fu_sg, YA_SK7 and syoku with `every 3: attack own`: no crash. fu_sg cycles states 0 -> 1 -> 2 with animations 0-4; YA_SK7 plays animations 4, 0, 1, 2, 3. The request bytes and projectiles were not checked (no time for frames). |
| 130 state classes, mode 1 | Mostly PASS (memory) | `every 4: attack own`:<br>- fm68: +0xF3A8 = 2 set, then states 2 -> 3 -> 4 -> 0 every 4 s;<br>- evil: +0xF3A8 = 3, state 3 with animations 2/3, back to 0;<br>- oferia: state 3, back to 1 (5 s cycle);<br>- amala: state 5 -> 8 with animation 2, back to 5.<br>harpy stayed in state 1 and imp in state 0, so neither reached its starting state (not exercised). matan0: its +0xF3A8 is not a clean field (noise). Projectiles were not checked in frames. |
| 131 refusals | **FAIL** (mid-air) / partial | Mode 2 Skeleton `jump 48 / attack own / wait 2`: the attack **started in the air** (state 3 and animation 1 at 6.01 with y 709, rising to 671; +0xF3B9 1 at 6.66 while still airborne at y 695). The item expects nothing until it lands. "Twice in a row" on the axe: no second wind-up, but no axe either (see 128). fu_sg `while 1: attack own / wait 0`: no crash, state unchanged. The dying / before-activation / hurt cases were not run. |

## Other items

| Item | Result | Evidence |
| --- | --- | --- |
| 126 gravity jumps | PASS | `every 3: jump 48` in mode 1: minoHD rises 48.0 px, succ 48.3, mimi00 49.4. No "airborne gravity is not as the tools know it" line. |
| 125 Disc Armor | PASS (memory) | `move toward`: stops at 407 (wall 416). `move patrol 1`: turns at each wall (442 / 598, walls 416 / 608), 10 turns in 24 s, no wall hits. No "disk00's own wall / ledge check" line. The flip toggles in memory at its stop, but earlier frames showed no flicker. The Enemy Maker warning for it was not re-checked. |
| 124 hold through jumps | Suspicious | `face right`, then `while 1: move forward 1 / jump 48 / wait 1` (my layout had the player on its RIGHT, not its left as the item asks): it flipped about every 0.5 s (48 flips in 24 s) between x 55 and 97, with 23 wall-hit onsets, and made no progress right. It did not keep facing right through the hops. |
| 122 evil hop at a wall | NOT SEEN | Malachi stayed in state 0 the whole run again (+0xF3E0 0), even placed 5 cells from the player. |
| 123 axe at a small step near a wall | NOT RUN properly | My step cells (hit 0x35 on the floor row) acted as a raised step: the knight stopped at x 695 in front of them and never reached the wall. The layout was wrong for the item. |
| 121 Preview in game | NOT RUN (harness) | Through the backend op on a spare-port server: preview_options lists the 10 layouts and 11 characters (Maria among them). preview_in_game on a ya_skl clone (layout "below", Soma) made the room, installed it as chapter 32 ("stage09_99") and asked Play to start. But Play ended with "game window not found" and no game started. That is this session's known limit: Play's own launch from a server started by this session fails, as in the memory note. It needs a normal HoD Tools start. Not a judgement on the feature. |

State after part 10 (13:43):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is my plain level (clean; zz_ct_s2 was a throwaway, per the editor session).
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed.
- The preview's test library enemy (sre3f) was deleted.
- Tools target Dojutsu. Servers stopped. No game running.

---

# Game test results 2026-11-15: part 9 (11:29-11:36 KST; proxy round 48 built 11:13, md5 37d21fae, unreviewed)

## Boot and soak

**No crash or hang.** Each recomp ran the same 10-clone stage for 60 s:
- Dojutsu (run r48): every object read to 60.0 s, 2585 rows;
- Wrexxial (run r48w): every object read to 60.0 s, 6611 rows;
- the clones: axe timer, snip0, disk00, fu_sg, 2 evil, axe at a ledge, Brute axe, Brute fm68, axe jump + forward.

Both dlls synced with md5 37D21FAE. Windows logged no Application Error, and there were no "own turn code" / "not the one"
lines. Wrexxial's positions match Dojutsu's.

## Items (Dojutsu r48; Wrexxial the same positions)

| Item | Result | Evidence |
| --- | --- | --- |
| 116 Brute hop in the air | PASS (mostly) | Axe Knight: vx -108 (1.8 px a frame toward the player) in the airborne reads, with 2 reads of vx 0 mid-air (7.33 / 7.38) in the first hop. It **cleared the 2-tile wall and landed beyond** (1434 -> 1400). fm68 Brute: vx -108 in every airborne read, and it cleared its 2-tile wall too (1654 -> 1620). Afterwards both stood boxed against my next pen's wall (my layout), hopping there. |
| 117 `jump 48` + `move forward 1` (axe, mode 1) | PASS (mostly) | In the air x moves about 1 px a frame the way it is drawn, steadily (1854 -> 1786 over 4 hops). About 1 in 8 airborne reads shows vx 0, but x keeps changing. Its flip stays 0 in the air (one 2 on a landing frame). At the pen wall it then keeps hopping in place (81 wall-hit onsets in 60 s). |
| 118 Malachi state 0 at a wall | PASS (state 0) | `move toward` with the player beyond the wall: it stopped at x 861 with the wall at 880 (before: 881, inside the wall) and stayed there, never inside. It stayed in state 0 (+0xF3A4 = 0) for the whole 60 s, so **state 1 and its bounce were never reached** (+0xF3E0 0.0). |
| 119 Malachi `turn` after its bounce | NOT SEEN | The second Malachi (move toward + `if not facing_player: turn`) also stayed in state 0 (x 1296 -> 1268, 20 px off its wall), so no bounce happened. |
| 120 feet-only classes | PASS | `move toward` into a wall: snip0 stops at 343 (wall 352), disk00 at 519 (wall 528), fu_sg at 695 (wall 704): about 9 px short, never in it. Memory showed disk00's flip toggling often at its stop (318 changes), but the follow-crop frames over 14.0-15.4 s (r48\disk_flk.png) show it facing the same way in every frame (mid-think samples). snip0 had a few such toggles. The Enemy Maker check (/api/enemylib/ai) gives the feet-only warning for Lerajie, Disc Armor and Skeleton Gunman by name. |
| 105 Axe Knight at a ledge | PASS (accepted behaviour) | It never stepped off in 60 s (y 615-616). It stands short of the edge (x 1095, the edge at 992), facing the player. |
| 89 Axe Knight timer | PASS | 29 flips in 54 s: the 27 AI turns plus a short own wall turn at its pen wall (11.8-12.3 s), which is allowed. |

State after part 9 (11:36):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed (13 lines, CRLF).
- Tools target Dojutsu. Server stopped. No game running.

---

# Game test results 2026-11-15: part 8 (10:01-10:07 KST; proxy round 47 built 09:57, md5 c8e82f04, unreviewed)

## Crash check (our think calls the Axe Knight's and fm68's own wall / ledge check functions)

**No crash or hang on either recomp.** The same stage was played 34 s on Dojutsu (run r47) and 34 s on Wrexxial (run
r47w), each with 9 clones:
- Axe Knight, mode 1: face player at a wall; face player at a ledge; `move toward` + `if wall_ahead: turn`; the Brute preset at a 2-tile wall; `every 3: jump 48`;
- fm68, mode 1: `move forward 1` into walls; `move toward` + `if wall_ahead: turn`; face player at a one-tile step;
- evil, mode 1: `move toward`.

Every object was read to the end (34.0 s; Dojutsu 1092 rows, Wrexxial 2590 rows), and Windows logged no Application
Error. Both dlls synced with md5 C8E82F04. No "own turn code" / "not the one" / "can't be read" lines. Wrexxial's
numbers match Dojutsu's (the same turn positions and counts, below).

## Items (Dojutsu r47, Wrexxial the same)

| Item | Result | Evidence |
| --- | --- | --- |
| 109 Axe Knight at a WALL, `face player` | PASS | It turned by itself 14 px before each wall (x 162 with the wall at 176; x 46 with the wall at 32), once per arrival (4 flips in 28 s), and was never turned back. No wall-hit flag. |
| 105 / 109 Axe Knight at a LEDGE, `face player` | Never steps off: PASS. Turns back: FAIL | It walked toward the ledge (1184 -> 1065, the edge at 1024) and then stood 41 px short of it for the rest of the 34 s, with no flip, y constant, and +0xF3FC constant (no own turn). The player was below, past the edge. It neither stepped off nor turned and walked back. |
| 110 fm68 at a one-tile step down, `face player` | PASS | It turned by itself 11 px before the step's edge (x 1291, the edge at 1280), walked back to the far wall, and returned every about 4 s (7 turns). It never went down the step. |
| 110 fm68, `move forward 1` into walls | PASS | It turned 12-13 px before each wall (205 / 340, walls at 192 / 352), 12 turns in 30 s. Never pressed into the wall: no wall-hit flag. |
| 111 / 107 Brute preset on an Axe Knight | PASS | The hop now rises 45-46 px (y 712 -> 667), and it **cleared the 2-tile wall** (x below 1530 from 7.3 s). Past the wall my level boxed it into a 2-cell gap in front of a tall wall (col 93: my layout's mistake), where it kept hopping (30 wall-hit onsets). `every 3: jump 48` on a standing mode 1 axe_am: the peak is 51 px above the ground (712.9 -> 662), against the 48 expected (about 3 px over the item's 2 px). |
| 112 `move toward` + `if wall_ahead: turn` | PASS | Axe Knight: 5 flips in 28 s, turning 15 px before the walls (513 / 383): no back-and-forth. fm68: it walks away from the wall as its own AI does, about 3 flips per 7 s (one per arrival). No wall hits. |
| 113 evil at a wall, `move toward` | NOT SEEN / suspicious | It went from 784 to 881 (the wall's x is 880) and stayed there with no flip, no wall-hit flag, +0xF3E0 always 0.0 (no bounce counted), y 696 constant. No bounce happened, and its position reads as at or in the wall. Frames: r47\crop\<evil address>\. |
| 114 Enemy Maker notes | PASS (backend) | /api/enemylib/ai with "plus mine" + `face player`: the note names "Merman", "Axe Knight", "Malachi" and "Buer" (never axe_am), and none for succ, dula00 or zombi. `move fly toward player 2` on the Axe Knight gets it too. The Bat with `walls on`: "Bat has no collision of its own ...". The page's separate "AI note" was not opened. |
| 115 Chimyriad fallback | NOT RUN | No time (needs a DLC build and a part missing). |

State after part 8 (10:07):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored, and the Play slot is the plain level.
- Wrexxial: dxgi.dll back to the 11-14 10:05 build, hodmods restored, its Play copy and dlc_packages.txt line removed (13 lines, CRLF).
- No DLC enemies were made. Tools target Dojutsu. Server stopped. No game running.

---

# Game test results 2026-11-15: part 7 (08:31-08:44 KST; proxy round 46 built 08:25, md5 94425dd9; Dojutsu only; DLC engine as built at 08:4x, unreviewed)

Boot: the first Play synced the 08:25 dll (md5 94425DD9 in the game folder) and reached the stage. 3 base-game runs and
1 DLC run, no crash. No "own turn code" / "not the one" lines.

**Crops now follow each enemy.** The player stands at col 40-48, so the camera stays at x 0, and each frame is cropped
around every clone's memory position (scratchpad gt15\r46*\crop\<object address>\, about 30 fps). DLC objects are not
in memory, so for them I tracked the moving blob in the frames and zoomed in on it.

| Item | Result | Evidence |
| --- | --- | --- |
| 89 Axe Knight timer | PASS | r46: in 24 s the flips came only at the 10 AI turns (5.70 ... 23.78), with 0 turns of its own between them. |
| 105 Axe Knight at a ledge, `face player` | Never steps off: PASS. Turns back at the edge: FAIL (as the item expects it) | r46b: a plateau 9 cells long ending at x 592, the player on the lower floor 144 px past the edge, 40 s. It walked to the edge in 7 s (stomp steps, x 496 -> 590.4) and then **stood at the edge for 27 s, facing the player** (flip 2, +0xF3C0 = 0 from 12.9 s). Its state alternated 2 / 3 (it throws axes at the player: an axe shows in the frames). It never turned round and walked back, and y stayed 616 (never off the ledge). +0xF3FC stayed 2.75 (no own turn). Frames r46b\axeledge.png (cropped round it, 2x) show it at the edge, facing the player and throwing. So the block works (no step off, no turning back toward the ledge), but the expected "turns by itself at the floor's end and walks back" does not happen while the player stays in reach of its attack. Two trips were not possible. |
| 106 fm68 at a wall, `face player` | PASS | Wall at x 720 between it and the player: it reached 732 (12 px off the wall), turned by itself, walked to 772, and the re-aim brought it back. That is 16 flips at about 1 s intervals, alternating at 732 / 772 for 18 s, and no wall-hit flag (+277) ever. |
| 106 fm68, `move toward player 1` | PASS | Wall at x 944: it turned at 955 (11 px off) and walked away with its own speed to the far wall (1126), and back. 6 turns in 18 s, one per arrival, no wall hits, never standing at vx 0 facing the wall. |
| 107 Brute preset (axe_am, mode 1) | PASS with a note | At the 2-tile wall (x 1184) it turns by itself and in the next frame faces the player again (flip 2 -> 0 within 0.03 s), then hops toward the player. That repeats every 0.55 s, with 9 wall-hit onsets in 24 s. The `jump 48` rises only about 32 px for a mode 1 Axe Knight (as item 35 found), so it never clears a 32 px wall and keeps hopping at it. |
| 100 buer, `move toward player 2` into a wall | PASS | 3 wall-hit onsets in 18 s (8.55, 18.38, 21.63): one bounce per approach, not every other frame. |
| 102 pros walk state | PASS | `face left` (+0x127E8 -> -1) at 7.81. At its own turn toward the target (8.39) +0x127E8 went back to +1 and it walked toward the target (vx +50) and stayed so: the hold ended. |
| 101 dula00 hold | Partial | The `face right` came while it was not turning by itself (+0xF3B8 = 0), so the "during its own turn" case was not exercised. It flipped with no animation 6. |
| 108 Enemy Maker warnings | PASS (backend) | Through /api/enemylib/ai, the call the AI page makes (spare port 8811, no game): boosk with `face player` / `turn` returns "the Spittle Bone never turns its picture in its own code ... face and turn only change the AI's direction ..."; ent the same text plus "(so the Treant can visibly walk backwards)"; axe_am in "extend" mode with `face player` or `move toward player` returns the ledge note ("...does not follow a player down off a ledge it turned at"); axe_am in "replace" mode returns no note. The page itself was not opened in a browser. A small wording point: the ledge note says "axe_am's own AI ..." (the code name, not "the Axe Knight's"). |
| DLC Medusa Head (73) | Not settled | Blob-tracked and zoomed 3x (dlc4\zoom_FCmeduhead_clone.png): it held still facing the player for 4 s, then patrolled back and forth (x 34..339). The zoomed sprite shows two looks, but they don't line up cleanly with the movement direction, and the head's own animation frames make it ambiguous. The original Medusa Head flew out of its crop by 7.6 s. |
| DLC Dracula mode 1 (82) | PASS (frames, weak) | His tracked centre steps between two positions (253 / 260 px) every about 2 s and holds in between: he turns at each AI turn and is not turned back by his own think. The zoomed sprite (dlc4\zoom_FcDracula_clone.png) is small, but alternate frames look mirrored. |

State after part 7 (08:44):
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored (modules empty, no baseclones.txt), and the Play slot is the plain level.
- Wrexxial: untouched (still as restored).
- The 2 test DLC enemies (zbp6g, eyqjy) were deleted and their enemymods folders removed.
- Tools target Dojutsu. Server stopped. No game running.

---

# Game test results 2026-11-15: part 6 (07:30-07:42 KST; proxy round 45 built 07:25, md5 13c60dd2; DLC engine 95b6eae15ec4; both unreviewed)

## Boot (103)

PASS on both recomps. Dojutsu: the first Play synced the 07:25 dll (md5 13C60DD2 in the game folder) and reached the
stage. Wrexxial: the same dll synced (md5 13C60DD2), hodproxy.log starts as before ("hodproxy 2 ...", "modules: ...
match", "hook: rexruntime.dll!RegisterRecompiledModule hooked", "baseclones: stage hook in place", "bcx: 129 thunks
made"), and the stage ran 14 s. The dxgi.chain.dll case was not tried. No crash in any run, and no "own turn code" / "not
the one" lines.

## Base-game (run r45 on Dojutsu, r45w on Wrexxial; memory about 45 reads a second)

| Item | Result | Evidence |
| --- | --- | --- |
| 95 boosk never turned | PASS | With `every 2: turn` + `face player`, its third sprite stayed 2 all run. Clone and original, placed the same way on identical blocks, matched read for read for 22 s (0 differences in x / y / third flip): they crawled round the block from y 415 to 735 together. No upside-down art was checked in frames. |
| 96 ent never turned | PASS (memory) | +0x13414 stayed 1.0 and its flip 0 all run despite `every 2: turn`. The model object was not read, and the frames are not usable (see the note). |
| 89 / 98 Axe Knight timer | PASS | Mode 1 `every 2: turn`, player away: in 22 s the drawn flip changed only at the 9 AI turns (5.83, 7.84, ... 21.89), with **0 extra turns of its own** between them. +0xF3FC drops by about 5.0 at each AI turn (0 -> -5.0; -3.14 -> -7.97; ...). Wrexxial: flips only at the AI turns too (5.84 ... 13.90). |
| 99 Axe Knight `face player` at a ledge | PASS (partial) | On a plateau with the player on the lower floor beyond the ledge: it walked toward the ledge (x 1344 -> 1493, the plateau ends at 1552) and never walked off (y stayed 616). A turn-back at the floor's end was not seen within the run, and the "player walks round" part was not run. |
| 97 fm68 state 0 | PASS (memory) | `face left` while wandering right (8.84 s): flip 0 and vx -40 in the same read (no moonwalk), +0xF3BC = 4.0 right after. Its own timed turns follow every 4.0 s (12.85, 16.86, 20.86), with vx sign = drawn side each time. Frames not checked (see the note). |
| 100 buer, 101 dula00, 102 pros | NOT RUN | No time. |
| Note on frames | - | The player stood at x 1600, so the camera scrolled and my fixed crop boxes missed the enemies: no usable crops for r45. The half-size full frames are in r45\. |

## DLC engine 95b6eae1 (run dlc3, Dojutsu; clones next to the player's start, full-res crops per pen, originals beside)

Builds: Ghost, Medusa Head, Kyokotsu, Dracula (mode 1), Legion took 38-40 s each, 195 s total for both recomps. The run
lasted 22 s with no crash. The module objects' addresses are not in hodproxy.log (modules have no log path), so there
are no memory reads of part flags.

| Item | Result | Evidence |
| --- | --- | --- |
| 73 Ghost | PASS (frames) | `face player` for 4 s, then `move patrol 2`: it stayed in place while facing the player (on its right), then flew back and forth (x 31..188 in the pen). Zoomed 4x (dlc3\ghost_zoom.png), the sprite has one orientation while facing the player and while moving right, and the mirrored one while moving left: it is drawn the way it moves, and facing the player. The ORIGINAL ghost beside it was never seen in its crop, so there is no comparison with an original. |
| 73 Medusa Head | NOT JUDGED | The clone and the original left their crops by 7.6 s (Medusa Heads fly off); too few frames. |
| 83 Kyokotsu | PASS (frames) | 2x crops: the clone's body looks whole in every sampled frame next to the original, which was attacking with its swords. Part flags were not read. |
| 84 Legion | PASS with a note | Full-pen crop (not cut): it crosses the pen and reverses once at each wall, with no back-and-forth. At the right wall it then stays still for about 2.5 s (left edge constant at 144 px from 11.7 to 14.3 s and 17.9 to 20.4 s) before coming back; at the left wall it turns straight away. Its round picture can't show mirroring. |
| 82 Dracula mode 1 | NOT JUDGED | Crops saved (dlc3\crop\FcDracula_clone) but not reviewed in time. |
| 66-72, 85, 104 | NOT RUN | No time. |

## State after part 6 (07:42)

- Dojutsu:
  - dxgi.dll back to the 11-14 18:31 build;
  - hodmods restored (modules empty, no baseclones.txt);
  - the Play slot is the plain level.
- Wrexxial:
  - dxgi.dll back to the 11-14 10:05 build;
  - hodmods restored, no baseclones.txt;
  - its Play copy HoDEditor_09 (package and header) and its dlc_packages.txt line removed (13 lines, CRLF).
- The 5 test DLC library enemies were deleted and their projects\enemymods folders removed.
- Tools target Dojutsu (no paths.json). Server stopped. No game running.

---

# Game test results 2026-11-15: part 5 (06:18-06:32 KST, Dojutsu; proxy 06:16 md5 da3ecf35; DLC engine af801e53ef36; both unreviewed)

Boot check: the first Play synced the 06:16 dll (md5 DA3ECF35 in the game folder) and reached the stage. 3 runs, no crash.
None of the logs has an "own turn code ..." or "not the one" line, and none has glued lines (r44a / r44b; 94 PASS for
these short sessions). Data are in scratchpad gt15\r44a, r44b and dlc2 (mem.jsonl, crop\<class>\ frames).

| Item | Result | Evidence |
| --- | --- | --- |
| 89 Axe Knight mode 1 | PASS (memory) | `every 2: turn` with an original in the same pen and the player away. The drawn flip changes once at each AI turn (6.11, 8.14, 10.14, 12.17, 14.18, 16.18) with +244 following, and no flick back within frames any more. The other flip changes (11.64, 13.84, 15.0, 17.42) are 0.6-1.5 s after an AI turn: its own turns (it bumps into the original in the shared pen). Frames were not reviewed one by one. |
| 90 fm68 mode 1 `face player` | PASS (from frames) | Memory still shows single-sample flips to the other side (6.34, 6.57, 11.10, ...), but the frame crops at 30 fps over 6.28-6.62 (two of those samples) show it facing the player in every frame (r44a\fm_zoom.png). Those samples were mid-think, as the item warns. armc02 `face player`: steady, no flip change. |
| 86 boosk | PASS | Its THIRD +260 sprite flips 0 / 2 at each AI turn; the first keeps its flip; +120 unchanged. While crawling (+0xF3B8 0.0) +0xF3B4 took the side (-1); while climbing (+0xF3B8 -1.0 / 1.0) +0xF3B4 stayed 0.0. No original was placed. |
| 87 buer | PASS | +0xF3BC changes sign at each AI turn and vx reverses at once (+30 / -30); +260 is not touched. States 2 / 3 and the sparks were not seen. |
| 88 ent | PASS (memory) | +0x13414 = -1 / +1 at each AI turn. The model object and the body mirroring in frames were not checked. |
| 92 dula00 | PASS | AI turns at 6.11 and 8.14 flipped it with no animation 6 (its animation stayed 0 / 1). Animation 6 at 9.97 came from its own turn before the 10.14 AI turn. Waiting during its own turn was not seen directly. |
| 91 hold, halfh | PASS | `face left` + `wait 20`: it walked left, turned by itself at the wall (and at the original in the same pen) and walked away. No pushing; F58C follows. |
| 91 hold, evil | NOT SEEN | evil stood still for the whole run (vx 0), so no wall turns happened. |
| 91 hold, pros | PASS | After `face left` (+260 0,0,0,2,0) it walked left (vx -50): no moonwalk. |
| 66 / 83 / 73 / 82 / 84 (DLC) | Partial (frames only) | 6 modules were rebuilt with engine af801e53: zombie, Kyokotsu, Ghost, Medusa Head, Dracula (mode 1), Legion. 38-40 s each, 233 s total for both recomps. One 22 s run on Dojutsu with no crash. Modules have no log path, and at the zoom the Play view uses the sprites are small:<br>- the Ghost patrols back and forth after face player (its facing is too small to judge);<br>- Kyokotsu's body looks whole in every sampled frame;<br>- Legion (84) crosses its pen both ways, about 3.5 s per crossing. Near each wall the tracked centre wobbles for 0.3-0.9 s (several sign changes): this may be jitter, or just my tracking where the sprite is cut off at the crop edge, so it is not settled.<br>- Medusa Head and Dracula sheets were not reviewed.<br>No memory reads of DLC objects (their addresses are not logged). |
| 67-72, 85 | NOT RUN | No time. |

State after part 5:
- Dojutsu: dxgi.dll back to the 11-14 18:31 build, hodmods restored (modules empty, no baseclones.txt), and the Play slot is the plain level (HoDEditor_31).
- The 6 test DLC library enemies (hee3s, bpqx9, hwunv, di5ji, stykr, dwxt7) were deleted and their projects\enemymods folders removed; projects\enemies holds only u4g7s again.
- Wrexxial untouched. Tools target Dojutsu. Server stopped. No game running.

---

# Game test results 2026-11-15: part 4 (04:55-05:10 KST, Dojutsu; proxy build 04:47, round-43 turning, md5 d1a87c92, unreviewed)

Boot check: the first Play synced the 04:47 dll (its hash matched tools/bin) and reached the stage in 11.4 s. No crash in
any of the 3 runs (r43a, r43b, r43c). None of the 3 logs has "own turn code is not as the tools know it", "not the one",
or "can't be read". Method:
- each clone (mode 1, `every 2: turn` unless noted) stands next to an ORIGINAL of its class in a split pen;
- every sprite of +260 / +244 (flip +0x30, +0x10, anim) and the named fields were read about 45 times a second;
- frame crops of each pen were grabbed at about 25-30 fps (scratchpad gt15\r43a, r43b, r43c, crop\<class>\).

| Item | Result | Evidence |
| --- | --- | --- |
| 74 halfh | PASS | Its first sprites of +260 and +244 flip together. +0xF58C = +1.0 after the turn to flip 0, and -1.0 after the turn to flip 2. Between turns its own walk goes that way (flip 0: vx +240; flip 2: vx -240), the same as the original (flip 0 with F58C +1 walks right). **It LOOKS right with flip 0**: frames r43a\halfh_look.png, horse's head to the right, the same as the original walking right with flip 0. +120 never changes on either. |
| 75 pros | PASS (memory) | Turn left: +260 = 0,0,0,2,0 (the fourth keeps its placed 2), +244 = 0000, the fifth's +0x10 = 10, +0x127E8 = -1. Turn right: 22222 / 2222, the fifth's +0x10 = -10, +0x127E8 = 1. The original turning toward the player: 22202 / 2222, +0x10 -10, +0x127E8 1 (its fourth keeps its placed 0). The extra object's +0x6C was not read, and "looks joined" was not checked in frames. |
| 76 nirus | PASS | Both lists (1 + 1 sprites) flip at each turn. |
| 76 syoku | PASS | Placed right: flip 0 with +0xF3B8 = 1.0. After a turn: body flip 2, all 9 +244 sprites 2, +0xF3B8 -1.0, the same as the original placed left (2 / 2s / -1.0). In frames (r43b\b_look.png) the turned clone's head points left like the original's. |
| 76 wdrag | PASS | Body and +244 first sprite flip; +0xF3AC = 2 / 0 with the flip; +244's second stays 0. The original was placed left: 0 / 0. |
| 76 oferia | PASS | All 16 +260 sprites and the +244 sprite flip together; +0xF57C = +1 right / -1 left. The original was placed left: all 0, F57C -1. |
| 77 maze | PASS | Turn left: +260 = 0,2,2, third +0x10 = 3.0 (the first's 0 - (-1 x 3)), all +244 = 2, +0xF4A8 = -1. Turn right: 2,0,0, third +0x10 = -3.0, +244 all 0, +0xF4A8 = +1. Its own think's own facing-left state on the original is exactly 022 / 2222222222 / +3 / -1. The next reads keep it. |
| 78 succ, patrol 2 | PASS (memory), frames inconclusive | In 14 s it turned 7 times, once per wall (x 54..314, a turn every 2.1-2.2 s, no back-and-forth in about 25 reads a second). The frame crops at this zoom show the succubus too small to judge its facing. |
| 78 succ, face left hold | PASS | No flip change during the 4 s `face left` state. 0.4 s after the state change (log "SH state b") it turned to the player (flip 2). +0xF40C was not checked. |
| 79 dula00 | PASS | After each AI flip its first sprite plays animation 6 (+8 = 6). "No animation when it already faced that side" was not tried. The original never turned (no player near). |
| 80 sakyu | PASS | +0xF3CC = 2 / 0 with the flip after each AI turn; +0xF3D0 stays 0. The original never turned. |
| 81 | PASS | The mode 2 zombie is visible from its AI start (5.81 s, "ZS shown"). No glued lines in the 3 logs (31 / 35 / 42 lines: short sessions, not a long one). |
| 40 | PASS | Mode 2 axe_am patrol: +260 / +244 flip together at each wall turn and the +244 +0x10 = +-10, the same as the original's own turn (-10 to +10 at 7.62 / 7.66). |
| 58 | PASS, with a note | Mode 1 axe_am `every 2: turn`: the shield follows the body, but its own think turns it back toward the player within 0.04-0.1 s (20 flip changes in 14 s, in pairs). On screen that is a 1-3 frame flick at each AI turn (mode 1 by design: the class's own think wins). |
| fm68 mode 1 `face player` | FLICKERS | 3 brief flips to the wrong side in 14 s (10.02-10.09, 11.54-11.58, 11.65-11.69). Frames r43c\fm68_flk.png show the body mirrored for about 3 frames (10.05-10.12), then back. |
| armc02 mode 1 `face player` | PASS | One flip at its AI start, then steady. |
| 16, 19, 20 | NOT RUN | Play (play_chapter) refuses to start while the game is in a stage ("go back to the main menu first"), and there is no scripted way back to the menu here. Item 19 also needs killing a clone. |
| 1-7 | NOT RUN, except 7 | 1 and 2 need DLC modules (not to be touched tonight). 3, 4 and 5 were not done. 4 is partly covered by other runs: ent and armc02 clones ran on Dojutsu, and armc02 on Wrexxial in part 3. 7: every fast Play tonight worked, 11.2-11.6 s to the stage on both recomps; the cursor fallback and title box were not specifically tested. |

State after part 4 (05:10):
- Dojutsu: dxgi.dll is back to the 11-14 18:31 build, hodmods restored, no baseclones.txt, and the Play slot is the plain level zz_test_gt15_plain (HoDEditor_31).
- Wrexxial: not touched in this slot; still as restored in part 3.
- Tools target Dojutsu (no paths.json). Server stopped. No harmonyrecomp running.

---

# Game test results 2026-11-15: part 3 (03:43-03:57 KST; proxy build 03:40, the turning rework, md5 09412ed1, unreviewed)

All 5 runs below used tools/bin/hodproxy/dxgi.dll 2026-11-15 03:40:05: it was synced into each game folder at Play,
and the md5 matched every time. No crash on either recomp. The first Wrexxial run doubles as the boot check of this
build. A small log observation: in runt, two "bcx: ... AI runs" lines were written onto one line with no newline
between them (frdm / YA_SK7 / halfh). That looks like concurrent log writes.

## Wrexxial smoke (run runw, recomps\wrexxial\game, tools switched with use_game.py and back with --default)

| Item | Result | Evidence |
| --- | --- | --- |
| boot / 22 / 31 | PASS | The 03:40 build booted; fast Play reached the stage in 11.6 s. The log has "129 thunks made", "43 vtables copied", and no "not the one the tools know" / "can't be read" line. |
| 24 | PASS | zombi turned at 536.6 (one-tile block) and 311.9 (wall). ya_skl turned at both platform ends (900.5 / 651.7), feet on the platform. axe_am turned at 1174.4 / 984.9 (pen walls 1184 / 976). |
| 40 | PASS | The axe_am clone's +244 sprite flips with the body, with at most one read of lag (the original lags the same way). Its +0x10 is -10 facing left and +10 facing right at every turn, the same as the original next to it. With this build, +0x10 sometimes reads 9.99994 / 10.00006 for a frame (rounding in the class's own turn code). |
| 49 | PASS | Placed right: invisible until its AI starts, then flip 2 from the first visible frame. Placed left (forward 1): flip 0 throughout, walked left to the wall. |
| 41 | PASS | jump 48: rise 48.1 / 47.9 px, 0.78 s in the air (the same as Dojutsu). |

## Dojutsu, turning next to originals (run runt, mode 1 `every 2: turn` unless noted)

| Item | Result | Evidence |
| --- | --- | --- |
| 58 | PASS | Mode 1 axe_am: at each AI turn the shield flips with the body, +0x10 = +-10, and +0xF3F0 = +-1 with the body. Its own think then faces it back toward the player 0.05-0.2 s later; the shield follows each time. Mode 2 axe_am: every 2 s the shield flips (at most one read late), +0x10 = +-10 and +0xF3F0 = +-1, matching the original's values at its own turn (original: F3F0 -1 / +1, +0x10 -10 / +10). |
| 59 / 53 | PASS (turns) | halfh: the +260 and +244 first sprites flip together at every turn, and +120 stays 1.0. The patrol-2 part was not run. |
| 60 | PASS | cyupa: +120 / +124 = (+-1, 0). The +260 first sprite flips, and the +244 first sprite takes the same flip in the same read. |
| 61 | PASS | grasha: the body flips with +120; the +244 first sprite stays 2 (does not flip). The ORIGINAL grasha did the same at its own turn (t 8.12: +260 -> 2, +244 stays 0), so the per-frame copy is not happening in the game. |
| 62 | PASS | frank: the +260 first and +244 first sprites flip together, +0xF3F0 = +-1, +120 stays 1.0. It walks the way it is drawn (x decreased while drawn left). The second +260 sprite was not read. |
| 63 | PASS (frdm) | The +260 and +244 first sprites flip together, and +0xF3C0 = +-1. The object at +0xF3A8 was not read, and its attack was not checked. thdm / sedm were not run. |
| 64 | Jittery (as the item expects) | succ, mode 1, patrol 2: at each wall the drawn flip toggles 2 / 0 about 8 times within 0.3 s (vx alternates +35 / -120), then it walks away (1751 -> 1719, later 1903 -> 1722). That is better than part 2's endless jitter on the 03:13 build with patrol 1: it gets free now. |
| 65 | PASS | evil: the body flips and +0xF3C8 changes sign at each turn (-1 / +1). YA_SK7: the body flips and +0xF458 = 0 throughout. |

## Dojutsu, phase 1 (runp) and the fall-through flag (runq)

| Item | Result | Evidence |
| --- | --- | --- |
| 9 | PASS (mechanics) | The data-only zombi.090 is added to the class map with the class's own factory ("-> zombi (8236E708) added", no "our factory"). Its object's +0 is 0x821E55F0 (the class's own vtable). HP 4321 from its record. Its behaviour against an original could not be compared: both depend on the zombies' random rise timers, and the clone and one original stayed underground for all 18 s. |
| 10 | PASS | Mode 1 zombi with an empty AI: +0 is the copied vtable (40B848F0) and the originals' +0 is 0x821E55F0. It rose and turned toward the player like an original that rose at a similar time. |
| 11 | PASS | Mode 1 `move toward player 1`: zombi 704 -> 956, axe_am 800 -> 1006, bat 1056 -> 930, all toward the player (928). Flip matched facing in every visible read. |
| 13 | PASS (log) | "bcx: zombi.095 draws from DLC01:data/opd/enemy/zombi_095/p_zombi.opd" and "armc02.096 draws from DLC01:data/opd/enemy/armc02_096/p_armc02.opd" ("no AI, own sprites"). The recolour was not confirmed in frames: at that sampling the clone showed only as the red mound. |
| 14 | PASS (partial) | HP from its record: the data-only clone's +152 = 4321. Kill / destructor were not run: it needs killing in game. |
| 15 | PASS | A spawner of "@tsp" made 3 clones (x 1609 / 1640 / 1796, +0 = the copied vtable). Each said "SP spawned clone thinks", so the group path reaches our factory thunk. |
| 17 | NOT RUN | A hand-damaged hodmods\baseclones.txt is rewritten by Play's sync at launch (before == after in runq), so a damaged file can't reach the game through Play. It needs a launch without Play, which doesn't reach a stage here. |
| 48 | PASS | dula00 and ent (mode 1, patrol 1) placed on one-way platform cells (hit 0x01) both have +300 = 1 and fell through the platform to the floor once their collision came on (feet y 79 / 53 put them on the floor at 736). ledge_ahead stayed 0 on the floor: it follows what the game did to their feet. |
| 16, 19, 20, 21, 1-7 | NOT RUN | No time. 16/20 need a second stage in one game session. 19 needs killing a clone. 21 is hard to force. |

## State after part 3 (03:57)

- Both game folders were put back from my backups:
  - Dojutsu dxgi.dll = the 2026-11-14 18:31 build;
  - Wrexxial dxgi.dll = the 2026-11-14 10:05 build;
  - hodmods files restored, no baseclones.txt, modules folders empty.
- Wrexxial:
  - the Play copy HoDEditor_09 (package and header) that my export created was removed;
  - its "HoDEditor_09" line was removed from recomps\wrexxial\game\dlc_packages.txt (CRLF kept, 13 lines as before).
- Dojutsu's Play slot holds the plain level zz_test_gt15_plain (HoDEditor_31), with no clones.
- Tools target Dojutsu (no paths.json, as before). The editor server on 8811 is stopped. No harmonyrecomp running.

---

# Game test results 2026-11-15: part 2 (02:58-03:24 KST, Dojutsu release runtime, proxy 02:57 then 03:13)

10 Play runs (fast Play: 11.2-11.4 s to the stage), with no crash. Each run read every clone object's fields from guest
memory about 50 times a second, from hodproxy.log's "object X made with the copied vtable Y" plus a scan for the copied
vtable values: position, +120, velocity, +152, +232, +277/+278/+285/+293/+294, wall/feet points, and the first sprites
of +260/+244 (flip +0x30, anim, visible, loop flags, raw bytes). Each run also grabbed frames at about 25-30 fps.

Files are in the scratchpad gt15\ folder:
- the levels: projects\zz_test_gt15_*.json;
- per run: runN\mem.jsonl, hodproxy.log, sheet_*.jpg and frame PNGs;
- the analysis scripts ana.py, ana_jump.py and ana_parts.py.

## Results

| Item | Result | Evidence |
| --- | --- | --- |
| 8 | PASS | Every run logs:<br>- "bcx: 129 thunks made (828CC8C8..828CCAC8)";<br>- "43 vtables copied";<br>- the settings lines ("only its AI" / "AI beside its own");<br>- "added (our factory: its own settings)";<br>- "object ... made with the copied vtable". |
| 22 / 31 | PASS | No "not the one the tools know" or "can't be read" line in any of the 10 logs. |
| 18 | PASS | `say` writes "ai <obj>: ..." lines. |
| 23 | PASS (partial) | "bcx: a zombi clone fired shot 11:100": legion fire is installed here, so the "not installed" path could not be tried. Axes are visible in the run5 frames, from mode 1 zombi with face player + shoot axe, and from a mode 2 zombi shooting every frame. No crash, and the memory-read rate stayed steady at 52 a second. Shot counts per second, and whether the axes hurt, were not measured. |
| 24 | PASS | run1, patrol 1:<br>- zombi turned at x 536.7 (one-tile block at 544) and at 311.7 (wall at 304);<br>- ya_skl turned at both platform ends (899.7 / 651.1; platform 640..912) with its feet on the platform;<br>- axe_am turned at 1268.6 (2-tile step at 1280) and 1017.9 (wall at 1008).<br>run2: the bat on the ceiling (y 16) turned only at the walls (1206 / 986). |
| 25 | PASS | run4:<br>- zombi with walls off fell through the platform (+293 = 0);<br>- walls on in the air (+293 = 1): it landed on the floor (y 736);<br>- at walls on, x moved 400 -> 393 (pushed out, 7 px);<br>- the bat with walls on + jump 50: y stayed 16, +293 stayed 0.<br>The "walker frozen inside a wall" limit was not tried. |
| 26 | PASS (partial) | The zombie's body is shown (visible 0 -> 1) once the AI starts. anim 1 loops on the zombie, anim 0 on ya_skl and axe_am. The attack-box hurt was not measured. |
| 27 | PASS (partial) | A zombi placed at x 2640 (off-screen) was activated at the same time as the others (1.65 s), with no fall (y 736) and normal patrol. No late activation could be produced, so "waits until activated" was not seen as a delay. |
| 28 | PASS | on_ground said 1 standing and 0 in the air, at every jump (run3: 5 jumps on each of 2 clones). |
| 29 | PASS | Wall points read (x): succ 2 at 5, cyupa 3 at 4, fm68 3 at 4, halfh 5 at 16, minoHD 4 at 17, syoku 2 at 16; final has 0. Turns sit about \|x\| + 1-2 px from the wall: cyupa 490.7 (wall 496), halfh 958.5 (976), minoHD 1059 (1040). |
| 30 | PASS (bat) | The bat's +285 became 0 at its AI start (mode 2 turns its gravity off) and stayed 0 after its own `gravity on` / `gravity off`. |
| 32 | PASS / FAIL | PASS:<br>- ya_skl feet y 18, axe_am feet y 24;<br>- they turn at platform ends with their feet on;<br>- mode 1 patrols of cyupa, fm68 and halfh are clean.<br>minoHD, mode 1: extra turns mid-pen (its own think, toward the player).<br>**FAIL, succ mode 1 patrol:** it jitters against the left wall from 7.8 s to the end of the run (x 54-56, about 60 turns, wall_ahead toggling 1/0). See the notes. |
| 33 | PASS (partial) | Turns at a one-tile block (zombi), a full wall, and a 2-tile step (axe_am). The tall class (11 wall points) was not found: final has no points. |
| 34 | PASS (partial) | +277 became 1 when a forward-walking zombi pushed into a wall (run2, from t 7.51 on). Patrols always turned before touching, so "turns once on the flag" was not seen. |
| 35 | PASS with a note | mode 1 axe_am `every 3: jump 50` jumps and lands, but rises only 24-31 px. See the notes. |
| 36 | PASS | "Z36 stale" was never said. "a1 done" then "a2 done" repeat in order. |
| 37 | PASS with a note | 45 and 22.5 degree ramps: zombi, zombi (22.5), ya_skl and axe_am walked up and down without turning, and turned only at the walls (positions match the walls). No "cell type query" log line. **Note:** every walker said "ledge 1" then "ledge 0" once, going UP its ramp. It caused no turn. |
| 38 | PASS (borderline) | Going down the ramp: airborne (+294 = 1) for 0.15-0.2 s twice per descent. The worst float is 8.0 px over the slope line under the position: zombi, and ya_skl 8.0. |
| 39 | PASS | syoku mode 1 with walls on stayed on the floor (y 736) for 18 s. Its counts were not zeroed here (walls 2 / feet 3). ya_skl with gravity off + patrol: ledge_ahead stayed 0 on the flat floor. |
| 40 | FAIL with proxy 02:57, PASS with proxy 03:13 | Flip +0x30 matched on both sprites in both builds. With 02:57, the axe_am clone's +244 sprite kept +0x10 = +10.0 facing left; the original sets -10.0 (shield behind the body, frames run2\cmp_zoom.png). With 03:13 (run9): the clone's +0x10 is -10.0 facing left and +10.0 facing right at every turn, the same as the original, and frames run9\cmp_fix.png show the shield in front, matching the original. |
| 41 | PASS | jump 48: rise 46.2-48.0 px, 0.78-0.79 s in the air. jump 96: rise 95-97 px, 1.13-1.15 s. |
| 42 | PASS (from frames) | Rebuilt modules (45 s for the first build on both recomps, 39 s each after). Warg (patrol 1) went back and forth between walls 928..1216 without getting stuck. Kyokotsu turned at the 8 px half block (0x33) at x 1440. The 1-16 px-short detail can't be judged from frames. |
| 43 | PASS (from frames) | Slogra (patrol 1) on a 27-cell platform walked its full length and turned at both ends without falling. No jitter seen at 0.5 s sampling. The slope part was not run. |
| 44 | PASS | 5 rebuilt DLC modules ran for 22 s with no crash. Patrols turned. |
| 45 | PASS | ya_skl anim 0 said "S45 cycle" on edges and never "done stays 1". "A45 attack done" came once per attack. |
| 46 | PASS | ya_skl: forward 2 s, then `move home 1` until `distance(home) < 8`. "HM home reached" was said and it stopped at 966.9 (home 960). The chaser preset itself could not be tested: a walking player cannot outrun it. |
| 47 | PASS | forward 20: 7.95-7.99 px/frame (vx field 480). |
| 49 | PASS | Placed right: +120 = 1 and flip 2 from the moment it shows; walks right. Placed left: flip 0; walks left. Before the AI starts, the zombie is invisible (visible 0). |
| 50 | PASS | pros: +232 = 0.5, rise 46-48. cyupa: +232 reads 1.0 (as the item allows), rise 47.8-48.2. |
| 51 | PASS | Running jump (forward 8, jump 96): rise 95.3-98 px. |
| 52 | PASS | patrol 2 + jump 6: the turn at the platform end at 6.82 happened while falling (vy +19, 5 px over the floor), not while rising. It never fell off the platform. |
| 53 | PASS | halfh mode 1 `every 2: turn`: the +244 first sprite flip equals the +260 first sprite at every turn. |
| 54 | PASS | frank: forward 20 measured 20-21 px/frame. jump 300: rise 298-300 px, 1.95 s. |
| 55 | PASS | zombi: walls off + jump 48 rose 47.7 px, then fell through. DLC skeleton (rebuilt module), from frames: rose about 48 px (32 half-px at 0.662 scale), then fell through the platform. |
| 56 | PASS (from frames) | The Panther clone with patrol 2 turned at both walls. |
| 57 | PASS (indirect) | The patrols turned at walls and ledges, so the queries ran. No crash. |
| 1-7, 9-17, 19-21, 48 | NOT RUN | No time in this slot. Wrexxial smoke tests (22/31, 24, 40/49, 41): NOT RUN, left for the next slot. |

## Notes

- **35, mode 1 axe_am jump:** the same start speed as a zombie's jump 48 (vy -240), but vy reaches 0 in about 0.21 s,
  against 0.33-0.37 s on the zombie. That is about 1.6 times the deceleration (about 1100 vs 700 px/s²). Rise 24-31 px,
  air time 0.45 s (run4, run9). +232 reads 1.0 and +285/+293 stay 1. So the class's own think probably adds a gravity
  step of its own in those frames on top of the base gravity. pros and cyupa in mode 1 rise the full 48. Trace:
  run4\mem.jsonl, key 1_axe_am_*, t 5.67-6.15.
- **AI start delay:** in every run the AI starts about 4 s after the activation (+278 at 1.6-1.8 s, first AI action at
  about 5.7 s). Probably the stage's start fade, not a fault.
- **32, succ (mode 1) with patrol 1:** at the left wall, the class's own think gives vx -35 (its own walk), which keeps
  it pressed on the wall. The engine turns it right each time (+277 / probe), the class turns it back, and it turns
  every 0.05-0.2 s. Rows: run7\mem.jsonl, key 0_succ_*.
- **37 ledge blip:** each ramp walker said "ledge 1" then "ledge 0" once, on its way up. The say lines have no times,
  so the exact spot (the foot or the top of the ramp) is not known. It did not turn.
- **DLC modules** have no log path (`say` does nothing in a module, hodai_engine.cpp:814), so items 42-44 and 55-57 on
  DLC clones are judged from frames only.

## State after this slot

- Dojutsu folder:
  - dxgi.dll put back to the 2026-11-14 18:31 build (the user's state before tonight);
  - hodmods files (fastplay.used, hodproxy logs, modules.txt) put back from my backup;
  - no baseclones.txt; hodmods\modules is empty.
- Play's next sync will copy in the current tools/bin/hodproxy/dxgi.dll (03:13) again.
- Test library enemies (5 DLC clones: ct5a3, jiur4, byu3w, p8yqi, gx3sv) were deleted through /api/enemylib/delete, and
  their built folders were removed from projects\enemymods. projects\enemymods\approved.json was rewritten by the run10
  export (03:21) with Play's copy approval; I had no earlier copy to put back.
- Play's slot holds the plain test level zz_test_gt15_plain (HoDEditor_31).
- Test levels kept in projects\: zz_test_gt15_patrol, _plain, _run2.._run9, _slopes.
- The editor server on 8811 is stopped. No harmonyrecomp running. Tools still target Dojutsu. Wrexxial untouched.

---

# Part 1 (history): the boot crash

# In-game test results, 2026-11-15 (02:37-02:54 KST, Dojutsu release runtime)

## Summary: BLOCKED. The current HoD proxy crashes the game at boot

The proxy build tools/bin/hodproxy/dxgi.dll (321024 bytes, 2026-11-15 02:28, log line "hodproxy 2 ... base clones
with AI engine 2") kills harmonyrecomp.exe about 3 s after start on Dojutsu. That happens with or without
hodmods\baseclones.txt, and with or without fast Play. No stage was ever reached, so no enemy item could run.

Evidence (4 starts, all the same):
- Windows Application log, event 1000: faulting module dxgi.dll (time stamp 0x6af89a50), exception 0xC00000FD (stack
  overflow), fault offset 0x170F7. Seen at 02:45:21 (Play run 1, base clones in the level), 02:48:46 (Play run 0, no
  base clones: Play's export had removed baseclones.txt) and 02:51:08 (game started directly, no Play, no fast start;
  exit code C00000FD after 3.3 s).
- hodproxy.log stops after its 4th line every time:
  ```
  hodproxy 2 (dxgi.dll proxy for HarmonyRecomp enemy modules; base clones with AI engine 2)
  fastplay: armed by Play          (only in the Play runs)
  modules: built for rexruntimerd.dll 6AD44AE7 00EB7000; running rexruntimerd.dll 6AD44AE7 00EB7000: match
  hook: rexruntimerd.dll!RegisterRecompiledModule hooked (0 module(s) to add)
  ```
  The next line, which older builds write, is "baseclones: stage hook in place" (install_hooks, hodproxy.cpp:1615).
  So the overflow happens after DllMain/patch_exe, when the runtime calls RegisterRecompiledModule: hook_register
  (hodproxy.cpp:1660), which runs install_hooks, or something it calls, before that log line.
- The game log (runtime\...\logs\harmonyrecomp_027/028.log) ends at "[gpu] DXGI adapter: NVIDIA GeForce RTX 4090".
- Copies: scratchpad gt15\crashlogs\hodproxy.log / hodproxy.prev.log.

Control runs, same game and same session, direct start:
- The previous proxy (the one that was beside the game, 2026-11-14 18:31, "AI engine 1") boots: alive after 15 s, with
  "baseclones: stage hook in place" and "bcx: no hodmods\baseclones.txt at start ...".
- The round-33 test build (scratchpad r33rev_high\dxgi_test.dll, 2026-11-14 18:40, also "engine 1") boots: alive
  after 12 s, the same lines.
- No engine-2 build older than 02:28 was found, so I could not bisect further.

Where it faults: offset 0x170F7 is the stack-probe loop of __chkstk (`movb $0,(%r11)` at 0x1800170F7, in the
function at 0x1800170C0). Only 5 functions in the DLL call __chkstk with a fixed frame:
- 0x103B8 bytes: the DllMain/load_real path (file_has_mark's 64 KB buffer). It already ran fine, since its log lines
  are there.
- 0x10158 bytes: bcx_read_settings, which also has a 64 KB buffer. It is not reached at boot.
- 0x1450 / 0x1450 / 0x1470 bytes: three functions at 0x18002DF16 / 0x18002E01E / 0x18002E13E, probably CRT printf
  internals.

No single frame is big enough to use up a 1 MB stack, so the likeliest cause is unbounded recursion on the
registering thread, ending in one of those probes. A huge inlined frame is the other possibility. I did not pin it down.
- install_hooks and hook_register are unchanged since the r38 backup (scratchpad hodproxy.r38.bak, 2026-11-14
  23:10).
- Things that are new since engine 1 and worth a look first:
  - `static thread_local BcxOkCache t_okc` (hodproxy.cpp:789-790, round 40's region cache), which brings a .tls
    section into the DLL;
  - anything in the engine-2 code that runs from hook_register / install_hooks / bcx_boot, or at static init.

Not a display or session problem: the engine-1 proxies boot on the same machine minutes apart.

## Per item

All Dojutsu items 1-57: NOT RUN (blocked by the boot crash). Items 8 / 22 / 31 count as FAIL because they are boot
checks and the boot itself fails. Wrexxial: NOT RUN. Syncing the Wrexxial game would have put the same crashing
build there, and the user's game would then not start, so I left Wrexxial untouched (its dxgi.dll is still the
2026-11-14 10:05 build).

| Item | Result | Evidence |
| --- | --- | --- |
| 8 | FAIL (boot) | no "bcx: ... thunks made" line: the game dies before install_hooks logs |
| 22 / 31 | FAIL (boot) | the first-stage checks never run: crash 3 s after start (0xC00000FD in dxgi.dll +0x170F7) |
| all others (1-7, 9-21, 23-30, 32-57) | NOT RUN | blocked: no stage can be reached with the current proxy |

## Ready for a retest once the proxy boots

- scratchpad gt15\gt.py: level builder (test_level_bosses with the air letters removed, floor top y 736), Play
  through an editor server on port 8811, per-frame guest memory reads of every clone object named in hodproxy.log
  ("object X made with the copied vtable Y": the guest base is found from the vtable copy). It reads x/y, +120,
  velocity, +152, +232, +277/+278/+285/+293/+294/+300, wall/feet points, +466, and the first sprites of +260/+244
  (flip +0x30, anim, visible, loop flags). It also grabs frames and closes only the game PID it found.
- scratchpad gt15\run1.py: patrol lab for items 24, 26, 28, 32, 33, 34, 40 and 49:
  - zombi m2 between a wall and a one-tile block;
  - ya_skl m2 on a floating platform (ledges);
  - axe_am m2 between a wall and a 2-tile step;
  - armc02 m2 between air walls;
  - a zombie placed facing left with forward 1;
  - each one `say`s its wall/ledge/ground changes.
- scratchpad gt15\boot.py: a 15 s boot check (start directly, watch the exit code).
- Notes:
  - Launch from the PowerShell tool. From Bash, Play's own launch reports "game window not found"; here the game
    had died in any case.
  - Play's launch path calls procs.kill("harmonyrecomp.exe") before starting. gt.play() refuses to Play while any
    harmonyrecomp is running, so that kill can never hit a game that is not ours.

## State left behind

- Dojutsu folder:
  - dxgi.dll put back to the build that was there before (2026-11-14 18:31);
  - hodmods\fastplay.used, hodproxy.log, hodproxy.prev.log and modules.txt put back from my backup;
  - no baseclones.txt (there was none before).
- Play's copy (the editor's Play slot) now holds my plain test level zz_test_gt15_plain (HoDEditor_31, chapter 32).
- projects\zz_test_gt15_patrol.json and projects\zz_test_gt15_plain.json are kept for the retest.
- Tools still target Dojutsu (dev layout); Wrexxial untouched.
- No harmonyrecomp running. My editor server (PID 32124, port 8811) is stopped.
- The lock was released at 02:54.
