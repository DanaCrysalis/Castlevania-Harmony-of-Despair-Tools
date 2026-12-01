# Glasya Labolas (`grasha`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_grasha.json`. Units: px, px/s, s. No level-editor placement settings (no
FLAG_FIELDS entry). It has collision and gravity of its own.

## Object

- Think 0x82320D70: state +0xF3A4 (jump table 0x821DF318: 0 start, 1 idle, 2 moved (never entered by its own code),
  3 turn, 4 lunge, 5 back-step, 6 beam, 8/9 dying), step +0xF3D0, alert flag +0xF3F4.
- vt+0x6C 0x82320A40: in state 0 it makes its beam object (class 0x1AC, `sub_824AB048`, 0.2) once and keeps its handle
  at +0xFEBC; afterwards it aims it at the noted point and keeps it active 100/60 s (0x82320B30: 100.0 / 60.0) once
  state 6 fires it.
- vt+0x88 0x82322930 (death): state 8 (animation 21), then 9 (67 pieces, fade).

## Tests

- **Sees the player (0x82322610):** dx from -200 to 180, dy from -100 to 80 (its body), and two stage ray checks
  through `sub_823C3150` (line of sight). Once true, +0xF3F4 = 1 (stays alert).
- **Room to move (0x82322E38):** `sub_8224EAF8` sweep of 76 px ahead (r4 1, before the lunge) or behind (r4 0, before
  the back-step).

## States

- **1 idle (0x82320F04..0x82321344):** animation 10; at each loop's end, alert: a player seen behind -> state 3; else
  RandInt(0, 3) (0x82320FF0): 0 lunge (needs room ahead), 1 back-step (needs room behind), 2 beam; the move refused:
  another loop.
- **3 turn (0x82321348):** animation 12; at its end faces the player (0x823213F8), animation 10, state 1.
- **4 lunge (0x823214E8):** 13 x 6 loops; then 14, vx = side x 90.0 (0x821DAB1C), vy = -120.0 (0x821F98C0), sound 0x4E
  (0x82321950); landing: sound 0x4D (0x82321804), dust (RandInt(0, 3) puffs at (-23, -6) offsets), slows (its own
  formula, not decoded); at 14's loop end state 1.
- **5 back-step (0x82321988):** 15 x 6 loops; then 16, vx = side x -90.0, sound 0x4D and dust (0x82321AF4), slows;
  at 16's loop end state 1.
- **6 beam (0x82321E3C):** step 0 notes the player position, 17 x 6 loops, 18, then 19 with sound 0x51 (0x82322270) and
  the beam active for 100/60 s, then state 1.

## Proxy needs (attack own 1: its beam)

- State field +0xF3A4 (u32); start: +0xF3A4 = 6, +0xF3D0 = 0 (step 0 notes the target's position itself, so nothing
  else to write); allowed only in state 1 (idle), not 3-6 / 8-9.
- It runs steps 0-4 of state 6 (animations 17 x 6, 18, 19; the beam object at +0xFEBC is made at its state 0 already
  and only aimed and switched on), then its own code sets state 1, step 0: that is the return.
- Code words to check: 0x82321E3C (state 6 entry), 0x82320A60 (`ori r27, r10, 0xFEBC`), 0x82320B30 (100.0).
- Beside its own AI its own idle also picks it; with no "only my AI" for this class, the script's `attack own 1` line
  stays a comment until the entry exists.

## Sounds

`sub_82250AD8(id, x, y)`: 0x4E hop, 0x4D landing / slide, 0x51 beam.
