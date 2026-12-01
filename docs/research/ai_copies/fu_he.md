# The Ectoplasm (`fu_he`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) with the recompiled C (`harmonyrecomp_recomp.65.cpp`) for the vector compares.
[seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_fu_he.json`. Units: px, px/s, frames
(this class counts per frame, not by dt, except where said). No placement settings read by its code (no FLAG_FIELDS).

## Object

- Think 0x822CFF10 (vt+0x70): state +0xF3A4 (0 start, 1 drift, 2 swirl, 4 dying, 5 gone), swirl sub-state +0xF414.
- Heading (unit vector) +0xF3C0/+0xF3C4; a reference point +0xF3A8/+0xF3AC [inferred: its home]; spawn point +0x50;
  remembered spot +0xF3B8/+0xF3BC; swell +0xF428; wobble flag +0xF4B8 (byte), wobble counter +0xF4B4; settle speed
  +0xF418; its room byte +0xE4.
- vt+0x84 sub_822D2798 (hit): +0xF4B8 = 1, its target's position into +0xF3B8/+0xF3BC. vt+0x88 sub_822D2820: state 4.
- No collision of its own (ENEMY_AI.md 4.5).

## States

- **0 start (0x822D1778):** +0xF3C0 = +0x78 (its facing as its heading), state 1.
- **1 drift (0x822D0FAC):** r1, r2 = RandFloat(0.01, 0.03) (0x825C0958). Its room `sub_823C3150(stage, x, y)` against
  +0xE4: when they differ, the turn per axis is +-(r + 0.01), else +-r; the sign by comparing its drawn position with
  +0xF3A8 (x) and +0xF3AC (y) (vcmpgtfp128: greater -> negative, so the heading is pulled toward that point; equal: no
  turn). Heading += turn, normalised (sub_82454930). Velocity +0x80 = heading x 10.0 (0x821F89D0). Offset to its spawn
  point (sub_82340028); when its length squared > 10000.0: velocity = (unit offset x 10 + heading x 10) x 0.5.
  Then sub_822D18F8 (the floating blobs) every frame.
- **Wobble (0x822D17B4, every frame outside states 4/5):** when +0xF4B8: s = sin(+0xF4B4 x 0.5), +0xF428 = s, scale
  (sub_822402E0) = 1 + s x 0.4; +0xF4B4 += 1; past 48 (0x30): counter and flag cleared, then sub_8224EEB8(box -300,
  -300, 300, 300, r9 = 1 [inferred: the sight test]) and state 1 -> state 2, sub-state 0. Without the flag: +0xF428 eases
  to 0 by 0.1 a frame, scale = 1 + +0xF428 x 0.5.
- **2 swirl:** sub 0 (0x822D0D14) gets onto the circle [its path: not decoded; |offset| < 50 is its test]; sub 1
  (0x822D0948): 0.0436332 rad (2.5 degrees) a frame, radius 140 - 7 x laps, 3 laps, grows 0.05 a frame to 4x; sub 2
  (0x822D0584): its course = 0.13 x toward the spot + 0.87 x its course (0x821F99B0 / 0x821F99A0), speed +0xF418 +=
  0.05 a frame up to 4.0 px a frame, position moved by sub_824D3CB8; within 3.0 px -> sub 3; sub 3 (0x822D04A0): scale
  - 0.08 a frame until 1.0, then state 1.
- **4 dying (0x822CFFB0):** sub 0: voice cue "VX_ECTOPLASM_OUT" (sub_825993B0, by name), sound 0xAB at 0x822D009C,
  a burst; alpha down in 20 steps (x 7 frames); state 5 removes it (+0x15 cleared, vt+0x44).

## Sound

`sub_82250AD8(0xAB, x, y)` in its death; its voice by name `sub_825993B0("VX_ECTOPLASM_OUT")` (no number: `sound N`
can't play it, but it is in its own death anyway).
