# R. Black Leopard (`DLL_FCpanther`), its own AI decoded (2026-11-29)

Read in the module's flat image (`dll\enemy\DLL_FCpanther.dll` unpacked with `tools/bin/hodxex.exe`, base
0x88280000) lined up with `external/Harmony-of-Despair/generated/dll_fcpanther`. [seen] unless marked [inferred]. Used
by `tools/hodlib/ai_originals/dlc_DLL_FCpanther.json`. Offsets are the DLL mirror object's (decimal). Units: px,
px/s, s; dt is the think's f1.

## Fields

- +17600 state (0 crouch, 1 run, 2 hop, 3 high leap, 4 dying); +17604 previous state; +17608 timer (death);
  +17612 side (-1 / +1); +17616 "state entered"; +17617 death done; +17619 damaged (OnDamaged 0x88292000);
  +17620 died; +17621 "turned after its first hop" (cleared only by the constructor 0x882913F0: once a life);
  +17624 room-turn timer.
- s16 (vt+0x40, `sub_88290068` = `lbz 560`) = `hard_mode`: only the high leap uses it.

## Think 0x88291960

+17617 set: nothing. +17620: state 4. +17619 while in state 0: state 1 (previous 0). +17619 is cleared every frame,
so a hit in another state does nothing.

## Turn function 0x88291F90 (f1 = new side)

Side +17612 = sign, part 0 flip +48 = 0 (left) / 2 (right), floor probe (+568/+572) = (side * 18, 6), enabled.

## State 0 crouch 0x88291AB8

Entering: vx = 0, part 0 animation 0, mode +43 = 1 (looped [inferred]), SetAnim restart; home room +543 = its room
+545 (s41). Wake: +545 == +544, |tx - x| < 80, |ty - y| < 128 (target point = the player's body centre) -> state 1.

## State 1 run 0x88291BA0

- Entering: when the previous state is 2 and +17621 is clear: turn (to the other side), +17621 = 1. vx = side * 150,
  animation 2, mode 1.
- Every frame, in order: the wall probe on its side (+608 / +612): turn, vx = side * 150. Else, when +17624 > 0:
  +17624 -= dt; else when +545 != +543: +17624 = 1.0 and turn. Without a turn: no floor ahead (+600 == 0) -> state 2;
  else s16 and +545 == +544 and |tx - x| < 60 and -80 < ty - y < -40 -> state 3.

## States 2 hop 0x88291DC0 / 3 high leap 0x88291EA8

Entering: vy = -120 (hop) / -250 (leap), animation 1, mode 0 (once). vx kept. Every frame: the wall probe on its
side: vx = side * 16 (stays so). vy < 0 and the ceiling probe +604 set: vy = 0. vy > -1e-5 and not airborne (+67 == 0):
state 1. With the game's gravity (about 600 px/s/s on it [inferred from the heights]) that is about 12 / 52 px high.

## State 4 dying (inline in the think)

Entering: v = 0, timer 0, part 0 hidden, part 1 shown, gravity off, probes off. When part 1's animation ends: part 1
hidden, +17617 = 1.

## Init 0x88291580

AddPart(0, 1, 0), AddPart(3, 0, 1), gravity on, wall probes (-8, -14) / (8, -14), ceiling probe (0, -18)
[inferred from +576/+580], vt+544(0x40000069) [meaning unknown]. No sounds are queued in its own code.
