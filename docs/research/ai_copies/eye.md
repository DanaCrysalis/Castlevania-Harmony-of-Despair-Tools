# The Peeping Eye (`eye`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) lined up with the recompiled C (its comments decode the VMX128 ops). [seen]
unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_eye.json` and `tools/hodlib/ai_placement/eye.json`.
Think 0x822CC4A8, state +0xF3A4 (0 start, 1 rest, 2 wander, 3 fly, 5 dying), sub-state +0xF420 (the earlier notes).

## Placement `sub_822CC418(obj, byte)`

The placement byte 0 -> +0xF42C = 0, 1 -> 1, anything else -> 2 (a u32). State 0 (0x822CD528) reads it (0x822CD570):
0 -> state 1 with +0xF430 = 0; 1 -> state 1 with +0xF430 = 1 [what +0xF430 changes: not traced]; 2 -> state 2 with
animation 4. State 0 also rolls +0xF43C = random(0, pi) (heading) and +0xF45C = random(1.5, 3.5).

## Wake (states 1 and 2)

0x822CD2E4: `sub_8224EEB8` box -150..150 each way around it, with its stage line test [the line test: from the earlier
notes; the script uses `sees_player`]. Wake: animation 4 on its body, 5 on its parts, wait for its end (0x822CD0BC),
state 3.

## Flight `sub_822CE178(obj, dt)` (vt+0xB8, state 3)

- +0xF410/+0xF414 = its drawn point (`sub_822400E0`). Target +0xF418/+0xF41C [set by `sub_822CD778` and the
  constructor; that it is the player's point: inferred].
- Per axis: +0xF444 = -0.8 when its point is past the target on x, +0.8 when short of it (0 kept else); +0xF448 the
  same on y.
- Speed +0xF44C: at or above 60 its rate +0xF450 = -90 * dt; at or below 40 (0x821D8F34) +90 * dt; else kept.
  +0xF44C += +0xF450 * dt * 60 (90 px/s each second: a pulse between 40 and 60 px/s).
- Velocity +0xF404/+0xF408 += (+0xF444, +0xF448) * dt * 60, then = unit(that) * +0xF44C; v (+128/+132) = it.
- +0xF440 += 18 * dt while below 60 (its parts' phase), used by `sub_822CDDF8` (vt+0xB4: its seven chained parts'
  places, `sub_82271ED0`; drawing only).

## Proxy needs

None.

## New shots

None.
