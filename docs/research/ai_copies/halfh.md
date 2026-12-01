# The Dead Warrior (`halfh`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) with the recompiled C (`harmonyrecomp_recomp.63.cpp`). [seen] unless marked
[inferred]. Used by `tools/hodlib/ai_originals/basegame_halfh.json`. Units: px, px/s, s. No level-editor placement
settings (no FLAG_FIELDS entry). It has collision and gravity of its own; it hurts by touch (OWN_TOUCH).

## Object

- Think 0x82323778: state +0xF3A4 (0 start, 1 walk, 2 skid/turn, 3 leap, 5 dying, 6 gone); walking side +0xF58C
  (+-1), start position +0xF584, time since the turn +0xF5A0, leap allowed +0xF5BB.
- Drawn facing right with flip 0; it flips both sprites when it turns (ENEMY_AI.md 4.5).

## States

- **0 (0x823243F0):** +0xF58C from +0x120 (its placed facing), +0xF584 = its position, animation 1 looped.
- **1 walk (0x82323FB8..0x823243EC):** vx = +0xF58C x 240.0 (0x821F8D80). Turns (state 2) when 70.0 (0x821F8B30) past
  +0xF584 on its side, or the stage wall query `sub_823C2720` 50.0 (0x821F8B40) ahead finds a wall. Foot steps: sound
  0x62 at two frames of its walk (0x82324058 / 0x823240E4, frames 10-20). Leap: +0xF5BB set, +0xF5A0 < 0.05
  (0x821BFA40), `sub_825C08C8(0, 20) == 0` (RandInt: 1 in 20 a frame) and `sub_8224F0F8(200, -100, 100)` (a player
  ahead within 200, 100 up or down) -> state 3.
- **2 skid (0x82323C3C..0x82323F6C):** animation 2; speed 240 - 12 every frame (frame-counted) to 0; then animation 1,
  flips, side reversed; +48 every frame back to 240; +0xF5A0 = 0, +0xF5BB = 1, state 1. Dust (its vt+0xB4) at random
  frames.
- **3 leap (0x8232394C..0x82323B6C):** animation 0; 200.0 (0x821F8C40) along its side for 0.2 s; then vy = -300.0
  (0x821D82C0), **sound 0x61** (`sub_82599310`), +0xF5A0 = 0; animations 14 / 15 / 16 on its second sprite at 0.1 /
  0.2 s; on the ground with vy >= 0 back to state 1.
- **Every frame, end of the think (0x82324498):** when `sub_82240348(obj, 1, 0)` is true [inferred: in the air] vy +=
  5.0 (0x821F8A10) a frame (an extra fall acceleration of its own; vx unchanged). The old note "changes vx in the air"
  was wrong.
- **5 dying (0x82325678) / 6 gone:** 13 pieces over 2 s (0x82324570); sounds 0xA8 / 0xAB (0x82323918 / 0x8232393C).

## Its skid writes vy (2026-11-30)

State 2 (anim 2) sub-states 1 and 2 write the whole velocity every frame: `(vx, vy) = (+0xF58C, +0xF590) x +0xF598`
(sub 2: 0x82323C64..0x82323CFC; sub 1: 0x82323DA4..0x82323E40, `std .., 0x80(r31)`). +0xF590's only writer in its
code is 0.0 (0x82323B08, from 0x821030C4), so the skid sets vy = 0 on the ground or not; the think end then adds
5.0 while airborne. Sub 0 (0x82323F70) writes no velocity. The state is read once at the think's start
(+0xF3A4, 0x823237A4 / 0x823237B8). This is what cut an AI `jump 48` beside its own AI to 25-46 px (game item 161,
"its glide"): any jump whose air time overlaps a skid lost its rise. The base-game engine puts that vy back while the
AI's jump is in the air (hodai_exe.h Services::vy_keep, the proxy's kVyKeep).
