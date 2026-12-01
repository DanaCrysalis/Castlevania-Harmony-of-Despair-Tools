# R. Dragon Cannon (`DLL_FCbonep`), its own AI decoded (2026-11-29)

Retail module flat image (`hodxex.exe`, image base 0x88100000) lined up with `generated/dll_fcbonep`. Offsets are the DLL
mirror object's (decimal). [seen] unless marked. Used by `tools/hodlib/ai_originals/dlc_DLL_FCbonep.json`.

## Fields

+17600 state, +17604 previous state, +17608 fire sub-state, +17612 timer, +17616 side (+-1; part+48 flip **2 when
the player is left**, 0 right: its art faces left), +17620 entered, +17621 removed, +17623 damaged (0x88111F30),
+17624 died (0x88111F40), +17628 lost timer, +17632 shot count.

## Think 0x881119C8

+17624: state 3. +17623: from state 0 -> state 1 (previous 0); always lost = 0.

## States

- **0 idle 0x88111A78:** entry animation 0 (part+0 = 0, +43 = 1, +40 = 0, +28 = 1, +84 = 0). Wake (state 1):
  +545 == +544 and |dx| < 192 and |dy| < 80.
- **1 wait 0x88111B30:** interval I = 3.0, 1.5 when vt+64 (Hard). Entry: previous 0 -> timer = RandFloat(0, I),
  lost = 0; previous 2 -> timer = 0. Every frame: faces the player; timer += dt, > I -> state 2. In range (same test
  as the wake) -> lost = 0, else lost += dt, > 5 -> vx = 0, state 0.
- **2 fire 0x88111D28:** entry animation 1, timer 0, sub 0, count 0. Faces the player every frame. Sub 0: after 1.0 s
  animation 0, timer = 0.5, sub 1. Sub 1: timer += dt; > 0.5: timer -= 0.5, shot, count += 1; count >= 2 -> state 1.
- **3 dying 0x88111E88:** v = 0, part+41 = 0, part+173 = 1, vt+652; removed when part+172.

## Shot 0x88111F50

ShotReq at (x + side * 0, y - 20), velocity (0, 0), type 8 id 23 (fireball), flip = side < 0, pushed with
0x88113BB8. Hard: two more with velocity (side, 0.4) and (side, -0.4) (21.8 degrees down / up, 1.077 px/s).

Constants 0x88101CC8..: 3, 1.5, 5 (CD4), 0.5 (CD8), 2 (CDC), 0 (CE0), 1 (CE8), 192 (CEC), 80 (CF0), -1 (D00),
20 (D08), 0.4 (D0C), -0.4 (D10). No placement setting read.
