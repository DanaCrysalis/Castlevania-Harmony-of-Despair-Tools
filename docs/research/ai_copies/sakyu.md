# The Succubus (`sakyu`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_sakyu.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4CF0: vt+0x4C 0x823485E0 placement (low byte non-zero -> +0xF3A5 = 1, "No disguise"), vt+0x58
  0x82348538, vt+0x68 0x82347758 activation (picks the state function by +0xF3A5), vt+0x6C 0x82347AA8 (sound 193),
  vt+0x84 0x8235ABC8 (shared), vt+0x88 0x823484A8.
- Think 0x82348210 calls the state function at +0xF3A8.

## The disguised stander 0x82348600
- Animation 8; faces a player on her level (`sub_8234AB38` / `sub_8234B430`); 0x823487D0 animation 9 for 0.85 s
  (0x821D8EB0). Her change: 0x82348870 animation 10 for 0.8 s (0x821C497C), 0x82348910 animation 11 for 0.85 s, then
  the mover; the level editor's notes say it starts when she is hit (the trigger itself not traced).

## Sounds
191 in `sub_8234B6A0` (the 30 / 70 roll), 192 and 194 in `sub_8234BA28` (the 50 / 50 roll: which goes with the
attack and which with the leap [inferred]), 193 in vt+0x6C.

## The rest
As in the file's sources (review round 54).

## Proxy needs
Her bite as `attack own 1` would keep her hold on the player: state function +0xF3A8 = 0x823498B8 (the leap), its
own body-touch test 0x82349A3C..0x82349AD0 and the bite 0x82349DA8; it returns through 0x82348B10 (walk). Not added
(the bite's effect on the player not traced).
