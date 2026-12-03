# One-way collision: stairs, floors, walls, ceilings

Status (2026-12-03, Opus): one-way **stairs** and **floors** work with the game's own codes (editor done, game check
owed); one-way **walls** and **ceilings** are built as engine kinds in the HoD proxy's collision probe ports (§4;
offline tests pass, proxy boot check and game checks owed); **player-only stairs** (enemies ignore them) are a
player-only kind in the same ports (§5; offline tests pass, game checks owed). Sources: `COLLISION_PROBES_FLOOR.md`, `COLLISION_PROBES_WALLS.md`,
`COLLISION_SHAPES.md` §7.1. Tags as there: [code] read in the PPC, [inferred], [game] tried in game.

## 1. What the stock codes already do

- **One-way floors**: 0x01 / 0x21 (top at the cell's top) and 0x31 (top at its middle): stand on them, jump up
  through them [game 2026-11-15]. The walk check and the wall probes skip codes without 0x02 [code].
- **One-way stairs** = a floor slope (0x41 / 0x45, and the 2- and 4-cell pieces) with nothing solid under it.
  - Ceiling probe: a slope without 0x02 is empty [code], so the head never stops under it.
  - Wall probes: slope cells are free unless `slopes` is set, and then only codes with 0x02 [code]; the walk check's
    cell read gives class 3/4 (not 1 = blocked) for a floor slope [code]. So you walk and jump under and through it.
  - Floor probe: inside its cell it pushes the feet up to the surface, like 0x01 does for its cell; 0x01 is
    jump-through in game, so landing must be gated on falling [inferred from the game test of 0x01].
  - Down + jump (passthrough) drops through it: the probe's `passthrough && !(c & 2)` test comes before the slope
    branch [code].
  - **Gap:** where the stair's lowest cell sits on a floor, a player walking on that floor into the cell's back
    (from the side where its surface is high) meets a floor-probe step of up to 16 px; the walk check blocks steps
    over `|dx| + 2` [code]. So that one cell is a wall from behind. Editor tooltip says so; fix in §2.3.
  - The editor: Slope line (S), option **Stairs (one-way)**: floor pieces only, never filled, flat parts 0x01 (0x09 in
    water). It is an Enhanced Level Editor Features option (user, 2026-12-03): shown only with Extended collision on;
    drawing with it sets the project's `oneway_stairs`, and `build_package` then puts `collision-shapes` in
    `needs_hodmods`, so the Mod Loader starts the level only with that mod on. No runtime code: the cells are the
    game's own floor slopes. Turning Extended collision off drops the flag; the stairs stay as plain floor slopes.

## 2. What needs runtime code (design, for the HoD-proxy session)

The proxy's Extended collision already replaces the five probe entries (cell read aside) and serves codes 0x11-0x16
(`COLLISION_SHAPES.md`). The new kinds fit there, behind the same level setting (collision_ext) and game mod.

### 2.1 One-way walls

The two wall probes are per side [code]: `823C2468` = the body's left side (moving left, push right), `823C2720` =
its right side (moving right, push left). A one-way wall is solid for one probe only:
- "Blocks going right" (pass going left): 2720 gives the full-cell push `-1 - (x & 15)`, 2468 gives 0.
- "Blocks going left": 2468 gives `16 - (x & 15)`, 2720 gives 0.
- Floor and ceiling probes: empty (a wall, not a ledge). Results stay under 16 (caller 6.1 freezes at |r| >= 16).
- A body that passed through and turns back inside the cell is pushed out the way it came: one-way door behaviour.
- Raw cell readers: the walk check blocks a non-slope code with both 0x01 and 0x02 and ignores codes without 0x01
  [code]; the ground class needs 0x01; the hazard test needs 0x04; water 0x08. So the byte must have **none of
  0x01, 0x04, 0x08** and be non-zero (the vx == 0 `cell != 0` test). Code choice is the proxy session's (stand-in
  rule of `COLLISION_SHAPES.md` §7.2 if v2 kinds carry it).

### 2.2 One-way ceilings (solid from below only)

Ceiling probe: full cell; floor probe and both wall probes: empty. Same byte constraints as 2.1. Stock 0x02 is not
enough: it is also a wall, and a body falling into it from above gets pushed sideways by the wall probes [code,
caller 6.1]. Stock 0x22 (top half, ceiling bit, no floor) might work (wall probes miss top halves, as for 0x23
[game]) but is untried; not offered.

### 2.3 Stair foot from behind (optional)

Floor probe for a one-way stair kind: return 0 when the point is more than `8` px under the surface **and** the body
is on the ground moving toward the slope's high side; else the stock slope result. Needs the walk check's direction,
which the probe does not get, so it is a hook on `82455AD0`, not only on the probe. Recommendation: skip; level makers
end stairs at a wall or with the floor behind the foot open (editor tooltip).

## 3. Editor side (planned; as built: §4)

Three rows in the Extended collision group (like 0x11-0x16): "One-way wall, blocks going right", "... going left",
"One-way ceiling", drawn with an arrow; `EXT_CODES` in `build_package.py`; the collision-shapes hodmod lists them;
`collext.js` suite. Game checks: walk through each wall both ways (blocked one way only), stand inside and turn,
an enemy walking into it, jump into the ceiling from below (head stops) and fall through it from above.

## 4. As built (2026-12-03, Opus, acting as the proxy owner for this change)

- **Kinds** (`kinds.py` `KINDS_ONEWAY`; `collshapes.h` `kWallRight`, `kWallLeft`, `kCeilingOnly`):
  `oneway-wall-right` (only 2720 sees the body: stops bodies going right), `oneway-wall-left` (only 2468: going left),
  `oneway-ceiling` (only the ceiling probe). No floor; no water; any body, the whole cell allowed (no stock code has
  these). `Shape.walls` split into `wall_l` / `wall_r`, also for the rows 4 and 8 px above the point.
- **Stand-in 0x00** (air) for every point: the walk check, ground class, hazard and water tests and the raw cell
  readers see nothing, so bodies step in and the probes push them back on the blocking side only. Consequences to
  check in game: the enemy standing branch (6.1, `cell != 0`) does not probe a standing enemy inside one; shots that
  test cells (not probes) pass both ways.
- **Files:** a start using one writes `kinds 4` (`collision_shapes.txt`) and needs a proxy with `hodkinds 4`
  (`kinds.PROXY_MARK4`, `hodproxy.cpp` `kKindsMark4`); the Mod Loader refuses it otherwise ("update the HoD proxy").
  The proxy refuses a one-way kind under `kinds 1-3`, as `pure:`, or with water.
- **Enhanced Level Editor Features v9** (`kinds.ELEF_SHAPES`): "One-way wall, stops going right", "... stops going
  left", "One-way ceiling (solid from below only)", whole cells, no default code. The editor lists them under Shapes
  (faint body, the blocking face as a 3 px bar) and the level check reads them as air.
- **Tests (offline):** `tools/hodproxy/test_collshapes.py` 69/69 (new: each one-way kind x six bodies + whole cell x
  every in-cell point answers on its one probe only, 64,512 checks; the file rules); vectors regenerated (122, byte
  equal); `test_kinds.py` 113, `test_kinds_v2.py` 55; editor suites shapes 39, collext 19. The DLL builds with the
  mark. Not rebuilt into `tools/bin/hodproxy` (the release build does that).
- **Owed (game, user's OK + lock):** boot check (`hodkinds 4` in the kinds line, self-check equal), then the checks in
  `owed-game-tests.md` "One-way walls and ceilings".

## 5. Two kinds of stairs (2026-12-03, Opus; the user: "one enemies can walk up, and one enemies ignore")

- **Stairs (one-way, enemies use):** the stock floor slope codes of §1 (Slope line option, `oneway_stairs`). Enemies
  walk them as the game always did (the enemy collide `82243EA8` skips slope cells for walls and stands on them).
- **Stairs (one-way, player only):** the same codes behind a **player-only** shape kind (`kinds.py` `KIND_PLAYER`,
  `collshapes.h` `kPlayerOnly`). A shape has no body, only `alias`: one of the 30 stock one-way floor codes
  (`ALIAS_CODES` / `alias_code_ok`: 0x01, 0x09 and every floor slope piece without 0x02: 45° offset 0, 2-cell offsets
  0/8, 4-cell offsets 0/4/8/12, mirrored or not, water or not). The cell read and all four probes turn the shape's
  code into that stock code and run the stock path (`resolve`), so the player gets exactly the stock stairs, **except
  when called from the game's enemy code**, which gets 0x00 (air): enemies neither climb nor walk down them, and fall
  through them.
- **Who is "enemy code"** [inferred]: the guest return address the port was called with lies in
  `[0x8223E000, 0x823C0000)` (`kEnemyCodeLo/Hi`, `enemy_caller`). That range holds the enemy framework (ctor
  `8223FBB0`, the collide `82243EA8`, `82240348`, `82249EF8`, the think wrapper `82252E88`), its services for the
  enemy DLLs (`8225B080` ... `8225B150`) and the enemy classes the exe carries (zombie `8236E790`, axe armor
  `822F...`, harpy `822D...`, succubus `8235...`; ENEMY_AI.md). The player's physics (`82454AA8` ... `82458D18`), the
  stage code (`823C...`) and everything above sees the stairs. Consequences to check in game: other objects whose code
  lies in that range (item drops, some gimmicks [unknown]) also fall through; an enemy DLL that reads cells through
  the service `823C2178` (a tail call: the lr is the DLL's) sees the stairs' code there while its floor service sees
  air (it may walk onto the stairs' cells and fall).
- **Files:** `shape <n> <mod> <id> player-only 0 alias:<2 hex digits>` (kinds 4, `hodkinds 4`); the proxy refuses it
  under kinds 1-3, with water 1 (the code carries water), with a mask or `pure:`, or an alias that is no one-way floor
  code; `alias:` on another kind is refused.
- **Enhanced Level Editor Features v9** carries 30 shapes `player-only-<code>` (39 shapes in all). The editor does not
  list them under Shapes; the Slope line's **Stairs (one-way, player only)** paints them (each piece takes one of the
  room's 16 shape codes; a full room refuses the whole line). They draw as the stock piece with a pink corner; the
  level check reads the stock code (the player's view).
- **Tests (offline):** proxy `test_collshapes.py` 81/81 (new: every alias code x every in-cell point x cell read,
  floor, floor dropping, ceiling, both walls, walls with slopes, from the player's lr and the enemy's: equal to the
  game's own functions on that code / on air, 215,040 checks; the range; 10 file rules); `test_kinds_v2.py` 66;
  `test_kinds.py` 113; editor suite slopeline 59 (8 new).

## 6. Game check 2026-12-03 and the fixes (Opus)

- **Result of the first game run** (game-test-results.md, 20:52):
  - Passed: the boot (`hodkinds 4`, self-check equal) and the ceiling from below.
  - Failed: the stairs of both kinds and every angle. The player drops between pieces, and every penned axe armor
    dropped, including the one on the enemies-use flight.
  - Failed: one-way walls, which the player walked through both ways.
- **Why the stairs fail** [code + game]: floor probe 823C2D80 holds a body on a floor slope only while the point is
  in the slope's own cell. An empty cell ends the walk with no ground; only a solid cell steps up (`-1 - (y & 15)`)
  and goes on into the cell above.
  - Between two pieces the feet are in the cell under the next piece. The stock stages always fill that cell with
    0x03: all 2,077 one-way floor slopes of the ten base stages sit on 0x03.
  - §1's "nothing solid under it" was inferred, and it is wrong for walking.
- **Stair fix** (`collshapes.h` `stair_above`, `kStairReach` = 11; replaced in §7): with Extended collision on, a point
  gets the 0x03 step and the climb goes on, as over the stock fill, when all of these hold:
  - it is the probe's first cell;
  - the cell has neither 0x01 nor 0x02;
  - the body is not dropping;
  - the point is in the cell's top 12 rows;
  - the cell above resolves, for this caller, to a one-way floor slope. An enemy reads a player-only piece as air,
    so player-only stairs still let enemies fall.
  - Unchanged:
    - bodies on a floor under a stair (feet in a cell's last row);
    - the stock stages (never an empty cell under such a slope);
    - the boot self-check (ext off).
  - Offline: `stair_model`, 28 codes x 256 points x pass x stock/shape x player/enemy, against the game's own
    function over a 0x03 fill (57,344 checks).
  - Owed in game:
    - Dropping (down + jump) may be caught again by the piece above once the drop flag clears, if the feet are still
      in the top 12 rows below it.
    - Enemy climbing on the enemies-use kind, if their own checks (82243EA8) ask this probe.
- **Why the walls fail** [code]: a one-way wall's cells read as air (stand-in 0x00). The player's walk/step check
  82455AD0 (COLLISION_SHAPES.md §7.1) reads raw cells, and only it stops a walking body; the wall probes alone don't.
- **Wall fix** (`features.h` `oneway_walk_check`, hub feature `oneway-walls`; `hodproxy.cpp` names it when the kind
  file holds a one-way wall): a hook on 82455AD0.
  - After the game's answer, it looks up the column the game samples in the stage's shapes:
    - the column is `floor(x + ([+2440] + step))` when `[player +2340]`'s vt+648 == 1 equals side != 0, else
      `floor(x + ([+2432] - step))`, with x = f1, step = f3, side = r6 (82455C00..82455D40);
    - the rows run from `floor(f2 + [+2436])` by 16 to `floor(f2 + [+2444])`;
    - the direction is the edge's own move from `floor(x + edge)`.
  - A body pixel of a wall that stops this direction, whose entry face the edge crosses now (the edge was outside the run
    before), answers 1 (blocked).
  - An edge already inside (the body came through the open side) is left to the wall probes, which push it out the
    way it came.
  - Only the player uses 82455AD0. Enemies already ask the wall probes, which see one-way walls (owed 246).
- **Re-run kit:** `docs/start_here/level_editor_scripts/oneway_check/` (README): the same level with 3-cell walls and
  stock stairs with solid under them leading up to the ceiling. One launch, when the user says so.

## 7. Re-run 2026-12-03 and the second fixes; the one-way floor (2026-12-04, Opus)

Re-run result (game-test-results.md, c2959b5): boot and the ceiling from below pass. Stairs still drop or walk
badly. The walls let the player through both ways. The penned axe armors get stuck or can't climb.

- **Why the walls still failed** [code + trace]: the player's walk sub_824571B0 moves 1 px a step and calls the walk
  check 82455AD0 with f1 = the next x and **f3 = 0.0** (0x821030C4). §6's hook took the direction from the edge's own
  move (`X == X0` → return), so in the walk it never answered.
  - Fix (`collshapes.h` `walk_wall_blocks`, called by `features.h` `oneway_walk_check`): the direction is the side the
    check samples (`right = (vt+648 == 1) == side`; the +2440 edge ⟺ moving right).
  - It blocks when a column between the edge before and after the step (only the sampled column when f3 = 0) is an
    **entry column**: a body pixel of a wall that stops this direction whose neighbour on the approach side is not.
  - A body that came in through the open side and turns leaves the way it came. A body pushed past the face is
    stopped again only at an entry column.
  - Offline: `wall_walk_model` (both kinds, both ways, turning inside, a lookahead caller, rows outside the wall).
- **Why the stairs still failed** [trace, 581 events]: two more reads see the empty cell under the next piece where
  the stock stages have 0x03:
  1. the **ground class** sub_82454AA8 reads the cell at (x, feet + 1) (lr 0x82454B24). Air there is class 0 (no
     ground: the walk goes airborne and falls a frame);
  2. the walk's **16 px look-down** at 824579B4 (floor probe at y + 16 when the class is 0/3/4) probes rows 12-15,
     which §6's `kStairReach` = 11 left out.
- **Stair fix** (`collshapes.h` `stair_support`; replaces `kStairReach`): in an empty cell (no 0x01/0x02) under a
  one-way floor slope (for this caller; enemies never see a player-only piece), every row answers as over the stock
  0x03 fill, except the cell's last row when the cell below is a floor (a body standing on a floor under a stair).
  - Floor probe: the 0x03 step on the probe's first cell, as before, but for all 16 rows.
  - Ground class read (lr 0x82454B24 only): **0x01** (class 2, one-way), not 0x03, so Down + jump still drops through.
  - Offline: `stair_model` over a 0x03 fill and over air below (200,704 checks, the ground class reads included).
- **Enemies** [trace; not settled]: the enemies-use axe armor walked down (floor probe from 82244094/82244A34) but
  did not climb. The base axe AI asks only 82243EA8 for cells. The full-row support may change this. The re-run adds
  a control pen with a stock 45° flight over 0x03 fill: if the armor can't climb that either, the AI does not climb
  stairs, and the one-way kind is not the cause. "Stuck inside" in the player-only pen is expected (enemies ignore
  those stairs). Never hook the base AI (memory: no engine on base-game AI).
- **One-way floor** (new kind `oneway-floor`, kinds 4; ELEF shape "One-way floor (jump up through, no dropping
  down)", whole cell):
  - Floor probe and every other caller: the platform's answer (stand-ins 0x01 / 0x21 / 0x31). The pass (drop) flag
    is ignored, so Down + jump never drops through it.
  - Ground class read on the shape's top row (the feet stand on it): **0x03** (class 1, solid), so the game never
    starts a drop.
  - No ceiling, no walls: you jump up through it from below.
  - Editor: teal, a bar on the top face; the level check reads 0x01 (or 0x21 / 0x31 for half bodies).
  - Offline: `floor_model` (six bodies and the whole cell vs the platform, pass forced 0; 43,008 checks).
- **Owed in game** (owed-game-tests.md): the four stair flights again, walls both ways, the one-way floor
  (stand, jump up through, Down + jump refused), the control pen, and a proxy boot check.
