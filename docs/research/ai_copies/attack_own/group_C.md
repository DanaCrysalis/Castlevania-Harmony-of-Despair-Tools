# attack own, group C: snip0, succ, wdrag, disk00, cyupa (2026-11-29)

Read in TU2's image (work/re/default_image.bin, capstone over ppc.py's image). Read only: no repo file changed, no game
launched. [seen] = read in the code; [inferred] = not read, a guess. All entries are mode 1 only (`.modes = M1`,
`"modes": OWN_BESIDE`). vt108 = the live vtable's slot +108 (kBaseClasses vtable + 108), read from the image [seen]:
snip0 0x822E3EE8, succ 0x82355E58, wdrag 0x823689C8, disk00 0x822DAD70, cyupa 0x822FDA28.

**Engine needs (all in one place):**
1. cyupa uses the planned start-only condition: `.need_off = 0xF3C8, .need_size = 4, .need_val = 0, .need_ne = true`
   (start only once its decide state's step 0 has run; reason under cyupa). AttackOwn has no need_* fields yet.
2. Nothing else. No class needs a function call, a copy write or `run`. The `.anim` field is -1 everywhere: each
   class's own entry or step 0 plays the animation.
3. OwnWait::kSubs is 2. That is enough: cyupa's state 4 waits in all of its sub-states (no sub entry needed).

Fixes to the ai_copies docs (do not apply, just note them):
- snip0.md "code words": 0x822E46D0 is the shot handler's `mflr`, not a compare. The state 3/5 tests are 0x822E471C
  (`addi r10, r11, -3`, in sub 3's pending pick) and 0x822E47B0 (`cmpwi cr6, r11, 3`, sub 2's animation 2/12).
- succ.md: its walk writes only the state and timers. The kick's own sub-state 0 (0x82357568) zeroes vx, plays
  animation 1 (looped: r5 = 1, forced), faces the player (0x82357260) and sets sub 1. So the engine plays no animation.
  The walk writes neither +0xF430 nor the velocity.
- cyupa.md: the decide state writes only the state and step 0 (0x822FE8FC / 0x822FE900). Each attack's step 0 sets
  +0xF3DC = 0 itself (6: 0x822FF56C; 5 and 7: through 0x822FE9A0). So the engine does not write +0xF3DC. Its own code
  never starts an attack from state 2 (the hop, in the air). It starts 5 and 6 from state 4 too.
- wdrag is listed in enemyai.OWN_TOUCH ("no projectile"), but its breath is an object its vt+108 makes (sub_8249A4C8,
  0x82368B3C). Take it out of OWN_TOUCH when its rows go in.

---

## snip0 (Lerajie): 1 shot from rest, 2 wary shot

Kind AENTER [seen]. The think applies the pending state +0xF3A8 at its end (0x822E4078..0x822E4090, sub_822E40B0).
The entry stores state = pending and pending = -1 (0x822E4658 / 0x822E4650).
- Case 3 (0x822E427C): velocity 0 (std of the zero vector at 0x82931880, 0x822E42A8), +0x120 = 0.0, sub +0xF3AC 0,
  +0xF3B0 2.0, animation 4 or 6 at random.
- Case 5 (0x822E42D4): the same with animation 8 or 10.

The shot handler sub_822E46D0 runs sub-states 0-3:
- Sub 0: the flag +0xF3E8 = 1; its vt+108 makes the arrow, 0x1B4 bytes, sub_824F1B00, handle +0xF3E4.
- Sub 1: holds 2 s, then plays animation +0xF3D0 + 1.
- Sub 2: waits for that animation's first run (+0x49, 0x822E4790).
- Sub 3: waits while the arrow lives. Then, if the pending is -1, it sets pending = 0 (state 3) or 4 (state 5)
  (0x822E471C..0x822E4780).

The gate is pending == -1. Tracking stays open on the pending, then on the busy state, as for fm68 [seen].

Doubts:
- Its rest handler (0x822E4990, which runs before the pending is applied) may overwrite the engine's pending 3 with its
  own 2 or 3 in the same think, as fm68's can [inferred, harmless: tracking ends when the state is not busy].
- Its own wary shot fires only at players in front. The engine's attack 2 doesn't turn it (no `.face`).
- `.ground` on attack 2: the wary state can begin in mid-hop (the wall check). Its entry zeroes the velocity
  [inferred: it is grounded by then]. A refusal there only delays.

```cpp
    // Lerajie: vt+108 sub_822E3EE8 makes its arrow when its flag +0xF3E8 is set (cleared 0x822E3F14, 0x1B4 bytes,
    // sub_824F1B00, handle +0xF3E4). Its think applies its "next state" +0xF3A8 at its end (0x822E4078..0x822E4090,
    // sub_822E40B0: state = pending 0x822E4658, pending -1 0x822E4650): 3 (0x822E427C) / 5 (0x822E42D4) zero its velocity
    // and set sub +0xF3AC 0, +0xF3B0 2.0 and animation 4|6 / 8|10. sub_822E46D0's sub 0 sets the flag (0x822E4944),
    // sub 1 holds 2 s and plays the release, sub 2 waits for its first run (0x822E4790), and sub 3 waits for the arrow,
    // then pending 0 (state 3) or 4 (state 5) (0x822E471C..0x822E4780). Its rest (0) asks for 3 and its wary state (4)
    // for 5. Mode 1: next state 3 from 0 (it faces its target first, as its rest does), next state 5 from 4
    {"snip0", 0x822E3EE8, 2,
     {{.kind = AENTER, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(0),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .w = {{W32(0xF3A8, 3)}}, .ground = true,
       .face = true},
      {.kind = AENTER, .modes = M1, .state_off = 0xF3A4, .atk_state = 5, .busy = B(5), .idle = B(4),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .w = {{W32(0xF3A8, 5)}}, .ground = true}},
     {{0x822E3EFC, 0x396BF3E8u}, {0x822E3F00, 0x894B0000u}, {0x822E3F14, 0x994B0000u}, {0x822E3F60, 0x388001B4u},
      {0x822E3F6C, bl_word(0x822E3F6C, kFnAlloc)}, {0x822E3F88, bl_word(0x822E3F88, 0x824F1B00)},
      {0x822E3FA8, 0x614AF3E4u}, {0x822E3FAC, 0x7D7F512Eu},
      {0x822E3FDC, 0x616BF3A4u}, {0x822E3FE4, 0x2B0B0001u}, {0x822E3FE8, 0x41980084u}, {0x822E3FEC, 0x2B0B0003u},
      {0x822E3FF4, 0x419A0058u}, {0x822E3FF8, 0x2B0B0005u}, {0x822E3FFC, 0x41980020u}, {0x822E4000, 0x419A004Cu},
      {0x822E4044, bl_word(0x822E4044, 0x822E4C78)}, {0x822E4054, bl_word(0x822E4054, 0x822E46D0)},
      {0x822E4074, bl_word(0x822E4074, 0x822E4990)}, {0x822E407C, 0x616BF3A8u}, {0x822E4084, 0x2F0BFFFFu},
      {0x822E4090, bl_word(0x822E4090, 0x822E40B0)},
      // (the entry: its fields, its switch's cases 3 / 5, their stores, the state and pending stores, the animation)
      {0x822E40D4, 0x3B5AF3A8u}, {0x822E40E8, 0x394AF3ACu}, {0x822E40EC, 0x396BF3B0u}, {0x822E4118, 0x60D9F3A4u},
      {0x822E4124, 0x2B090007u}, {0x822E412C, 0x7D2903A6u}, {0x822E4130, 0x2F090000u}, {0x822E413C, 0x405A0140u},
      {0x822E4144, 0x405A0190u}, {0x822E429C, 0x938A0000u}, {0x822E42A4, 0xD00B0000u}, {0x822E42A8, 0xF93F0080u},
      {0x822E42CC, 0x617D0004u}, {0x822E42FC, 0x938A0000u}, {0x822E4300, 0xD00B0000u}, {0x822E4304, 0xF93F0080u},
      {0x822E4328, 0x617D0008u}, {0x822E4650, 0x92FA0000u}, {0x822E4658, 0x7D5FC92Eu},
      {0x822E46B8, bl_word(0x822E46B8, kFnSetAnim)},
      // (the shot: its sub-state field, sub 0's flag store, sub 2's wait, sub 3's pick and pending store)
      {0x822E46E4, 0x3BBDF3ACu}, {0x822E46EC, 0x2B0B0001u}, {0x822E46F8, 0x2B0B0003u}, {0x822E46FC, 0x4198008Cu},
      {0x822E492C, 0x614AF3E8u}, {0x822E4944, 0x7D7F51AEu}, {0x822E4790, 0x896B0049u}, {0x822E4714, 0x39200004u},
      {0x822E471C, 0x394BFFFDu}, {0x822E4770, 0x396BF3A8u}, {0x822E4778, 0x2F0AFFFFu}, {0x822E4780, 0x90EB0000u}}},
```

kOwnWait (new) [seen]: sub 2 of states 3 and 5 waits for the release animation's first run (0x822E4790). No other
state reads +0x49, +0x4A, its frame or its keys (0x822E3FB8..0x822E5C38 scanned).
```cpp
    // Lerajie (sub-state +0xF3AC in states 3 / 5): sub 2 waits for its release animation's first run (0x822E4790)
    {"snip0", {.state_off = 0xF3A4, .wait = B(3) | B(5), .sub_off = 0xF3AC, .sub = {{3, B(2)}, {5, B(2)}}},
     {{0x822E3FDC, 0x616BF3A4u}, {0x822E3FEC, 0x2B0B0003u}, {0x822E3FF4, 0x419A0058u}, {0x822E4000, 0x419A004Cu},
      {0x822E4054, bl_word(0x822E4054, 0x822E46D0)}, {0x822E46E4, 0x3BBDF3ACu}, {0x822E46EC, 0x2B0B0001u},
      {0x822E46F8, 0x2B0B0003u}, {0x822E46FC, 0x4198008Cu}, {0x822E4790, 0x896B0049u}}},
```
```python
    "snip0": {"state_off": 0xF3A4, "wait": [3, 5], "sub_off": 0xF3AC, "subs": {3: [2], 5: [2]},
              "where": "its two shots (after it lets the arrow go)"},
```
ATTACK_OWN. release 2 = the arrow made one think after the entry [inferred: it is let go ~120 frames later]. lasts is
[inferred]: 1 + 120 hold + the release and recovery animations + the arrow's flight, capped at 300 by the engine.
```python
    "snip0": ({"what": "starts its own shot: it turns to the player, stops and draws (animation 4 or 6), holds 2 s, "
                       "lets its own arrow go (its voice and sound), recovers, then waits until the arrow is gone",
               "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 2, "projectile": "arrow", "ground": True,
               "face": True, "stands": True, "lasts": 200, "waits": True,
               "start": "only while it rests (not while it hops, is wary, attacks, is hurt or in the air)"},
              {"what": "starts its own wary shot: it stops and draws (animation 8 or 10), holds 2 s, lets its own "
                       "arrow go, recovers, waits until the arrow is gone, then is wary again",
               "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 2, "projectile": "arrow", "ground": True,
               "stands": True, "lasts": 200, "waits": True,
               "start": "only while it is wary (after its hop hit a wall; not while it rests, hops, attacks or is "
                        "hurt); it does not turn first"}),
```
Script (basegame_snip0.json):
- In rest__loop, replace `pass_own = 0   # attack own 1 (its own attack: ...)         # state 3: draws (animation 4
  or 6), holds 2 s, shoots its own arrow` with `goto shot   # state 3: its own shot (attack own 1)`. Delete the
  `goto rest` after it.
- In wary__loop, replace the `pass_own = 0   # attack own 2 (...)` line with `goto wary_shot   # state 5: its own
  wary shot (attack own 2)`.
- Add these two states, so `anim 0` / `anim 12` don't cut the draw (subs 0-1 are not in the wait mask):
```
state shot:                      # state 3, its own code (attack own 1): draws, holds 2 s, shoots, waits for the arrow
    attack own 1
    wait 2.5
    goto rest

state wary_shot:                 # state 5, its own code (attack own 2): the same, then wary again
    attack own 2
    wait 2.5
    misses = 0
    goto wary__loop
```

---

## succ (Yorick): 1 kick

Kind ASTATE [seen]. The walk's pick (0x82357914..0x82357968) needs:
- on the ground: sub_82240348(obj, 1, 0) == 0 at 0x823578E0;
- its cooldown +0xF440 <= 0;
- the box and the rolls.

The pick stores, in order: +0xF428 1.0, +0xF440 0.5, sub +0xF414 0, +0xF420 0.0, state 3 (4 for its other attack).

State 3 (0x82357294):
- Sub 0 (0x82357568): vx 0, +0xF40C 0.0, animation 1 (looped, forced: r4 1, r5 1, r6 0, r7 1, 0x82357594), sub 1,
  then it faces the player (kFnFaceTo, 0x82357260).
- Sub 1: at frame > 5 with +0xF430 == 0: its kick sound 0xAA and its skull (sub_82358960, its own 0x90-byte object),
  then +0xF430++. At animation 1's cycle end (+0x4A, 0x8235740C): state 1, animation 0, sub 0, +0xF430 0.

So: the walk's stores, from state 1, on the ground. No animation of the engine's, and no `.face` (sub 0 turns it).
The skull is made in the think, not in vt+108 (vt+108 0x82355E58 only sets state 6 from the skull object it tracks
[seen in the doc, not re-read]).
```cpp
    // Yorick, the kick: its walk (state 1, on the ground, 0x823578E0) picks it (0x82357914..0x82357968): +0xF428 1.0,
    // +0xF440 0.5, sub +0xF414 0, +0xF420 0.0, state 3. State 3's sub 0 (0x82357568) zeroes vx, plays anim 1 (looped)
    // and faces the player (0x82357260). Sub 1 kicks its skull at frame > 5 (0x823572CC, sub_82358960, sound 0xAA) and
    // ends at anim 1's cycle end (0x8235740C): state 1. Mode 1: the walk's stores, from 1, on the ground
    {"succ", 0x82355E58, 1,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(1),
       .w = {{W32(0xF428, 0x3F800000u), W32(0xF440, 0x3F000000u), W32(0xF414, 0), W32(0xF420, 0), W32(0xF3A4, 3)}},
       .ground = true}},
     {{0x82356BE8, 0x3B39F3A4u}, {0x82356BF8, 0x2B0B0001u}, {0x82356C00, 0x419A0A28u}, {0x82356C04, 0x2B0B0003u},
      {0x82356C0C, 0x419A0688u}, {0x82356C10, 0x2B0B0005u}, {0x82356C14, 0x4198048Cu},
      // (the walk's pick: its ground test, its stores and the constants they load, its state store)
      {0x823578E0, bl_word(0x823578E0, 0x82240348)}, {0x8235762C, 0xC3D8F5C4u}, {0x82357864, 0x615BF440u},
      {0x823578F0, 0x7FDFDA14u}, {0x82357918, 0xC018F4DCu}, {0x82357924, 0x616BF428u}, {0x8235792C, 0x7C1F5D2Eu},
      {0x8235793C, 0xC018FD38u}, {0x82357944, 0xD01E0000u}, {0x82357940, 0x616BF414u}, {0x82357950, 0x7EFF592Eu},
      {0x82357948, 0x614AF420u}, {0x82357954, 0x7FDF552Eu}, {0x82357968, 0x39200003u}, {0x82357960, 0x91390000u},
      {0x82102FDC, 0x3F800000u}, {0x82103838, 0x3F000000u}, {0x821030C4, 0x00000000u},
      // (the kick: sub 0's velocity store, animation and turn; sub 1's frame test, the skull, its cycle-end wait, the
      // state 1 store)
      {0x82357298, 0x3B5AF414u}, {0x823572A0, 0x2B0B0001u}, {0x823572A4, 0x419802C4u}, {0x82357570, 0xD03F0080u},
      {0x82357580, 0x38A00001u}, {0x82357584, 0x38800001u}, {0x82357594, bl_word(0x82357594, kFnSetAnim)},
      {0x8235759C, 0x917A0000u}, {0x823575A0, 0x4BFFFCB8u}, {0x82357260, bl_word(0x82357260, kFnFaceTo)},
      {0x823572CC, 0x2F0B0005u}, {0x823573F4, bl_word(0x823573F4, 0x82358960)}, {0x8235740C, 0x896B004Au},
      {0x8235752C, 0x39600001u}, {0x82357538, 0x91790000u}}},
```
kOwnWait (new) [seen]: states 3 (the kick) and 4 (its other attack, 0x823570C0) both wait for animation 1's cycle end.
States 1, 2 and 6 read none (scanned).
```cpp
    // Yorick: states 3 (its kick) and 4 (its attack) wait for animation 1's cycle end (0x8235740C, 0x823570C0)
    {"succ", {.state_off = 0xF3A4, .wait = B(3) | B(4)},
     {{0x82356BE8, 0x3B39F3A4u}, {0x82356C04, 0x2B0B0003u}, {0x82356C0C, 0x419A0688u}, {0x82356C10, 0x2B0B0005u},
      {0x82356C14, 0x4198048Cu}, {0x8235740C, 0x896B004Au}, {0x823570C0, 0x896B004Au}}},
```
```python
    "succ": {"state_off": 0xF3A4, "wait": [3, 4], "where": "its kick and its attack"},
```
```python
    "succ": ({"what": "starts its own kick: it stops, turns to the player and plays animation 1; at its 6th frame it "
                      "kicks its own skull ahead (its kick sound), then walks on when the animation ends",
              "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 7, "projectile": "skull", "ground": True,
              "stands": True, "lasts": 40, "waits": True,
              "start": "only while it walks (not while it attacks, kicks, backs off or is in the air)"},),
```
release 7 and lasts 40 are [inferred]: 1 think + frame 6; the length of animation 1 was not read.

Script: in `state kick:` replace `pass_own = 0   # attack own 1 (...)` with `attack own 1   # state 3: its own kick
(the skull at frame 6)`. Then add `wait 0.7` before its `goto walk_in`: `anim 0` would be ignored anyway while state 3
runs, by the new wait mask.

---

## wdrag (White Dragon): 1 breath, 2 swing

Kind ASTATE [seen]. Its watch (state 2, 0x82368C48) checks the defeated byte +0xFCEC, then sways and checks the room.
Every 2 s (+0xFA70) its pick sub_8236BD68 runs (0x82368CC8). On a pick it stores:
- +0xFA64 = the pick;
- the repeat count +0xFA6C (+1 or 1);
- the state: 3 for pick 0, 4 for pick 1 (0x82368D34);
- +0xFA68 = the pick;
- sub +0xF3A8 = 0 (0x82368D48);
- +0xFA70 = 0.0 (0x82368D54).

States 3 and 4 return 0 when done. Then the think sets state 2 and +0xFA70 = -1.0 (0x82368C04..0x82368C14, 0x82368D7C).

The breath (0x823697A8):
- Sub 0 (0x82369B4C) sets its timer +0xFA74 itself and sub 1.
- Sub 1 aims about 1 s, then turns the breath on (+0x170 = 1, 0x82369B10).
- Sub 2 ends after 1.5 s (0x821C67C8): breath off, done.

The breath object is made once, by vt+108 while the state is 0 (its set-up, 0x82368AB8..0x82368B50, handle +0xFCE8):
there is no gate in vt+108.

The swing (0x82369D90) runs sub-states 0-7 of +0xF3A8. Sub 2 waits for its animation's first run 3 times
(+0x49, 0x8236A45C; count +0xFA78).

Writes: the sub-state, the timer and the state, in its own order. +0xFA64/+0xFA68/+0xFA6C are left out on purpose:
they steer only its own next pick (the repeat penalty). Its count update is conditional (+1 or 1), which writes cannot
copy. So an attack the engine starts does not count toward its own repeat penalty. The roll chance is not touched
either.

Doubt: its own pick needs a player in its room (sub_8236BCB8). The engine does not check that [inferred: the head
aims at its target point regardless]. Not ground, no `.still`: it is a fixed head with no collision of its own [seen
in the doc: sub_82369548 / sub_8236AD18 move only the neck].
```cpp
    // White Dragon: its watch (state 2, 0x82368C48) picks every 2 s (sub_8236BD68, 0x82368CC8): state 3 (its breath) or
    // 4 (its neck swing) (0x82368D28..0x82368D34), sub +0xF3A8 0 (0x82368D48), +0xFA70 0.0 (0x82368D54); its repeat
    // count / last pick (+0xFA6C, +0xFA68) only steer its own next pick: not written. Its breath object is made once by
    // vt+108 sub_823689C8 in state 0 (0x82368AC0, sub_8249A4C8, handle +0xFCE8). The breath's state (sub_823697A8) turns
    // it on after its 1 s aim (0x82369B10), off after 1.5 s (0x82369898), and is done. Both attacks end in state 2
    // (0x82368C10). Mode 1: those stores, from 2
    {"wdrag", 0x823689C8, 2,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(2),
       .w = {{W32(0xF3A8, 0), W32(0xFA70, 0), W32(0xF3A4, 3)}}},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 4, .busy = B(4), .idle = B(2),
       .w = {{W32(0xF3A8, 0), W32(0xFA70, 0), W32(0xF3A4, 4)}}}},
     {{0x82368AB8, 0x616BF3A4u}, {0x82368AC0, 0x2B0B0000u}, {0x82368AC4, 0x409A0090u}, {0x82368AD4, 0x388001B0u},
      {0x82368ADC, bl_word(0x82368ADC, kFnAlloc)}, {0x82368B3C, bl_word(0x82368B3C, 0x8249A4C8)},
      {0x82368B4C, 0x616BFCE8u}, {0x82368B50, 0x7C7F592Eu},
      // (the think: its switch, states 3 / 4 and their return to 2 with +0xFA70 -1.0)
      {0x82368B7C, 0x3BBDF3A4u}, {0x82368B84, 0x2B0B0001u}, {0x82368B90, 0x2B0B0003u}, {0x82368B94, 0x419800B4u},
      {0x82368B98, 0x419A0084u}, {0x82368B9C, 0x2B0B0005u}, {0x82368BA0, 0x41980010u},
      {0x82368BCC, bl_word(0x82368BCC, 0x82369D90)}, {0x82368C38, bl_word(0x82368C38, 0x823697A8)},
      {0x82368C08, 0x39200002u}, {0x82368C10, 0x913D0000u}, {0x82368C14, 0xC00B0004u}, {0x82368D78, 0x614AFA70u},
      {0x82368D7C, 0x7C1F552Eu}, {0x82368C4C, 0x616BFCECu},
      // (the watch's pick: its stores)
      {0x82368CA8, 0x3BDEFA70u}, {0x82368CC8, bl_word(0x82368CC8, 0x8236BD68)}, {0x82368D28, 0x39600004u},
      {0x82368D30, 0x39600003u}, {0x82368D34, 0x917D0000u}, {0x82368D44, 0x616BF3A8u}, {0x82368D48, 0x7D5F592Eu},
      {0x82368D50, 0xC00B30C4u}, {0x82368D54, 0xD01E0000u}, {0x821030C4, 0x00000000u},
      // (the breath's sub-state 0 and its timer, the breath on / off; the swing's sub-state 0)
      {0x82369840, 0x3B9CF3A8u}, {0x82369848, 0x2B0B0001u}, {0x8236984C, 0x41980300u}, {0x82369D54, 0x616BFA74u},
      {0x82369D60, 0x7C3F5D2Eu}, {0x82369D78, 0x937C0000u}, {0x82369B10, 0x9B6B0170u}, {0x82369898, 0x9B6B0170u},
      {0x8236A024, 0x3B18F3A8u}, {0x8236A02C, 0x2B0B0001u}, {0x8236A030, 0x41980794u}}},
```
kOwnWait (new) [seen]: in the swing, sub 2 waits for 3 first runs (0x8236A45C). The breath's sub 1 replays
animation 1 when its first run ends (0x82369B24), so it moves on by its timer and is no wait. Doubt: swing sub 6
compares the sprite's animation time (+0x68, 0x8236A064) and was not followed [inferred: no wait].
```cpp
    // White Dragon (sub-state +0xF3A8 in state 4): its swing's sub 2 counts 3 first runs (0x8236A45C)
    {"wdrag", {.state_off = 0xF3A4, .wait = B(4), .sub_off = 0xF3A8, .sub = {{4, B(2)}}},
     {{0x82368B7C, 0x3BBDF3A4u}, {0x82368B9C, 0x2B0B0005u}, {0x82368BA0, 0x41980010u},
      {0x82368BCC, bl_word(0x82368BCC, 0x82369D90)}, {0x8236A024, 0x3B18F3A8u}, {0x8236A038, 0x2B0B0003u},
      {0x8236A03C, 0x41980418u}, {0x8236A45C, 0x896B0049u}}},
```
```python
    "wdrag": {"state_off": 0xF3A4, "wait": [4], "sub_off": 0xF3A8, "subs": {4: [2]}, "where": "its neck swing"},
```
```python
    "wdrag": ({"what": "starts its own breath: its head aims near the player for about 1 s, then its own breath "
                       "streams for 1.5 s", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 61,
               "projectile": "breath", "lasts": 152,
               "start": "only while it watches (not while it attacks or once defeated)"},
              {"what": "starts its own neck swing: its head swings at the player in several quick phases",
               "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": None, "projectile": None, "lasts": 180,
               "waits": True, "start": "only while it watches (not while it attacks or once defeated)"}),
```
release 61 is [seen] approximately (sub 1's ~1 s, the doc's figure). lasts 152 is [inferred] for the breath; lasts 180
is [inferred] for the swing (not timed). Remove "wdrag" from OWN_TOUCH.

Script: in `state breath:`, replace `pass_own = 0   # attack own 1 (...)` with `attack own 1   # state 3: its own
breath`, then `wait 2.6` before `goto cool`. In `state swing:`, replace with `attack own 2   # state 4: its own neck
swing`, then `wait 3` before `goto cool`.

---

## disk00 (Disc Armor): 1 throw

Kind AENTER [seen]. The think applies the request +0xF3A8 before the state handler (0x822DAE58..0x822DAE68,
sub_822DAEF0). The entry, for every request:
- zeroes the velocity (0x822DAF94);
- stores state = request and request = -1 (0x822DB10C / 0x822DB104).

Case 3 (0x822DB090) sets sub +0xF3AC 0 and plays animation 2 (0x822DB168). It faces the target (0x822DB088
sub_822DC058).

The throw (sub_822DB568):
- Sub 0 waits for key 0x15 of its animation (0x822DB7C4 / 0x822DB7CC), then sets the throw request +0xF3C4 = 1 and
  sub 1. Its vt+108 makes the disc: 0x1EC bytes, sub_824AE210, handle +0xF3C0.
- Sub 1 waits for the disc's return (+0x194), then plays animation 3, frees the disc, sound 0xC5, sub 2.
- Sub 2 waits for the first run (0x822DB5A4), then, if the request is -1, stores request 0 (the guard), or 0 / 2 by
  its roll (0x822DB5E0..0x822DB618).

Mode 1: request 3 from states 0, 1 and 2, as each of them asks.

Doubt: its stand, walk and backing handlers write their requests unchecked (as fm68's). One may overwrite the engine's
3 in the same think [inferred, harmless].
```cpp
    // Disc Armor: vt+108 sub_822DAD70 makes its disc on its throw request +0xF3C4 (cleared 0x822DAD9C, 0x1EC bytes,
    // sub_824AE210, handle +0xF3C0). Its think applies its "next state" +0xF3A8 first (0x822DAE58..0x822DAE68,
    // sub_822DAEF0: velocity 0 0x822DAF94; state = request 0x822DB10C, request -1 0x822DB104); 3 (0x822DB090) sets sub
    // +0xF3AC 0, anim 2 and faces its target (0x822DB088). sub_822DB568: sub 0 sets the request at key 0x15
    // (0x822DB7C4..0x822DB7E4), sub 1 waits for the disc's return, catches it (anim 3, sound 0xC5), and sub 2 at the
    // anim's first run (0x822DB5A4) asks for 0 or 2 (0x822DB618). Its states 0 / 1 / 2 ask for 3. Mode 1: next
    // state 3, from 0 / 1 / 2
    {"disk00", 0x822DAD70, 1,
     {{.kind = AENTER, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(0) | B(1) | B(2),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .w = {{W32(0xF3A8, 3)}}, .ground = true}},
     {{0x822DAD84, 0x396BF3C4u}, {0x822DAD88, 0x894B0000u}, {0x822DAD9C, 0x994B0000u}, {0x822DADE0, 0x388001ECu},
      {0x822DADEC, bl_word(0x822DADEC, kFnAlloc)}, {0x822DAE08, bl_word(0x822DAE08, 0x824AE210)},
      {0x822DAE28, 0x614AF3C0u}, {0x822DAE2C, 0x7D7F512Eu},
      {0x822DAE58, 0x616BF3A8u}, {0x822DAE60, 0x2F0BFFFFu}, {0x822DAE68, bl_word(0x822DAE68, 0x822DAEF0)},
      {0x822DAE78, 0x616BF3A4u}, {0x822DAE80, 0x2B0B0001u}, {0x822DAE84, 0x41980044u}, {0x822DAE88, 0x2B0B0003u},
      {0x822DAE8C, 0x4198002Cu}, {0x822DAE90, 0x419A001Cu}, {0x822DAEB0, bl_word(0x822DAEB0, 0x822DB568)},
      {0x822DAEC0, bl_word(0x822DAEC0, 0x822DB318)}, {0x822DAED0, bl_word(0x822DAED0, 0x822DB180)},
      // (the entry: its fields, its switch's case 3, its stores, the state and request stores, the animation)
      {0x822DAF08, 0x3B7BF3ACu}, {0x822DAF60, 0x3B39F3A8u}, {0x822DAF90, 0x2B0B0007u}, {0x822DAF94, 0xF95F0080u},
      {0x822DAF9C, 0x7D6903A6u}, {0x822DAFA0, 0x2F0B0000u}, {0x822DAFAC, 0x405A00E4u}, {0x822DB090, 0x935B0000u},
      {0x822DB094, 0x3BA00002u}, {0x822DB098, 0x4BFFFFECu}, {0x822DB088, bl_word(0x822DB088, 0x822DC058)},
      {0x822DB104, 0x92D90000u}, {0x822DB10C, 0x916A0000u}, {0x822DB168, bl_word(0x822DB168, kFnSetAnim)},
      // (the throw: its sub-state field, sub 0's key and request store, sub 2's wait and its request stores)
      {0x822DB580, 0x3BBDF3ACu}, {0x822DB588, 0x2B0B0001u}, {0x822DB58C, 0x41980214u}, {0x822DB594, 0x2B0B0003u},
      {0x822DB7C4, bl_word(0x822DB7C4, 0x823D4098)}, {0x822DB7CC, 0x2B0B0015u}, {0x822DB7DC, 0x614AF3C4u},
      {0x822DB7E4, 0x7D7F51AEu}, {0x822DB5A4, 0x896B0049u}, {0x822DB5D0, 0x2F0AFFFFu}, {0x822DB610, 0x2F09FFFFu},
      {0x822DB618, 0x914B0000u}}},
```
kOwnWait (new) [seen]: sub 0 waits on key 0x15 of animation 2 (another animation freezes it there). Sub 2 waits for
animation 3's first run. Sub 1 waits on the disc only. The walk's key read (0x822DB40C) only syncs its speed. The
other key reads are in its dying state (0x822DB8A0..).
```cpp
    // Disc Armor (sub-state +0xF3AC in state 3): sub 0 waits on key 0x15 of anim 2 (0x822DB7C4: another animation
    // freezes it), sub 2 on anim 3's first run (0x822DB5A4)
    {"disk00", {.state_off = 0xF3A4, .wait = B(3), .sub_off = 0xF3AC, .sub = {{3, B(0) | B(2)}}},
     {{0x822DAE78, 0x616BF3A4u}, {0x822DAE88, 0x2B0B0003u}, {0x822DAE90, 0x419A001Cu},
      {0x822DAEB0, bl_word(0x822DAEB0, 0x822DB568)}, {0x822DB580, 0x3BBDF3ACu}, {0x822DB588, 0x2B0B0001u},
      {0x822DB58C, 0x41980214u}, {0x822DB594, 0x2B0B0003u}, {0x822DB7C4, bl_word(0x822DB7C4, 0x823D4098)},
      {0x822DB7CC, 0x2B0B0015u}, {0x822DB5A4, 0x896B0049u}}},
```
```python
    "disk00": {"state_off": 0xF3A4, "wait": [3], "sub_off": 0xF3AC, "subs": {3: [0, 2]}, "freezes": True,
               "where": "its disc throw and its catch"},
```
```python
    "disk00": ({"what": "starts its own disc throw: it stops, turns to the player and plays animation 2; its own disc "
                        "flies out at frame 21 and comes back, it catches it (animation 3, its catch sound), then "
                        "stands or backs away as its own roll says", "modes": OWN_BESIDE, "anim": None, "loop": 0,
                "release": 22, "projectile": "disc", "ground": True, "stands": True, "lasts": 150, "waits": True,
                "freezes": True,
                "start": "only while it stands, walks or backs away (not while it throws, is dying or in the air)"},),
```
release 22 is [seen] approximately (key 21 plus one think). lasts 150 is [inferred]: the disc's flight was not timed.

Script: in `state throw:`, replace `pass_own = 0   # attack own 1 (...)` with `attack own 1   # state 3: its own
throw, the disc's flight and its catch`. Then replace `goto caught` with `wait 2.5` and `goto stand`. Its own sub 2
picks the next state itself (request 0 or 2), and the `caught` state's own roll would be a second, different pick.

---

## cyupa (Cave Troll): 1 close attack, 2 leap, 3 flail

Kind ASTATE [seen]. The think's jump table is at 0x821DF038 (halfwords, base 0x822FE234): 3 decide 0x822FE6AC,
4 turn 0x822FE9A8, 5 leap 0x822FEC8C, 6 close attack 0x822FF3B4, 7 flail 0x822FF594.

Decide:
- Step 0 (0x822FE908): vx 0, second list shown, first hidden, second-list animation 4, step 1 (0x822FE994), timer
  +0xF3DC 0.
- Step 1 (after 0.1 s): picks 7, 6 or 5 (or 4 or 2). It stores only state = N (0x822FE8FC) and step +0xF3C8 = 0
  (0x822FE900).

Each attack's step 0 does its own set-up:
- 6 (0x822FF418): faces both lists, vx 0 (0x822FF558), +0xF3DC 0 (0x822FF56C), second-list animation 3, step 1,
  +0xF400 0.
- 5 (0x822FF1AC): clears its spin, faces, vx 0 (0x822FF31C), first-list animation 5 (0x822FF36C), first list shown,
  step 1, +0xF3DC 0.
- 7 (0x822FF90C): faces, second list hidden, first-list animation 3 looped (0x822FFA94), first shown, step 1
  (0x822FFACC), +0xF3DC 0 (0x822FE998).

How each ends:
- The close attack ends in its vt+108: step 2 after 1 s gives step 0 and state 3 (0x822FDB8C..0x822FDB94). Its vt+108
  also makes the hit object in step 1 after 0.5 s (0x330 bytes, 0x822FDC98) and sets +0xF41C.
- The leap ends at its landing: state 3, step 0 (0x822FEE0C..0x822FEE18).
- The flail ends at 0x822FF6B0..0x822FF6BC: state 3, step 0, +0xF414 0, +0xF3D8 0.

Mode 1: step 0, state N, from 3 only. Its own code starts them only from 3 and from 4's step 1. The hop (2) is in the
air. From 4 (or from 3 before decide's step 0 has run) the first list may still be shown and the second hidden, and the
close attack plays on the second list only.

Hence the start-only need: step +0xF3C8 != 0, i.e. decide's step 0 has set up its lists [seen; the visibility harm is
inferred]. This also matches its own wait: it picks only at step 1.

Not copied: its distance rules and the leap's sweep test (sub_823004C0, 60 px clear on both sides). Doubt: a leap
started next to a wall springs back (vx = side x -60) into it [inferred: its own collision stops it].
```cpp
    // Cave Troll: its think's table (0x821DF038, base 0x822FE234): decide (3, 0x822FE6AC) picks at step 1 by distance
    // and stores state N (0x822FE8FC) and step +0xF3C8 0 (0x822FE900); each attack's step 0 faces it, stops it and plays
    // its animation itself (6 0x822FF418, 5 0x822FF1AC, 7 0x822FF90C). 6: vt+108 sub_822FDA28 makes its hit object
    // after 0.5 s (0x822FDC98, flag +0xF41C) and ends it in state 3 (0x822FDB94); 5: the leap ends at its landing
    // (0x822FEE14); 7: the flail ends at 0x822FF6BC. Mode 1: step 0, state N, from 3 once its step 0 has run (need:
    // +0xF3C8 != 0, its lists set up), on the ground
    {"cyupa", 0x822FDA28, 3,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 6, .busy = B(6), .idle = B(3),
       .w = {{W32(0xF3C8, 0), W32(0xF3A4, 6)}}, .ground = true,
       .need_off = 0xF3C8, .need_size = 4, .need_val = 0, .need_ne = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 5, .busy = B(5), .idle = B(3),
       .w = {{W32(0xF3C8, 0), W32(0xF3A4, 5)}}, .ground = true,
       .need_off = 0xF3C8, .need_size = 4, .need_val = 0, .need_ne = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 7, .busy = B(7), .idle = B(3),
       .w = {{W32(0xF3C8, 0), W32(0xF3A4, 7)}}, .ground = true,
       .need_off = 0xF3C8, .need_size = 4, .need_val = 0, .need_ne = true}},
     {{0x822FE1F8, 0x3AF7F3A4u}, {0x822FE1FC, 0x6176F3C8u}, {0x822FE204, 0x2B0B000Au}, {0x822FE214, 0x398CF038u},
      {0x822FE21C, 0x3D808230u}, {0x822FE220, 0x398CE234u}, {0x821DF03C, 0x00CC0478u}, {0x821DF040, 0x07740A58u},
      {0x821DF044, 0x11801360u},
      // (decide: its step test, its picks' states and their stores, its step 0's step 1)
      {0x822FE6B4, 0x2B0B0001u}, {0x822FE6B8, 0x41980250u}, {0x822FE784, 0x39600007u}, {0x822FE798, 0x39600006u},
      {0x822FE7F0, 0x39600005u}, {0x822FE8F8, 0x39400000u}, {0x822FE8FC, 0x91770000u}, {0x822FE900, 0x915E0000u},
      {0x822FE994, 0x915E0000u}, {0x822FE99C, 0x616BF3DCu}, {0x822FE9A0, 0x7FDF5D2Eu},
      // (6: step 0's stores; vt+108's state / step tests, its hit object, its end in state 3)
      {0x822FF3B4, 0x7D7FB02Eu}, {0x822FF3BC, 0x2B0B0001u}, {0x822FF3C0, 0x41980058u}, {0x822FF558, 0xD3DF0080u},
      {0x822FF564, 0x915C0000u}, {0x822FF568, 0x38800003u}, {0x822FF56C, 0x7FDF5D2Eu}, {0x822FDA68, 0x3BBDF3A4u},
      {0x822FDA80, 0x2B0B0005u}, {0x822FDA84, 0x419A02A8u}, {0x822FDA88, 0x2B0B0006u}, {0x822FDA94, 0x3B7BF3C8u},
      {0x822FDA9C, 0x2F0B0001u}, {0x822FDAA4, 0x2F0B0002u}, {0x822FDC08, 0x610BF41Cu}, {0x822FDC90, 0x38800330u},
      {0x822FDC98, bl_word(0x822FDC98, kFnAlloc)}, {0x822FDB8C, 0x39600003u}, {0x822FDB90, 0x92FB0000u},
      {0x822FDB94, 0x917D0000u},
      // (5: step 0's stores and animation, its landing's end; vt+108's step tests and its hit object)
      {0x822FEC94, 0x2B0B0001u}, {0x822FEC98, 0x41980514u}, {0x822FF31C, 0xD3DF0080u},
      {0x822FF36C, bl_word(0x822FF36C, kFnSetAnim)}, {0x822FF3A8, 0x616BF3DCu}, {0x822FF3AC, 0x915C0000u},
      {0x822FEE0C, 0x39600003u}, {0x822FEE14, 0x91770000u}, {0x822FEE18, 0x915C0000u}, {0x822FDD30, 0x3B5AF3C8u},
      {0x822FDD38, 0x2F0B0003u}, {0x822FDD40, 0x2F0B0004u}, {0x822FE03C, 0x38800330u},
      {0x822FE044, bl_word(0x822FE044, kFnAlloc)},
      // (7: step 0's animation and step store, its end in state 3)
      {0x822FF59C, 0x2B0B0001u}, {0x822FF5A0, 0x4198036Cu}, {0x822FFA8C, 0x38800003u},
      {0x822FFA94, bl_word(0x822FFA94, kFnSetAnim)}, {0x822FFACC, 0x91590000u}, {0x822FFAD0, 0x4BFFEEC8u},
      {0x822FF6B0, 0x39400003u}, {0x822FF6BC, 0x91570000u}}},
```
kOwnWait (new) [seen]: these are the only first-sprite reads of +0x49 in its think (0x822FE234..0x822FFF44 scanned).
Its second-list animations are waited on through vtable calls, which the engine's `anim` does not touch.
- State 4 step 1: first-list animation 2 (0x822FE9CC).
- State 5 step 1: animation 5 (0x822FF03C).
- State 7 step 1: animation 3 (0x822FF6F8).

State 4 waits in all of its steps (step 0 lasts a single think). That fits OwnWait::kSubs = 2.
```cpp
    // Cave Troll (step +0xF3C8): its turn (4) waits for first-list anim 2's first run (0x822FE9CC); step 1 of the leap
    // (5) and the flail (7) for anim 5's and anim 3's (0x822FF03C, 0x822FF6F8)
    {"cyupa", {.state_off = 0xF3A4, .wait = B(4) | B(5) | B(7), .sub_off = 0xF3C8, .sub = {{5, B(1)}, {7, B(1)}}},
     {{0x822FE1F8, 0x3AF7F3A4u}, {0x822FE1FC, 0x6176F3C8u}, {0x822FE204, 0x2B0B000Au}, {0x822FE214, 0x398CF038u},
      {0x822FE21C, 0x3D808230u}, {0x822FE220, 0x398CE234u}, {0x821DF040, 0x07740A58u}, {0x821DF044, 0x11801360u},
      {0x822FE9B0, 0x2B0B0001u}, {0x822FE9CC, 0x896B0049u}, {0x822FEC94, 0x2B0B0001u}, {0x822FEC9C, 0x419A0384u},
      {0x822FF03C, 0x896B0049u}, {0x822FF59C, 0x2B0B0001u}, {0x822FF5A4, 0x419A0124u}, {0x822FF6F8, 0x896B0049u}}},
```
```python
    "cyupa": {"state_off": 0xF3A4, "wait": [4, 5, 7], "sub_off": 0xF3C8, "subs": {5: [1], 7: [1]},
              "where": "its turn, its leap's wind-up and its flail's wind-up"},
```
```python
    "cyupa": ({"what": "starts its own close attack: it stops and turns to the player (animation 3); 0.5 s in (0.3 s "
                       "on Hard) its own hit box appears just ahead of it for 1 s", "modes": OWN_BESIDE, "anim": None,
               "loop": 0, "release": None, "projectile": None, "ground": True, "stands": True, "lasts": 92,
               "start": _CYUPA_START},
              {"what": "starts its own leap: it winds up (animation 5), leaps straight up, stops in the air and spins "
                       "toward the player with its own hit box at its head for 0.8 s, springs back and falls, landing "
                       "with its sound", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": None,
               "projectile": None, "ground": True, "lasts": 170, "waits": True, "start": _CYUPA_START},
              {"what": "starts its own flail: it stops, turns to the player, winds up (animation 3), flails about "
                       "2 s, then 2 s more with a sound every 0.25 s and dust", "modes": OWN_BESIDE, "anim": None,
               "loop": 0, "release": None, "projectile": None, "ground": True, "stands": True, "lasts": 270,
               "waits": True, "start": _CYUPA_START}),
```
with, above ATTACK_OWN:
```python
_CYUPA_START = ("only while it stands deciding, after a landing or an attack (not while it hops, turns, attacks or "
                "dies); it turns to the player itself")
```
lasts are [inferred]: close attack 1 + 30 + 60 frames [seen as timers]; leap and flail from the doc's timers plus
untimed animations.

Script: in `state grab:`, replace `pass_own = 0   # attack own 1 (...)` with `attack own 1   # state 6: its own
close attack`. In `state leap:`, replace with `attack own 2   # state 5: its own leap`. In `state flail:`, replace with
`attack own 3   # state 7: its own flail`. The following `*_wait` states already wait about as long, and its own code
returns it to state 3 itself.

---

## Open doubts (all minor)

- lasts / release figures marked [inferred] (animation lengths not read).
- Copy scripts beside its own AI: its own think picks attacks too (mode 1). The engine only adds the AI's picks.
- wdrag's swing sub 6 (+0x68 time compare) was not followed.
