# The Gurkha Master (`troop`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x82364300 0x82367900`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_troop.json`. The level editor ignores its placement flags (FLAGS_IGNORED).

## Object

- A 3D model (+0xF3A4) moved by its model animations; think 0x823643D8 calls the state function at +0xF3C8, set by
  0x82364788 (which also starts the model animation). Awake byte +0xF3C0.

## Decision 0x82364808

- Asleep: the room id (`sub_823C3150`, as imp.md) at its point == at the player's point, and the player within 250 px:
  awake for good. Not awake: rest.
- Farther than 128 px: walk (when its floor check 0x82366FA8 finds open space with floor 12 px under it 64 px
  ahead), else attack B.
- Player behind: turns, decides again. Else random % 5: 0 lunge (floor check, else B), 1 attack A, 2 attack B, 3
  walk (floor check, else B), 4 step back (floor check behind).

## States

- rest 0x82364CF0 (2.0 s, model animation 0); walk 0x82364DC8 (1); step back 0x82364EE0 (3); lunge 0x82364FF8 (2, an
  effect at its end, sound 0xCB = 203 `SE_EN_GURUKA_KAITEN_NAGE`); attack A 0x823651A8 (4; its blade part launched
  -300 px/s; sounds 0xCB, 0xCC); attack B 0x82365880 (5; 500 px/s, 16 px cell checks; sound 0xCB; its helpers after
  it play 0xCB and 0x55). All by `sub_82250AD8`.

## Proxy needs

- **attack own 1** = attack A: state function +0xF3C8; start with 0x82364788(obj, 0x823651A8) as its decision does
  (it starts model animation 4); returns when +0xF3C8 is the rest function 0x82364CF0 again. Allowed only while it
  rests or decides. Waits.
- **attack own 2** = attack B: the same with 0x82365880 (model animation 5).
- Code words to check: the stores of 0x823651A8 / 0x82365880 into +0xF3C8 inside 0x82364808.
