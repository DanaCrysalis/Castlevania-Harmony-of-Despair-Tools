# Lerajie (`snip0`), its own AI decoded (2026-11-29)

Read in TU2's image (`scratchpad/ann.py 0x822E3E00 0x822E6000`). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/basegame_snip0.json`. No placement settings read (no FLAG_FIELDS entry).

## Object

- Think 0x822E3FB8: first the sighting `sub_822E5C38` (every frame), then the state at +0xF3A4 (0 rest, 1 hop
  forward, 2 hop back, 3 shot, 4 wary, 5 wary shot, 6/7 hurt / dying `sub_822E5148`); a pending state +0xF3A8 (-1
  none) is entered at the end by `sub_822E40B0` (the entries: animations, velocities, timers).
- Sub-state +0xF3AC (shots), hold timer +0xF3B0 (2.0), check timer +0xF3BC (1.0), the aim's animation +0xF3D0,
  the arrow's handle +0xF3E4, arrow-made flag +0xF3E8, "either side" byte +0xF3CD (set at rest), sighted +0xF3CC.

## Sighting `sub_822E5C38`

Sighted = 0; its point (+0xF3DC/+0xF3E0 from +0x60/+0x64); room id (`sub_823C3150`, as imp.md) at its point ==
room id at the player's point; |player - it| (vector length) <= 384 (0x821DB650); then with +0xF3CD: sighted; else
only when the player is on the side it faces (sprite vt+0x74 flip 2 / 0 against the side).

## States

- **0 rest (0x822E4990):** animation 0 looped; look-around timer RANDF(0, 1) + 1.5 -> turns (flips); every 1 s
  (+0xF3BC) with sighted: faces the player; |dx| < 64: pending 2, else pending 3.
- **1 / 2 hops (0x822E4D38, entries 0x822E41C8 / 0x822E4248):** vx +-150, vy -250, animation 14, sound
  `SE_EN_RERAIE_JUMP` (id 178); animation 15 once vy >= 0; its wall check `sub_822E4F48` (both sides, at its point
  and 24 px up) turns it and sends it to state 4; on landing (after 0.04 s) `SE_PL_LAND_1` (id 8), state 0.
- **3 / 5 shot (0x822E46D0), sub-state +0xF3AC:** entry: animation 4 or 6 (state 5: 8 or 10) at random, +0xF3B0 =
  2.0. Sub 0: sub 1, +0xF3E8 = 1 (vt+0x6C 0x822E3EE8 makes the arrow, 0x1B4 bytes, handle +0xF3E4), voice
  `VX_RERAIE_ATK1` (422), `SE_EN_S_GUNMAN_SOUTEN` (111). Sub 1: +0xF3B0 -= dt; below 0: animation +0xF3D0 + 1 (the
  release), voice `VX_RERAIE_ATK2` (423; state 5 `VX_RERAIE_ATK3` 424), `SE_EN_S_GUNMAN_RIFLE` (109), the arrow let
  go (its +0x179 from its +0x1A0 >= 2), sub 2. Sub 2: animation ends: animation 2 (state 5: 12), sub 3. Sub 3: waits
  while the arrow's handle is alive; then pending 0 (state 5: 4).
- **4 wary (0x822E4C78, entry 0x822E4198):** animation 12; every 1 s: sighted (front only) -> pending 5; else a miss;
  the 6th miss -> pending 1.

## Proxy needs

Two new own attacks (none existed for snip0):
- **attack own 1** = its shot from rest: state field +0xF3A4 (pending +0xF3A8); start by writing pending +0xF3A8 = 3
  (its entry 0x822E40B0 then picks animation 4 / 6, +0xF3B0 = 2.0, +0xF3AC = 0); runs state 3 through sub-states
  0-3; returns when the state is back to 0 (its own pending 0). Allowed only in state 0. Waits (about 2.5 s plus the
  arrow's flight).
- **attack own 2** = its wary shot: the same with pending 5 (animations 8 / 10), allowed only in state 4; returns at
  state 4.
- Code words to check: 0x822E46D0 `cmpwi cr6, r11, 3` (state 3 vs 5), 0x822E4778 `cmpwi cr6, r10, -1`.
