# Yorick (`succ`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x82355E00 0x82359600`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_succ.json`. No placement settings read (no FLAG_FIELDS entry).

## Object

- Think 0x82356AE0, state +0xF3A4 (0 start, 1 walk, 2 reset, 3 kick, 4 attack, 6 back off), sub-state +0xF414; walk
  speed +0xF418 = 35; turn timer +0xF428 (1 s); attack cooldown +0xF440 (0.5 s); frame counter +0xF430 (kick).
- No Hard (`+0xFC4`) test in its code.

## Target box vt+0xB0 0x82358150

A player within 200 px across and 100 px up or down, and the room id (`sub_823C3150`, as imp.md) at the player's
point equal to the one at its own point.

## States

- **1 walk (0x82357628):** 35 px/s ahead; `sub_82359460` (its cell test 10 px ahead) on the ground: hop vy -200;
  every 1 s turns toward the player when walking away; every 0.5 s on the ground with the box: RANDI(0, 3) != 0 and
  then RANDI(0, 5) != 0 -> state 4, RANDI(0, 5) == 0 -> state 3.
- **4 attack (0x823570A0):** stops, faces, animation 1 once; at its end animation 0, state 1.
- **3 kick (0x82357294):** stops, faces, animation 1; when its frame counter +0xF430 reaches 5: sound 0xAA (170,
  `SE_EN_SOCCERBOY_KICK`) via `sub_82250AD8`, an effect, its skull `sub_82358960` in front of it; when the animation
  ends: animation 0, state 1.
- **6 back off (0x82356C20):** animation 2, set by its vt+0x6C 0x82355E58 on a condition about the skull object it
  tracks (its own kick sound 0xAA there too).
- **dying:** five falling pieces (sound 0xA8, 168, `SE_EN_SKEL_SMALL_OUT`, 0x82358428), its own code.

## Proxy needs

- **attack own 1** = its kick: state field +0xF3A4; start by writing state 3, sub-state +0xF414 = 0, +0xF430 = 0,
  velocity 0, animation 1 (sprite `sub_8225CEC0(spr, 1, 0, 1, ...)`) as its own walk does; runs state 3; returns
  when the state is back to 1. Allowed only in state 1, on the ground. Waits (about the length of animation 1).
- Code words to check: 0x823572CC `cmpwi cr6, r11, 5` (the kick frame), 0x823573F4 `bl 0x82358960`.
