# The Bat (`armc02`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) lined up with the recompiled C (`harmonyrecomp_recomp.60.cpp`, `sub_822C85C0`).
[seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_armc02.json`. Units: px, px/s, s; dt is
the think's f1. No placement settings are read (no FLAG_FIELDS entry, no ai_placement file).

## Object

- Think `sub_822C85C0`, state +0xF3A4 (0 -> 1; 1 hang; 2 takeoff; 3 fly; 4 death; 5 removed).
- Every frame first: +0xF3AC/+0xF3B0 = +0x60/+0x64 (its target's point).
- Fields: +0xF3A8 wave phase (radians), +0xF3B4 climb rate, +0xF3B8 flap count, +0xF3C8 fade timer, +0xF3CC speed now,
  +0xF3D0 its speed, +0xF3D4 side (+-1), +0xF3D8 wave size, +0xF3DC wave rate.
- Hard = `sub_82223348()+0xFC4` (the script's `hard_mode`).
- No collision of its own; hit box off while its alpha is below 127.5 (ENEMY_AI.md 4.5).

## States

- **0:** state 1. (Its activation `sub_822C7FE0` lifts it to the ceiling above its spot and flips its sprites.)
- **1 hang (0x822C8D38):** +0xF3D0 = RandInt(600, 1200) x 0.1 (Hard RandInt(1200, 1800) x 0.1), rolled every frame.
  Box `sub_8224EEB8(obj, target, f1, 0, f3, 160, r9 = 1)`: facing right (+0x78 > 0) f1 = -32, f3 = 200; left f1 = -200,
  f3 = 32; dy 0..160; r9 = 1 the same room. Inside: animation 1 (loop), state 2; else animation 0 (loop).
- **2 takeoff (0x822C8B94):** +0xF3B8 += 1 at each cycle end (sprite +0x4A == 0). At 2: animation 2 (loop), state 3,
  side = 1, -1 when its x > the target's x; count 0. Every frame of state 2: +0xF3B4 = 0.5 (Hard 1.0), +0xF3D8 = 1.0
  (Hard 2.0) + RandInt(-30, 30) x 0.01, +0xF3DC = 0.05 (Hard 0.1).
- **3 fly (0x822C8700):** P = its drawn position (`sub_822400E0`), H = +0xF3B0.
  - climb c = +F3B4 when H >= P.y + 50; -F3B4 when P.y - 50 >= H; else 0.
  - pos.y (+0x5C) = P.y + c x dt x 60 + F3D8 x sin(F3A8) x dt x 60 (set directly; pos.x from P.x).
  - F3CC = min(F3D0, F3CC + F3D0 x 10 x dt); F3A8 += F3DC x dt x 60; velocity +0x80 = (F3D4 x F3CC, 0).
  - Room: `sub_823C3150(stage, x, y)` at its position vs at its spawn (+0x50/+0x54). Different: alpha =
    255 - F3C8 x 240; > 0 sets it, else alpha 0 and state 5; F3C8 += dt (only while outside).
  - Cycle end (+0x4A == 0): **sound 0x9E** at its position. Then `sub_82242960` (faces by its velocity).
- **4 death (0x822C866C):** **sound 0x9F**, +0x120 = 0, velocity reset, state 5.
- **5 (0x822C8628):** +0x15 = 0, vt+0x44(0), +0x1D2 = 1 (removed).

## Script mapping

`velocity side x cur / 60, c + wave` reproduces the step (px a frame x 60 x dt). `opacity` follows the fade; at 0 the
copy hides and turns harmless (it can't remove itself).
