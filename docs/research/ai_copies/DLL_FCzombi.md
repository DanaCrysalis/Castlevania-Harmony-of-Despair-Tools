# R. Zombie (`DLL_FCzombi`), its own AI decoded (2026-11-29)

Image base 0x88400000. [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCzombi.json`.
ENEMY_AI.md section 2 (1.10) has its fields.

## States (think 0x88411A00, +17600)
- **0 buried** 0x88411B68: still; +545 == +544, |dx| < 128, |dy| < 64 (0x88401CE4 / 0x88401CE8) -> faces the
  player (0x88411F78), state 1. Invisible and harmless until then (Init 0x88411570).
- **1 rising** 0x88411C80: entry: +17604 = 0, part +31 = 1, part rate 0, +17480 = 0 (touch on), `vt+544(0x40000008)`,
  part scale y (+60) = 0. Each frame: +17604 += dt; < 1.0: visibility bit +17616 flipped and copied to part +41
  (flicker every frame), scale y = clamp(t, 0, 1). At 1.0: scale y 1, `vt+544(0x40000009)`, part +31 = 0, rate 1,
  visible, state 2.
- **2 walk** 0x88411DB0: speed 60 ([0x88401CC8]); `vt+0x40` (s16, Hard) -> 90 ([0x88401CCC]). vx = side * speed.
  Wall: side < 0 tests +608, else +612 -> turn. With a patrol box (+17504): timer +17624 counts down; else x left of
  +17508 / right of +17516 -> turn, timer 1.0. Without: timer +17620 counts down; else +543 (home room) != +545 ->
  turn, timer 1.0. +67 (airborne) -> state 3.
- **3 fall** (inline): vx 0; landed -> home room = current room (vt+164), state 2.
- **4 dying**: its own.

## Sounds
None of its own (no sound queue pushes).
