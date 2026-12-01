# The Zombie (`zombi`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, `scratchpad/ann.py 0x8236E790 0x8236F480`). [seen] unless marked [inferred].
Used by `tools/hodlib/ai_originals/basegame_zombi.json`. Units: px, px/s, s; dt is the think's f1.

## Object

- Think 0x8236E9E0, state +0xF3A4 (0 rise, 1 start walking, 2 walk, 3 sink, 4 underground, 5/6 dying).
- Side +0xF3B4 (+1 / -1), walk timer +0xF3B0, underground timer +0xF3AC / limit +0xF3A8, rise room byte +0xE4.
- No placement settings read (no FLAG_FIELDS entry).

## Activation 0x8236E790

- Every sprite of both lists gets vt+0xC0(0) (hidden), body vt+0x20(0); state 4; +0xF3AC = 0;
  +0xF3A8 = RandInt(1, 20) * 0.1 (0.1-1.9 s).

## States

- **4 underground:** +0xF3AC += dt; past +0xF3A8: state 0, byte +0x15 = 1, vt+0x44(1) (active again) [the exact
  meaning of +0x15 / vt+0x44: inferred, "active / collides"].
- **0 rise:** +0xE4 = `sub_823C3150(stage, x, y)` at its position (the room id, as in imp.md); body sprite vt+0x20(1)
  (shown); animation 0 once (`sub_8225cec0`); with a target (+0x2C): side = +1, or -1 when the player's x is less than
  its own; faces that way (`sub_82242A88`). Sound by name `SE_EN_ZOMBI_COME` (`sub_825993B0(name, pos, 0)`), then
  `RandInt(0, 10) < 5`: `VX_ZONBIE_COME`, its handle kept at +0xF3BC. State 1.
- **1 start walking:** when the body sprite's +0x49 (playing) is 0: animation 1 looped; velocity = side * 30
  (0x821BFA84); with `sub_82223348()+0xFC4` (Hard): side * 45 (0x821D8028) and the sprite's speed vt+0xEC(1.5).
  +0xF3B9 = 1, +0xF3B8 = 0, +0xF3B0 = 0, state 2.
- **2 walk:** room at its own position != +0xE4: sink. +0xF3B0 += dt; > 10.0 (0x82103B00): sink. Bytes +0x114,
  +0x124 (flags of its own collision, not read) or +0x115 (wall hit): sink. With byte +0xF384 set, `sub_8224FB40`
  over its box (purpose not read) false: sink. `sub_8224E7C0` at 16 px ahead (side * 0.5 ...: its ledge probe) true:
  sink. Sink = animation 2 once, +0x120 = 0, velocity 0, state 3.
- **3 sink:** when animation 2 ends: state 4, +0x15 = 0, vt+0x44(0), position = home (+0x50/+0x54 -> +0x58/+0x5C),
  faced toward the player, +0xF3AC = 0, +0xF3A8 = RandInt(1, 10) * 0.1.
- **5/6 dying:** its death, its own code.

## Sound ids

The name-to-id table at 0x821091C0 (`sub_82591790`: 128-byte names, 0x1683 ids): `SE_EN_ZOMBI_COME` = 201,
`VX_ZONBIE_COME` = 401 (so `sound 201` / `sound 401` play the same cues; the name call picks the Japanese voice
`VXJ_` twin by the voice setting, the id call does not [inferred]).
