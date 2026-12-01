# Chapter 1 rebuilt in the editor: test report

## Update: the second pass fixed everything on the list

The editor now has an eyedropper and better palette views. The magenta and teal stripes are explained. The brown
"armour" turned out to be the Minotaur. The level is now Chapter 1 cell for cell, built with the editor's own tools and
checked in the game. Pictures: [CH1_FIXED_castle.jpg](CH1_FIXED_castle.jpg) (zoomed out) and
[CH1_FIXED_boss.jpg](CH1_FIXED_boss.jpg) (boss intro), the original above the rebuild in both.

| First-pass problem | What it really was | Fix | Checked in game |
|---|---|---|---|
| Holes where tiles repeat | The palette's stage view shows each tile only once | New palette view **Every placement**: the stage exactly, repeats and collision included | No holes |
| Background art 32 px too high | The stage view silently dropped stage rows with no new tile. Chapter 1's background has two such rows at the top, so every copied background piece landed two rows up | The stage view keeps every row now, so copies line up | Lined up |
| Magenta and teal stripes | Background tiles 13208–14234 are the purple shading at the foot of the arcade bays (the teal is similar filler). In the original they sit behind the foreground stone ledge. That ledge's tiles repeat, so they were missing, and the 2-row shift pushed the shading into view | Floors copied whole, rows fixed | Gone |
| Brown axe armours missing | They are **Minotaurs** (minoHD), not armour. Chapter 1 has 7, the count I saw | Minotaurs in their places | Yes, e.g. the two in the boss intro |
| armc02 "never appears" | armc02 is a small black-and-blue **bat**. It climbs to the first ceiling above its spot, wakes when a player passes below, and vanishes after leaving its room. At standing height it climbs away, and it's tiny zoomed out | Nothing to fix in the export. The editor now says what it is | Same as the original |
| Blue knights look gold in the editor | The palette files store each colour as blue, green, red; the editor read them as red, green, blue, so red and blue were swapped on every sprite (blue knights gold, red mermen blue). Separately, mirrored sprite parts were flipped the wrong way (bells, big gears, Death's cloak and more) | Both fixed in the sprite reader and every picture extracted again | Blue knights with red plumes and red mermen, as in the game |
| Floors and walls approximate | Collision came from tiles, and repeated floor tiles were missing | Every placement copies the stage's own collision | Exact |
| Gimmicks guessed or missing | The editor drew gimmicks as name badges (now pictures from the game) | All 132 originals. Among them: the 4 golden teal stands are **menuSwitch**, the tower beams are **fafniFloor** ×5, the cage lift is **switch → elevator**, plus 36 gears, 20 candles, 4 breakable walls, 2 boss doors, a drawbridge | Zoomed-out view matches |
| "Grabbable ledges" | The small shaft ledges are 12 **moveFloor** moving platforms; Shanoa's grab points are 5 **magnetHook**s | Both in place | Ledges move (frames 1 s apart). Hooks not tried: they need Shanoa |
| Water | Chapter 1's water is built into the game code: switch → sluice → sluiceWater, two pools at fixed places that drain one into the other. Each pool counts as water only inside the room at its middle. Separately, collision value **0x08 is plain water** anywhere | The chain, the switch and the original rooms (pools in rooms 26 and 34) came with the copy. The editor now names 0x08 **Water**, and its level check flags pools split across rooms, which Auto rooms causes | The water draws; mermen swim and leap out. Players swimming not tried: keyboard movement isn't mapped in this setup. The game code doesn't check the stage id, so the test copy's different id is fine |
| Chest contents | Not visible without opening every chest | The 17 original chests with their loot tables | — |
| Rooms one per screen | Auto rooms is per screen | The original 50 rooms. The boss room is room 4, fafni's | — |
| Enemies | I placed 48 by eye; 45 more never showed in the zoomed-out view (13 nirus, 5 eye, 5 boosk, more skeletons, mermen and bone pillars) | All 93 originals | Yes |
| Hard mode copied from Normal | Never looked at | Hard's own 93 enemies and 132 gimmicks | — |
| Player starts | Exact spots unknown | The original spots (x 352–400, y 2336), six starts | Yes |

**How:** these fixes use the game's own data through the editor's features: the new **Every placement** palette view,
and **Copy from stage…** of the whole stage with rooms and objects, done for both difficulties. So the level is now
Chapter 1 itself, made and exported by the editor. The hand-measured first version is kept as
[ch1_remake_measured.json](ch1_remake_measured.json). Three first-pass findings were wrong. armc02 works (it's a small
creature). Chest ids are loot-table numbers that the original shares between chests, not ids that must be unique. And
enemies whose feet are inside a floor don't drop through it: Chapter 1's own enemies often stand mid-cell.

**New in the editor:**
- **Pick tile** (eyedropper, `I`, or Alt-click while painting) makes the clicked tile the brush, with that cell's collision. The palette jumps to the tile and says how often the stage uses it. The status bar shows the tile number under the mouse.
- Palette views: **As in the stage** (now line-for-line with the stage), **Every placement**, **Most used first**, **Packed**.
- In a narrow window the top bar now scrolls sideways instead of hiding Play and Resize, and the Level settings drawer moves left so its close button stays on screen.
- **Water (0x08)** is a named collision type and a tile physics choice.
- New level checks:
  - Chapter 1's pools split across rooms (counted in cells);
  - the sluice chain broken, or its switch set to start on;
  - moving floors whose path crosses rooms (use moveFloor2);
  - grab hooks outside the gimmick's room;
  - bats (armc02) with no ceiling above them.
- The wall check no longer flags hanging bats, or enemies a few pixels inside a floor; Chapter 1's own placements now pass clean.
- Corrected labels: elevator option 1 is Chapter 5's shaft, not "chapter 1 tower". Moving floors now show their looks, and "Jump-through" is confirmed.
- Enemy notes in the catalog: bat, minotaur, axe knight, merman and others. Searching "bat" finds armc02.
- `tools/make_guide.py` now waits for Edge to finish writing the PDF and no longer leaves profile folders in `docs/guide`.
- Tests: `tests/pick.js` (13 checks) and `tests/water.js` (11) pass, and so do the existing prefab (24) and feature (62) suites. The guide (HTML and PDF) covers all of this.

The game-code details are in [WATER_ARMC02_LEDGES.md](WATER_ARMC02_LEDGES.md). That report includes what only a game-code
change could add: water, a lift or a drawbridge at other places. Those are written as requirements for an upstream copy,
not patches.

**Since then (third pass):**
- Gimmicks are drawn with their pictures from the game: 41 of the 54 types, 130 pictures
  (`tools/extract_gimmick_sprites.py`), in the look a parameter word picks (chest style, candle, moving-floor look, wall
  picture). 13 keep their badge: the invisible ones (light, snow, lightningWeather, enemySwitch, cellController),
  setItem (it marks its pickups instead), and seven whose art needs a look in the game first (hammer, Rock, viscera,
  diffusionFloor, chandelier, opdObject, candleDlc).
- Moving floors show their route (dashed, with arrows and faint copies at the other stops) and how far and how long:
  *↔ 128 px · 2.6 s each way*, *264 px · 2.9 s each way*, *loop 400 px · 8.0 s round*, *still*. The lift shows its
  shaft and other stop, the sluice its two pools.
- Enemies go by their names from the Castlevania Wiki's Harmony of Despair bestiary, with the internal name next to them
  (catalog, objects list, inspector, map labels). Map labels go on last and never overlap.
- The moving-floor looks were named from the swapped colours; they are gold tile, grey stone ring, teal bowl, dark iron
  (two gear directions) and orange bar.
- Tests: `tests/gimmicks.js` (31 checks). All eight suites pass (279 checks).

---

*The first pass, as written then (some of its conclusions are corrected above):*

**The test:** rebuild Chapter 1 using only the editor, working the way a person would, without reading the level's data, then
list everything that couldn't be rebuilt faithfully.

**The result:** `projects/ch1_remake.json` (270 × 152 cells, "Chapter 1 Remake"). It runs: Play starts it as the editor's
test chapter 32. Players spawn in the start room. The boss intro pans to fafni in the tower top. Zombies rise. Chests,
bells, pendulums, gears, mirrors, crates and the balance all show up where they are in the original. It is **not** a
faithful copy, though. About 40 % of the castle has no tiles, so the sky shows through. Most floors are invisible
collision that I painted by hand. The seven brown axe armours never appear. Rooms are a rough grid.

Pictures, taken in the game and zoomed out with the right stick (K):
[CH1_RECREATION_castle.jpg](CH1_RECREATION_castle.jpg) shows the original above the recreation;
[CH1_RECREATION_boss.jpg](CH1_RECREATION_boss.jpg) shows the boss intro of each.

## What is in the level

| Part | Recreated | How close |
|---|---|---|
| Tiles (background + foreground) | Copied from the tile palette in 78 × 90 pieces, "As in the stage" view | Shape and art match; every repeated tile is missing (~42 % of the castle has no tile) |
| Collision | Unique tiles' own physics, plus 49 rectangles painted by hand (7 solid, 42 jump-through) | Main floors within about one row; small ledges, stairs and slopes only partly |
| Boss | fafni in the top room of the right tower; that room is room 201, set as the Boss room | Matches, including the "Target" intro |
| Enemies | 47 besides the boss: 20 blue knights (axe_am), 7 brown axe armours (armc02, **invisible in game**), 10 winged archers (amala), 5 bone pillars (honeb), 3 red skeletons (ya_skl), 2 mermen (fm68) | Positions measured from the zoomed-out frame; types partly guessed |
| Spawners | Zombies ×3 (start room, arcade, green corridor), flying heads (medusa) ×2 in the boss tower and its left shaft | Areas guessed from where the enemies were seen |
| Chests | 19, each with its own chest id (101–119) | Positions match the game's chest icons; contents and looks unknown |
| Gimmicks | 3 bells, 4 pendulums, 2 gears, 2 linked magic mirrors, 2 crates, 2 crossed-blade traps, 1 balance, 1 clock hand | Placed by name; some types are guesses (below) |
| Player starts | 6 on the start-room floor | Original spots unknown |
| Rooms | Auto rooms (one per 16 × 12 screen, 200 rooms) plus the boss room | Coarse |
| Music, backdrop | Stage BGM_1_1, boss BGM_1_B1, Chapter 1 parallax | Same |
| Hard mode | Copy of Normal | Hard mode was never looked at |

## What I couldn't recreate faithfully

1. **Repeated tiles: the level is full of holes.** In its "As in the stage" view the palette shows each tile only where it
   first appears in the stage. Every repeat is blank: plain walls, floor ledges, repeated arches and window bays, most of
   the tower interiors. Copying the stage piece by piece therefore copies the holes too: 12,924 of the 30,886 cells inside
   the castle outline have neither a background nor a foreground tile. In the game the sky and mountains show through, and
   players walk on floors you can't see. To fill them I'd have to find each repeated tile among 5,259 unnamed tiles
   (the "Packed" view) or copy an intact patch from somewhere else in the level. There's no eyedropper and no "where is
   this tile used". I didn't attempt it: it means many hours of tile hunting per chapter. **What would fix it:** a palette
   view with the repeats left in, a pick-tile-from-the-map key, or "find this tile".
2. **Collision is approximate.** Collision came with each tile's physics, so floors built from repeated tiles had none and
   players fell through the start room. I re-painted 49 floor and wall rectangles by laying the editor's collision over the
   game's zoomed-out frame. Main floors land within about a row of the original (one game pixel at that zoom is 3.4 level
   pixels). Interior floors are jump-through platforms, because I couldn't see where the stairwells and openings are and
   solid floors would have sealed them off. So players can drop through floors that are solid in the original. The start
   room's stair became two 16 px steps. The small climbing ledges in the tower shafts, the ladders and the scaffolding are only there where
   their tiles happened to be unique.
3. **Solid magenta and teal stripes.** A few tiles copied from the palette draw as flat magenta or teal bars, both in the
   editor and in the game: under and above the arcade in the left building. In the original those spots look like normal
   stone trim. I couldn't tell which tiles belong there.
4. **The seven brown axe armours are missing in game.** The editor's portraits misled me twice. axe_am is drawn with gold
   armour and a blue plume, but in game it's the **blue knight with the red plume**, the most common enemy in Chapter 1.
   armc02 has no picture at all, just a dot. I first placed the blue knights as armc02 and the brown armours as axe_am.
   Testing in game showed the swap, so I switched every enemy's type. Now the 20 blue knights are right, but the 7 brown
   armours, set to armc02, **never appear**. I tested three places, at normal zoom right next to the player and in the
   boss intro. No other editor level has ever used armc02. Either the editor doesn't write something armc02 needs, or
   the brown armour is a different type. I couldn't tell which using only the editor.
5. **Gimmicks: a lot of guessing, and some missing.** The editor draws every gimmick as a type badge ("PL furiko",
   "HZ guillotine"), not as it looks in game, so matching what I saw to the catalogue came down to the names.
   - Guessed from the name and confirmed in game (they render where the original's do): bell, gear0/gearobj (gears),
     warpMirror (magic mirrors), PushBox (crates), **furiko** (the Japanese word for pendulum, which you'd have to know).
   - Guessed and not confirmed: **rotateNeedle** for the two crossed-blade traps, **balance** for the pair of hanging golden
     lamps, **clockHand** on the clock face.
   - Not placed: the **teal cage lift** at the top bridge. elevator takes positions for the whole stage, so it can't be
     placed by clicking; you'd have to type raw coordinates. The **four golden stands with teal flames** (start room, upper
     middle, between the towers, right annex): no type matched with any confidence (candle? warpFrame? light?). Any
     **fafniFloor**: the catalogue has a type named after this boss, but nothing in the game shows where it goes.
   - Anchors were unknown: I placed pendulums at their pivot and bells at their centre. Both look right in game.
6. **Chests: right spots, unknown contents.** You can't see loot without opening every chest. In the zoomed-out view chests
   flash white, so you can't tell their look apart either. In the boss intro the original has at least two chest colours.
   Every placed chest carries the template's settings (style 1, no item list), and I gave each its own chest id so they
   don't share an "opened" state. Loot, styles and ids are all guesses. I skipped two white spots I wasn't sure were
   chests.
7. **Rooms are a grid.** Enemies notice players only inside their own room. Auto rooms gives one room per screen (200),
   while the castle's real rooms are whole halls and shafts. Painting real rooms is another long manual job; I only gave
   the boss chamber a proper room. The pause-menu map will show the grid.
8. **Variants and colours.** All enemies use the default facing and variant flags. The arcade's grey zombies and the
   corridor's green ones are both plain zombi. The mermen are red in the original and blue in the editor's portrait; I
   didn't check them in game. Spawner counts (9 total / 3 at once for zombies, 30 / 6 for flying heads) come from the
   catalogue template, not from the game.
9. **Water.** The water room has the water art, but I found no water tool and no gimmick for a swimming area, so the
   mermen's water isn't recreated as such.
10. **Hard mode.** I never looked at it in the game; it's a copy of Normal.
11. **Smaller unknowns.** The exact player spawn spots and the Area style setting (left at 0).

## What worked (checked in game)

- Spawn: six players stand on the start-room floor (on invisible collision).
- The 20 blue knights after the type fix (the clock-tower rooms, the axe room), red skeletons, winged archers (they seem
  to start as the grey statues seen in the original), and fafni with its "Target" boss intro. I didn't check the bone
  pillars or mermen up close.
- The zombie spawner raises zombies beside the start room.
- Chests flash white in the zoomed-out view just like the original's.
- Bells, swinging pendulums, gears, mirrors, crates, the balance and the clock all draw in the right places.

## Editor problems found along the way

1. Compact mode (Tab) collapsed the map to nothing. **Fixed during the test** in `editor.css` (`#stage-wrap` keeps
   grid column 2), not committed.
2. At narrow window widths the toolbar overflows: Play and Resize sit off-screen, and the Level settings drawer overflows
   with its close button out of reach (Escape works once a field inside has focus).
3. The axe_am portrait has the wrong palette, armc02 has no portrait, and enemies are listed only by internal names.
4. Gimmicks are badges with internal names, never their in-game look.
5. The palette's stage view leaves repeats blank (item 1). There's no eyedropper or tile search, and the Packed view is
   5,259 unlabelled tiles.
6. Nothing shows the stage size; I worked out 270 × 152 from where the palette clamps.
7. "Copy from stage…" previews draw no objects, rooms or collision.
8. Every chest you place gets the template's chest id (all 101) unless you change it.
9. A placed enemy whose feet are a few pixels inside a jump-through floor falls through it, and the level check doesn't
   warn about it.
10. Painting collision overwrites whatever is there, so a platform row cut through solid walls; there's no "empty cells
    only" option.
11. Auto rooms works per screen, with no "rooms from walls" option.
12. Escape doesn't deselect while an inspector field has focus, and shortcut letters get typed into that field. The
    objects list's trash icon didn't delete (selecting the row and pressing Delete did).
13. Play saves the level before it starts.

## How I worked, and where the editor gave away the original

- **Measuring:** the game's zoomed-out frame (K) is 0.2971 frame pixels per level pixel, worked out from hand-measured
  landmarks. Every enemy, chest and gimmick position was measured on that frame and converted.
- **Seeing the editor:** the browser pane's screenshots lagged behind the page, so I captured the editor's own canvas
  instead. I also laid its collision over the game frame with a small script to find the missing floors. The editor's
  own "Save level image" button would have done part of that job.
- **Input:** the repetitive edits went through the editor's own tools as scripted mouse clicks and drags on the canvas:
  the 49 collision rectangles, 19 chests, gimmicks, spawners, and the per-enemy type and height edits in the inspector.
  Nothing was written to the level file directly. I also read my own level's data in the editor to put chests on the
  floor below each icon and to count things.
- **Leaks I ran into:** these are worth knowing if the test is meant to be blind.
  - Picking a type hands you a template copied from a shipped stage, with that stage's position and settings. Several
    say stage00_00, which is Chapter 1: the chest template carried a Chapter 1 chest id, and the mirror's partner point
    sat next to the real mirror. I never placed anything at a template position. But placed objects keep the template's
    settings, and the balance template sitting between the two golden lamps nudged me toward "balance".
  - The enemy inspector's Variant line lists counts per stage ("4× in stage00_00"). The earlier part of this test used
    those counts to confirm which enemy types are in Chapter 1, and they're why armc02 was my pick for the brown armours.
  - "Copy from stage…" and "Rooms from the game" would copy Chapter 1 outright. I didn't use them. The palette's "As in
    the stage" view is itself the original's layout, minus repeats. That was the main method, and the reason the shapes
    match.

## Files

- `projects/ch1_remake.json`: the level (saved; the Play test copy is installed as chapter 32).
- `docs/research/CH1_RECREATION_castle.jpg`, `docs/research/CH1_RECREATION_boss.jpg`: original vs. recreation in game.
- `tools/editor/static/editor.css`: the compact-mode fix (uncommitted, like everything above).
