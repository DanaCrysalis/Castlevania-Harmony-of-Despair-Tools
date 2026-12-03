# Discord messages: NEXT (draft). Each message is under 2000 characters.

## Message 1

**HoD Map Editor and Mod Loader: update on top of 0.7.0-SUPERALPHA (version to be set)**

This update needs the HoD proxy and tools that come with it. **Dana's five mods are not included.** They left the package, and changes to them go to her as patches.

**Fixes for bugs in 0.7.0**
- Boss rules and enemy-switch groups were switched off in the game, because the tools' check refused two of the game's functions. Fixed and game-tested.
- Play and Start never wrote the boss rules file, so levels with several bosses played without their rules. It is written at every Start now.
- Online co-op: scripted enemies (Cerberus, Poison Worm, Skeleton Bomber) could stand somewhere else or die on one PC only. The host now sends their position. A review also found every PC thought it was the host; fixed. Offline is unchanged. Two players online: not tested yet.
- Music zones never changed the music, and thin zones on the floor were missed. Fixed and game-checked.
- Character hosts: Alucard's package is no longer refused. Getsu's sword wave now appears and hits. Axe Armor's axe now does real damage.
- Move modifiers (extra air jumps, dive kick, air backdash) now work for character mods.
- `hod.strike_touched` and `cast_fire` now work in the game.

## Message 2

**New in the Level Editor (needs Enhanced Level Editor Features)**
- **Enemy patrol paths:** draw a path on the new Paths layer and link enemies to it. Stock walkers, flyers, the Minotaur, Glasya Labolas, the Succubus and Enemy Maker copies follow it until they see you, then fight and go back. Default chapters stay vanilla. Game-tested. Not tested online. Other bosses can't have paths.
- **Doors and mirrors that open when enemies are beaten:** an enemy switch waits for a group of enemies; a warp mirror can stay hidden until a switch turns it on. Game-tested. Not tested online.
- **One-way collision:** one-way floor, walls, ceiling, and two kinds of one-way stairs (enemies use them, or only the player does). Game-tested. Known quirk: a one-frame stall after the peak of a "^" of stairs; the game's own stairs do it too.
- One-way stairs now only count in stages of levels that use the mod, so other levels play as stock.
- **Level check:** warns when a difficulty has more than one boss chest (the game only uses the first).

## Message 3

**For mod makers**
- `hod.add_status(player, "poison" | "curse" | "stone", seconds)`: scripts can poison, curse or stone the player, and weapons can do it to enemies. A timed stone ends by itself. Game-tested. Example: `venom_ring`.
- Scripts can grant the game's armour abilities (`ability.thief_ring`, ids 1-43). Game-tested. Example: `fused_ring`.
- New `move path` and `hod.enemy_path(e)` for enemies on patrol paths (scripted enemy: not tested yet).
- Art and sound from Dawn of Sorrow and Portrait of Ruin ROMs: checked on an Order of Ecclesia ROM only, not yet on those ROMs or in the game.
- `stat_curve`, `shot_path` and `hit_filter` from 0.7.0 now have game checks. `cell_height` is still untried.

**Not yet tested online or in the game:** everything with two players (enemy sync, switch groups, statuses, patrol paths, `cast_fire`, music zones), Dawn of Sorrow and Portrait of Ruin art, `cell_height`. Many 0.7.0 entries still say "not tried in the game yet" in CHANGELOG.txt.
