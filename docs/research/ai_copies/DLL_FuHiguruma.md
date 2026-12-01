# Gyropyre (`DLL_FuHiguruma`), its own AI decoded (2026-11-29)

Read in the module's recompiled code (`external/Harmony-of-Despair/generated/dll_fuhiguruma/`, the asm comments) on top of
the earlier decode in the file's `sources`. [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_FuHiguruma.json`. Offsets are the DLL mirror object's (decimal). Units: px, px/s, s;
dt is the think's f1. Common: its room +545, its target's room +544, its home room +543, Hard = s16 (vt+64) / +560.

## Think 0x891118B8 (state +17600)

- Preamble: +17617 set -> nothing; +17620 (death) -> state 5; +17619 (hit) in state 0 -> 1. Entry flag +17616.
- **0:** vx = 0 (+172, part 0 +16), state 1.
- **1 roll 0x891119B8:** vx = side * 150; RoomAt(x + side * 64) != +545 -> turn (0x89111FC8, f1 by the side);
  wall probes +608 / +612, floor probe +600 == 0 or the step test 0x891120B0 -> state 2.
- **2 jump 0x89111AE0:** entry vy = -200 (+176); the same room test -> turn and vx = side * speed; else a wall probe
  on its side -> vx 0; vy < 0 and ceiling probe +604 -> vy 0; vy > 0 and not airborne (+67 == 0) -> state 1.
- 3 (0x89111C08, vy -260) and 4 (0x89111D30, vy -80) exist but nothing stores 3 or 4 to +17600.
- Step test 0x891120B0: up to 5 floor-below queries at x + side * 40 from y - 2: a rise under 16 px -> jump.

## Copy

`move forward 2.5`, `jump 33` (200 px/s up with the game's gravity [inferred from the earlier decode]); the room
look-ahead becomes "turn once when its own room changes from its start room" (latched until it is back).
