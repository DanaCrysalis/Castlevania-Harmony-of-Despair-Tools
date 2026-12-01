# The Specter (`spec00`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x822E5FB8 0x822E7C00`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_spec00.json`. No placement settings read (no FLAG_FIELDS entry).

## Object

- Think 0x822E6720: pending state +0xF3A8 (-1 none) entered by 0x822E6780; then 0x822E7B18 (player within 192 px:
  sets its target), then the dispatch 0x822E6980 on +0xF3A4 (0 glide 0x822E6C80, 1 brake 0x822E6F80, 2 chase
  0x822E7130, 3 home 0x822E74C0, 4 dying 0x822E77E8, 5 gone).
- Direction +0xF3D0/+0xF3D4, speed +0xF3E4 (start RANDF(20, 60)), x shift +0xF3E8 (+-11.5 by its flip, 0x821DF9A0),
  y float +0xF3EC, float phase +0xF3F4, fade phase +0xF3F0, alpha +0xF3F8, check timer +0xF3FC (1 s), keep distance
  +0xF3E0 = 64 + RANDF(0, 16) on each state-0 entry, a companion object (0x1A4 bytes, `sub_824F4460`) at handle
  +0xF3D8.

## Every frame

- After the state (0x822E6980 tail): velocity +0x80 = direction * speed; its drawn point = its base point + (+0xF3E8,
  +0xF3EC) written into +0x58 (so its body, not only its picture, floats); the companion object gets that point and
  the alpha.
- 0x822E64A8 (not dying): float phase += pi/2 * dt (wraps at 2 pi), fade phase += pi/4 * dt (back to 0 past 2 pi);
  +0xF3EC = 20 * sin(float phase); alpha = |sin(fade phase)| * 255 on both sprites (vt+0x8C, white with that alpha).

## States

- **0 glide:** accelerates 30 px/s^2 to 100 px/s; from 60 px/s on: >= 576 px from home (0x822E7AA0, 0x828F6774) -> 3;
  the player behind and farther than +0xF3E0 -> 1; every 1 s a player within 192 px: in front -> 2, else -> 1.
- **1 brake:** 45 px/s^2 (0x828F6778) to 0, then flips (+0xF3E8 flips sign), state 0.
- **2 chase:** at the target, accelerating, until within 8 px or past it; 576 px from home -> 3.
- **3 home:** toward home until within 28.8 px (0x8292024C).
- **4 dying:** its alpha falls with a timer +0xF3DC; its sound by name (0x821E37A0); then 5.
