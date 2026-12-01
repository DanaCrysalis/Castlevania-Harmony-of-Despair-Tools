# R. Black Knight (`DLL_FClance`), its own AI decoded (2026-11-29)

Read in the module's flat image (`dll\enemy\DLL_FClance.dll` unpacked with `tools/bin/hodxex.exe`, base 0x88200000)
lined up with `external/Harmony-of-Despair/generated/dll_fclance`. [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_FClance.json`. Offsets are the DLL mirror object's (decimal). Units: px, px/s, s;
dt is the think's f1.

## Fields

- +17600 state (0 wander, 1 follow, 2 dying); +17604 timer; +17608 side (-1 / +1); +17612 "state entered";
  +17613 death done; +17615 damaged (OnDamaged 0x88211EE8); +17616 died (OnDied 0x88211EF8); +17620 turn time;
  +17624 lost timer.
- Speed: 30 px/s, 60 when s16 (vt+0x40, `lbz 560`) is set = `hard_mode`.

## Think 0x88211930

- +17613 set: nothing more. +17616: state 2 (entered flag cleared). +17615: state 1 unless already 1 (entered flag
  cleared), and +17624 = 0 in both cases; then +17615 cleared. So a hit wakes it, or restarts its 5 s while it follows.

## Turn function 0x88211E78 (f1 = new side)

f1 < 0: side -1, part 0 flip +48 = 0; else side +1, flip 2. Floor probe (+568/+572) = (side * 4, 12), enabled (+616).

## State 0 wander 0x88211A58

- Entering: vx = side * speed, timer 0, turn time = RandFloat(3, 5) (0 without the random service).
- Every frame: the wall probe on its side (+608 left, +612 right) or no floor ahead (+600 == 0): turn (timer kept).
  Else timer += dt; past the turn time: timer 0, a new turn time, turn. vx = side * speed after a turn.
- Notice: +545 (its room) == +544 (the target's room), |tx - x| < 128 and -48 < ty - y < 0, with (tx, ty) the
  target point (+156/+160: the player's body-box centre, `sub_82448730`) and (x, y) its own position (feet). So a
  player on its own floor (centre about 20 px above the floor) is noticed; one more than ~28 px higher, or lower, is not.
  -> state 1.

## State 1 follow 0x88211C70

- Entering: vx = side * speed, timer = 1.0 (so the first frame turns it to the player), +17624 = 0.
- Every frame: wall or no floor: timer 0, turn. Else timer += dt; past 1.0: timer 0, turn to the sign of tx - x
  (right when 0).
- In the notice range (same test): +17624 = 0; else +17624 += dt, past 5.0 -> state 0.

## State 2 dying (inline in the think)

Entering: v = 0, timer 0, part 0 hidden (+41 = 0), part 1 shown (+41), gravity off (s163 0), probes off (+616..+618).
When part 1's animation ends (+40): part 1 hidden, +17613 = 1. [removal by the exe: inferred]

## Init 0x88211580 / activation 0x882116A0

Init: AddPart(0, 1, 0), AddPart(3, 0, 1), gravity on, wall probes (-8, -14) / (8, -14), sync mask +17568 = 0x24012.
Activation: turns to the placed facing (+188), part setup (a 50 % part +0xB4 = 2 [meaning unknown]), its collision box
from its frame's rect. No sounds are queued anywhere in its own code.
