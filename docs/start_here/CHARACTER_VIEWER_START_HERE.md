# Character Viewer: start here

**Status 2026-12-03:** v1 built and tested offline (coordinator 11's reserve session): the Mod Loader's **Characters**
page (`/characters`) shows the 12 base characters and installed host characters: states -> motions -> animations,
hurt/attack boxes, voices and player SE, frame rates 30-144. In game (runner 26): ids and timing pass; frames without a
hurt box show the default body box (PLAYER_DEFAULT_HURTBOX.md); open: per-state voices (design section 8).
Next (Character Maker steps): weapon art and clips, per-frame SE of base characters, more state -> motion reads.

## Files

- Design and facts: `docs/research/CHARACTER_VIEWER_DESIGN.md` (sources, gaps, data model `hod-charview/1`).
- Server side: `tools/hodlib/charviewer.py` (routes `/characters`, `/api/charview/{list,data,sheet,sound}`, wired into
  `tools/modloader/modloader.py` next to modview; the button is `btn-characters` in `tools/modloader/static/index.html`).
- Our facts: `tools/hodlib/charviewer_states.json` (state ids, names, motion and voice ids per character from
  `docs/research/charhost/*_TEMPLATE_RE.md` section 4.3; ships through `tools/build_exe.py` DATA_FILES). The module's
  motion table, voice table and voice bank name are read from the player's own module (templates' rvas, `hodxex.exe`).
- Page: `tools/editor/static/charviewer.{html,js,css}`; the shared clock `spriteanim.js` (also the Enemy Maker's);
  the shared sheet maker `hodlib/sprites.sheet` (also `editor/enemymaker._sheet_of`).
- Tests: `tools/hodlib/test_charviewer.py` (scanners, tables, base data, a custom character in a temp mod folder);
  `tools/modloader/test_charviewer_page.py` (headless Edge, runs `editor/static/tests/charviewer.js`; also
  `run_suites.py`'s `py:test_charviewer_page`).

## Rules

- Read-only; game files only from the install at run time; nothing of the game in the repo.
- A state without a known motion stays "motion not known" (never guessed); the All motions / All animations lists cover
  the art. Box roles: index 0 hurt, 1 attack (exe `8244A450`), others "other".
- Frame-rate model is inferred (the game measures time; the clock moves 60/fps ticks per shown frame): CV-G1 checks it.
