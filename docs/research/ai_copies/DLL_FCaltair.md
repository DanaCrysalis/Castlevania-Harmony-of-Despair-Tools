# R. Eagle (`DLL_FCaltair`), its own AI decoded (2026-11-29)

Read in the retail module's flat image (`hodxex.exe`, image base 0x88980000) lined up with
`generated/dll_fcaltair`. Offsets are the DLL mirror object's (decimal). [seen] unless marked. Used by
`tools/hodlib/ai_originals/dlc_DLL_FCaltair.json`. Units px, px/s, s; dt is f1 of the state functions.

## Fields

- +17600 state, +17604 previous state, +17608 sub-state, +17612 timer, +17616 side (+1 right / -1 left),
  +17620 "entered" byte, +17621 done (removed), +17622 hit flag (s?? 0x88991C28), +17623 died flag (OnDied 0x88991C38),
  +17624 flicker byte (state 2), +17628 room-turn lock.
- +543 home room, +545 own room (ENEMY_AI.md 2 §1.3). Sprite part 0 = +696; part+48 flip (2 right, 0 left).

## Activation 0x88991660

- side = (+188 >= 0) ? 1.0 (flip 2) : -1.0 (flip 0): the placed facing.
- RandInt(0, 1000) < 500 -> part+180 = 2 else 0 (an animation detail [inferred: start frame]).

## Think 0x889917A8

- +17621 set: nothing. +17623 (died): state 3. +17622 (hit) in state 0: state 1 (it never stays in 0 anyway).
- State 0 (inline): v = 0, vt+164(+545) (home room = the room it is in), state 1.
- State 2 0x88991AC0: a 0.3 s flicker then removed; never entered by any code read.
- State 3 0x88991B80 dying: v = 0, timer 0, part+41 = 0, part+173 = 1, vt+652; removed (+17621) when part+172 is set.

## State 1 0x889918C0

- Entry: vt+64 (s16, "flag +560" = Hard): sub 0, timer 0 (flies for good). Else RandInt(0, 10000) < 5000 ->
  sub 0 with timer RandFloat(0, 1.0), else sub 1 with timer RandFloat(0, 0.5). vy = 0.
- Sub 0 fly: if lock +17628 > 0: lock -= dt; else when +543 != +545: lock = 1.0 and turn (side flips, flip 2/0).
  vx = side * 130. Unless Hard: timer += dt; > 1.0 -> sub 1, timer 0.
- Sub 1 pause: vx = 0; timer += dt; > 0.5 -> sub 0, timer 0.

Constants: 0x88981CD8 = 130, CDC = 1, CE0 = 0.5, CE4 = 0.3, CE8 = 1, CF0 = 0, CF4 = -1.

No player sensing, no shots, no sounds of its own in the think. No placement setting read.
