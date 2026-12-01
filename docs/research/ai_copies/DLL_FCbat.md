# R. Vampire Bat (`DLL_FCbat`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88300000) lined up with `generated/dll_fcbat`. Offsets are the DLL
mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCbat.json` and
`tools/hodlib/ai_placement/DLL_FCbat.json`.

## Fields

- +17600 state, +17604 previous, +17608 timer, +17612 side (+-1; part+48 flip 2 right / 0 left), +17616 entered,
  +17617 done, +17618 hit (0x88312268), +17619 died (0x88312278), +17620 bob phase, +17624 swoop time T,
  +17628 / +17632 swoop acceleration (x, y), +17636 flicker bit, +17640 variant (constructor 0x883113F0: 0).
- Part 0 = +696: +64/+68 drawn offset (x, y), +41 visible, +16 animation speed [inferred], +0 animation [inferred].

## Placement s4 0x88311588

`if (flags & 1) +17640 = 1`. The level editor's "Flight": 0 sine bob, 1 straight dive. (Activation 0x883115A0 also
sets +546 = variant.)

## Think 0x883117E8

+17617: nothing. +17619: state 4 (dying). +17618 in state 0: state 1. Then states 0-4; the part offset is copied
to part+196 after every think.

## States

- **0 hang 0x883118E8:** entry v = 0, vt+164(+545) (home room = own room). Wake (state 1): +545 == +544 and
  -27 < (py - y) < 96 and |px - x| < 160.
- **1 swoop 0x883119C8:** speed S = 90, K = 0.7; Hard (vt+64): 120, 0.4. Entry: timer 0, side = (px - x < 0) ? -1 : 1,
  d = clamp(py - y, 8, 96), T = 0.3 + clamp((d - 8) * (1/88), 0, 1) * K, vx = 0, vy = 2d/T, ax = side * S / T,
  ay = -vy / T; part: animation speed 0 (+16 = 0.0), anim fields +0 = 1, +43 = 1, +40 = 0, +28 = 1, +84 = 0.
  Each frame t += dt; t < T: v += a * dt (variant 0 also offset y = sin(pi/2 * t/T) * 16); else vx = side * S,
  vy = 0 (variant 0 offset (0, 16)), state 2.
- **2 fly 0x88311DD8:** S as above. Entry vx = side * S, vy = 0, part+16 = 1.0. Variant 0: period P = 1.0 (0.5 Hard),
  phase += dt wrapped by P, offset y = sin(2 pi phase / P + pi/2) * 16. +545 != +543 -> state 3.
- **3 vanish 0x88311FA0:** entry vx = side * S, vy = 0, timer 0, vt+544(0x40000008) [meaning unknown]. Variant 0 keeps
  bobbing. For 0.3 s part+41 = !part+41 each frame; then part+41 = 0, done +17617 = 1, vt+668(1), v = 0.
- **4 dying 0x883121C0:** v = 0, part+41 = 0, part+173 = 1, vt+652; done when part+172.

Constants 0x88301CE8.. : 90, 120, 8 (CF0), 0.7 (CF8), 0.4 (CFC), 0.3 (D04), 16 (D08), 1 (D0C), 0.5 (D10), 160 (D14),
96 (D18), 0 (D20), -1 (D24), -27 (D28), 2 (D2C), 1/88 (D30); 2 pi (0x88331130), pi/2 (0x88331134).
