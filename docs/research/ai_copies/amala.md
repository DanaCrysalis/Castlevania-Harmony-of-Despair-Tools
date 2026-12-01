# The Amalaric Sniper (`amala`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the annotated dump `ann.py 822EE1F8 822F0F40`) lined up with the recompiled C
(`harmonyrecomp_recomp.51.cpp`, `sub_822EE1F8`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_amala.json` and `tools/hodlib/ai_placement/amala.json`. Units: px, frames (60 a
second), s; dt is the think's f1 (f28). P = the target point +0x60/+0x64 (the nearest player's, filled each frame), O =
its drawn position (`sub_822400E0`), home = +0x50/+0x54.

## Object and vtable

- Vtable 0x821E3A48: vt+0x4C 0x822ED0B0 placement, vt+0x68 0x822ED3F0 activation, vt+0x6C 0x822ED590 per-frame shots,
  vt+0x70 0x822EE1F8 think, vt+0x84 0x822F2438, vt+0x88 0x822F2490 death, vt+0xB0 0x82358150 box test (4 floats).
- Think state +0xF3A4 (jump table 0x821DF470, u16 offsets from 0x822EE298, states 0-12); sub-state +0xF7E4.
- Fields: +0xF7EC frame timer (+= dt x 60), +0xF7F8 frame counter (+= 1), +0xF7F0 still timer (s), +0xF7C8/+0xF7CC
  direction (a unit vector), +0xF808 speed (px a frame), +0xF7C0/+0xF7C4 goal point, +0xF7E8 alpha step,
  +0xF81C facing sign (+1 / -1 from the first sprite's flip, every frame), +0xF7FC flip byte, +0xF824 "appears at once",
  +0xF825 bullet fired, +0xF800 sound played, +0xF830 16 shot handles, +0xF668 + i x 20 the 16 shots' records
  (x, y, angle).
- Common helpers: `sub_82340028` vector a - b, `sub_824D3CB8` a + b, `sub_82454930` normalize, `sub_822FD040` scale,
  `sub_822F1868` distance, `sub_825C0958` RandFloat(a, b), `sub_825C08C8` RandInt(a, b), `sub_8225CEC0(sprite, anim,
  ...)` play, `sub_82240178` rotate picture (rad), `sub_822428D8` flip, `sub_823C3150` room at a point, `sub_823C31D8`
  collision cell at a point.

## Placement (vt+0x4C 0x822ED0B0)

Byte 0 of the placement word (the level editor's "Hidden", shift 0, 8 bits): 0 -> +0xF824 = 1; else +0xF824 = 0. Then
state 0. So Hidden = `field(0xF824, u8) == 0`. [seen]

## States

- **0 start:** makes its helper object (0x7C bytes, handle +0xF7D8), clears +0x11D, state 1.
- **1 wait:** target = the nearest player (+0x2C -> +0xF7E0); vt+0xB0(400, 400, 400, 400) true **or** +0xF824 set ->
  state 2, sub 0. So without Hidden it passes at once.
- **2 drop:** first frame (+0xF7EC <= 0): +0xF7A8 = O.x, +0xF7AC = O.y - 50; a point moving at (8 - 0.3 x frames) px a
  frame is fed to `sub_82271ED0` (moves it there); +0xF7F8 += 1 each time it reaches its old height (O.y + 5 test);
  shown (sprite vt+0x20(1)). At +0xF7F8 >= 2: **sound 0x59** (`sub_82250AD8(0x59, x, y)`), state 3. Colour flicker
  (vt+0x8C 0xFFFFFF00 every 4th frame, 0xFFFFFFFF every 2nd). [the exact path: inferred]
- **3 appear:** direction = unit(-1, 0); +0xF808 -= 0.03 a frame (2.0 again when its animation ends) and it glides
  along it [inferred]; on the first frame animation 3; alpha = frames x 0.02 + +0xF7E8 (+0xF7E8 += 0.03 a frame) up
  to 1; flicker while frames < 40. When frames > 50 and the animation has ended: animation 0, alpha 1, timers 0,
  +0xF7FF = 1, state **4 + (+0xF824 == 0)**: drift without Hidden, aim straight after the Hidden wait.
- **4 drift:** kx, ky = RandFloat(0, 0.03) each frame, signed toward home on each axis (0 when level); dir += k x dt x
  60, normalized; velocity +0x80 = dir x 25 (px/s). When |O - home|^2 > 22500 (150 px) or the room at O != +0xE4: dir
  turns back toward home (constants 0.5 and 60 blend it) [the blend: inferred]. Moving against its facing (+0x78 vs
  +0xF81C) at an animation's end: state 6. A player in vt+0xB0(400 x 4): +0xF824 = 0, velocity 0, +0x120 = 0, state 5.
- **5 aim:** the turn test as in 4 (player side vs +0xF81C, at an animation's end) -> 6. Goal = (P.x - 100 x facing,
  P.y - 80) (+0xF7C0/+0xF7C4); d = distance; speed = d < 100 ? d x 0.01 x 0.6 : 0.6 (+0xF808); when d > 1: O += dir x
  speed (the position is set, not the velocity), still timer +0xF7F0 = 0; else dir = 0, +0xF7F0 += dt. Then, each only
  overriding the one before (the last write wins): at an animation's end RandInt(0, 60) == 0 and vt+0xB0(300 x 4) ->
  state 9; at an animation's end RandInt(0, 15) == 0 and int(P.y) - int(O.y) < -96 -> state 7 (animation 1); when
  +0xF7F0 > RandFloat(0.5, 2.0) (rolled every frame) and the cell at O is clear (`sub_823C31D8` low byte 0) -> state 8
  (animation 2). Each start zeroes +0xF7EC, +0xF7F8, sub, dir.
- **6 turn:** sub 0: snapshot P (+0xF7B8), flip byte from the sprite, timers 0, sub 1. Sub 1 (frames from +0xF7EC):
  <= 9: rotate +-frames x 0.0873 rad (5 degrees); <= 20: flip (`sub_822428D8` 2 / 0) and rotate (frames x 5 - 93
  degrees, sign by side); goal / dir refreshed toward P + (+-100, -80) (box 300 decides the side); at 20 frames sub 2.
  Sub 2: flip byte, timers 0, state 4 + (+0xF824 == 0) (0x822EED28).
- **7 rise:** sub 0: sub 1, goal = P + (-100, -80) when the player is right of it (or level), else P + (100, -80);
  +0x84 cleared, speed 3.5, flip byte. Sub 1: the turn's rotation (<= 9, <= 20 frames); dir = unit(goal - O); from
  frame 30 to 60 O += dir x speed x 60 x dt; at 60 sub 2. Sub 2: speed x 0.9 a frame, moving on; +0xF7EC += dt x 61,
  when >= 1 and its animation has ended: animation 0, state 5.
- **8 shoot:** sub 0: animation 2 (set by state 5); after frame 30 **sound 90** once (+0xF800); vt+0x6C fires the
  bullet once its frame passes 52 (+0xF825); at the animation's end animation 1, sprite +0x4C = 1, sub 1. Sub 1: after
  1 s animation 0, +0xF825 = 0, state 5.
- **9 special:** sub 0: rotate over 5 frames (5 degrees a frame), then sub 1. Sub 1: `sub_82242718(1, 1)`, animation 5,
  rotate 0, its helper object (+0xF7D8) set going (+0x70 = 4, `sub_82233D28(0.5, 1, 0)`), sub 2. Subs 2-3 are vt+0x6C's
  (below). Sub 4: rotate 0; after 60 frames animation 0, state 5, sub 0.
- **11/12 death:** fades out (alpha from 255) and removes itself (vt+0x88 starts it).

## vt+0x6C 0x822ED590 (every frame)

- State 8, sub 0, +0xF825 clear, frame > 0x34: +0xF825 = 1; side = -1 / +1 by the sprite flip; spawn = O + (side x 30,
  ...) (0x821F8980); `HEAP_ALLOC(0x1A8)` + `sub_82497A20` (its bullet class). This is attack own 1.
- State 9: sub 1 (0x822EDF38): fills the 16 records around it and calls `sub_822F0FC0(obj, i)` for i = 0..15, each a
  0x1A8 shot (`sub_82497A20`) at the record's point, direction (-cos(a + c), sin(a + c)), handle in +0xF830 + 4i, shot
  +0x199 = 0. Sub 2 (0x822ED9D4): moves / turns the shots (25000, 65.536 factors), animation 3 on a part, sub 3. Sub 3
  (0x822ED628): fades them (255 down) and releases its helper; then the think's sub 4. [subs 2-3 in detail: not read]

## Proxy needs (its special attack, state 9)

To start it as `attack own 2` the proxy entry would be: state field +0xF3A4 = 9; sub +0xF7E4 = 0; its own picker
(state 5, the roll at 0x822EF9C8) also writes +0xF7EC = 0 (f31 0.0), +0xF7F8 = 0, +0xF7C8/+0xF7CC = 0 (the zero vector from
0x82931880). States it runs through: 9 subs 0 (think) -> 1 (think: animation 5; vt+0x6C: the 16 shots) -> 2, 3 (vt+0x6C)
-> 4 (think, 60 frames) -> state 5 sub 0 (the return: wait on state 9, done when +0xF3A4 == 5). Start only from state 5
at an animation's end (the original's condition: player within vt+0xB0(300 x 4)). Code words to check: the stores at
0x822EFA0C..0x822EFA24 and the sub tests at 0x822ED60C..0x822ED624.

## New shots

None (base-game copy): its bullet and the special's 16 shots are both the 0x1A8 class `sub_82497A20`, made by its own
code.
