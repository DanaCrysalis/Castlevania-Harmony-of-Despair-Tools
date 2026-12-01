# R. Fish Man (`DLL_FCfishman`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88900000) lined up with `generated/dll_fcfishman`. Offsets are
the DLL mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCfishman.json`.
States 2-6 were read in less detail than 0-1 (their branches and constants; the order of checks as in the earlier
notes).

## Fields

+17600 state, +17604 previous, +17612 timer, +17616 side (+-1; part+48 flip 2 right / 0 left), +17620 entered,
+17621 removed, +17622 hit, +17623 died, +17624 box set up (leap), +17628 lost timer, +17632/+17636 start position,
+17640 leap animation latch. Base: +67 airborne, +600..+612 probes (+608 / +612 walls), +628 & 8 in water.

## Think 0x88911828

+17623: state 7 (dying: v = 0, part+41 = 0, part+173 = 1, vt+652, box off; removed when part+172). +17622: in
state 2 -> state 3; always +17628 = 0. Then a jump table on states 0-6.

## States

- **0 hidden 0x889119B0:** entry v = 0, animation 1, part hidden, vt+652(0), vt+300(1), probe points (0, 0),
  (-8, -16), (8, -16), (-32 ...), box off, vt+544(0x40000008), start saved. Wake (state 1): +545 == +544 and
  128 < |dx| < 144 and |dy| < 160.
- **1 leap 0x88911B58:** entry: faces the target, v = (0, -350), vt+544(0x40000009). Every frame vy += 500 * dt.
  Rising: shown (with its splash 0x88912B08) once out of water; with vt+64 animation 2 above vy -100. Falling: with
  vt+64 animation 1 below vy 100 (and 0x889129F0 once); in water -> vt+668(1), HP = max (vt+552(+492)), splash,
  state 6; until the box is set (all probes clear: box +668..+680, +17624 = 1); then landed (+67 == 0): vy = 0,
  vt+652(1), faces the target, RandInt(0, 10000) < 5000 -> 3, else 4.
- **2 wander 0x88911FE8:** speed 60 (120 when vt+64, Hard). Entry: side flipped (turns around), vx = side * speed,
  animation 0. A wall on its side (+608 / +612) turns it. Water -> heal, state 6. Airborne -> 5. Same room and
  |dx| < 128 and |dy| < 128 -> 3.
- **3 approach 0x88912200:** speed 60 / 120, spit timer 1.0 / 0.5 (Hard). Entry: faces the target, timer 0,
  animation 0. Walls turn it; water -> 6; airborne -> 5; +545 != +544: lost += dt, > 5 -> 2, else lost = 0; timer > T ->
  4.
- **4 spit 0x88912450:** 0.3 s, shot 0x889128B8, 0.3 s, -> 3. Shot: ShotReq at (side * 6, -24), velocity 0, type 8
  id 23, PushEffect 0x88914820; Hard: a second with velocity (side, -0.5) (26.6 degrees up).
- **5 fall 0x88912548:** water -> 6; landed -> 3.
- **6 dive 0x88912630:** hidden, box off, probes reset; after 3 s back to +17632/+17636 (or, with a patrol box, a
  RandFloat x inside it); state 0.

Constants 0x88901CC4..: 1, -350 (CC8), 500 (CCC), 60 (CD0), 120 (CD8), 0.5 (CDC), 0.3 (CE0), 6 (CE8), 3 (CF0),
-8 (CF8), -16 (CFC), 8 (D00), 0 (D18), 144 (D30), 128 (D34), 160 (D38), 5 (D3C), -1 (D40), 24 (D4C), -0.5 (D50),
-100 (D54), 100 (D58). No placement setting read (its patrol box comes from the placement through s82).
