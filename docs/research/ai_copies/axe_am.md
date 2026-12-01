# The Axe Knight (`axe_am`), its own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`) lined up with the recompiled C (`harmonyrecomp_recomp.72.cpp`, `sub_822F32D8`).
[seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/basegame_axe_am.json` and
`tools/hodlib/ai_placement/axe_am.json`. Units: px, px/s, s; dt is the think's f1. Constants base r19 = 0x82103A2C.

## Placement (vt+0x4C `sub_822F2870`)

- Nibble 0: 0 -> +0xF3E8 = 1 (shield), 1 -> +0xF3E8 = 0 (no shield; the level editor's "No shield"); others leave it.
- Nibble 1: 0 -> +0xF3E9 = 0, 1 -> +0xF3E9 = 1 ("Ledges"): its own check passes it to its floor probe `sub_8224E7C0`
  (r5) [what the probe does with it: inferred, platforms count as floor].

## Activation (`sub_822F28D8`)

Flips every sprite by +0x78, draws its shield part, +0xF418 = RandInt(2, 5) (Hard RandInt(1, 4)): the walk cycles
before it attacks.

## Preamble (every frame)

- +0xF3A8/+0xF3AC = +0x60/+0x64 (the target's point).
- +0xF3F0 = 0.25 then -1 / +1 by the first sprite's flip (vt+0x74): its facing side.
- Airborne (`sub_82240348(obj, -1)` != 0): velocity = (vx, vy + 500 x dt). On the ground: velocity.x = +0xF3C0.x x
  +0xF400 (its direction times its walk speed).
- +0xF3E8 set: the shield sprite placed beside it and flipped like the body (0x822F34B8..0x822F35B4).

## States (+0xF3A4, 0..8; sub-state +0xF3D4)

- **0:** +0x11D = 1 (gravity), +0xF3C0 = sign of +0x78, state 1.
- **1 walk:** +0xF3F8 (cycle clock) and +0xF3FC (turn timer) += dt; +0xF400 = 30; animation 0's frame (inner +0x14) in
  0..16 or 33..48: +0xF400 = 0. Own check `sub_822F4EA8`. Turn timer > 5 and speed <= 0.1: side negated, timer -= 5;
  else own check 0 (blocked): side negated, timer -= 5. Cycle end: clock -= the animation's length. Faces by velocity
  (`sub_82242960`). Box `sub_8224F0F8(f1 200, f2 -100, f3 224, its flip)` -> state 2.
- **2 approach:** clock += dt; at a cycle end: faces the target (`sub_82242A88`), +0xF41C += 1. +0xF400 = 30. Aim
  +0xF3B0 = target.x - 100 when the target is right of it, else + 100; +0xF3B4 = target.y; D = aim - its position. At a
  cycle end: +0xF3C0 = unit(D) (`sub_82454930`), +0xF3D8 = 0, and when +0xF41C >= +0xF418: count 0, state 3, a new
  +0xF418. Stomp frames: speed 0. On the ground: D.x^2 > 100 -> velocity = (+0xF3C0 x 30) (both components); else at a
  cycle end +0xF3C0.x = 0 and it stops. Own check blocked: +0xF3C0.x = 0, stopped.
- **3 sub 0 choose (0x822F4000):** +0xF3EA = 0 (the throw's once-flag), vx = 0, r = RandInt(0, 5):
  0 box(200, -50, 20) -> anim 1, sub 1; 1 the same box -> anim 2, sub 2; 2 box(200, -100, 224) -> anim 2, sub 3;
  3 (+0xF3E8 == 0) box(200, -50, 20) -> anim 2, sub 4; 4 (+0xF3E8 == 0) box(30, -50, 20) -> anim 4, sub 5, faces.
  No match: faces the target, rolls again next frame.
- **3 subs 1-3:** the throws (vt+108 `sub_822F3030`: sub 1 frame >= 0x2B, sub 2 / 3 frame >= 0x14; the axe via
  `sub_822F6DE0`); at the animation's end state 2, sub 0, animation 0. Sub 1 with the shield moves it from frame 5.
- **3 sub 4:** own check; then state 4 sub 0 (always).
- **3 sub 5 lunge:** own check blocked -> state 2, anim 0. Clock += dt; vx = side x max(0, 30 - 10 x clock); cycle
  end -> state 2, anim 0.
- **4 sub 0:** vx = 0, +0xF3D8 = 0, clock 0, animation 8 (loop), sub 1, +0xF3C0 = unit(target - its position).
- **4 sub 1:** cycles of animation 8 counted in +0xF3D8; > 2: animation 4 (loop), sub 2.
- **4 sub 2 dash:** n = int(clock / 0.0166834); n % 3 == RandInt(2, 3) (= 2) and n > 5: vt+0xB0 (dust, effect 2
  [inferred]); vx = +0xF3C0.x x (210 - 4n). Own check blocked: sub 3. Cycle end: state 2, anim 0.
- **4 sub 3:** velocity x 0.95 a frame; cycle end -> state 2.
- **5 (0x822F4394, set by its damage code):** +0xF3E8 = 0 (shield gone), +0xF3F4 = -side x 2, +0xF3D4 = 0, state 2,
  animation 0.
- **6/7/8:** death (animation 5, a sound, alpha down 8 per 1/30 s), removed.

## Own check `sub_822F4EA8`

Returns 1 when clear: no wall within 15 px along its side (`sub_8224EAF8`) and a floor below a point 2 px ahead
(`sub_8224E7C0(.., 5, +0xF3E9)`).

## Script mapping

Speeds become `velocity px/s / 60`. Stomp frames from a cycle clock (`floor(t x 60)`, reset at each cycle end:
[inferred] one animation frame per 1/60 s). The engine's `wall_ahead` / `ledge_ahead` stand in for its own check.
Shield = `1 - placement(1)`. Its throws: `attack own 1 / 2 / 3` (unchanged numbers). Proxy needs: none new.

## Its thrown axe (2026-11-30)

`sub_822F6DE0` (from the throws, 0x822F32B8; the caller drops the result) allocates 436 bytes and runs
`sub_82498EA8(obj, owner handle +4, ...)`: vtable 0x821EA310, on the shot base `sub_82481D60(obj, "axe_am"
0x821E1758, handle, 0)` (type 0x30000; +0xA0 the name, +0xA4 the owner's handle). That base builds the string at
+0x12C with `sub_82484C30(+0x12C, name, 0)`: kind 0 = `data/opd/enemy/` + name + `/` + `p_` + name + `.opd`, so
`data/opd/enemy/axe_am/p_axe_am.opd`, the stock folder by the class's constant name. `sub_82498EA8` sets +0x192 = 1
when the owner's +8 has bit 0x4 (live: every active enemy), 0 for one with only bit 0x2. Its first update (vt+8
0x824990F0): +0x192 set -> `sub_824838C8(obj, 0x1F)`, the load of +0x12C's path (`sub_82483918`: a 0x48-byte sprite
object, the resource from the cache at 0x82919DC4 by path, pushed to +0xC4); +0x192 clear -> the fixed
`data/opd/skill/ub/p_ub01.opd` (0x821EA2EC) with flags 8. So a copy's axe loads the stock knight's .opd: the copy's
own folder (renamed files) is never asked, and it stays in the stock colours. A fix needs the axe's +0x12C to name the
copy's own .opd before its first update runs ([inferred] the object manager calls vt+8 on a later step, channel +0x20, before
any draw): HoD proxy work (brief in the coordinator's notes folder, `axe_part_proxy_brief.md`).
