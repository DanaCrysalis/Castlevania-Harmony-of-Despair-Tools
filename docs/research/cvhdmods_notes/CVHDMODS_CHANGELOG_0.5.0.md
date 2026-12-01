# CVHDmods part of the 0.5.0-SUPERALPHA changelog (plan session, 2026-11-25)

Player-facing text for CHANGELOG.md, in its style, to replace the uncommitted "Enemies from game mods (groundwork...)"
and "Nathan's DSS" sections. The known bugs are in CVHDMODS_KNOWN_BUGS_0.5.0.md.

```markdown
### DanaCrysalis's CVHDmods in the Mod Loader
Five of DanaCrysalis's mods (CVHDmods, ported with permission) come with the tools as game mods. Everything they
take from another Castlevania game is made on your PC from your own copy of that game (the Mod Loader asks for it in
the mod's settings, the gear); the tools carry none of it. They run in the HoD proxy that comes with the tools.
- **Shield Rod** (needs your own Symphony of the Night USA disc): Alucard's Shield Rod casts each shield's Symphony
  of the Night spell when he guards and presses the rod's button.
- **Familiars** (Symphony of the Night disc): a familiar card in Alucard's Enchanted slot brings its familiar (Ghost,
  Bat, Faerie, Demon, Sword), which follows him and fights.
- **Glyphs** (Order of Ecclesia USA ROM, optional): Shanoa's Refectio heals over time and Arma Custos raises her
  strength, with their own effects (drawn without the ROM's art if you don't give it).
- **Nathan Graves** (Circle of the Moon USA ROM, the Simon Belmont DLC, and clone building): a new playable
  character with Circle of the Moon's Dual Set-up System: all 20 cards, Card Swap, the summons, the Item Crashes,
  his whip and Tackle, his sounds and his menus. Cards drop from chests and enemies.
- **CotM enemies** (Circle of the Moon USA ROM, the One Who is Many and Origins DLC, and clone building): the
  Catacombs' Poison Worm, Skeleton Bomber and Cerberus (a boss), with Soma's souls for each of them and Charlotte's
  Lightning Orb. Place them in your own levels (see the level editor below).
- Game mods that need native code (Nathan, the CotM enemies) have it compiled on your PC the first time: the Mod
  Loader shows "needs clone building" until the Enemy Maker's clone-building kit is set up, then builds it in the
  background.

### Level editor
- **Enemies from game mods**: the enemy palette has a "From game mods" group with the CotM enemies, drawn with their
  own animated sprites; a placed one shows its name. A game mod's boss counts as the stage's one boss. They count
  toward the 10 custom enemies per level. On install their module, stats, sprites, Compendium picture, name and
  sounds come from the mod's files on your PC, never from the chapter file.
- Chests list a game mod's souls and spells (the CotM souls, the Lightning Orb) by name while the mod is installed.
- Chapters name every game mod they need: Play and the Mod Loader's Start refuse while one is off, and say which.
  Chapters with enemies from game mods use a newer chapter format.
- Share's import opens a .hodchapter's level (its game files are not used). The enemy inspector can snap an enemy to
  the ceiling above, and the object list can replace an object on Normal and Hard at once.

### Mod Loader
- **Start waits for a build**: pressed while a game mod's native code is being built, Start now waits and starts the
  game when the build is done (any change in the Mod Loader meanwhile calls it off).
- A mod whose native code is already built or being built shows a note instead of a red "can't be played".
- Mods that change the same file only in ways designed to combine (chest items, text, drops) are no longer marked
  "may not work".
- Declining Install's question says nothing was installed.
- For mod makers: docs/MARKUP_AND_BUILD.md (the guide) and docs/HODMOD_REFERENCE_FOR_AI.md (every field, rule and
  error message of a .hodmod) describe the mod format.

### Fixed in the ports (also in Dana's originals)
- Nathan's summons (Uranus) were drawn cut off: every summon but Salamander's lost part of its creature.
- The Skeleton Bomber was drawn half in the ground (8 px too low, with its hitbox).
- Nathan's attacks fell through floors (Apollo + Salamander's bomb exploded out of sight): they now meet floors,
  walls and slopes.
- A crash in the game's collision code with only Nathan on.
- The Skeleton Bomber's explosion outlived the bomber.
- Circle of the Moon's DSS effect sounds that the original left out now play (Apollo with Serpent, Manticore,
  Griffin, Thunderbird, Unicorn and Black Dog; Mars with Golem, Griffin and Cockatrice; Diana with Golem).
```
