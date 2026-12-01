# The Une (`sf_une`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_sf_une.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4FE0: vt+0x68 0x82354B68 activation (its box from its bud sprite), vt+0x84 0x82354C10 sets +0xF3B4
  (sprout flag), vt+0x88 0x823554D8 death.
- Think 0x82354E58, state +0xF3A4 (0-5). Sprites: list +0xF8 (the bud), list +0x108 (the plant).

## Wake test 0x82354C28
- d = (obj+0x60 point, the target's) - (its drawn point, `sub_822400E0`); |d.x| < +0xF3A8 (128) and |d.y| < +0xF3AC
  (64), ints.
- Then 1 when `sub_823C3150` (the room) at the target's point == the room at its own drawn point; else 1 when the line
  test `sub_823C37D0(..., mask 3)` is clear. So: same room, or in plain sight.

## States
- 0: the test or +0xF3B4 -> state 1, **sound 153** (0x99) at its position.
- 1: bud sprite hidden (vt+0x20 0), plant shown (vt+0x20 1), plant animation 0 (`sub_8225CEC0`), touch +0x1C8 = 1,
  state 2.
- 2: when the plant sprite's +0x4A reads 0: animation 1 (loop), state 3. 3: nothing.
- 4 (dying): alpha 255 - timer x k x 255 on both sprites while timer < 0.5; then state 5 removes it. Death sound 56.

## Proxy needs / New shots
None (touch only).
