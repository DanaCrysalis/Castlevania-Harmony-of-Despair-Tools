# Pejora's Mask (`DLL_FuHannya`), its own AI decoded (2026-11-29)

Image base 0x89000000. [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FuHannya.json` and
`tools/hodlib/ai_placement/DLL_FuHannya.json`.

## Placement
- vt+16 (s4) 0x89011590: `stw r4, 17632` (u32): the placement value, the level editor's "Travel" (FLAG_FIELDS
  `DLL_FuHannya`, bits 0-15). State 0: +17624 = y, +17628 = y + 16 * +17632.

## Fields
+17600 state, +17604 sub-state (state 3), +17608 pause timer, +17612 side, +17616 "entered", +17620 height in use
(0 +17624, 1 +17628), +17636 late flag, +17637 player seen under it, +17638 pause on.

## States
- **1 cruise** 0x890117D8: speed 120 ([0x89001CD4]); `vt+0x40` (s16, Hard) 160. Entry: vx = side * speed, vy 0,
  timer 0, RandInt(0, 100000) < 50000 -> +17636 = 0 (dive at once) else 1. RoomAt(x + side * 64, y) != +545:
  Travel 0 -> turn (side and part flip +48), else state 2. With +17638: timer += dt until 1.5, then cleared.
  Dive test 0x89011F38 (+545 == +544, |dx| < 64, |dy| < 512): at once, or (late) once seen and then no longer.
- **2 change height** 0x890119F8: turns; vy = +-speed toward the other height; RoomAt 48 px above / below
  (0x89011FC8) or reaching it: y snapped, state 1.
- **3** 0x89011B70: sub 0 vy = +-speed to the player's y (or the room ends 48 px on); sub 1 faces the player, vx
  toward them for 1.5 s or the room ends 64 px ahead; sub 2 vy back to the height in use, y snapped, +17638 = 1,
  state 1.
- **4 dying**: its own.

## Sounds
None of its own.
