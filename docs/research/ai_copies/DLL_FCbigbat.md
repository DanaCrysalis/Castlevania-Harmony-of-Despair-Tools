# R. Phantom Bat (`DLL_FCbigbat`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88A80000) lined up with `generated/dll_fcbigbat`. Offsets are the
DLL mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCbigbat.json` and
`tools/hodlib/ai_placement/DLL_FCbigbat.json`.

Correction to the earlier file: +17660 is the placement's **Giant** bit, not an online flag. The path the earlier
notes called "online" is the Giant's own decision path; only inside it does the online host/guest split (+17418,
+17416) send or receive commands.

## Fields

- +17600 state, +17604 previous, +17608 swoop sub-state, +17612 timer, +17620 entered, +17621 removed,
  +17622 hit (0x88A92C50) -> +17625 for one think, +17623 died (0x88A92C60), +17624 cut-short-outside-home-room,
  +17632/+17636 flight direction, +17640 flight speed (120), +17644 flight time (0.5), +17648/+17652 the noted target
  spot, +17656 target handle (locked; reset to the exe's +17596 when its player is gone, `sub_88A951E0`),
  +17660 Giant, +17712 the Giant's wait, +17724 the Giant's next command (2 fly, 3 swoop, 4 shoot), +17737 lock value.

## Placement 0x88A91710 and activation 0x88A917E0

- `if (flags & 1) +17660 = 1`.
- Giant: vt+676(1, 0.33) [meaning unknown], HP and max HP x2, attacks x1.2, +17624 = 1.
- +17712 = 1.0 when vt+64 (Hard), else 1.5.

## Think 0x88A91AB0

States: 0/1 inline then the decision 0x88A922B0; 2 fly 0x88A91CE0; 3 swoop 0x88A91D90; 4 shoot 0x88A91F70; 5 dying
(v = 0, part+173 = 1, vt+652, removed when part+172); 6 the Giant's wait 0x88A92020. State 0 entry: v = 0, vt+164
(home room). State 1 entry: v = 0, timer 0, animation 1.

## Decision 0x88A922B0

- **Not Giant:** state 1: timer += dt; at 1.0: the spot +17648 = target position; below test 0x88A92A60
  (0 < dy < 80, |dx| < 80): state 3, else direction 0x88A92B30 and state 4. State 0: wake test 0x88A92990
  (target room == +545, |dx| < 192, |dy| < 192) or +17625 (hit): target = +17596, direction, state 2.
- **Giant** (offline or online host): state 1 at once: target = 0x88A927A0 (nearest living player whose room is
  +543, else +17596), +17737 = (target room == +543 and +545 == +543), below test with 100 / 160, command 3
  (0x88A92BB8 also rolls an unused random direction) or 4 with the direction; state 6. State 0: wake test only (no
  hit), direction, command 2, +17737 = 1, state 6. The host sends the command (0x88A92200). An online guest only runs
  received commands.
- 0x88A92B30 direction: unit(target point - (0, 32) - position). Speed 120, time 0.5.

## States 2-4, 6

- **2 fly:** entry v = direction * 120; timer += dt; >= 0.5, or +17624 and +545 != +543: state 1.
- **3 swoop:** sub 0: v = 0, animation speed (part+16) 2.0; after 1.0 s: u = unit(spot - position);
  a = atan2(ux, uy) clamped to +-pi/2 (runtime constant 0x88AB15BC = pi/2 from 0x88AB1204): outside, u = (sin a, cos a)
  = (+-1, 0); v = 200 u, ay = -180. Sub 1: vy += ay * dt for 1.2 s; cut short by +17624 and the room; then part+16 = 1,
  state 1.
- **4 shoot:** v = 0, animation 1, shot 0x88A92C70: ShotReq at its position, velocity = unit(spot - position)
  (1 px/s; the fireball's own code gives its speed), type 8 id 23, flip = +17616 < 0, PushEffect 0x88A94A28; Hard:
  the same rotated by +-0.5236 rad (30 degrees). 0.3 s, then state 2.
- **6 the Giant's wait:** v = 0; timer to +17712 (an online guest also slides from +17716 to +17728 meanwhile); then
  +17624 = +17737, state = +17724.

Constants 0x88A81CF0..: 0.5, -32, 1, 200, 1.2, -180, 120, 0.5, 0.3, 1.5, 1, 0.33, 2, 1.2, 1, 192, 192, 80, 80, 100, 160.
