# Spittle Bone (`boosk`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, the scratchpad `ann.py`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_boosk.json` and `tools/hodlib/ai_placement/boosk.json`. Units: px, px/s, s, rad.
No collision of its own (`customenemies.BASE_GAME_NO_COLLISION`); never turned (`enemyai.BASEGAME_NO_TURN`).

## Placement (vt+0x4C `sub_822FA208`)

- Nibble 0 ("Speed") -> +0xF3E0 (u8, raw). vt+8 `sub_822F70C0`: +0xF3E4 = n * 60.0 for n 2..8, else stays 60.0.
- Nibble 1 ("Hang") non-zero -> +0xF3AC = 1. Nibble 2 ("Cling") non-zero -> +0xF3AD = 1.
- Nibble 3 ("Spit") -> +0xF3B0 = n * 128 (u32; `rlwinm r10,r4,27,21,24`). Only "non-zero" matters: the `cmplwi 2`
  tests at 0x822FCE20 / 0x822FCF40 never match.

## Start surface (`sub_822FA258`)

- +0xF3AC set (asked first): looks up to 0x400 px above for the ceiling (`sub_823C37D0`, `sub_823C29C8`), puts it there,
  state 2, surface angle +0xF3D8 += pi (wrapped).
- Else +0xF3AD set: looks 0x400 px right for a wall (`sub_823C2720` / `sub_823C2468`), state 3 or 4 by which way is
  open, +0xF3D8 = +-pi/2 ([0x821DF71C] / [0x821DF738]); direction +0xF3CC from the side, the head sprite (list +0x108
  sprite 2) placed with offsets -3 / 24.
- Else: finds the floor below (`sub_823C2D80`), state 1.
- Its side +0xF3B4 / +0xF3B8 is copied from +120 / +124 by vt+8; its activation flips its third sprite to it once
  (ENEMY_AI.md 4.5).

## Think `sub_822F7968`

- Preamble (0x822F79A8): when +0xF43C is clear and +0xF3B0 != 0: +0xF440 -= dt; < 0 sets +0xF43C (the spit is on).
  +0xF440 comes from its activation `sub_822F7208`: RandInt(50, 100) * 0.1 s.
- Switch on +0xF3A4: 1 floor (0x822F8F8C), 2 ceiling (0x822F8778), 3 / 4 walls (0x822F812C / 0x822F7B00), 5 / 6 slopes
  (0x822F7AF0 / 0x822F7AE0), 7 death. Each crawls +0xF3E4 * dt along its direction and asks the cells ahead and under
  it to go round corners (not traced cell by cell this round). The head shake `sub_822FCD58` is called from
  0x822F9780.

## Head shake `sub_822FCD58` (sub-state +0xF3A8; not in state 7)

- 0 wait: +0xF444 -= dt; < 0: sub 1, swing time +0xF448 = 2.0. Meanwhile the ease timer +0xF454 -= dt clamped 0..1
  scales the head angle +0xF44C (it eases back to 0 over 1 s).
- 1 (one frame): sub 2; vt+0x6C makes the spit.
- 2 swing: +0xF44C += / -= pi/2 * dt, turning at +pi/4 and -pi/4 (flag +0xF450); +0xF448 -= dt; < 0: sub 3.
- 3 end: the spit told to end (its +0x17 = 1), handle +0xF438 cleared, sub 0, +0xF444 = 5.0, +0xF454 = 1.0.
- The head sprite's rotation = +0xF3D8 - +0xF44C (vt+0x64 of list +0x108 sprite 2).
- So: first swing 5-10 s after it appears, then every 2 + 5 s (and a frame).

## Spit (vt+0x6C `sub_822F7658`; only with +0xF43C set, not in state 7)

- Sub 1, no shot yet: HEAP 0x1B0, `sub_8249A4C8(shot, obj+4, pos, &dir, ...)` at its position + (0, 48) along its
  direction +0xF3CC turned by the head angle; handle +0xF438; the shot's +0x170 = 1, +0x198 = 4.
- Sub 2, every frame while the shot lives (handle checked in the object table 0x8291D9F0 +0xAC): the shot's position
  (+0x2C / +0x30) and velocity (+0x174 / +0x178) set from its mouth and the head's direction: the spit stays at its
  mouth and follows the swing.

## Proxy needs

An `attack own 1` for boosk ("its head-shake spit"), to start it on demand: state field +0xF3A8 (sub-state of the
head shake, 0 wait / 1 spit made / 2 swing / 3 end); to start: +0xF43C = 1 (the gate byte), +0xF3A8 = 0 and
+0xF444 = 0.0 (next frame sub 1, the shot from vt+0x6C, then 2 s of swing); it returns at sub-state 0 (after sub 3
sets +0xF444 = 5.0). Runs only while +0xF3B0 != 0 [inferred from the 0x822F9780 caller's gate; check] and the state
+0xF3A4 != 7. Code words to check: 0x822FCD58 (sub-state switch at 0x822FCD9C), 0x822F7658 (0x822F7690..0x822F76A8),
0x822F79A8..0x822F79D4 (the gate). New shots: none (its own 0x1B0 shot class, made by its own code).
