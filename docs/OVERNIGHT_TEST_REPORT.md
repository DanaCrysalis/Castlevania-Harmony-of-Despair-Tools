# Overnight test report (27 Oct 2026)

Every editor feature was tested in the browser, the game-facing ones also in the game. Nothing from the feature
branches was merged into `main`; fixes for bugs in `main` were committed to `main`.

## Browser test suites (all passing)

| Suite | Checks | Covers | Where |
| --- | --- | --- | --- |
| `tests/e2e.js` | 24 | core flow: new level, copy from stage, stamping, collision, rooms, enemies, gimmicks, links, locks, undo/redo, level settings | main and preview |
| `tests/full.js` (new) | 80 | every other control: zoom/grid/help/compact, fast and interrupted paint drags, layer keys, eye, opacity, palette selection, paint/erase/rectangle, brush follows the layer, collision and room brushes, catalog filters, spawner fields, flag variants, Dracula, nudges, Ctrl+D/Delete, chest and placed-item loot, script order, raw params, player starts, difficulties, level settings, picture upload + fit, resize, tileset import + physics palette + save, copy-from-stage options, whole-stage copy, save/open/Ctrl+S, undo/redo buttons, SoundFont preview | main and preview |
| `tests/features.js` (new, preview only) | 48 | the 12 review features: sprites, level check, gimmick settings, area copy/paste/delete/undo, prefabs, reach preview, Normal/Hard compare, room insights, pause map + titles, music import (WAV and MIDI), share pack export/import, level image, test-from-here arming | preview |

Run one on a freshly loaded editor page (browser console):
`await (await fetch('/static/tests/full.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))`

## Checked in the game

| What | Result |
| --- | --- |
| Gimmick settings: plate sending on/off → door | door opens while pressed, closes when released |
| Plate sending a plain trigger → door | door stays shut, exactly the case the editor warns about |
| ceilingGuillotine (26-byte name) linked under a plate | spawns and drops when the plate is pressed |
| Moving floor with an edited path | runs back and forth on the new path |
| 200, 210, 250 zombies | load (enemies past 201 are dropped silently) |
| Bone pillars (`honeb`) | 144 load, 145 crash: object memory runs out (see limits) |
| DLC bosses | Legion alone, two Legions, Legion + Ryukibi load; Legion + Beelzebub crashes |
| Level size (empty levels) | 280×158, 300×300, 320×320, 400×250, 512×256, 256×512 load; 352×352, 448×292, 460×260, 512×300, 512×384, 512×512 crash |

## Game limits now in the editor (Level check / Install)

| Limit | Value | Editor |
| --- | --- | --- |
| Enemy slots | 201 per stage load (placed + spawner pools + mimic chests) | error in the check |
| Object memory | ~18.4 MB free after an empty stage loads; enemies 63–92 KB each, bosses more, a bone pillar 127 KB+ (per-type costs measured in game, `static/enemy_costs.json`); gimmicks < 1 KB, breakable-block grids 10 KB per block | error past it, warning when less than 3.5 MB would be left (about what the busiest shipped stage keeps for projectiles and drops) |
| Player starts | every difficulty needs one for solo and for co-op play, else the game crashes | install refuses |
| DLC bosses at one address | only one of Beelzebub / Legion / Ryukotsu per stage; several of the same boss, and other bosses, are fine (seen in HarmonyRecomp; unknown on the console) | error in the check |
| Level size | each side's pixels rounded up to 1024, product ≤ 8192×4096 | install refuses |
| Rooms | 255 (8-bit ids) | editor limit |

Not counted: tiles (any number; only the level size matters) and collision (2 bytes per cell).

## Bugs found and fixed on `main` tonight (highlights)

* Gimmick co-op/solo buttons moved the gimmick ~16,000 px instead of setting its gate; falling rocks (y −32) broke.
* Linking/nesting broke 26-byte gimmick names (ceilingGuillotine, lightningWeather): they would not spawn.
* Copying or dragging moving floors, magnet hooks, search switches, warps kept their stored coordinates behind;
  catalog placement used the source stage's coordinates.
* Install skipped the "Export anyway?" problem list; Play could close the game when cancelled or launch twice.
* Unsaved-edit tracking: edits after a save (loot rows, nudges, rectangle fills) could be lost without warning;
  saves now run one at a time and only mark what they saved.
* Renaming a level stranded its old install; renames now move the file and keep the level's id.
* Level files copied in Explorer get their own identity; levels saved before ids keep their old installs.
* Many smaller fixes (see `git log`). Independent review rounds 8–24 ran tonight; rounds 12+13, 16+17, 21+22
  and 23+24 were consecutive rounds without major issues, and every major found in between was fixed and
  re-verified. The minor issues from round 24 (paint drags across a view change or a missed mouse-up, level
  files with names the editor cannot open) are fixed too.

## Chapter loader (`feature/mod-loader`, not merged)

32 chapter slots (1–11 taken by the base game and official DLC), a list of dropped `.hodchapter` files, install
into any free slot, move, remove, forget or delete, and a chapter save-data reset. Checked in the game: a
chapter installed as chapter 20, moved to 25, shows as "Chapter 25" after chapter 15, plays and uninstalls;
a save reset clears just that chapter's records. Four independent reviews ran, the last two without major
issues; every finding is fixed and covered by scratch-folder tests (paths with `[ ]`, failed swaps that keep the
old install, damaged or mismatched packs, music name clashes with the base game, a status poll during installs).

## Object list (`feature/object-list`, new, not merged)

Press O on the Enemies or Gimmicks layer: everything placed, by type, with position, room and co-op/solo; click
to find it, replace or delete a whole type. Two independent reviews without major issues; `tests/objlist.js`
33/33.

## Not verified / open

* Imported music has not been heard by ear (it loads byte-identically into the game's sound memory).
* Titles per language were checked in the files, not by switching the game's language.
* Play-time memory (projectiles, drops) on a level near the object-memory limit; the 3.5 MB warning is a margin.
* Whether the DLC boss clash also happens on the console.

## Installed test packages

HoDEditor_26 ("Music Test", chapter 15) and HoDEditor_31 (play-test copy) remain from earlier; tonight's crash
test package HoDEditor_30 was removed. The game is not running.
