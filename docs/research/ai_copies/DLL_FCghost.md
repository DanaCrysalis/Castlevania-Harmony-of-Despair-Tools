# R. Ghost (`DLL_FCghost`), its own AI decoded (2026-11-29)

Read in the module's flat image (Wrexxial's `dll/enemy/DLL_FCghost.dll` unpacked with `tools/bin/hodxex.exe`, image
base 0x88180000). [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/dlc_DLL_FCghost.json`. Offsets
decimal (hex in brackets) of the DLL mirror object; units px, px/s, s; dt is the think's f1.

## Object and vtable

- Vtable 0x88181D70: s2 Init 0x88191580, s3 activation 0x88191650, s7 think 0x88191798, s31 OnDamaged 0x88191DC8
  (sets +17618, never read), s32 OnDied (sets +17619 -> state 3), s16 = `lbz r3, 560(r3)` (+560: Hard; `hard_mode`).
- State +17600 [0x44C0] (0 hidden, 1 appear, 2 drift, 3 dying), previous state +17604, timer +17608 [0x44C8],
  side +17612 [0x44CC] (-1 / +1), entered +17616 [0x44D0], flicker bit +17620 [0x44D4], target lock +17624 [0x44D8].
- Parts: part 0 = body, part 1 = its death picture (Init: AddPart(0,1,0), AddPart(3,0,1)).

## Activation (s3)

- Side from +188 (facing): < 0 -> side -1, part 0 flip 2; else +1, flip 0.
- Part 0 and part 1 hidden (+41 = 0, part 1 +173 = 0); part 1's flip RandInt(0, 1000) < 500 ? 2 : 0.
- Touch box off: +17480 [0x4448] = 1.

## Think preamble

- Dying flag +17619 -> state 3. A lock +17624 that no longer resolves (0x88193850, GetObjectPos fails) takes the exe's
  target +17596.
- The target point: the lock's position (0x881938C8) when it resolves, else the exe's target point +156/+160.

## States

- **0 hidden:** on entry v = 0. Wake test 0x88191CB8: the target's room (+544; for a lock, its own room query) ==
  its own room +545, |dx| < 128, |dy| < 128 (target point - own point +164/+168). Then +17624 = target, state 1.
- **1 appear:** entry: faces (0x88191B28: side and flip from the sign of target.x - x), timer 0. Each frame timer += dt;
  while < 1.0 part 0's visible = the flicker bit toggled (shown every other frame); then shown, state 2.
- **2 drift:** entry: timer = 0.5, +17480 = 0 (touch on). Each frame timer += dt; when > 0.5: timer 0,
  u = unit(target - own) (0x88191BE8), vx = s * (u.x + RandFloat(-0.1, 0.1)), vy = s * (u.y + RandFloat(-0.1, 0.1)),
  s = 40 (50 when s16, Hard), and it faces the target. No other test: it never stops chasing.
- **3 dying:** v = 0, timer 0, part 0 hidden, part 1 shown, gravity off (s163 0); when part 1's animation ends (+40),
  part 1 hidden and +17617 set (removed). Its own code in every mode.

## Sounds and shots

- None: its code makes no s95 / s96 sound pushes and no shot or effect requests.

## The copy

- Everything above is in the script (room test, flicker with show/hide, harmless until the drift, velocity held
  0.5 s with the wobble, Hard speed). Left out: the lock on one player (the copy aims at the nearest), the death
  picture's random flip (its own code).
