# R. Raven (`DLL_FCcrow`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88480000) lined up with `generated/dll_fccrow`. Offsets are the DLL
mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCcrow.json`.

## Fields

+17600 state, +17604 previous, +17608 timer, +17612 side (+-1; part+48 flip 2 right / 0 left), +17616 entered,
+17617 removed, +17618 hit (0x884920C8), +17619 died (0x884920D8), +17624/+17628 acceleration (x, y), +17632 dash time,
+17636 target handle (locked; reset to +17596 when its player is gone, `sub_88493AE0`; position `sub_88493B58`).

## Think 0x884917C0

+17619: state 4. +17618 in state 0: state 1 (previous 0). States 0 (inline), 1-3, 4 dying (v = 0, part+41 = 0,
part+173 = 1, vt+652, removed when part+172).

## States

- **0 perch:** entry v = 0. Test 0x88491EE8: the target's room (0x88493A48) == +545, |dx| < 128, |dy| < 80 ->
  target = +17596, state 1.
- **1 watch 0x88491988:** W = 1.5, 0.8 when vt+64 (Hard). Entry: timer = W when previous is 0, else 0; v = 0;
  animation 1. Faces the target every frame (0x88491E28: dx < 0 -> -1). Timer += dt; >= W: close test 0x88492000
  (+545 == +544, |dx| < 80, |dy| < 48) and RandInt(0, 100) < 70 -> state 3, else state 2.
- **2 glide 0x88491AD8:** T = 1.5 (0.8 Hard). Entry: timer 0, faces; goal = target + (-side * RandFloat(16, 48),
  RandFloat(-16, 32)); d = goal - position, each axis clamped to +-64; vx = 0, ax = 2 dx / T^2, vy = 2 dy / T,
  ay = -vy / T. t < T: v += a * dt; then v = 0, state 1.
- **3 dash 0x88491CE8:** A = 120 (160 Hard). Entry: timer 0, faces, v = 0, ax = side * A, ay = 0,
  time = sqrt(2 * RandFloat(96, 144) / A). t < time: v += a * dt; then v = 0, state 1.

Constants 0x88481CD4..: 1, 1.5 (CE4), 0.8 (CE8), 16 (CEC), -16 (CF4), 32 (CF8), 64 (CFC), 120 (D04), 160 (D08),
96 (D0C), 144 (D10), 128 (D14), 80 (D1C), 48 (D20), 0 (D30), -1 (D38), 2 (D3C). No placement setting read.
