# The White Dragon (`wdrag`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x82367F00 0x8236BE80`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_wdrag.json`. No placement settings read (no FLAG_FIELDS entry).

## Object

- Think 0x82368B60, state +0xF3A4 (0-1 set-up, 2 watch, 3 breath, 4 swing, 5 defeated, `sub_8236A858`); sub-state
  +0xF3A8; defeated byte +0xFCEC; roll timer +0xFA70; attack chance; last attack +0xFA68 (-1 none), its repeat count
  +0xFA6C; the choice +0xFA64.
- Its room byte +0xF3B0: set in 0x823684B0 (set-up) from the room id (`sub_823C3150`, as imp.md) at one of its
  joints' points (x from its joint table, y +0xFA50), i.e. the room it stands in.

## States

- **2 watch:** `sub_82369548` (sway) and `sub_8236AD18` (neck); `sub_8236BCB8`: room id at its target's point ==
  +0xF3B0. In the room: +0xFA70 += dt; at >= 2.0 (0x821D8F38) `sub_8236BD68` (chance +30 up to 100, weights 50/50 at
  0x821D8168, the repeat penalty) -> -1 nothing, 0 state 3, 1 state 4 (+0xF3A8 = 0); the same pick as last:
  count + 1, else count = 1; +0xFA70 = 0. Out of the room: +0xFA68 = -1, +0xFA70 = 0.
- **3 breath 0x823697A8:** 1 s aim, breath on (its vt+0x6C 0x823689C8 makes the breath, `sub_8249A4C8`, 130 and
  0.436 passed), 1.5 s, breath off; returns true when done -> state 2 with +0xFA70 = -1 (0x821030C8).
- **4 swing 0x82369D90 (then 0x8236AD18):** its neck swung in phases; done -> state 2, +0xFA70 = -1.
- **5 defeated:** explosions and sounds (`SE_EN_W_DRAGON_OUT2` 0x72, `SE_EN_W_DRAGON_TAME` 0x73 nearby), its own.

## Proxy needs

- **attack own 1** = its breath: state field +0xF3A4; start by writing state 3 and sub-state +0xF3A8 = 0 (as its
  watch does); runs 0x823697A8 until it returns true; returns when the state is 2 again. Allowed only in state 2.
  Waits (about 2.5 s).
- **attack own 2** = its swing: the same with state 4 (0x82369D90).
- Code words to check: 0x82368D28 `li r11, 4`, 0x82368D30 `li r11, 3`, 0x82368C08 `li r9, 2`.
