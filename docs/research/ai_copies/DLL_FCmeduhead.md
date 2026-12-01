# R. Medusa = Medusa Head (`DLL_FCmeduhead`), its own AI decoded (2026-11-29)

Read in the module's flat image (Wrexxial's `dll/enemy/DLL_FCmeduhead.dll` unpacked with `tools/bin/hodxex.exe`,
image base 0x88800000). [seen] unless marked [inferred]. Used by
`tools/hodlib/ai_originals/dlc_DLL_FCmeduhead.json`. Offsets decimal (hex in brackets) of the DLL mirror object; units
px, px/s, s; dt is the think's f1.

## Object

- s7 think 0x88811848, s3 activation 0x88811650, s16 = +560 (Hard, `hard_mode`, as in every module's library).
- State +17600 [0x44C0] (0 start, 1 appear, 2 cross, 3 respawn, 4 dying), timer +17608 [0x44C8], side +17612
  [0x44CC], delay +17620 [0x44D4], weave phase +17624 [0x44D8], flicker bit +17628 [0x44DC], entered +17616.
- Patrol box (the placement's, ENEMY_AI.md 2 §1.3): min x +17508 [0x4464], min y +17512, max x +17516 [0x446C],
  max y +17520. Not a level-editor FLAG_FIELD, so `placement()` can't give it (no ai_placement file).
- Each think's end copies part 0's offset (+64/+68) to part 1.

## Activation (s3)

- Side from +188 (flip 2 when facing left), parts 0 and 1 hidden, touch box off (+17480 = 1).
- Weave period P = 2.0 (1.5 with s16); phase = RandFloat(0, P); part 0 offset = (0, 48 sin(2 pi phase / P)).

## States

- **0 start:** entry: mid = (min x + max x) / 2. x < mid: x = min x, side +1, flip 0, delay = (x - min x) * 0.0222
  (1/45); else x = max x, side -1, flip 2, delay = (max x - x) / 45. v = 0, home room = current room (s41),
  part 0 hidden, part 0 +16 = 0, touch off. Waits until timer >= delay (no weave while waiting); state 1.
- **1 appear:** entry: +17480 = 0 (touch on), vx = side * 90, vy = 0. Weave each frame; for 1 s part 0 visible = the
  flicker bit toggled each frame; then shown, state 2.
- **2 cross:** entry: vx = side * 90, vy 0, touch on. Weave; state 3 when side > 0 and x > max x, or side < 0 and
  x < min x.
- **3 respawn:** entry: as state 2 (still flying, still hurting). Weave; flicker for 0.3 s; then part 0 hidden,
  RandInt(0, 10000) < 5000 ? (x = min x, side +1, flip 0) : (x = max x, side -1, flip 2), y = RandFloat(min y, max y),
  HP = max (s138 with +492), s167(1) twice (+561, meaning unknown); state 1.
- **4 dying:** v = 0, part 0 hidden, part 1 shown (death picture), gravity off; when part 1's animation ends, removed.
  Its own code in every mode.

## Weave 0x88811EC8 (states 1-3)

phase += dt, minus P when past P; part 0 offset = (0, 48 sin(2 pi phase / P)). The body never moves up or down.

## Sounds and shots

- None: no s95 / s96 sound pushes, no shots or effects.

## The copy

- All of it is in the script (teleport for the edge jumps, heal, show/hide flicker, harmless before it appears, the
  weave with `offset`, Hard's period), except the patrol box itself: a stand-in box centred on its placement,
  `half` = 160 and `tall` = 0 (set them to the box's half width and height). With a centred box the original also
  starts at the right edge (x == mid) flying left, as the copy does.
