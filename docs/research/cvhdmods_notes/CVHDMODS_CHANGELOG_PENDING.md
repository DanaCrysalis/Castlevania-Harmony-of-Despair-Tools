# CVHDmods changelog text kept out of CHANGELOG.md (2026-11-24)

An agent added these lines to CHANGELOG.md "Unreleased" for the Catacombs mod-enemy work (commit 7fcc9d0). The main session left them uncommitted for the user to decide (CVHDmods stays out of release changelogs). Copy kept here:

```diff
diff --git a/CHANGELOG.md b/CHANGELOG.md
index 2a59330..740f901 100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -3,6 +3,17 @@
 What changed in each version of the HoD Level Editor and Mod Loader. The newest version is at the top; changes not
 in a release yet are under "Unreleased". The release package carries this file as CHANGELOG.txt.
 
+## Unreleased
+
+### Enemies from game mods (groundwork for the Catacombs port, not usable yet)
+- A level's custom enemy can now be an enemy that a built-in game mod brings ("mod:<mod>/<enemy>"), such as the
+  Circle of the Moon enemies planned for the "CotM enemies" mod. It counts toward the 10 custom enemies per level
+  and the 5 per kind. On install, its module, stats, sprites, Compendium picture, name and voice come from the
+  mod's files on your PC, never from the chapter file. Chapters with such enemies get a newer chapter format.
+- Game mods that come with the tools may bring their own shot, soul and spell modules in their package. The HoD
+  proxy side lists them for the game (the proxy must still learn to accept them).
+- New cloned enemies never get the ten guest addresses the CotM enemies keep for themselves.
+
 ## 0.4.1-ALPHA (2026-11-23)
 
 ### Mod Loader
```

## More text from tonight's agents (not in CHANGELOG.md; for the user's decision)
- Level Editor (d5e105d): Share import opens a .hodchapter's level and says its game files are not used.
- Enemies from game mods are in the enemy palette ("From game mods"), with their picture; a game mod's boss is one per stage.
- Chests list a game mod's souls and spells by name while the mod is installed.
- Chapters name every built-in game mod they need (format 9), and Start refuses while one is off.
- Enemy inspector: Snap to the ceiling above. Object list: Replace on Normal and Hard at once.
- CotM enemy modules (Catacombs, 758a8b1): Dana's Poison Worm, Cerberus and Skeleton Bomber code, with their shots,
  souls and the Lightning Orb, ported into tools/cotmmodule and built into the clone modules' host libraries;
  exe-word guard with fallback to the template.
- Nathan (aa2b102 and before): the Nathan mod (Dana's Nathan Graves, CotM DSS cards) in the Mod Loader; needs the
  CotM (USA) ROM, Simon (8-bit) DLC and clone building.
- CotM enemies mod (CVHDmods Catacombs port, dev builds): Dana's Poison Worm, Cerberus (boss) and Skeleton Bomber can
  be placed as enemies from a game mod, with their Soma souls (116-118) and Charlotte's Lightning Orb; everything is
  made on your PC from your own CotM USA ROM and the official DLC 02 and 04, and the game modules are compiled there
  (clone building). Needs the HoD proxy's dev build.
- Mod Loader: a mod whose host library is already built (cached) or being built shows a note that Start puts it in
  place, not a red "can't be played"; mods that change the same file only with recipes that combine by design are no
  longer marked "may not work"; declining Install's question says nothing was installed.
- (final review round 1 fixes, dbbc5f1) Cerberus preloads for a later Cerberus at the same address; a Cerberus placed
  above the ground starts on the floor; Play refuses a level whose game mod is off; mod enemies show not ready while
  their mod is off; two game-mod bosses on one difficulty refused; CotM enemies blocked while a level's clone uses one
  of its kept slots; packages carry only the seven proxy-listed CotM shot modules; dev proxy recognised by explicit
  marks; MARKUP_AND_BUILD.md safe-testing section rewritten.
- (final review rounds 3-5) Skeleton Bomber explosion ends with the bomber and its death runs once; Lightning Orb and
  bomber-soul rarity match Dana; Cerberus's death explosions last the whole death; installed levels pick up rebuilt
  mod-enemy host libraries (temp-file swaps, retries on busy files, approval before the swap; a half-updated level
  makes Start refuse); player modules rebuild when the shared build code changes.
- Level Editor (7ab4128): game mod enemies placed in a level show their names (not the internal id) in "Your enemies",
  on the map, in the object list and the inspector; they're drawn with their animated sprite from the mod's enemy kit,
  and icons use it too (or the Compendium picture cropped to the enemy).
- Nathan: nine Circle of the Moon DSS sounds that the original mod left out are added to his sound banks (Apollo pairs, Mars + Golem/Griffin/Cockatrice, Diana + Golem); they play once the module calls them.
- Mod Loader (d0b2349): Start pressed while a game mod's player module or the CotM enemies' modules are being built now waits and starts the game when the build ends (before, it refused even though the page said "Start waits for it"); any change made meanwhile calls it off.
- HoD proxy (dfe1695, dev builds): fixed a crash in the game's collision code with only Nathan on: the proxy now also puts its collision lock and request check on for Nathan (Dana's mods put them on for every mod; the port had them only for Familiars and Shield Rod).
- Nathan (9cb2e3c and the review fixes after it, up to 02337d0): fixed Apollo + Salamander's bomb falling through the floor and exploding out of sight: his attacks asked the game about water instead of floors; they now use the game's floor and wall checks, so the bomb, the Serpent orb and the Golem ground wave meet floors, walls and slopes (shots still fly up slopes and through one-way floors; projectiles spawned inside a wall get out without passing through walls they're fired at).
- Nathan (dfe1695): the nine new DSS sounds now play: Apollo with Serpent, Manticore, Griffin, Thunderbird, Unicorn and Black Dog, Mars with Golem, Griffin and Cockatrice, and Diana with Golem.
- Level editor / Mod Loader (d352b51): levels installed with a game mod's enemies now pick up the mod's changed art (sprites, voice, Compendium picture) without a reinstall: the Skeleton Bomber floor fix reaches levels installed before it.
