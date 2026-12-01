# The Ghost (`sf_bor`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad annotator) lined up with the recompiled C where vector ops mattered. [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_sf_bor.json`. Units: px, px/s, s; dt is the think's f1. Sound ids are the first argument of `sub_82250AD8` / `sub_82599310`.

**vt+0x84 [inferred]:** in every class of this batch that has one it reads as the hurt call (Fleaman: dormant or hopping on the spot -> hopping; Minotaur: -> walk; Une: its sprout flag; the Imp lets go of a grab), so the copies use `hit` there.

## Object
- Vtable 0x821E4F28: vt+0x68 0x823526E8, vt+0x84 0x823548A8 (sets +0xF3E0; not read in its think), vt+0x88
  0x823548C0, vt+0xB0 0x823545C0 (box test).
- Think 0x82352AE8, state +0xF3A4 (0 start, 1 drift, 2 chase, 3 recoil, 4 death, 5 remove). Target point copied each
  frame from +0x60 into +0xF3A8. Velocity +0x80 (px/s).
- Speed f24 = 20.0 (0x820F8CDC); **30.0 (0x821BFA84) when `sub_82223348()+0xFC4`** (Hard).

## States
- 0 (0x82353F90): **sound 61** (0x3D), animation 1 looped, home, start heading; invisible.
- 1 (0x823533B8): alpha +60 a second (+0xF3D0, 255 = visible); random nudges (RandFloat 0..0.02 per axis), the 64 px
  home rule with a room check (`sub_823C3150`); its heading normalised (`sub_82454930`); front box
  `sub_8224F0F8(100, ...)` only once fully visible -> state 2. [the nudges' exact signs: inferred]
- 2 (0x82352F84): frame counter % 50 == 1: faces the target (`sub_82242A88`), picks n = RandFloat(0, 0.02) (0.04 =
  0x821D5368 on Hard) per axis, signed toward the target, into +0xF3C0/+0xF3C4. Every frame: heading +0xF3B8 += n,
  normalised; speed +0xF3DC = f24 x (2 - d/150) when d < 150 (0x821C4468, 1/150 = 0x821DFE30), else f24; v = heading
  x speed.
- 3 (0x82352E08): sub 0 takes the push vector +0x1B4/+0x1B8 as its heading; sub 1: speed = 2 f24 - frames x f24/30
  (frames = timer x 60); at speed <= f24: vt+0xB0(200) -> state 2, else 1.
- 4: sound 56, effects; 5 removes.

## Proxy needs / New shots
None (touch only).
