# The Disc Armor (`disk00`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad `ann.py 822DA000 822DD000`). [seen] unless marked [inferred]. Used
by `tools/hodlib/ai_originals/basegame_disk00.json` and `tools/hodlib/ai_placement/disk00.json`. Units: px, px/s, s.

## Object and vtable

- Vtable 0x821E3338 (set by the constructor 0x822DA850): vt+0x4C 0x822DA830 placement, vt+0x68 0x822DABC8 activation,
  vt+0x6C 0x822DAD70 the disc, vt+0x70 0x822DAE38 think, vt+0x88 0x822DBEA8 death (request 6), vt+0x10 0x822DAD18
  (frees the disc), vt+0x84 none (no hurt reaction).
- State +0xF3A4; request +0xF3A8 (-1 none; the constructor leaves 0, so the first think enters state 0); throw sub-state
  +0xF3AC; animation now +0xF3B4; seen +0xF3B0 (byte); guard +0xF3B1 (byte); disc handle +0xF3C0; throw request
  +0xF3C4 (byte); timers: a float vector at +0xF3C8 (begin +0xF3CC), t0 / t1 / t2; target point +0xF3B8/+0xF3BC (copied
  from +0x60/+0x64 each frame). +0x80 = vx (px/s). +0x1D2 set (dying) forces request 6.

## Placement (vt+0x4C) and activation (vt+0x68)

- Bit 0 of the placement word -> +0xF3B1 (1 = the guard). The level editor's FLAG_FIELDS calls it "Pattern" ("alternate
  attack timing"); what it does is make a guard that never walks.
- Activation: plays its animation; flip = 0 (left) when RandInt(-10, 10) > 0 (9 in 20), else 2 (right); its frame
  hitbox registration.

## Think (0x822DAE38) and state entry (0x822DAEF0)

Each frame: when the request is not -1, the entry runs; then the sight test (0x822DC150); then the state handler (0
stand, 1-2 walk, 3 throw, 6 dying). Entry per request (timers pushed in order t0, t1, t2; animation; loop; play mode):

| request | timers | animation |
|---|---|---|
| 0 | 4 x (0.3 guard, 1.0 else), 2.0, 0.0 | 0, looped |
| 1 | 0.4, 4.0 | 1, looped |
| 2 | 0.4, 2.0 | 1, looped, played backwards (mode 2); faces the target |
| 3 | sub 0 | 2, once; faces the target |
| 4 | 4.0, 2.0, 0.0 | 0 (never requested: unreachable) |
| 5 | sub 0 | 2 (never requested: unreachable) |
| 6 | sub 3, frees the disc | keeps its animation |
| 7 | removes itself (vt+0x44) | |

## Sight (0x822DC150) and distance (0x822DBEF0)

seen = 0; skipped when the target point is about (0, 0) [inferred: no target]; the room (0x823C3150, stage cell high
byte) at the target point must equal the room at its own point; a stepped walk along the line asks the wall query
0x823C31D8 at each step (any hit: not seen); and the distance must be <= 256 (0x821D9A34). Distance = |target point -
its drawn position| (0x822400E0). Face (0x822DC058): flip 2 when the target is to its right, else 0.

## States

- **0 stand (0x822DB180):** t0 -= dt, t1 -= dt. When t0 < 0: t0 = 0.4; if not seen: t2 += 0.4, and (not the guard) when
  t2 > 4: flip toggled, request 1. Seen and guard: face, request 3. Seen: distance < 64 -> request 2; > 128 -> face,
  request 1; else request 3.
- **1 walk / 2 back away (0x822DB318):** t0 -= dt, t1 -= dt; t1 < 0 -> request 0. vx = (flip 0 ? -1 : 1) x 28 (x -1 in
  state 2: backwards); 0 when the walk animation's frame is 7, 8, 11, 12 or 13 (its step frames). Own check 0x822DC6A8
  (a wall at its side, or no floor 7-21 px under it) -> flip toggled, vx negated, t1 = 4. Else when t0 < 0: t0 = 0.4; seen
  and 64 < distance < 128 -> request 3.
- **3 throw (0x822DB568):** sub 0: at frame 21 of animation 2: sub 1, +0xF3C4 = 1 (vt+0x6C makes the disc next). Sub 1:
  waits while the disc object is valid and its +0x194 (back) is 0; then animation 3 once, sub 2, disc freed, **sound
  0xC5** at its position. Sub 2: when the animation ends: guard -> request 0; else RandInt(-10, 10) > 0 -> 0, else 2. Its
  vx is not touched in state 3 [the script stops it: inferred that it stands].
- **6 dying (0x822DB7F8):** breaks into parts (**sound 0x55**), then request 7 when they are done.

## The disc (vt+0x6C 0x822DAD70)

When +0xF3C4: cleared; a class 0x1EC object (pool 0x825FC4B0) set up by `sub_824AE210(obj, owner id, its drawn
position, facing left?, target handle +0x2C)`; its handle in +0xF3C0. Not one of `enemyai.SHOTS`.

## Proxy needs (attack own 1, its throw)

- Start: when its state +0xF3A4 is 0, 1 or 2 and its request +0xF3A8 is -1, write +0xF3A8 = 3 (its own entry then sets
  +0xF3AC = 0, plays animation 2 once and faces its target); not while dying (+0x1D2), not in 3, 6 or 7.
- It runs sub-states 0 -> 1 -> 2 of +0xF3AC; its vt+0x6C makes the disc from +0xF3C4; the catch plays animation 3 and sound
  0xC5; it ends when +0xF3A4 leaves 3 (its own pick writes the request 0 or 2). With "only my AI" the proxy should leave
  its own pick's request to the AI (or clear it) so the script's own roll decides.
- Code words to check: 0x822DB568 (throw), 0x822DAEF0 entry case 3 (0x822DB090), 0x822DAD70 (the disc), 0x822DB5E0 (its
  pick).

## New shots

None (its disc stays its own object through attack own).
