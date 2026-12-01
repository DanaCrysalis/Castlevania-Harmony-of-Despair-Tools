# The Thunder Demon (`thdm`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x8235EF00 0x82362800`, the steering in `harmonyrecomp_recomp.15.cpp`).
[seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_thdm.json`. No placement settings read.

## Object

- Think 0x8235F9F0 calls the handler at +0xF430 with dt; speed limit +0xF3CC (|v| clamped after v += a dt);
  acceleration +0xF3C4; side +0xF3C0 (from `sub_8234EE40`, its facing); hover time limit +0xF3D0; state timer
  +0xF3BC; goal offset +0xF438 / +0xF43C (from the player's point); "entered" byte +0xF434.
- Activation 0x8235EFB0: +0xF3D0 = 3.0, or 1.5 when `sub_82223348()+0xFC4` (Hard).

## Steering `sub_823604A8(obj, goal, k1, k2)`

a = k1 * (goal - its point) then a -= k2 * v (two `sub_824D3CB8` / `sub_823201D0` vector steps) [the exact pairing:
inferred from the vector ops]; hover passes k1 = 6.0 (0x821BD5BC), k2 = 3.0 (0x821BE748).

## Handlers

- **wait (0x823608F0 / 0x82360A50, decide 0x823607E8, appear 0x82360B58):** until a target; its start handler picks
  one of two waits by the stage cell under it; the appear handler fades it in.
- **hover 0x82360DF8:** entry: animation 0, limit 300 (0x821D9470), +0xF438 = -side * RANDF(55, 85), +0xF43C =
  RANDF(-85, -55). Each frame: timer += dt, steers to player + offset; with timer > +0xF3D0 and |goal - it| < 30
  (0x821BFA84): `sub_823625E0` (random % 5 < 2: dive 0x82361098, else strike 0x82361A60). Then wing flaps
  `sub_823626B0` (sound 0xD0, 208).
- **dive 0x82361098 / 0x823613D8 / 0x82361510 / 0x82361770:** goal RANDF(-115, -85) above the player, 40 px
  closeness, 10 px/s stillness, animation 1, limit 600 (0x821C6D4C), +-100 constants in step 3 (not followed).
- **strike 0x82361A60 / 0x82361D00 / 0x82361E60 / 0x82361FC0 / 0x82362148:** goal RANDF(40, 65) beside, RANDF(-10,
  10) up or down; 15 px closeness; steps of 0.4, 0.1, 0.3 and 1.0 s; its jointed body's moves.
