# The Final Guard (`final`), its own AI (2026-11-29)

Read in TU2's image (`tools/ppc.py`). Used by `tools/hodlib/ai_originals/basegame_final.json`. Its think 0x8230EE50
calls the state function +0xF448 (next +0xF450); its idle 0x82310E58 and move pick 0x823133B0 (112 / 208 px, the
rand % 31 / % 30 / % 11 tables) were decoded before (the file's sources) and are in the script as they are. It stays
**rough**: a jointed model whose animations move it (root motion) and time its attacks.

## Sounds (`sub_82250AD8(id, x, y)`), keyed to its model animations' frames [the frames: not read]

0xA0 (160) footsteps in every move (0x823110F0, 0x823113E8, ...); 0xA1 / 0xA2 / 0xA3 / 0xA6 / 0xA4 / 0xA5 its moves'
swings and impacts (0x82311708, 0x82311BC8, 0x82311E40, 0x82312348, 0x82312740, 0x82312BC8); 0x106 (262) in moves 6 / 7
(0x82312348 / 0x82312740); 0xA3 its hit 0x82312E70; 0xA7 its death 0x82312FE8. Left out of the script: their timing
comes from the model's frames.

## Proxy needs

None.

## New shots

None.
