# The Cave Troll (`cyupa`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad `ann.py 822FD000 82300A00`), the leap's vector code in
`harmonyrecomp_recomp.2.cpp` (around `ctx.lr = 0x822FF0E8`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_cyupa.json`. Units: px, px/s, s. It has no placement settings.

## Object and vtable

- Vtable 0x821E3CA8: vt+0x68 0x822FD578 activation, vt+0x6C 0x822FDA28 hit objects, vt+0x70 0x822FE178 think, vt+0x84
  0x82300138 hit (state 1 -> 2), vt+0x88 0x82300158 death (ends its hit object, state 9).
- State +0xF3A4 (jump table 0x821DF038, states 0-10); step +0xF3C8; timers +0xF3DC (s) and +0xF3D8 (frames); side
  +0xF3E0 = 1 when its first sprite's flip is not 0, else -1 (every frame); target point +0xF3A8/+0xF3AC (from
  +0x60/+0x64); hit object handle +0xF418; spin +0xF400 (now), +0xF404 (a frame), +0xF408 (goal), done +0xF412; flags
  +0xF413/+0xF414 (flail), +0xF41C (close attack). Two sprite lists: the first (+0x108) and the second (+0xF8, most
  animations). +0x80/+0x84 = vx/vy (px/s); +0xE8 its gravity scale.
- Sound call `sub_82250AD8(id, x, y)`: 0x5C landing, 0x60 flail, 0x5E death.

## States

- **0:** +0xE8 = 0.7 (its gravity), state 1.
- **1 wait:** rotations reset; box `sub_8224EEB8(-300, -150, 300, 150)` around the target -> faces it (0x82242A88),
  state 2. A hit (vt+0x84) also gives state 2.
- **2 hop:** step 0: vx = side x 60, vy = -150, second-list animation 5; step 1 after 2 frames: animation 1; step 2 when
  vy > -36: animation 2; step 3 when vy > 36: animation 3; on ground (0x822403E0) step 4 with vy = 0; then (on ground,
  vy >= 0) **sound 0x5C**, state 3.
- **3 decide:** step 0: vx = 0, second list shown, first hidden, animation 4. Step 1 after 0.1 s: animation 0; d = |target x
  - its x|: d < 100: d < 30 -> 7; d < 70 -> 6; else with its sweep (0x823004C0, 60 px) clear on both sides -> 5, else it
  waits (asks again next frame). d >= 100: the target behind it (side > 0 and dx < 0, or side < 0 and dx > 0) -> 4; else
  with its sweep clear on its facing side -> 2, else waits.
- **4 turn:** step 0: vx = 0, second list hidden, first-list animation 2 shown. Step 1: when that animation has ended and
  0.2 s passed: both lists' flips toggled, second list shown; d < 100: d < 70 -> 6 else 5; else 2 (no sweep).
- **5 leap (0x822FEC8C):** step 0: spin cleared, faces the target, vx = 0, first-list animation 5. Step 1: when it ends and
  0.2 s passed: vy = -300 (straight up: vx stays 0), second-list animation 18; +0xF3F8 = 300 / (gravity x k x 0.5) (its
  time to the top). Step 2: on ground -> animation 3, step 5; after 0.5 s: goal angle toward the target (0x82300008) +- 2
  pi, +0xF404 = goal / 24 (/ 18 on Hard: `sub_82223348()+0xFC4`), animation 19, step 3. Step 3: spins +0xF404 a frame,
  v = 0 and its gravity off (+0x120 = 0); when the spin reaches its goal (+0xF412) vt+0x6C makes a hit object (class
  0x330, 9 px out along its angle, +0x1D8 = 1.5) and step 4. Step 4 (vt+0x6C): the object kept at its head; after 48
  frames vx = side x -60, vy = -60, step 5. Step 5: unspins, animation 3; on landing **sound 0x5C**, state 3.
- **6 close attack (0x822FF3B4):** step 0: faces, vx = 0, second-list animation 3, step 1. vt+0x6C: after 0.5 s (0.3 s on
  Hard) +0xF41C = 1 and a hit object (class 0x330) 10 px ahead (side x 10); the think: step 2, animation 11; vt+0x6C keeps
  the object there and after 1 s: step 0, state 3.
- **7 flail (0x822FF594):** step 0: faces, vx = 0, first-list animation 3, step 1. Step 1 (frames): after its animation
  and 12 frames: +0xF413 = 1, second-list animation 15 (and 1 in 16 a frame its second part shown); at 120 frames:
  first-list animation 4, step 2. Step 2: **sound 0x60** every 15 frames, dust (0x823005E8: an 0xA8 object at a random
  0-4 offset) every 0.1 s; after 120 frames: state 3.
- **9 dying:** **sound 0x5E**, faces, vx = side x -100, vy = -200, second-list animation 19; then for 60 frames alpha 255
  -> 0, rotation +-10 x t, dust every 2 frames; state 10 removes it.

## Proxy needs (attack own 1 / 2 / 3)

Start each only in state 3 (decide) or 2 (hop) and never in 5-10; write the step +0xF3C8 = 0, +0xF3DC = 0, then the state:

- **1 close attack:** state 6. Runs steps 0-2 (its vt+0x6C makes and ends the hit object, handle +0xF418, flag
  +0xF41C); ends when its own code writes state 3. Check 0x822FF3B4, 0x822FDA90.
- **2 leap:** state 5. Its step 0 clears +0xF400/+0xF404/+0xF408/+0xF412 itself; runs steps 0-5 (step 4 is
  vt+0x6C's); ends at its landing (state 3, 0x822FEE0C). Check 0x822FEC8C, 0x822FDD2C.
- **3 flail:** state 7. Runs steps 0-2 with +0xF413/+0xF414; ends at 0x822FF6BC (state 3, +0xF3E8 = 0). Check 0x822FF594.

The death handler already ends a live hit object (vt+0x88 writes its +0x32C = 3).

## New shots

None (its hit objects stay its own through attack own).
