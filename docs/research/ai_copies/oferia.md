# The Frozen Shade (`oferia`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_oferia.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4AE0: vt+0x68 0x823403B0, vt+0x6C 0x82340788 (both attacks), vt+0x84 0x82341F80 (sets +0xF598),
  vt+0x88 0x82341F98, vt+0xB0 0x82342290.
- Think 0x82340EC8, state +0xF3A4, sub-state +0xF568, wave speed +0xF578, timer +0xF560, side +0xF57C.

## Float (state 1, 0x82341894)
- Speed +0xF578 += 0.1 a frame up to 20.0; times RandFloat(0.7, 1.0); the wave from sin/cos (`sub_82755460` /
  `sub_82755380`) of its timer [the timer's rate: inferred]; box (200, 100) -> + 0.15 x the height difference
  (0x821C448C), else + 0.1 x the offset to its spawn; velocity +0x80. Alpha 153 +/- 51 by cos of its timer.
- Turn checks, front box and RandInt(0, 5) as the file's sources say.

## Attacks
- State 3, the ice shot: already `attack own 1` (enemyai.ATTACK_OWN "oferia", beside its own AI only).
- State 4: effect 72, frame 187, then vt+0x6C: effect 70, **sound 70** (0x82340A34), its object +0xF594 (0x1B0 bytes,
  `sub_8249A4C8`, made in state 0) aimed (+368 = 1) for 2.0 s, then +368 = 0, animation 3.
- Sounds 71 (0x823413C0) and 72 (0x8234163C) in its think: their paths not traced.

## Proxy needs
The second attack as `attack own 2`: state field +0xF3A4 = 4, sub-state +0xF568 = 0; it runs subs 0-4 (slow to stop,
animation 1, frame 187, animation 2 for 2 s, animation 3), its vt+0x6C aims its object +0xF594; it returns to state
1 at sub 4's animation end (+0x4A). Code words to check: the state switch at 0x82340EC8, 0x82341494, 0x823407C4.
