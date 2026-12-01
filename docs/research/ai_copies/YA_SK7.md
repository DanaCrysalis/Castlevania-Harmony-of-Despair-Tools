# The Nova Skeleton (`YA_SK7`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad's `ann.py`) lined up with the recompiled C
(`harmonyrecomp_recomp.14.cpp`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_YA_SK7.json`. Units: px, px/s, s; dt is the think's f1.

## Object and vtable

- Vtable 0x821E3998: vt+0x68 0x822EA548 activation, vt+0x6C 0x822EA730 per-frame extras (the beam), vt+0x70
  0x822EA9C0 think, vt+0x80 0x822EC970, vt+0x84 0x822EB638 (hit), vt+0x88 0x822EB650 (death).
- Constructor 0x822EA160: state +0xF444 = 0, walk speed **+0xF450 = 60.0**, direction +0xF448 = (0, 0) (the zero
  vector at 0x82931880), shot timer +0xF454 = 0, +0xF458 = 1 (turn pending), charge handle +0xF45C = -1, bytes
  +0xF459 / +0xF460 / +0xF467 / +0xF484..+0xF486 / +0xF494 = 0, +0xF48C = 0.
- Target handle +0xF490 (the nearest player); P = the target's point (`sub_8224F358`), O = its first sprite's world
  position (`sub_822400E0`).
- No placement settings are read (no FLAG_FIELDS entry; no ai_placement file).

## Helpers

- `sub_822EBB20(f1, f2, f3, f4)` box: -f1 < P.x - O.x < f2 and -f3 < P.y - O.y < f4.
- `sub_822EBD18` shot ready: offline (or host) +0xF454 >= **3.5** and box(130, 130, 60, 1), i.e. within 130 px
  across, from 60 px above to 1 px below; an online guest uses the byte +0xF484 the host sent.
- `sub_822EBDD8` face: the first sprite's flip toward P (2 when P is to the right); returns 1 when it flipped or
  +0xF458 was set, and clears +0xF458.
- `sub_822EBEF0` band: d = P - O; |d.x| <= **70**: +0xF448 = (+1, 0) when the first sprite faces left, (-1, 0) when
  right (away from the player, still facing it); |d.x| >= **130**: the opposite (toward); returns 1 when it wrote
  the direction, 0 in between (the direction stays).
- Walk velocity: +0x80 = +0xF448 * +0xF450 (60 px/s), written only on a state entry and when the band helper
  returns 1.

## Think states (+0xF444, mtctr/bdzf switch at 0x822EA9F4)

- **0** (0x822EAA1C): anim 4 looped, state 1.
- **1** (0x822EAA4C) wait: only at a cycle end of the looped animation (first sprite +0x4A == 0) and with a target:
  +0xF460 set (it was hit) skips both tests; else room(at P) (`sub_823C3150`, the stage cell's room byte) must equal
  its room byte +0xE4 and box(250, 250, 100, 100). Then +0xF454 = 3.5, face, band, velocity, anim 0 looped, state 3.
- **2** (0x822EABE8) lost: cycle end, target, box(250, 250, 100, 100) (no room test); +0xF454 = 0, face, band,
  velocity, anim 0, state 3.
- **3** (0x822EACF4) walk: +0xF454 += dt; when +0xF459 is clear and ready: +0xF459 = 1 (online: a 0x1C-byte message,
  kind 2). At a cycle end only: armed and +0xF467 clear -> velocity 0, +0x120 = 0, anim 1 once, the charge object
  made (`sub_822EC610`, at its position), +0xF459 = +0xF484 = +0xF494 = 0, state 4. Else no target -> velocity 0,
  anim 4 looped, state 2. Else face, and when the band helper returns 1 the new velocity.
- **4** (0x822EAFE4) charge: anim 1 replayed (forced) from 1.33 s each time it ends. The charge object (handle
  +0xF45C, `sub_82232BA0`): gone -> state 7; its +0x670 == 0 -> wait. Offline its target is kept up to date by
  `sub_822EC240` (the nearest player within 400 px passing a check on the player's character, its vt+0x254: not
  decoded) into its +0x684. Its report +0x670: **4** -> `sub_822ECBF0(1)` (online message), +0xF48C = 1.0, the
  object removed (vt+0x14), anim 2 once, state 5, **+0xF494 = 1** (the beam request); **3** -> +0xF48C = 1.0,
  **+0xF467 = 1** (it never charges again), the object removed, anim 3 once, state 6.
- **5** (0x822EB380): anim 2's end -> anim 3 once, state 6.
- **6** (0x822EB3BC): anim 3's end -> state 7.
- **7** (0x822EB3D4) rest: +0xF454 += dt; when +0xF454 >= +0xF48C (1.0): +0xF48C = +0xF454 = 0, then as state 2's
  exit (no target: anim 4, state 2). The shot timer was at least 3.5 s when it armed and states 4-6 do not touch
  it, so **the rest ends on its first frame** [seen: no other store to +0xF454 in states 4-6].
- **8** (0x822EB4DC) dying: the charge object removed; +0xF454 += dt; alpha = 255 * (1 - clamp(t * 0.5, 0, 1)) on
  every sprite; at 2.0 s the sprites hidden, state 9.

## The charge object (class 0x82230150, 0x690 bytes, vtable 0x821E0C60, update 0x82230300)

A generic object made from its own resource (vt+0x38(5), flip byte +0x5A). Its own states (+0x644): 0 waits 0.2 s;
2 aims at +0x684 when set (+0x670 = 2, state 3), else after 0.2 s more reports **4**; 3 flies to the target with a
looping sound 0x181, on reaching it sound 0x180 and reports **3**; 5 applies something to that player
(`sub_823CA1E8`, kind 3 + 0x80D) [what it is: not decoded]. So the charge's length is the object's (at least about
0.2-0.4 s) [inferred from its timers]; the copy fires at the end of animation 1 instead.

## Beam (vt+0x6C 0x822EA730)

When +0xF494 is set: cleared, the beam made by the factory `sub_8250C098` at its position, offset to the side it
faces. The proxy's request entry (`hodproxy.cpp`, mode 1: +0xF494 = 1) is `attack own 1` (enemyai.ATTACK_OWN).

## Hit and death

- vt+0x84 (0x822EB638): +0xF460 = 1 (wakes it from state 1 without its tests).
- vt+0x88 (0x822EB650): death effects, +0xF354 = 400, +0xF454 = 0, state 8.

## Proxy needs / new shots

None: `attack own 1` (the beam request) already exists.
