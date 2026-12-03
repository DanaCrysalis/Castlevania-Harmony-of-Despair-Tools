# Release notes: NEXT (draft, version number to be set)

Draft updated 2026-12-04 from the Unreleased section of CHANGELOG.md, the game-test results and `git log 4edaad1..HEAD`.
Before the release: re-check the "not tried" lines against the newest results, add anything committed later, and set
the version.

## What this is

An update on top of 0.7.0-SUPERALPHA. It needs the HoD proxy and tools that come with this release. The Level Editor
features below do nothing without the matching proxy. Dana's five mods are **not included**. They are no longer part
of this package. Changes to them go to Dana as patches.

## Fixes for bugs that shipped in 0.7.0

- **Boss rules and enemy-switch groups were switched off in the game.** The tools check the game's own code before
  they hook it. That check refused two functions (the enemy switch's settings reader and the warp mirror's message
  handler). So every boss rule and gimmick tag was off, with no message. Fixed. A game check of group doors, a
  switched mirror and the stock switch passed.
- **Play and Start never wrote the boss rules file.** The Mod Loader built the rules for levels with several bosses
  and for enemy-switch groups. It never put the file into the game's mod folder. The game said "boss rules off". It is
  now written at every Start, and taken away when no chapter needs it.
- **Online co-op: scripted enemies out of step.** An enemy whose script replaces its own AI (Cerberus, Poison Worm and
  Skeleton Bomber of the Circle of the Moon enemies) ran a separate copy on every PC. It could stand in another place,
  or die and clear the stage on one PC only. The host's PC now sends the position and the other PCs follow it. The
  release review found that every PC thought it was the host. That is fixed too: the tools now copy the game's own
  host check. Offline play is unchanged (checked in the game, also after the host-check fix). Two players online:
  not tried yet.
- **Music zones never changed the music.** The game plays a stage's own music without leaving its "stage loaded" state,
  and the proxy waited for that. Fixed and game-checked. Zones also now test the player's feet, so a thin zone along
  a floor works (checked with Soma, Alucard and Jonathan). Mods can read `feet_x` and `feet_y`.
- **`hod.strike_touched` never turned true in the game.** It now does when a strike takes HP from an enemy.
- **Scripts: a cast answered "handled" now really replaces the game's sub-weapon or spell.** Before, the game still
  made its own object and no `cast_fire` event came. Checked with Simon, Jonathan, Soma and Charlotte. A cast thrown to
  the left now has the right direction. The thrown sub-weapon example now hits through the hit event.
- **Character hosts:**
  - Alucard: the Mod Loader refused the package because the sword picture had a base-game file name. Fixed. The host
    boots, draws his sword, turns to mist and hits like Alucard.
  - Getsu Fuma: the sword's wave never came, so the sword did no damage. Fixed. The wave shows and hits. It stays at
    its first size.
  - Axe Armor: the axe did almost no damage. Fixed (9-10 HP a hit instead of 0-2). Such a character still needs its own
    weapon and sub-weapon rows, or X and B do nothing.
- **Move modifiers** (`air_jumps`, `can_kick`, `air_backdash`) now work for character mods too. Down + Jump dive
  kicks again after an extra air jump. Checked with the Axe Armor host and Alucard.
- **A ROM art recipe with a palette name that is too long** is refused when the mod is checked, not at Start.
- **Level Editor:** a short network hiccup at start no longer kills the editor, and saving a level no longer fails
  with "Access is denied" while a virus scanner reads the file.
- Test scripts no longer leave headless Edge windows running.

## Level Editor (needs "Enhanced Level Editor Features" and the matching HoD proxy)

- **Enemy patrol paths.** Draw a path on the new Paths layer and link enemies to it. They walk or fly along it, with a
  speed, pauses and loop, back-and-forth or once, until they see the player. Then they fight as usual and go back to
  the path afterwards (setting "Resume").
  - Works on stock walkers, flyers (Ghost, Peeping Eye, Harpy, Ectoplasm, Imp, Witch), the DLC Bat, Giant Bat, Crow,
    Gaibon and Ketsugan, the Minotaur miniboss, the bosses Glasya Labolas and the Succubus, and Enemy Maker copies.
  - New for mod makers: the `move path` Behaviour (copies of other base-game enemies) and `hod.enemy_path(e)` (a mod's
    scripted enemy).
  - Not possible: other bosses, the Medusa Head, enemies that stand still or start hidden, enemies made from DLC
    enemies or from scratch.
  - Default chapters stay vanilla. Limits: 1024 paths and 4096 enemies on paths in all installed chapters. If they
    do not fit, the Mod Loader leaves out whole levels and says which.
  - Game-tested: walkers, flyers, stairs, the Minotaur, both bosses, Enemy Maker copies and `move path`. The Peeping Eye drift fix (it drifted off its path) was tried in the game too.
  - **Not yet tested:** `hod.enemy_path` in a scripted enemy (302), an AI that hands back to the path (303), and two
    players online (277).
- **Doors and mirrors that open when enemies are beaten.** An enemy switch can wait for a group (1-20) of enemies. When
  all are beaten, in any order, its doors open. A warp mirror can stay hidden until a switch turns it on. Game-tested:
  PASS (group door, switched mirror, stock switch, a restart through Play). **Not yet tested online** (EG-6).
- **One-way collision.** New shapes: a one-way floor, one-way walls (stop going right or left) and a one-way ceiling.
  The Slope line has two kinds of one-way stairs: ones enemies use, and ones only the player uses.
  - Game-tested (2026-12-04): the player walks both stair kinds, from behind and from below, and Down + jump drops
    through. Walls stop one side only. The ceiling stops the head from below. The one-way floor holds. Enemies climb
    the enemies-use stairs and walk through the player-only ones.
  - Known quirk: a one-frame stall after the peak of a "^" of stairs. The game's own stairs do it too.
- **One-way stairs only count in stages that use the mod** (release review). Before, the support was on in every
  stage once any installed chapter needed the mod. Then a level that needed no mod could play differently depending on
  the other chapters. Now other stages play as stock.
- **Level check:** warns when a difficulty has more than one boss chest. The game only uses the first one.

## Mod makers

- **Statuses:** `hod.add_status(player, "poison" | "curse" | "stone", seconds)`. Also in WebAssembly. Enemies can be
  poisoned, cursed or stoned by hits that carry the status. Game-tested: curse 5 s, poison 30 s, an immune player stays
  clean, a poison weapon poisons an enemy, stone petrifies until the player mashes, the stone-immunity ability refuses
  it. Example `venom_ring`. **Not yet tested online.**
- **A timed stone ends by itself:** `hod.add_status(p, "stone", n)`. Game-tested: a 3-second stone ended after about
  3 s.
- **Armour abilities by script:** `hod.modifier{stat = "ability.thief_ring", add = 1}`, any id 1-43. One item can mix
  several stock effects. Example `fused_ring`. Game-tested: totals by memory and the Thief Ring drop count.
- **Move modifiers and `cast_fire`** are in the fixes above. The `cast_fire` event gives the facing as 1 or -1.
  **Not yet tested on two machines** (R9-5).
- **Art and sound from Dawn of Sorrow and Portrait of Ruin ROMs** (`ds-sprite`, `dos-convert`, `por-convert`, and
  `tools/ds_sprite_info.py`). Checked on an Order of Ecclesia ROM only. **Not yet tried on a Dawn of Sorrow or
  Portrait of Ruin ROM, or in the game.**
- **Pure functions** from 0.7.0 now have game checks: `stat_curve` works, `shot_path` (sine path) works after a crash
  fix, `hit_filter` works for sub-weapon hits (other pairs untested). `cell_height` is still untried.
- **Chest recipes:** `remove` and added entries tried in the game (Ch1 gold chest gave the added dark magic 2).

## Known bugs and what is not yet tested

Not yet tested online or in the game:

- Two players online: scripted enemies (285-288), enemy-switch groups (EG-6), statuses, patrol paths (277), `cast_fire`
  (R9-5), music zones.
- Patrol paths: `hod.enemy_path` in a scripted enemy (302), AI handing back to the path (303).
- Dawn of Sorrow and Portrait of Ruin ROM art.
- `cell_height` shapes. The Level Editor draws such a shape as a hatched cell.
- Many 0.7.0 entries still say "not tried in the game yet" in CHANGELOG.txt (character hosts, new WebAssembly events,
  packages 21-99, Hitbox overlay and others).

Known limits:

- Getsu's sword wave stays at its first size.
- Glasya Labolas slides along its path in its standing pose and does not return to it after it noticed you. The
  Succubus follows a path only when placed with "No disguise".
- A music zone tests the player's feet, so a zone must reach the feet's height.

## To add before release

- Anything committed after d252657.
