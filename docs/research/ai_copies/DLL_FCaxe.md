# R. Axe-Man (`DLL_FCaxe`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88080000) lined up with `generated/dll_fcaxe`. Offsets are the DLL
mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCaxe.json`.

## Fields

- +17600 state, +17604 sub-state, +17608 step timer, +17612 facing (+-1, part+48 flip 2 right / 0 left),
  +17616 step side (+-1, the probes' side), +17620 entered, +17621 removed, +17623 damaged (0x880920C8),
  +17624 died (0x880920D8), +17628 next step side (0 none, 1 right, 2 left), +17632 throw timer, +17636 lost timer.
- Probes (ENEMY_AI.md 2 §1.6): think tail sets +616 = 1, point (+568, +572) = (side * 4, 15); results +600 floor,
  +608 / +612 wall left / right.

## Think 0x88091A10

- +17624: state 2. +17623: state 1 (unless already 1) and the lost timer +17636 = 0 (every hit).
- State 0 idle: vx = 0; wakes (state 1) when +545 == +544 (same room) and |dx| < 256 and |dy| < 256.

## State 1 0x88091B80

- Interval = 5.0, or 2.5 when vt+64 (s16, Hard).
- Entry: vx = 0, sub 0, step timer = RandFloat(0, 0.2), throw timer = RandFloat(0, interval), lost = 0.
- Every frame: step timer += dt.
- Sub 0: vx = 0; after 0.2 s: unless +17628 is set, d = px - x: d > 96 -> 1 (right), d <= -96 -> 2 (left),
  d < 0 -> 1 (away), else 2. 1: side +1, sub 1; 2: side -1, sub 2. +17628 = 0, timer 0.
- Sub 1 / 2: vx = +40 / -40; blocked = wall on the side's probe (+612 / +608) or no floor ahead (+600 == 0): then
  +17628 = the other side and vx = 0. After 0.2 s: sub 0, timer 0.
- Then facing = (px - x < 0) ? -1 : +1 (flip set), every frame, whatever the step's side.
- Lost: same room and |dx| < 256 and |dy| < 256 -> lost = 0; else lost += dt, > 5 -> vx = 0, state 0.
- Throw timer += dt; > interval: timer 0; RandInt(0, 100) < 50 -> h = 23 else 5; ShotReq at (x, y - h), velocity 0,
  type 0 id 61 (the axe), flip = facing < 0, pushed with 0x88093C60.

## State 2 0x88092018 (dying)

v = 0, part+41 = 0, part+173 = 1, probes off (+616/+618/+619 = 0), vt+652; removed (+17621) when part+172.

Constants (0x88081CC4..): 1, 40, 0.2, 96 (CD4), 5 (CE0), 2.5 (CE4), 4 (CF8), 15 (CFC), 256 (D00), 0 (D10), -1 (D18),
23 (D1C), -40 (D20), -96 (D24). No placement setting read.
