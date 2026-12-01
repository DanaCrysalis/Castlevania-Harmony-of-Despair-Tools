# Flying Flower (`DLL_FuHisyouka`), its own AI decoded (2026-11-29)

Read in the module's recompiled code (`external/Harmony-of-Despair/generated/dll_fuhisyouka/`, the asm comments) on top of
the earlier decode in the file's `sources`. [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_FuHisyouka.json`. Offsets are the DLL mirror object's (decimal). Units: px, px/s, s;
dt is the think's f1. Common: its room +545, its target's room +544, its home room +543, Hard = s16 (vt+64) / +560.

## Think 0x88F91920 (state +17600, entry flag +17616)

- Preamble: +17620 (death) -> state 4; +17619 (hit) in state 0 -> state 1 with +17636 = 0.
- **0 idle 0x88F919E8:** entry: timer +17608 = 0, vx 0, anim 1 (part +0 = 1, +84 = 0, +43 = 1, +40 = 0, +28 = 1),
  gravity on (vt+652, 1). Wake: +545 == +544 and |dx| < 128 and |dy| < 128 (both [7396]) -> state 1.
- **1 ready 0x88F91AD0:** entry as idle (anim 1, gravity on); +17608 += dt; +545 != +544: +17636 += dt, > 5.0 ->
  state 0; equal: +17636 = 0. +17608 > 0.1 -> state 2. (+17636 counts only in this state.)
- **2 hop 0x88F91BD0:** entry: Hard (s16) or RandInt(0, 10000) < 6000 -> faces the target (+17612 = -1 / 1, part
  flip +48 = 2 / 0); vx = +17612 * 80, vy = -110, anim 0, gravity off. Every frame vy += 320 * dt; wall probes
  +608 / +612 -> turn; ceiling probe +604 -> vy 0; falling and not airborne -> state 1.
- Constants 0x88F81CC4..0x88F81CEC: 0.1, 80, -110, 320, 128, 128, 5.

## Copy

All of it: `room(player) == room`, `hit`, `hard_mode`, `randint`, and its own gravity integrated with `velocity`
(gravity off, as its own code). Its side is worked out from `facing_player` and dx (the language has no facing value).
