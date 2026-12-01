# The Fire Demon (`frdm`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) lined up with the recompiled C (`harmonyrecomp_recomp.111.cpp`, whose comments
decode the VMX128 ops). [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_frdm.json`.
Units: px, px/s, s; dt is the think's f1. P = the target player's point (`sub_82448730`), O = its position (+88,
converted by `sub_824D3CB8` with 0x829209B4), v = +128/+132, side = +0xF3C0 (+-1.0, set by its turn `sub_8234EEB8`;
`sub_8234EE40(obj, &d)` turns it by the sign of d.x).

## Think 0x8231CCE0

- Dying (+466): vt+0x58. Accel a = +0xF3C4/+0xF3C8 cleared to 0 every frame.
- Outside the states 0x8231D970 / 0x8231DCB8 / 0x8231DE18 / 0x8231DF20, not dying, target handle +0xF3E0 gone
  (`sub_8245CD58` 0): state 0x8231DCB8 (looks for a target), +0xF3BC = 0. [what DCB8 / DE18 do: not read]
- Runs the state function +0xF430 (entered byte +0xF434 set by every change), then v += a * dt; when |v| > +0xF3CC,
  v = unit(v) * +0xF3CC (`sub_82454930` normalises).
- State timer +0xF3BC (cleared at each change; each state adds dt).

## Activation 0x8231C1E8

- Builds its attached object (+0xF3A8, 0xE0 bytes, `sub_823CECC0`); bob phase +0xF3DC = random(0, its anim length).
- First state 0x8231D970. **+0xF3D0 (hover linger) = 1.5 on Hard (`sub_82223348()+0xFC4`), 3.0 else.**

## Steering `sub_8231D7E0(obj, &point, k, damp)`

a = k * (point - O) - damp * v (a spring with damping).

## States

- **appear 0x8231DF20:** entry: **sound 211** at its position, its object shown; +0xF460 timer. Every 0.02 s it
  calls `sub_8231FEC8` (sparks) [inferred]; alpha = t * 0.5 * 255 for its sprites until the end (2 s) [seen: the
  0.5 and 255; the 2 s end: inferred from the 0.5]; then hover.
- **hit pause 0x8231DB20:** waits (1 - +0xF3FC) s, then appear (when +0xF3E8 is 0 and +0xF3A4 set) or hover.
- **hover 0x8231E1B8:** entry: top speed +0xF3CC = 200; +0xF3E8 = 1; faces P; +0xF438 = -side * random(55, 85),
  +0xF43C = random(-85, -55) (`sub_825C0958(lo, hi)` = lo + rand * (hi - lo)). Each frame: faces P; steer to
  P + (+0xF438, +0xF43C) with k 5, damp 2; when the timer > +0xF3D0 and |point - O| < 30: the pick 0x8231F9A0.
- **pick 0x8231F9A0:** `((rand >> 3) % 5) < 2` -> dive (0x8231E478), else close attack (0x8231EE40).
- **dive / climb 0x8231E478:** entry: a random bit (rand & 8) clear -> brake at once. Set: +0xF3CC = 200, vy = -100,
  +0xF440 = side * random(55, 85) (the player's far side), +0xF444 = random(-115, -85). Steer k 3, damp 1.5 to
  P + (+0xF440, +0xF444); within 40 px -> brake.
- **brake 0x8231E7B8:** a = -3 v (0x821F91D0); |v| < 10 -> wind-up.
- **wind-up 0x8231E8F0:** entry: +0xF3CC = 100; +0xF448 = P (the spot); v = -unit(P - O) * 100. Each frame
  a = -100 * unit(v). After 1 s -> dive.
- **dive 0x8231EB50:** entry: anim 1 on its sprite, **sound 209**, +0xF3CC = 600. Each frame d = spot - O: while
  d.x * side > 0, a = unit(d) * 1000 (0x821F8FF0); past it a = -3 v and |v| < 40 -> hover.
- **close in 0x8231EE40:** entry: +0xF3CC = 200; +0xF450 = random(30, 75), +0xF454 = random(-10, 10). Faces P; steer
  k 6, damp 3 to (P.x - side * +0xF450, P.y + +0xF454); |point.y - O.y| < 15 -> stop.
- **stop 0x8231F0B0:** a = -5 v (0x821F9130) for 0.4 s.
- **attack 0x8231F210:** +0xF45C = 1 (its vt+0x6C makes its attack object [inferred]); a = -5 v for 0.5 s.
- **thrown back 0x8231F380:** vx = side * -100, +0xF45D = 1; a = -5 v for 0.3 s.
- **wait 0x8231F508:** a = -5 v for 1 s, then hover.
- Animation numbers its states put on the attached object (+0xF3A8 +108): hover 0, climb 1, close in 2, wind-up 3,
  dive 4, stop 7, attack 8, thrown back 9, wait 10.

## Every state's tail `sub_8231FA70`

Reads its sprite's animation time; +0xF3D8 = 3 * (1 - f(2 pi t / len + pi/6)) [the picture use: not read]; when the
animation's time passes 0.33 once a cycle, **sound 208** (its wing beat; +0xF465 rearms it).

## Proxy needs

The close attack (states 0x8231F0B0 -> 0x8231F210 -> 0x8231F380 -> 0x8231F508, function pointer +0xF430, entered byte
+0xF434, timer +0xF3BC = 0) would be its `attack own 1`: set +0xF430 = 0x8231EE40 (or 0x8231F0B0 to skip the approach)
with +0xF434 = 1 and +0xF3BC = 0; it returns by itself to 0x8231E1B8 (hover). The dive likewise from 0x8231E478.
Check: +0xF45C / +0xF45D are the attack-object requests its vt+0x6C reads.

## New shots

None.
