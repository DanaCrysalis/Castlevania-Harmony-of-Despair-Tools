# Killer Fish (`DLL_PSkillerf`), its own AI decoded (2026-11-29)

DLL image base 0x88700000. Offsets decimal (DLL mirror object). [seen] unless marked. The earlier pass's reading
(sources in the JSON) was rechecked for the numbers below.

## Setup 0x88711638 / activation 0x887117D8

- Gravity off (s163(0)); wall probes at +-32 px, 16 px down (results +608 left / +612 right).
- Rest +17628 = 2.0 s, top speed +17620 = 59.94 px/s, acceleration +17624 = 71.856 px/s^2; with s16 (vt+64, the
  +560 flag = Hard): 1.0 s, 89.91, 107.784 (0.03 * 3592.8).
- Activation: side +17608 from its placement flip (+188). No placement settings in the level editor.

## Think 0x88711848, state +17600

- +17637 (OnDied) -> 3 (its death 0x88711CC0, its sound pushed inline into +236).
- 1 rest: timer +17612 += dt to +17628, then 2. 2: 0x88711948 returns 1 -> 1.

## Swim 0x88711948, sub +17604, speed +17616, timer +17612, duration +17632

- 0: duration = RandFloat(0, 1) + 2, anim 1.
- 1: wall probe on its side -> v = 0, anim 2, sub 2. Speed > 0.5 * top: the line-test service (+17564) from
  (x + side * 32, y + 16) along (side, 0); a hit within 16 px -> sub 3. Else speed = min(speed + acc * dt, top),
  vx = side * speed; timer += dt; >= duration -> sub 3.
- 2: anim done: turn (s186), anim 1; duration - timer < 2 -> anim 0, end (rest), else sub 1.
- 3: speed -= 2.5 * acc * dt; at <= 0 or a wall: timer < duration -> anim 2, sub 2; else anim 0, end.

## Sounds / shots

No sound or shot requests in its AI (the sound push is only in its death). None new.
