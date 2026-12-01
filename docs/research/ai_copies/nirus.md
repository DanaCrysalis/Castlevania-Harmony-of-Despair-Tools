# The Fleaman (`nirus`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_nirus.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4A08: vt+0x4C 0x8233E528 placement, vt+0x68 0x8233E1E8 activation (flips every sprite by +120),
  vt+0x84 0x8233FF78 (state 1 or 2 -> 4), vt+0x88 0x8233FFA0 (state 7), vt+0xB0 0x8233FC70 (box).
- Think 0x8233E558, state +0xF3A4 (0-8), sub-state +0xF3B8; hop vx +0xF3C0, hop vy +0xF3C4, gravity sum +0xF3C8,
  size class +0xF3D0, timer +0xF3BC; +0x11D a hold-still byte (states 0-1 set it, 2 and 4 clear it).

## Placement (vt+0x4C)
- Nibble 0 -> +0xF3DC: 0 -> 0, 1 -> 1, else 2. State 0: 0 -> state 2, 1 -> state 1, 2 -> state 3.

## States
- 1 dormant: anim 6 when int(timer) % 60 == 0, else anim 7 when % 30 == 0 (timer in frames); box 200 each way
  (0x821D7AA4) -> state 4.
- 2 on the spot: sub 1 picks RandInt(3, 6) (straight up), box -> state 4; sub 2 airborne.
- 3: waits for the ground (`sub_82240348`), then state 2.
- 4 hopping: landing: **sound 154** (0x9A); i = RandInt(0, 9); when `sub_82223348()+0xFC4` is clear (Normal):
  RandInt(0, 3) == 0 -> i = RandInt(3, 6). Size class: vy <= -450 -> 2, <= -300 -> 1, <= -100 -> 0. RandInt(0, 3) ==
  0: the body flips to the target's side. RandInt(0, 40) == 0: vx x -1 (0x821030C8). `sub_8233F808(vx)`: the room
  at (drawn x + vx-scaled, y) == +0xE4 (its room); if not, i = RandInt(3, 9) (vx > 0) or RandInt(0, 6).
- Air: +0xF3C8 += 1500 dt (0x821EFA6C); vy = min(700 (0x821EFA70), +0xF3C4 + +0xF3C8). Anim 8 when vy < 0 and
  class != 0; anim 10 when vy > 20 and class != 0; else 9.
- Table 0x82903AB0: (30,-100) (100,-300) (150,-450) (0,-100) (0,-300) (0,-450) (-30,-100) (-100,-300) (-150,-450).
- 5/6 aim and jump (no entry found in its think); 7/8 death.

## Proxy needs / New shots
None (touch only).
