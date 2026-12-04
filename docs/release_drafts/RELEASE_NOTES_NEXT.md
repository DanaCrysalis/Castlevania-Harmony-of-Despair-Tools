# Release notes: NEXT = 0.7.3-SUPERALPHA (draft)

Filled 2026-12-04 from the published 0.7.2-SUPERALPHA notes and the game tests after it (game-test-results.md,
22:04-22:52 KST). The user: "okay release as 0.7.3 but notes should have the old .2 notes too". Before the
release: set the date and sizes, and drop this paragraph and the title line above.

# HoD Editor 0.7.3-SUPERALPHA (@DATE@)

An update to 0.7.2-SUPERALPHA, built for Wrexxial's HarmonyRecomp v0.6.0. Unzip it over 0.7.2 or 0.7.1: your
levels, library, settings and mod data are kept. Coming from 0.7.1? Everything 0.7.2 brought is listed here too.

Files: `HoD-Editor-0.7.3-SUPERALPHA.zip` (@ZIP@ MB) and `.7z` (@7Z@ MB), the full package. Built from branch
`release/0.7.3-superalpha`, which is `main` plus the version and changelog commit.

## What this is

0.7.2-SUPERALPHA with its new parts tried in the game. The tools are unchanged from 0.7.2 apart from the version
number; this release adds the test results to the notes and the changelog. 0.7.2 brought fixes for scripted mods
(online draws, extra air jumps) and Dana's requests for character and item mods. It needs the HoD proxy that comes
with this release: 0.7.2's online draw fix, air-jump fix and select voice are in the proxy. Dana's five mods are
**not included**; changes to them go to Dana as patches.

## New in 0.7.3

Tried in the game since 0.7.2:

- **Item icons from Circle of the Moon and Rusty (PC-98)**: Nathan's DSS card from the CotM ROM and Rusty's four
  sub-weapon pickups show on their items (gear slot, gear list and Item Compendium). Three `item-icon-art` drawings
  and both `rom-icon` kinds chained on one sheet show as the loader built them, and other icons keep their stock look.
- **Four new characters at once**: four host characters took seats 12-15 and each was selectable and playable. A
  save with the old compiled Nathan's progress on seat 12 kept it in his mod's save folder.
- **`item_slots` sub-weapon characters**: the game's own check reads the character mask at row +0x22, which the test
  set directly (Simon could equip only Simon's dagger, Jonathan only Jonathan's). The `characters` key that fills the
  mask is covered by the offline tests only.
- **The Julius host's own whip**: a character's own chain shows on the whip hold and the Magnes swing, and stock
  Julius keeps his.
- **`hod.draw` online fix**: with the new proxy, draws and `hod.body_sprite` still work offline. Two players online
  are still untested.

## From 0.7.2-SUPERALPHA

### Fixes

- **`hod.draw` effects show in online games** (a player's report; tried in the game offline, not yet online). Online
  the game numbers the players from 32, but the proxy only knew 0-15, so every player's script handlers ran as if
  they belonged to no player: everything drawn with `hod.draw` or `hod.draw_quads` was refused on both PCs, and work a
  script queued for its player was dropped. Online players now get their own slots, and host characters' script
  states follow. `hod.body_sprite` works online too; `hod.get(p, "index")` still gives the game's number (32, 33, ...).
- **The `air_jumps` modifier no longer stops working after some landings** (a player's report: "the extra jump
  periodically just stops"). The count now starts again on every landing: holding forward, during an air attack,
  after a hit, or leaving water. The same fix covers a character host's `move.air_jumps_max`. Tried in the game on all
  11 base characters and two character hosts.
- **Familiar cards from before the Mod Loader are back** (Dana's report and proposed fix; tried in the game). The old
  CVHDmods familiar cards sat at souls 111-115, so Alucard's card slot said "Unused slot". At Start the Mod Loader now
  moves them to the numbers the cards have on your install: copies add up (at most 9), an equipped card stays
  equipped, and the save before the move is kept in save_backups. Nothing to do: the next Start does it.
- **Characters on the Julius host show their own whip** on the whip hold and the Magnes swing (Dana's report; tried in
  the game on the whip hold and the Magnes swing). When the character's package has its own whip art with at least the clips and chain-link frames
  Julius's has, the host loads that file. Stock Julius and every other character are unchanged.
- **Four new characters fit at once** (Dana's request; tried in the game). Seat 12 is no longer kept for the retired compiled Nathan:
  every character, the built-in Nathan too, takes its preferred seat or the lowest free one of 12-15, so only a fifth
  is turned away. Saves keep everyone's progress (CHANGELOG.txt has the details).

### For mod makers

- **Character Select voices for host characters** (Dana's request; tried in the game offline). A host character may
  name `"select_voice": {"bank": ..., "cue": ..., "cue_ja": ...}` (one of the mod's sound banks and a cue); the cue
  plays when the character is confirmed, as the game plays its own characters' voices. Scripts get the `menu` screen
  `"select-confirm"` with the confirmed character's number, `"select"` now passes the character under the cursor,
  and `hod.sound` works in `menu` handlers (on menus it plays without a position).
- **Item icons from Circle of the Moon and Rusty (PC-98)** (Dana's request; checked against the real CotM USA ROM and
  Rusty's English-patch disk; the CotM and Rusty icons and chaining with `item-icon-art` tried in the game). `rom-icon` reads `"rom": "AAME"` (a frame of the player's CotM
  ROM) and `"rom": "PC98-RUSTY"` (a frame of Rusty's sheets), besides the SotN disc. `item-icon-art` takes up to 8
  drawings instead of 2, and one mod may use `item-icon-art`, `rom-icon` and `sotn-card-icon` more than once on one
  sheet: each runs on the sheet as the one before it left it.
- **`item_slots` sub-weapons can name the characters who may use them** (Dana's request; the game's check of the
  mask was tried in the game, the `characters` key itself only in the offline tests). The loader sets the listed
  characters' bits in the sub-weapon's character mask (row +0x22), as for the other kinds. A sub-weapon sold with a
  mask of 0 is now refused (no character could buy it).

## Known bugs and what is not yet tested

Not yet tested in the game:

- Two players online: the online draw fix, the select voice (and its Japanese cue), and from 0.7.1 scripted enemies,
  enemy-switch groups, statuses, patrol paths, `cast_fire` and music zones.
- With the online fix, script calls that act on the player now run online for the first time: `hod.heal`,
  `hod.restore_mp`, `hod.drain_hp`, `hod.add_status`, `hod.cure_status`, `hod.equip`, `hod.add_mastery` and
  `hod.clear_enemy_shots` (they were refused online before), and `hod.net.send` (it always returned false online).
  None of these has been tried online yet.
- The `characters` key of `item_slots` sub-weapons (the mask at +0x22 was tried by setting it directly).
- From 0.7.1: Dawn of Sorrow and Portrait of Ruin ROM art; `cell_height` shapes.

Known limits (as in 0.7.1):

- Getsu's sword wave stays at its first size.
- Glasya Labolas slides along its path in its standing pose and does not return to it after it noticed you. The
  Succubus follows a path only when placed with "No disguise".
- A music zone tests the player's feet, so a zone must reach the feet's height.

@BOOT@ The package passed the leak check. Please report anything odd.
