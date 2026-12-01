# The Dullahan (`dula00`), its own AI (2026-11-29)

Read in TU2's image (`tools/ppc.py`). Used by `tools/hodlib/ai_originals/basegame_dula00.json`. Its command switch
(think 0x823023F8, command +0xF3AC, step +0xF3B4, decision 0x82302B70) was decoded before (the file's sources). It
stays **rough**: its body is a jointed model (+0xF4C0) whose animations move it and time its attacks, which the AI
language can't play; nothing in its code gives those speeds or lengths.

## Sounds (`sub_82599310(id, &pos, 0)`), all keyed to its model animation's frames [the frames: not read]

- 0xA1 (161) its entrance 0x823030C0; 0xA0 (160) footsteps in walk 0x82303360, step back 0x82303550, turn 0x823037A0
  and the sword attacks; 0xA6 (166) the sword swings 0x82303BA0 / 0x82304028; 0xA4 (164) / 0xA2 (162) the leap attack
  0x823044B0 (take-off / landing [inferred]); 0xA7 / 0xAB in its hit and death code 0x82305060 / 0x82305A40.

The script leaves them out: without the animation frames their timing would be guessed.

## Proxy needs

None.

## New shots

None.
