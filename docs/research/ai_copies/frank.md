# The Creature (`frank`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_frank.json`. Its states (functions kept in +0xF3F8, think 0x82316600, decision
0x82316E80) were decoded before (the file's sources); this pass added its wake sight test and its sounds. Its step is
its own (`sub_82316CC8`, no 8 px cap: ENEMY_AI.md).

## Wake

0x823178C8 idle + 0x82316E80: a player within 256 px and its line check clear: the script's
`distance(player) < 256 and sees_player` [the line check being the game's cell line test: inferred from the earlier
notes' "line-of-sight check"].

## Sounds (`sub_82599310(id, &pos, 0)`)

- **138** (0x8A) in the grab 0x823180E8, once, when its timer +0xF3E8 reaches the grab window's start (0x823181AC).
- **136** (0x88) in the front attack 0x82318BE8, once, with animation 7 (0x82318CC4 .. 0x82318D10).
- **128** (0x80) at the leap's take-off, 0.4 s into 0x823196F8 (with the 240 px/s and 1.4 s numbers).
- **126** (0x7E) on landing, 0x82319E08 (animation 4).
- Others in its death / hit code (0x82319F50 0x86, 0x8231A298 0x85, 0x8231A520 0x7D, 0x8231A7A0 0x36 / 0x68): not
  in the script (its death is its own).

## Proxy needs

None asked for (its grab and aimed attack would be the candidates for `attack own`; not specified this pass).

## New shots

None.
