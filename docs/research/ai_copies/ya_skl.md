# The Skeleton (`ya_skl`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x8236D000 0x8236E790`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_ya_skl.json` and its `attack own 1` (enemyai.ATTACK_OWN["ya_skl"], unchanged).

## Object

- Think 0x8236D278, state +0xF3A4 (0 idle, 1 wake, 2 approach, 3 throw, 4 airborne, 5/6 dying).
- Throw timer +0xF3B0; throw distance +0xF3B4 (96 + RANDF(-32, 32)); back-off flag byte +0xF3B8 with its timer
  +0xF3A8 and limit +0xF3AC; +0xF40D / +0xF410 a flag and a 2 s timer (set when it comes within 64 px, and by its hit
  handler; read outside these functions, not followed).
- No placement settings read (no FLAG_FIELDS entry).

## States

- **0 idle (0x8236D944):** animation 2 looped, velocity 0; straight-line distance to the player < 160: state 1.
  Hit handler vt+132 0x8236DA48: in state 0 -> state 1, +0xF410 = 2.0.
- **1 wake (0x8236D7DC):** animation 0 looped, faces by its velocity, state 2.
- **2 approach (0x8236E140):** +0xF3B0 += dt. With the back-off flag: +0xF3A8 += dt, past +0xF3AC the flag clears.
  Distance > 256 (0x821D9A34): animation 2 looped, +0xF3B0 = 0, state 0. Sign s = +1 (0x82102FDC):
  - |dx| > 128 (0x821C0708): walks toward (s = +1, even with the flag).
  - 64 (0x821D6C94) < |dx| <= 128: flag set: s = -1. Else throws when |dx| < throw distance - 2 (0x821D8F38), or
    +0xF3B0 > 2.0 (1.0 = 0x82102FDC when `sub_82223348()+0xFC4`, Hard); throw = face the player (`sub_82242A88`),
    animation 1, +0xF3B0 = 0, state 3.
  - |dx| <= 64: flag set: s = -1. Else flag = 1, +0xF3A8 = 0, +0xF3AC = RANDF(2, 3), +0xF40D = 1, +0xF410 = 2.0
    (this frame still s = +1).
  - velocity = s * 45 (0x821D8028) * unit(player - self) (`sub_82454930`, the whole line, not only x); faces by it.
- **3 throw (0x8236D69C):** stops at frame 18 of animation 1; its own vt+108 0x8236D030 makes the bone at frame 31;
  at the end: animation 0, back-off flag with +0xF3AC = RANDF(0.5, 1.5), a new throw distance, state 2.
- **4 airborne:** its sprite swaps while falling; on landing animation 2 and state 0.
- **5/6 dying:** its pieces fly off (sounds `SE_EN_SKEL_SMALL_OUT`, `SE_EN_SOCCERBOY_BOUND` by name), its own code.
