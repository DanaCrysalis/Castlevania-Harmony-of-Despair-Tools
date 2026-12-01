# The Witch (`majo`), her own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_majo.json`. Units: px, px/s, s. No level-editor placement settings (no FLAG_FIELDS
entry). No collision of her own; turning: flips (ENEMY_AI.md 4.5).

## Object

- Think 0x822E7FD0 -> state switch 0x822E8900 on +0xF3A4 (0 float, 1 fly, 2 floor spell, 3 fly and cast, 4/5 death),
  entries 0x822E8028 (pending state +0xF3A8); decision timer +0xF3D8; hit flag +0xF3EC (vt+0x84 0x822E9878).
- vt+0x6C 0x822E7EB0: request byte +0xF3F8 -> her floor spell object (0x284 bytes, `sub_825061F0`, at the point
  +0xF3F0); request byte +0xF3F9 -> her spell (class 0x1BC, `sub_82507830(.., 8)`: a shot of the game's own, type 8
  id 20 per the earlier notes).

## States

- **0 float (entry 0x822E8824):** animation 0 looped, speed 0, timer 1.0 (5.49779 is its trail phase). At 0 the
  decision 0x822E8D90: hit flag set -> cleared; RandInt(-10, 10) > 0 (9 in 20) -> state 2, else timer 0.5. Else a
  living player within 320 px (0x822E98E8) -> RandInt(-10, 10) > 0 ? state 3 : state 1; voice "VX_MAJO_TAME" by name
  (0x822E8D88) [inferred: when she picks the cast].
- **1 / 3 fly (entry 0x822E8550..0x822E8800; flight 0x822E8E78):** side f29 = +-1 by which side of her the player is;
  spot x = player x + side x (RandFloat(-24, 12) + 48) (24..60 past them), spot y = player y - (RandFloat(-12, 24) +
  24) (12..48 above; vaddfp128 for x, vsubfp128 for y); course = unit(spot - her) (`sub_82454930`), fixed. Spot behind
  her: animation 2 (turn, flip 0x822E87D8), then 0; else animation 3. Speed 80, +80/s up to 120; within 24 of the spot
  -120/s on the same course to 0; then state 0, or in state 3 animation 1, 1.4 s, the spell request at its frame 19,
  back to 0 at the animation's end.
- **2 floor spell (0x822E8C18):** a floor search up to 200 px under her; found: a sound, the floor-spell request
  (+0xF3F8) with that point, 2 s; not found: state 0.
- **4 / 5 death (entry 0x822E8114..0x822E82EC):** a burst (RandFloat 0.1..1.2 etc., 0x90-byte effect objects), sound
  0x7C (0x822E8240), voice "VX_MAJO_OUT".
- The trail: an effect object every 0.1 s while she flies (0x822E8900).

## Proxy needs

- **attack own 1, her spell:** state +0xF3A4 (u32): set the pending state +0xF3A8 = 3 for her entry (0x822E8028) to pick
  her spot and fly, or, to cast where she is, the cast's sub-part directly [the cast sub-part's field: not decoded].
  It runs state 3 (fly, animation 1, the spell request +0xF3F9 at frame 19) and her own code returns to state 0. Allowed
  only from state 0.
- **attack own 2, her floor spell:** pending state +0xF3A8 = 2 (it searches the floor itself and returns to state 0
  after 2 s, or at once without a floor). Allowed only from state 0.
- Code words to check: 0x822E8028 entry switch, 0x822E7ED4 (`lbz` +0xF3F8), 0x822E7F38 (`lbz` +0xF3F9).

## Sounds

`sub_82599310(0x7C, pos, 0)` in her death and in a second entry (0x822E84E8 [inferred: the floor spell]); 0xAF at
0x822E9630 (outside the think, not placed); voices by name (`sub_825993B0`): VX_MAJO_TAME, VX_MAJO_OUT.
