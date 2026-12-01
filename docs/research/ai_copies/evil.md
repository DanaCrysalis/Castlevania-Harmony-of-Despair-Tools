# Malachi (`evil`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_evil.json`. Its states were decoded before (the file's sources: think 0x822DD1A0,
state +0xF3A4, next state +0xF3A8 entered by 0x822DD280); this pass added its sight test and its sounds. Its spell is
`attack own 1` (`enemyai.ATTACK_OWN["evil"]`, unchanged).

## Sight 0x822DE6D0

A player within 480 px and no wall cell on the line between them (the stage cell walk 0x823C31D8): the script's
`distance(player) < 480 and sees_player`. Asked every 1.0 s (+0xF3DC) in its idle state.

## Sounds (`sub_82250AD8(id, x, y)` / `sub_82599310(id, &pos, 0)`)

- **145** (0x91) every 0.2 s while it hangs in the air (float sub-state 1, 0x822DD928; the timer reset from
  0xC74(r30)) [the 0.2 s: from the earlier notes' "sparkle every 0.2 s", which is this call].
- **152** (0x98) in its melee attack 0x822DDCC8, once its animation 0 reaches frame 14 (0x822DDD14; `sub_823D4098`
  gives the frame).
- **149** (0x95) when it starts dying (state 4 entry, 0x822DD3C4): its own death, not in the script.

## Proxy needs

None.

## New shots

None.
