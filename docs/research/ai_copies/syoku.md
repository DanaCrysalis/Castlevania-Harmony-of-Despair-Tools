# The Man-eating Plant (`syoku`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x8235A600 0x8235DB00`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_syoku.json`. No placement settings read (no FLAG_FIELDS entry).

## Object

- Think 0x8235AB50 calls the state function at +0xF3E4 (previous one at +0xF3E8), flags byte +0xF3EC (bit 0: just
  entered, bit 1: fired this cycle); state timer +0xF3A4; cycle timer +0xF3B4 (wraps at 1.29 s, 0x821D8700); cycle
  count +0xF3F4; its side +0xF3B8; hit flag +0xF3C8 (vt+0x84 0x8235ABC8).
- Shot requests read by vt+0x6C 0x8235A6A0: +0xF3F5 (its seed: enemyai.ATTACK_OWN["syoku"][0]) and +0xF3F6 (its
  second attack's object, 0x178 bytes).

## States

- **wait 0x8235C380:** animation 1 looped; sighting 0x8235D988 / 0x8235D820: on its front side, |dx| < 200,
  -100 < dy < 50, and the room id (`sub_823C3150`) at the player's point equal to its own; or the hit flag ->
  attack 1.
- **attack 1 0x8235C4E0:** entry animation 0 looped; each 1.29 s cycle: past 0.52 s (0x821D87A4) and not yet fired:
  +0xF3F5 = 1; after the 3rd cycle (+0xF3F4 >= 3) -> attack 2.
- **attack 2 0x8235C698:** entry animation 2 looped, sound 0x66 (102 `SE_EN_SHOKUJINBANA_HIRAKU`) via
  `sub_82250AD8`, +0xF3A4 = 0, +0xF3F4 = 0. Each cycle (while +0xF3F4 < 2): past 1.0 s and not yet fired: +0xF3F6 = 1.
  At +0xF3A4 >= 3.0 (0x821BE748): -> attack 1.
- **dying 0x8235CA58:** sound 0x6B (107 `SE_EN_SHOKUJINBANA_OUT`), its own code.

## Proxy needs

- **attack own 2** (new; attack own 1 stays its seed) = its second attack's object: beside its own AI, write byte
  +0xF3F6 = 1 (its vt+0x6C makes the object that frame and clears it), like attack own 1's +0xF3F5. No state change,
  no wait. Code words to check: 0x8235C810 `ori r9, r9, 0xf3f6`, and the +0xF3F6 test in 0x8235A6A0.
