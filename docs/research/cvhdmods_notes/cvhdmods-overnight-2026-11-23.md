# CVHDmods overnight 2026-11-23 (session "Research CVHDmods for Mod Loader support")

The user approved Phases 1 and 2 ("Start both") and went to bed at about 23:35 KST. Rule for tonight: make the
recommended choices and don't wait for answers. Nothing is committed. Not for the current release.

## Built (uncommitted)
- `tools/hodlib/dumps.py`: PS1 disc readers (.iso, .bin, .cue, .chd), plus NDS and GBA ROM readers. The CHD v5 reader
  is pure Python, ported from MAME (BSD-3), with references in `work/mame_ref/`. It reads the user's 4 SotN CHDs (USA +
  3 JPN). Its ECC tables are identical to MAME's.
- `tools/hodlib/resources.py`: the `resources` block, the `<id>-RESOURCES-<hash>` folder, extract/verify/forget, the
  sweep, and background jobs.
- `tools/hodlib/hodmod.py`: the capability `resources` and the block.
- `tools/modloader/hodmods.py`, `modloader.py`, `static/*`:
  - the "needs files" status;
  - the gear dialog's "Files from your own games" section;
  - the `/api/hodmods/resources/*` endpoints;
  - the dump dialogs;
  - resource values in the set code;
  - delete with the mod;
  - redirect mode (`hodredirects 1` marker in the tools' proxy, `built/<hash>/redirects.txt`, `HOD_REDIRECTS`,
    `hodmods\redirects.keep`).
- `tools/hodlib/test_resources.py`: synthetic discs and ROMs, plus the user's own CHDs when present. Everything
  passes. The existing modloader tests still pass.
- `.gitignore`: `*.chd *.cue *.iso *.nds *.gba` (the user put 4 SotN CHDs in the repo root; they must never be
  committed).

## Choices made (recommended, while the user was asleep)
- **No CHANGELOG.md entry yet.** The feature is not for the current release, and the user said release changelogs
  stay clean until they say so. The text to add later is below.
- **CHD:**
  - cdfl (FLAC) hunks are refused with a message. The USA disc and all 3 JPN discs have FLAC only on track 2
    (audio), so it is never needed.
  - Parent CHDs are refused.
  - v3/v4 CHDs are refused ("re-make it with chdman").
- **Redirect fallback.** Until a proxy with `hodredirects 1` is in tools/bin, the loader keeps today's on-disk
  overlays (jump kick). The switch happens by itself when the proxy lands.
- **Resource values in the set code.** `res.<source> = <variant>|absent` joins a mod's options in `current_setup`.
  Mods without resources are unchanged, so existing set codes stay the same.
- **`make` converters** are refused for now ("update the tools"), until Phase 4 adds them.

## JPN discs (for later, if JPN support is wanted)
Volume ids: JPN original and Rev 1 = `DRACULA_X`; Rev 2 = empty.
- SLPM_860.23 sha256:
  - JPN and Rev 1 = a68adcd6fc8a426bebeee28383d80550037d6199cf3a41a8d4fa743ae3d61166 (same exe!)
  - Rev 2 = 77635bf5a0c61554bd1768d5755c0d6f285e109a6d50c391f9a7669489aa9f7f
- USA: SLUS_000.67 = 8f3e09b5b607a49aab94a5516ca742a3a1ca93b086d0e91a8067c79faeaeab08
- DRA.BIN differs in all 4 discs, so a JPN variant needs DRA.BIN in its `accept` files. Dana's offsets (e.g. DRA.BIN
  0xC958) are USA-only, so JPN needs its own converter offsets in Phase 4.
- SERVANT/FT_001.BIN is identical on all 4 (fa7fccca...).

## Owed / open
- The proxy side of Phase 2: HoD Proxy session (contract sent: marker, table format, targets inside the table's own
  folder).
- `enemyproxy.py` must keep the proxy for `redirects.keep`: asked of the Make-new-enemy session (it owns that file).
- 3-reviewer rounds on this work (running).
- An in-game test once the proxy supports redirects: the jump kick served by redirect, with the game install
  unchanged (hash before and after).

## Changelog text for later (Unreleased, once the user allows it)
- Game mods can take the files they need from your own copy of another game (a PS1 disc as .iso, .cue/.bin or .chd;
  an NDS or GBA ROM), in the mod's settings (⚙). The mod holds none of those files: the Mod Loader takes them out,
  checks each one, and keeps them in the mod's own folder until you delete the mod.

## Review rounds (Mod Loader side)
- Round 1 (medium/high/max): 8 MAJOR found in total, all fixed (the sweep, mod lists, NDS loops, the size cap,
  names, job races, variant switch, the redirect `base` line, error wrapping, CHD caps, polling).
- Round 2: medium clean. High had 1 MAJOR (an unreadable file hid a mod with the same id) and max had 3 MAJOR
  (loose_id memory, deleting a broken mod's files, Play without redirects). All fixed except the last, which is a
  documented design limit (below).
- Known limit, dormant until a proxy with `hodredirects 1` ships: once redirects are on, game-file mods apply only to
  games started from the Mod Loader. Play (play_chapter.py) and direct or Steam starts get no HOD_REDIRECTS, so they
  run without the mods' changed files. Their memory patches already need the Mod Loader's start anyway. Options for
  later: Play passes the last table, or Play starts through the Mod Loader. Decide before the marker ships.
- Set code: `res.<source>` now holds a 12-hex hash of what was taken (the file names and their sha256s), not the
  variant's name. Same files give the same code.

## Committed and tested (2026-11-23)
- Mod Loader side committed locally as 82c5586 (after rounds 3+4 clean); proxy side as 89e585c (HoD Proxy session).
  No push. On the user's relayed "Yes, commit when clean".
- End-to-end test 00:50-00:53, on a copy: the Mod Loader (tools copy with dev proxy 1420763a) started the game with
  the jump kick on.
  - hodproxy.log: "redirects: on (1 files: 1 replaced, 0 new; 0 skipped)".
  - The table was written and read; 3,131 copy files were unchanged. Logs are in work/cvhd_e2e/logs.
  - The copy was deleted.
  - Together with the HoD Proxy session's run (the game opened the replacement as Charlotte loaded), M1 is covered.
- Still owed: a visual jump-kick check in a stage with Charlotte (the redirected sprite plus the Mod Loader's memory
  writes).
- Lock note: my 00:50 lock line failed to write (CRLF); logged afterwards. The writer must keep CRLF next time.

## After "I approve all phases" (~01:00)
- Phase 3 (game mods' own packages, HoDGameMod_NN): built and reviewed (rounds 1-2), fixes in. Per the user's later rule
  ("if something needs proxy or patching it shouldn't be a package"), packages are only for standalone content, and a
  mod with packages can't also patch. Dana's mods get no packages.
- Phase 4 so far:
  - hodlib/recipes.py: chest-items, table-row, text-bank, def-field, as table-edit overlays and package make-files;
  - dlc:NN/... targets for official DLC files, served only through the proxy's content: rows;
  - tests pass, including the real game files (the Mace row and base text 68 "Shield Rod").
- Design reviews written: docs/research/SHIELD_ROD_PORT.md, FAMILIARS_PORT.md, GLYPHS_PORT.md (each has a note about
  the no-package rule).
- Subagents building, as new files only: hodlib/r3000.py (a pure-Python PS1 CPU for tracing SotN code) and
  hodlib/ps1audio.py (PS1 ADPCM/VAB/SPU audio).
- HoD Proxy session: Phase 5 hub plus game-function calls, guest blocks and the thunk service; content: rows tested
  offline.
- **Open for the user (plan §10.2):** where new item, soul and glyph rows live without packages. Official DLC numbering
  follows straight after the base tables. My recommendation: serve new <set>_dlcNN.dat tables inside an owned official
  DLC folder (Chapter 7/8) through content: rows. It needs an in-game check that the game accepts gaps in the numbers.
- Glyphs Q1 (Arma Custos as a food buff, or Dana's proxy buff): keeping Dana's behaviour by default.
