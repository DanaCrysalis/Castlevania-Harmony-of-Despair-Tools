# Warg (`DLL_PSanfauglir`), its own AI decoded (2026-11-29)

Read in the module's recompiled code (`external/Harmony-of-Despair/generated/dll_psanfauglir/`, the asm comments) on top of
the earlier decode in the file's `sources`. [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_PSanfauglir.json`. Offsets are the DLL mirror object's (decimal). Units: px, px/s, s;
dt is the think's f1. Common: its room +545, its target's room +544, its home room +543, Hard = s16 (vt+64) / +560.

## Think 0x88E11790 (state +17600, sub-state +17604, timers +17612 / +17616)

- +17641 (OnDied) -> state 4 (its own death). 1 -> 2 (or at once on +17640 from OnDamaged), 2 -> 3, 3 -> 1.
- **Sight 0x88E11920(w, h, dir):** +545 == +544, |dx| <= w, |dy| <= h, dx * dir >= 0; the latch +17642 keeps it
  true while the target stays in its room.
- **1 idle 0x88E11B58:** stop, anim 1, RandFloat(0, 1) + 2 s, then sight(256, 80, 0) -> 2, else again.
- **2 prowl 0x88E11CB8:** target behind (dx * side < 0) -> anim 9, turn at its end, anim 1. Way: |x - start
  (+17632)| > 200 -> toward start, else 50 % with the history +17624 / +17628 (never a third time the same). Speed
  29.97 (35.964 on Hard), anim 0; away from the player anim 4 at half speed, still facing them. Floor probe +568 =
  dir * 60, +572 = 4; RandFloat + 2 s; sight(80, 70, vx) or +600 == 0 or the time -> stop, anim 1, 0.2 s (none on
  Hard), state 3; airborne -> prowl over.
- **3 attack 0x88E12098:** in front and |dx| < 80, else state 1. Anim 3 1.0 s, anim 2 1.0 s, anim 7; after
  1 - 12 * [88E310A0] (0.8 s) vx = side * 119.88, then -side * 239.76 per s down to 0; ends when anim 7 is done and
  vx == 0.
- 0x88E11890 its turn (s186 + s178 on part 0, side +17608); 0x88E11728 activation (faces as placed, start +17632).

## Copy

`velocity` (keeping `vy` so the game's gravity goes on) walks it without turning, so it backs away facing the
player, and integrates the lunge. The hit wake is the `hit` value in idle [whether +17640 stays latched from a hit
taken in another state: inferred not].
