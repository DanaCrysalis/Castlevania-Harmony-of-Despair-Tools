# Buer (`buer`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad `ann.py` for float constants). [seen] unless marked [inferred].
Used by `tools/hodlib/ai_originals/basegame_buer.json`. Units: px, px/s, s; dt is the think's f1 (f28 in the think).
No placement settings (no FLAG_FIELDS entry; its vt+0x4C was not needed).

## Fields

- +0xF3A4 state (0..5), +0xF3AC its sprite list (sprite 0 the wheel, sprite 1 the flaming picture, sprite 2),
  +0xF3B8 start delay, +0xF3BC side (+-1.0), +0xF3C0 wheel angle (rad), +0xF3C4 byte "started" (set when the delay
  ends; gates the wall bounce), +0xF3C8 charge timer, +0xF3CC speed (px/s), +0xF3D0 ramp time t, +0xF3D4 spin rate
  (rad/s), +0xF3D8 particle timer, +0xF3EC byte (landing flag for the slope code) and a 5-entry list after it (stride
  0x18, shifted on a bounce) [what it holds: inferred, a trail].

## Activation `sub_822C97D8`

- Delay +0xF3B8 = `sub_825C0958(1.0, 4.0)` (random float 1..4). +0xF3BC = -1.0 when its facing is left (its first
  vector test < 0), else the constructor's +1 [inferred]. +0xF3CC = 30.0, +0xF3D4 = 2.0. Sprite 1 (flames) hidden,
  colours 0xFFFFFFFF.

## Think `sub_822C9C58`

- **Wall bounce** (0x822C9CD4): with +0xF3C4 set, not dying (+0x1D2 clear) and the wall-hit byte +0x115 set (and none
  of its sprites busy, vt+0x28): side *= -1, vx mirrored; in states 2/3 sprite 1 flipped (vt+0x70, 2 when side > 0, else
  0); the 5-entry list shifted; ten particles `sub_822CBA88` at an offset of side * -22.0 (f31 = [0x821DAF38]); sound by
  name `SE_HIT_NN` (`sub_825993B0(name, pos, 0)`).
- **Detection** (0x822C9F60, states 0 and 1): the nearest player within **128 px** (vector length, [0x821C0708]) and on
  the side of its vx (dx > 0 with vx > 0, or dx < 0 with vx < 0; so never in state 0, where vx is 0): state 2, sprite 1
  shown and flipped to its side, t = 0, sound `SE_EN_BUEL_KOROGARU`.
- **Slopes** (0x822CA23C..0x822CA924): on landing (+0xF3EC, on ground +0x124) on a slope cell (`sub_823C31D8` bits 0xC0
  with bit 0x04) heading uphill: side *= -1; in states 1 and 3 on the ground its velocity is laid along the slope's
  direction (`sub_82454930`, the 821F8B50 / 821F8EB0 / 821F8C10 vectors). [details inferred]
- **State 0** (0x822CAFA0): delay -= dt; < 0: state 1, +0xF3C4 = 1, speed = 30, vx = side * 30.
- **State 1** (0x822CAF08): angle += side * dt * -2.0 (2 rad/s); applied to sprite 0 (vt+0x64) when +0x116 and on the
  ground (`sub_82242798` false, +0x119 clear).
- **State 2** (0x822CACE0): t += dt; speed += t^2 * 90 and spin += t^2 * 4 **each frame** (not times dt); speed > 120:
  speed 120, spin 6, state 3, t 0. vx = side * speed; angle -= side * spin * dt; particle timer > 0.1 -> a particle.
- **State 3** (0x822CAB74): angle += side * dt * -6; timer +0xF3C8 += dt > 3.0: timer 0, state 4, sprite 1 hidden;
  particle every 0.25 s.
- **State 4** (0x822CA96C): t += dt; speed -= t^2 * 90 * 0.05; spin -= t^2 * 4 * 0.05; speed < 30: state 1, speed
  30, spin 2, t 0. vx = side * speed; particle every 0.05 s. (From 120: 60 frames, 1 s.)
- **State 5**: `sub_822CB5F8` (death).
- After the switch: sprites 1 and 2 placed on it (vt+0x40).

## Particle `sub_822CBA88(obj, pos, vel)`

A 0xA8-byte object (`sub_82236468`, registered by `sub_822328E8`) with gravity 500, life numbers 0.1 / 0.05, animation
**5 or 2** (`RandInt(0, 10)` < 5 -> 5). Taken in the script as the game's effect 5 / 2 (data/opd/common/p_com00.opd)
[inferred: the same particle set as the Axe Knight's dust]; its own velocity is not reproduced.

## Sounds

By name through `sub_825993B0` (a bank lookup at run time, no fixed id): `SE_EN_BUEL_KOROGARU` (0x821E2E48) when it
sees a player, `SE_HIT_NN` (0x821E2E3C) on a wall bounce.
