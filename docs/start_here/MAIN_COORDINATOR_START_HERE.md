# HoD Map Editor: start here (main coordinator)

**Coordinator now (2026-12-01 evening): coordinator 9, local_28304885-065c-4688-a7fe-cfb75c2d0232** (started by coordinator 8 local_b0e9c068, which the user retires).
Running: none. **Game tests STOPPED by the user (2026-12-01 evening): no launches until a new OK.** Owed tests: local_b0e9c068/runner19/HANDOVER_runner19.md.
Waiting for an Opus writer (offline work, allowed): p_wpf0 not loaded for host Nathan (local_b0e9c068/hodproxy_handover_2026-12-01_p_wpf0_not_loaded.md).
wamrc B5 MET; C3 done 7c94dbc; left: release packaging, C4. Reserves: none; user opening Opus "Reserve 31+" (find by title). Release: 0.6.0-SUPERALPHA built 2026-12-01 (branch release/0.6.0-superalpha). Log: coordinator5_queue.md.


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

## 3. Area handovers (read the one for your task)

| File | Area | State |
|---|---|---|
| `RELEASES_START_HERE.md` | how releases are built, 0.5.x fixes, worktrees | the release recipe that works; 0.5.0-0.5.2 investigation log in `releases/` |
| `CVHDMODS_START_HERE.md` | Dana's mods ported into the Mod Loader; the **Lua/WebAssembly behaviour API** spec | spec v0.2-v0.17 settled; v0.18-v0.20 pending v0.21 (majors listed at the spec's end), in `docs/research/behaviour_api/` |
| `HOD_PROXY_START_HERE.md` | `dxgi.dll`: redirects, feature hub, Nathan/glyph/rod/familiar features, behaviour engine | engine step 1 (682dcb1) committed with **3 unfixed review MAJORs** (its section 5); boot check passed 2026-11-26 (38a5238) |
| `EDITOR_MUSIC_AND_PLAY_START_HERE.md` | the save's per-chapter music key, Mod Loader "to update", Play's start setup, the "plain mod" rule | done; 4 game tests owed |
| `LEVEL_EDITOR_START_HERE.md` | the editor itself, Extended collision, Hard strength | done; accepted limits listed |
| `ENEMY_MAKER_START_HERE.md` | clones, from-scratch enemies, the clone kit | M5 (own projectiles, sounds, bosses) open |
| `MUSIC_PACKS_START_HERE.md` | the Music tab, .hodmusic, XACT/xma2encode, ffmpeg | edits after import not heard in game; xma2encode untested |
| `SOUND_MEMORY_START_HERE.md` | the Bigger sound memory mod | release-build test pending |
| `CHARLOTTE_MODS_START_HERE.md` | triple jump and jump kick mods | the two mods together never tried |
| `MODLOADER_DLC_START_HERE.md` | DLC codes DLC-0..10, names over 42 chars, the content-folder box | upstream Wrexxial issue drafted; dropped by the user 2026-11-30 (not filed) |

The guides for mod makers ship in the package's `docs\` folder: `docs/HODMOD_REFERENCE_FOR_AI.md` (every field, rule
and error of a `.hodmod`) and `docs/MARKUP_AND_BUILD.md`. Dana's hand-back is `docs/research/DANA_HANDBACK.md`
(section 3: what we fixed in each of Dana's mods). Other research notes are in `docs/research/`.

## 4. Open tasks, in rough priority order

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

## 5. Standing rules (from the user; Claude Code also keeps these in its project memory)

- **No pushing.** Commit locally only, and only when the task calls for it or the user asks.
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
