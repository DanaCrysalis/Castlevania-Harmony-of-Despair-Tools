# attack own, group D: grasha, majo, maze, minoHD (2026-11-29, helper, read-only)

Read in TU2's image (tools/ppc.py + the recompiled C). [seen] unless marked [inferred]. All entries mode 1 only (`.modes = M1`,
`"modes": OWN_BESIDE`). vt108 = vtable + 0x6C, read from the image: grasha 0x82320A40 (0x821E42A4), majo 0x822E7EB0
(0x821E390C), maze 0x82331BE8 (0x821E4704), minoHD 0x82337340 (0x821E486C). Animation lengths from the opd
(enemymaker.enemy_anim_lengths). New engine fields used: `need_off/need_size/need_val/need_ne` (maze only).

---------------------------------------------------------------------------------------------------------------------
## grasha (Glasya Labolas): attack own 1 = its beam

Summary: its idle (state 1) starts the beam at an idle loop's end (pick 2, player ahead): 0x823212D0..0x82321344 stores
state +0xF3A4 = 6 (0x8232130C), +0xF3DC = 0.0 (f31, 0x821030C4 = 0.0; 0x82321310), step +0xF3D0 = 0 (r18 = 0,
0x82321338) and 8 bytes at +0xF3C8 = {+0xF3E0 (its facing, +-1.0, rewritten at every think start 0x82320DDC), 0.0}
(0x82321340). State 6 (0x82321E3C): step 0 vx = 0 (0x82321EF4), anim 17 looped, step 1; step 1 counts anim 17's cycle
ends in +0xF3E4 (> 5: anim 18, step 2); step 2 at 18's cycle end anim 19, step 3. Steps 3-4 are in vt108: step 3
(0x82320B90) aims the beam object +0xFEBC (made once in state 0, 0x82320AE8) from its facing and switches it on
(+0x17C = 1, 0x82320D58), step 4; step 4 (0x82320B20) +0xF3DC += dt x 60 until > 100 (0x821C4464), then beam off, anim 10,
step 0, state 1 (0x82320B7C..0x82320B88): the return.
Correction to grasha.md: the "noted spot" is not the player: +0xF3C8 is {facing, 0} and the beam copies it by value only
at its construction (sub_824AB048 reads r6 at once, 0x824AB0BC); nothing reads +0xF3C8 in state 6 (state 2, never
entered, uses it as a velocity). The beam aims from +0xF3E0 in vt108 step 3. Writing it anyway copies its own entry.
Timing: 1 + 6 x 8 (anim 17) + 4 (18) + ~1 + 100 = ~154 frames; beam on at ~frame 53.

```cpp
    // Glasya Labolas, its beam: vt+108 sub_82320A40 runs state 6 (+0xF3A4) steps 3-4 (+0xF3D0): step 3 aims its beam
    // object +0xFEBC (made in its state 0, sub_824AB048) and switches it on, step 4 holds it 100/60 s (+0xF3DC += dt x 60
    // past 100.0, 0x82320B30), then anim 10, step 0, state 1 (0x82320B7C..0x82320B88). Its idle (state 1) enters 6:
    // +0xF3C8 = {+0xF3E0 (its facing, set each think 0x82320DDC), 0.0}, +0xF3DC 0.0, +0xF3D0 0, state 6
    // (0x82321304..0x82321340); state 6 step 0 zeroes vx (0x82321EF4) and plays anim 17. Mode 1: those stores, from 1
    {"grasha", 0x82320A40, 1,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 6, .busy = B(6), .idle = B(1),
       .w = {{AW{0xF3C8, hodexe::kAtkCopy, 0xF3E0}, W32(0xF3CC, 0), W32(0xF3DC, 0), W32(0xF3D0, 0), W32(0xF3A4, 6)}},
       .ground = true}},
     {{0x82320A5C, 0x3B39F3A4u}, {0x82320A60, 0x615BFEBCu}, {0x82320AE8, bl_word(0x82320AE8, 0x824AB048)},
      {0x82320AFC, 0x2B0B0006u}, {0x82320B00, 0x409A0264u}, {0x82320B08, 0x3BBDF3D0u}, {0x82320B10, 0x2F0B0003u},
      {0x82320B18, 0x2F0B0004u}, {0x82320B30, 0xC1AB4464u}, {0x82320B7C, 0x39600001u}, {0x82320B84, 0x931D0000u},
      {0x82320B88, 0x91790000u}, {0x82320DD0, 0x3A94F3E0u}, {0x82320DDC, 0xD0140000u}, {0x82320DF0, 0xC3F7F824u},
      {0x82320DF8, 0x3A73F3A4u}, {0x82320E10, 0x3A400000u}, {0x821DF324, 0x0FEC14B8u}, {0x82321304, 0x39000006u},
      {0x82321308, 0x616BF3DCu}, {0x8232130C, 0x91130000u}, {0x82321310, 0x7FFF5D2Eu}, {0x82321320, 0x60E9F3C8u},
      {0x82321328, 0x614AF3D0u}, {0x82321338, 0x7E5F512Eu}, {0x82321340, 0x7D7F492Au}, {0x82321E40, 0x3BBDF3D0u},
      {0x82321E48, 0x2B0B0001u}, {0x82321EF4, 0xD3FF0080u}, {0x82321F08, 0x38800011u},
      {0x82321F14, bl_word(0x82321F14, kFnSetAnim)}, {0x82321F1C, 0x915D0000u}}},
```
(n = 1. `.still` not set: its state 6 step 0 zeroes vx itself, as fm68 / matan0. `.face` not set: its own code beams only
while the player is ahead and does not turn; a script that wants it turned uses `face player` first.)

```python
    "grasha": ({"what": "starts its own beam: it stops and winds up (animation 17 six times, 18, then 19), then its own "
                        "beam comes on about 0.9 s in, aimed by its own code ahead of it, and lasts 100/60 s",
                "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 53, "projectile": "beam", "ground": True,
                "stands": True, "lasts": 154, "waits": True,
                "start": "only while it stands idle (not while it turns, lunges, steps back, beams or is in the air); it "
                         "fires the way it faces"},),
```

OWN_WAITS / kOwnWait (new; OwnWait has kSubs = 2, so states 3-5 whole: their steps 1-3 all wait, step 0 is one frame):
- state 1: cycle (decides only at anim 10's cycle end, 0x82320F0C); state 3 (turn, anim 12 cycle end 0x82321368); state 4
  (lunge: 13's cycle count 0x82321858, frame > 10 of 14 0x82321768, 14's cycle end 0x82321714); state 5 (back-step: the
  same at 0x82321CFC, 0x82321C88, 0x82321C3C); state 6 steps 1-2 (0x82321EA0, 0x82321E64); steps 3-4 run on a timer.
```python
    "grasha": {"state_off": 0xF3A4, "wait": [3, 4, 5, 6], "cycle": [1], "sub_off": 0xF3D0, "subs": {6: [1, 2]},
               "freezes": True, "where": "its turn, its lunge, its back-step and its beam's wind-up",
               "cycle_where": "while it stands idle (it decides only at an animation's end)"},
```
```cpp
    // Glasya Labolas (step +0xF3D0): state 3 on anim 12's cycle end (0x82321368); states 4 / 5 count cycle ends
    // (0x82321858 / 0x82321CFC), wait for frame 10 (0x82321768 / 0x82321C88) and a cycle end (0x82321714 / 0x82321C3C);
    // state 6 steps 1-2 (0x82321EA0, 0x82321E64); cycle: state 1 decides at a cycle's end (0x82320F0C)
    {"grasha", {.state_off = 0xF3A4, .wait = B(3) | B(4) | B(5) | B(6), .cycle = B(1), .sub_off = 0xF3D0,
                .sub = {{6, B(1) | B(2)}}},
     {{0x82320DF8, 0x3A73F3A4u}, {0x821DF318, 0x0000002Cu}, {0x821DF31C, 0x061804F8u}, {0x821DF320, 0x06980B38u},
      {0x821DF324, 0x0FEC14B8u}, {0x82320F0C, 0x896B004Au}, {0x8232134C, 0x3BDEF3D0u}, {0x82321368, 0x896B004Au},
      {0x823214EC, 0x3B18F3D0u}, {0x82321714, 0x896B004Au}, {0x82321768, 0x816B0014u}, {0x8232176C, 0x2F0B000Au},
      {0x82321858, 0x896B004Au}, {0x8232198C, 0x3AD6F3D0u}, {0x82321C3C, 0x896B004Au}, {0x82321C88, 0x816B0014u},
      {0x82321C8C, 0x2F0B000Au}, {0x82321CFC, 0x894A004Au}, {0x82321E40, 0x3BBDF3D0u}, {0x82321E64, 0x8963004Au},
      {0x82321EA0, 0x896B004Au}}},
```
Script (basegame_grasha.json): state beam_start becomes the attack; beam_wind / beam_ready / beam_fire go (or stay unused):
```
state beam_start:                # state 6: its own beam (attack own 1): wind-up 17 x 6, 18, 19, beam 100/60 s
    move stop
    attack own 1
    wait 2.6                     # (its own beam: about 154 frames, then its own code plays 10 and idles)
    goto idle
```
(drop the comment lines 103-104 "# attack own 1 ... until then only animation 19".)

Doubts: the beam's aim in step 3 (a fixed angle from 0x821DFDD8 plus +0xF3E0) [seen code, meaning inferred]. Release 53 is
an estimate of the cycle counting.

---------------------------------------------------------------------------------------------------------------------
## majo (The Witch): attack own 1 = her spell (her own flight + cast), 2 = floor spell, 3 (proposed) = spell in place

Decoded [seen]: entry sub_822E8028 applies the pending state +0xF3A8 (think 0x822E7FF0..0x822E8000): state +0xF3A4 =
pending, pending = -1 (0x822E8870..0x822E887C), sub-state +0xF3AC per entry (0x822E8070 sets -1 first). States 1 / 3 run
sub_822E8E78 (0x822E8978), sub-states: 2 turn (anim 2 first run, 0x822E8FDC), 3 / 4 fly, 5 glide; at its end state 1 ->
pending 0, state 3 -> **the cast**: sub 6 (0x822E90DC): +0xF3B4 = 1 (her current anim number), anim 1 (loop 1, r6 1, r7 1:
the engine's play() passes the same), her first sprite's +0x4C = 0 (holds the animation), voice VX_MAJO_TAME by name
(0x822E9138), +0xF3DC = 0.0; sub 6 waits +0xF3DC >= 1.4 (0x821C4A98), then sprite +0x4C = 1, +0xF3E8 = 0, sub 7
(0x822E8F5C..0x822E8F7C); sub 7: sub_823D4098 (her anim's current picture) == 19 (0x822E8FB4) -> request +0xF3F9 = 1
(0x822E8FCC; vt108 0x822E7F38 makes the spell) and sub 8; sub 8: anim's first run over (+0x49, 0x822E8F08) and pending -1
-> pending 0 (0x822E8F2C): back to float. Picture 19 first shows at frame 37 of anim 1 (79 frames). Her velocity in
states 0-3 is course +0xF3C8 x speed +0xF3D4, written every frame (0x822E8A40); state 0's entry leaves the speed 0.0.
Floor spell sub_822E8C18: sub 0 searches 200 px down; found: voice VX_MAJO_TAME (0x822E8D88), point +0xF3F0, request
+0xF3F8 = 1 (0x822E8D68), sub 1; sub 1: +0xF3DC += dt to 2.0 (0x821D8F38), then pending 0; not found: pending 0 at once.
Her own decision (0x822E8DF8 / 0x822E8E60) writes pending 2 or 3 only while it is -1.

The in-place start (3): sub 7 directly, skipping sub 6. Sub 6's hold writes her SPRITE's +0x4C (not her block), which the
engine cannot write, so the 1.4 s frozen frame and the voice are skipped; anim 1 then runs at once [inferred: +0x4C is 1 at
rest; sub 6's end sets it 1].

```cpp
    // The Witch: vt+108 sub_822E7EB0 fires her floor spell on request byte +0xF3F8 (0x284 bytes, sub_825061F0, at
    // +0xF3F0) and her spell on +0xF3F9 (0x1BC bytes, sub_82507830(.., 8, 20)). Her think applies a pending state
    // +0xF3A8 when not -1 (sub_822E8028: state = it, pending -1, 0x822E8870..0x822E887C). 3: her flight to a spot near the
    // player, then the cast (sub_822E8E78 sub-states +0xF3AC 6-8: anim 1, the request at its picture 19, 0x822E8FCC; back
    // to state 0 through pending 0, 0x822E8F2C); 2: her floor spell (sub_822E8C18: the floor point and request
    // 0x822E8D68, 2 s, pending 0 0x822E8C80). Her decision (state 0) writes them (0x822E8DF8 / 0x822E8E60). Mode 1: 1 /
    // 2 pending 3 / 2 from 0; 3 her cast's sub 7 where she is (+0xF3B4 1, +0xF3E8 0, sub 7, state 3, anim 1 looped, as
    // sub 6's entry and end store; sub 6's 1.4 s hold on her sprite's +0x4C is skipped)
    {"majo", 0x822E7EB0, 3,
     {{.kind = AENTER, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(0),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .w = {{W32(0xF3A8, 3)}}, .frames = 600},
      {.kind = AENTER, .modes = M1, .state_off = 0xF3A4, .atk_state = 2, .busy = B(2), .idle = B(0),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .w = {{W32(0xF3A8, 2)}}},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(0),
       .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0xFFFFFFFFu, .anim = {1, -1}, .loop = {1, 0},
       .w = {{W32(0xF3B4, 1), W32(0xF3E8, 0), W32(0xF3AC, 7), W32(0xF3A4, 3)}}}},
     {{0x822E7EC4, 0x396BF3F8u}, {0x822E7ED4, 0x894B0000u}, {0x822E7EE0, 0x9BCB0000u}, {0x822E7F00, 0x38800284u},
      {0x822E7F0C, bl_word(0x822E7F0C, kFnAlloc)}, {0x822E7F24, 0x38A5F3F0u}, {0x822E7F2C, bl_word(0x822E7F2C, 0x825061F0)},
      {0x822E7F34, 0x396BF3F9u}, {0x822E7F38, 0x894B0000u}, {0x822E7F44, 0x9BCB0000u}, {0x822E7F90, 0x388001BCu},
      {0x822E7F98, bl_word(0x822E7F98, kFnAlloc)}, {0x822E7FC4, bl_word(0x822E7FC4, 0x82507830)},
      {0x822E7FF0, 0x616BF3A8u}, {0x822E7FF8, 0x2F0BFFFFu}, {0x822E8000, bl_word(0x822E8000, 0x822E8028)},
      {0x822E8044, 0x3B18F3A8u}, {0x822E8050, 0x3BBDF3ACu}, {0x822E8074, 0x2B0B0001u}, {0x822E807C, 0x419A04A4u},
      {0x822E8080, 0x2B0B0003u}, {0x822E8084, 0x4198046Cu}, {0x822E8088, 0x419A0498u}, {0x822E8870, 0x396BF3A4u},
      {0x822E8874, 0x92F80000u}, {0x822E887C, 0x914B0000u}, {0x822E8924, 0x3BDEF3A4u}, {0x822E8944, 0x2B0B0003u},
      {0x822E894C, 0x419A0024u}, {0x822E8968, bl_word(0x822E8968, 0x822E8C18)},
      {0x822E8978, bl_word(0x822E8978, 0x822E8E78)}, {0x822E8E98, 0x3BDEF3ACu}, {0x822E8EC0, 0x611CF3B4u},
      {0x822E8EF0, 0x2F0B0007u}, {0x822E8EF4, 0x419A008Cu}, {0x822E8EF8, 0x2F0B0008u}, {0x822E8F08, 0x896B0049u},
      {0x822E8F20, 0x2F0AFFFFu}, {0x822E8F2C, 0x914B0000u}, {0x822E8F68, 0x614AF3E8u}, {0x822E8F6C, 0x39000007u},
      {0x822E8F78, 0x7D3F512Eu}, {0x822E8F7C, 0x911E0000u}, {0x822E8FA4, 0x616BF3B4u},
      {0x822E8FAC, bl_word(0x822E8FAC, 0x823D4098)}, {0x822E8FB4, 0x2B0B0013u}, {0x822E8FC4, 0x616BF3F9u},
      {0x822E8FCC, 0x7F5F59AEu}, {0x822E90E0, 0x7F5FE12Eu}, {0x822E90FC, 0x38800001u},
      {0x822E9104, bl_word(0x822E9104, kFnSetAnim)}, {0x822E8C2C, 0x3B9CF3ACu}, {0x822E8C6C, 0x396BF3A8u},
      {0x822E8C80, 0x914B0000u}, {0x822E8D54, 0x616BF3F8u}, {0x822E8D68, 0x7F7F59AEu}, {0x822E8DF8, 0x39400002u},
      {0x822E8E60, 0x39400003u}, {0x822E8E6C, 0x914B0000u}}},
```
(n = 3. `.frames = 600` on 1: her flight is open-ended (~1.5-3 s) before the 1.4 s hold and the 79-frame cast, so the 5 s
default could let it go early. No `.ground` (no collision of her own), no `.still` (her code writes her velocity every
frame: 0 while she casts). If 3 is not wanted, drop it and keep n = 2.)

```python
    "majo": ({"what": "starts her own spell: she flies to a spot just past the player and above them (turning first when "
                      "it is behind her), stops, holds still 1.4 s, then casts (animation 1); her own spell, the game's "
                      "shot, comes at its picture 19, then she floats again",
              "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 250, "projectile": "spell", "lasts": 330,
              "let_go": 600, "waits": True,
              "start": "only while she floats (not while she flies, casts or dies; she has no hurt state)"},
             {"what": "starts her own floor spell: she looks for a floor up to 200 px under her; with one, her voice and "
                      "her own attack on that floor, then 2 s; without one she goes straight back to floating",
              "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 1, "projectile": "floor spell", "lasts": 120,
              "start": "only while she floats (not while she flies, casts or dies; she has no hurt state)"},
             {"what": "casts her own spell where she is: animation 1 and her own spell at its picture 19 (frame 37), "
                      "then she floats again (without the 1.4 s hold and the voice of her own cast)",
              "modes": OWN_BESIDE, "anim": 1, "loop": 1, "release": 37, "projectile": "spell", "stands": True,
              "lasts": 80, "waits": True, "freezes": True,
              "start": "only while she floats (not while she flies, casts or dies; she has no hurt state)"}),
```
(release 250 / lasts 330 for 1 are typical estimates: the flight's length depends on the distance.)

OWN_WAITS / kOwnWait (new): states 1 / 3 sub 2 (turn, anim 2 first run, 0x822E8FDC); state 3 subs 6-8 (sub 7 waits on
picture 19 of her anim: another animation freezes her there; sub 6 leads into it; sub 8 on the first run, 0x822E8F08).
```python
    "majo": {"state_off": 0xF3A4, "wait": [1, 3], "sub_off": 0xF3AC, "subs": {1: [2], 3: [2, 6, 7, 8]},
             "freezes": True, "where": "her turn before a flight and her spell's cast"},
```
```cpp
    // The Witch (sub-state +0xF3AC in states 1 / 3, sub_822E8E78): sub 2 on anim 2's first run (0x822E8FDC); state 3
    // sub 7 on picture 19 of her anim (0x822E8FAC..0x822E8FB4: frozen there by another), sub 8 on its first run
    // (0x822E8F08), sub 6 (the hold before it)
    {"majo", {.state_off = 0xF3A4, .wait = B(1) | B(3), .sub_off = 0xF3AC,
              .sub = {{1, B(2)}, {3, B(2) | B(6) | B(7) | B(8)}}},
     {{0x822E8924, 0x3BDEF3A4u}, {0x822E8938, 0x2B0B0001u}, {0x822E8940, 0x419A0030u}, {0x822E8944, 0x2B0B0003u},
      {0x822E894C, 0x419A0024u}, {0x822E8978, bl_word(0x822E8978, 0x822E8E78)}, {0x822E8E98, 0x3BDEF3ACu},
      {0x822E8EC8, 0x2F0B0002u}, {0x822E8ECC, 0x419A0108u}, {0x822E8EE8, 0x2F0B0006u}, {0x822E8EF0, 0x2F0B0007u},
      {0x822E8EF8, 0x2F0B0008u}, {0x822E8F08, 0x896B0049u}, {0x822E8FAC, bl_word(0x822E8FAC, 0x823D4098)},
      {0x822E8FB4, 0x2B0B0013u}, {0x822E8FDC, 0x894A0049u}}},
```
(All words in this file were read from the image with ppc.py; the bl words checked against their targets.)

Script (basegame_majo.json):
- line 30, `goto trip` in float__loop: replace the block `casting = 0 / if randint(-10, 10) > 0: casting = 1 / goto trip`
  with
  ```
            if randint(-10, 10) > 0:     # 9 in 20: her spell (state 3: her own flight and cast)
                attack own 1
                goto spell_wait
            goto trip                    # else a flight only (state 1)
  ```
  and add `state spell_wait:` / `    wait 5.5` / `    goto float` (states trip* keep the plain flight). Simpler
  alternative: in `state cast` replace `anim 1` + line 81 with `attack own 3` and `wait 1.4` with `wait 1.35`.
- line 91 `# attack own 2 ...` -> `    attack own 2`.

Doubts: the spell's own release in 1 is variable. Online: none of these writes sends anything; her own entry sends nothing
either [seen: no net calls in sub_822E8028 / sub_822E8E78].

---------------------------------------------------------------------------------------------------------------------
## maze (Aliorumnas): proposal attack own 1 / 2 / 3 = send part 0 / 1 / 2, attack own 4 = cast (within kMaxOwnAttacks 4)

Decoded [seen]: state 1 (float) starts an attack (0x823341F4..0x82334290): state +0xF470 = 2 (r23), sub +0xF494 = 0 (r20 =
0, 0x82332484), +0xF4BC = sub_82334698 (a random part whose byte +0xF4B6 / B7 / B8 is set, -1 when none; it stores
nothing itself). Online, only the host rolls and then calls sub_82335718(obj, part), which fills +0xF4DC..+0xF4EC and
sends network message 0xF (sub_82441518); offline no message. State 2 (windup 0x82333608): settles its wave (ramp +0xF4A4
down), a floor query (none -> state 1), then (0x823336A0..0x823336E8) **any part byte set -> state 4, all clear ->
state 3**: it does not read +0xF4BC there, so the cast is reached through state 2 only with no parts left (the picker's -1
happens only then). State 4 sends +0xF4BC's part only when its byte is set (0x82332B38..0x82332BB4), clears it
(0x82332F50..0x82332F8C), back to state 1 (0x823329E4 / 0x823331C4). State 3 (cast 0x82333354) is self-contained: sub 0
(0x82333508) zeroes the timer +0xF498, its velocity and the ramp +0xF4A4, faces the player, anim 1 on its second sprite;
subs 1-3 anims 2 / 3 and sound 0x3C; then state 1 (0x8233338C); its vt108 makes the cast effect on +0xF4CC == 1 and clears
+0xF4CC every frame of state 3 (0x8233220C), so nothing stale carries in. Default placement: all three part bytes 1
(constructor 0x8233106C..0x82331074, r11 = 1).

Picking the part: the engine cannot call sub_82334698, so each part is its own number, refused while that part is gone:
`need_off = 0xF4B6 + n, need_size 1, need_val 0, need_ne = true`. The cast cannot go through state 2 while parts remain
(state 2 would send a part, with +0xF4BC -1 = none of them), and "all three bytes clear" is not one need field (+0xF4B9 is
always 0, constructor 0x82331000 only, but +0xF4B6 is not 4-aligned for a u32). So **attack own 4 enters state 3 directly
(sub 0)**: its own cast sequence, minus the windup's 0.5-1 s settling and floor check [inferred: the wave then stops at
once; its float drives velocity (0x82334110), so no jump in position].

```cpp
    // Aliorumnas: its think's float (state +0xF470 1) starts its attack (0x823341F4..0x82334290): state 2, sub +0xF494 0,
    // the part +0xF4BC (sub_82334698: a random one of +0xF4B6..+0xF4B8 still set). State 2 (its windup) passes to 4
    // with any part left (0x823336A0..0x823336E8), 4 sends +0xF4BC's part when its byte is set (0x82332B38..) and clears
    // it (0x82332F50..), back to 1 (0x823329E4 / 0x823331C4). State 3 (its cast, sub 0 0x82333508: faces, stops, anim 1
    // on its second sprite) ends in 1 (0x8233338C); its vt+108 sub_82331BE8 makes the cast's effect (+0xF4CC 1) and
    // clears +0xF4CC every frame of state 3 (0x8233220C). Mode 1: 1-3 send part 0-2 (its byte must be set: need), from 1;
    // 4 its cast, state 3 sub 0 from 1 (its windup can't reach the cast while a part is left). The host's own start also
    // sends network message 0xF (sub_82335718): not sent here
    {"maze", 0x82331BE8, 4,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF470, .atk_state = 2, .busy = B(2) | B(4), .idle = B(1),
       .w = {{W32(0xF494, 0), W32(0xF4BC, 0), W32(0xF470, 2)}},
       .need_off = 0xF4B6, .need_size = 1, .need_val = 0, .need_ne = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF470, .atk_state = 2, .busy = B(2) | B(4), .idle = B(1),
       .w = {{W32(0xF494, 0), W32(0xF4BC, 1), W32(0xF470, 2)}},
       .need_off = 0xF4B7, .need_size = 1, .need_val = 0, .need_ne = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF470, .atk_state = 2, .busy = B(2) | B(4), .idle = B(1),
       .w = {{W32(0xF494, 0), W32(0xF4BC, 2), W32(0xF470, 2)}},
       .need_off = 0xF4B8, .need_size = 1, .need_val = 0, .need_ne = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF470, .atk_state = 3, .busy = B(3), .idle = B(1),
       .w = {{W32(0xF494, 0), W32(0xF470, 3)}}}},
     {{0x82332484, 0x3A800000u}, {0x82332548, 0x3A600001u}, {0x8233260C, 0x3EFF0001u}, {0x82332610, 0x3AF7F470u},
      {0x82332618, 0x2B0B0001u}, {0x82332620, 0x419A15F0u}, {0x82332624, 0x2B0B0003u}, {0x82332628, 0x41980FE0u},
      {0x8233262C, 0x419A0D28u}, {0x82332630, 0x2B0B0005u}, {0x82332634, 0x41980338u}, {0x823341F8, 0x39400002u},
      {0x823341FC, 0x616BF494u}, {0x82334200, 0x91570000u}, {0x82334208, 0x7E9F592Eu},
      {0x8233420C, bl_word(0x8233420C, 0x82334698)}, {0x82334218, 0x616BF4BCu}, {0x82334224, 0x7D5F592Eu},
      {0x82334270, 0x39400002u}, {0x82334274, 0x616BF494u}, {0x82334278, 0x91570000u}, {0x82334280, 0x7E9F592Eu},
      {0x8233428C, 0x616BF4BCu}, {0x82334290, 0x7C7F592Eu}, {0x8233360C, 0x3B9CF494u}, {0x823336A4, 0x616BF4B6u},
      {0x823336B8, 0x616BF4B7u}, {0x823336CC, 0x616BF4B8u}, {0x823336DC, 0x91570000u}, {0x823336E4, 0x39600004u},
      {0x823336E8, 0x91770000u}, {0x82332970, 0x3AB5F494u}, {0x82332B28, 0x616BF4BCu}, {0x82332F44, 0x614BF4BCu},
      {0x82332F64, 0x7E9F51AEu}, {0x82332F78, 0x7E9F51AEu}, {0x82332F8C, 0x7E9F59AEu}, {0x823329E4, 0x92770000u},
      {0x823331C4, 0x92770000u}, {0x82333358, 0x3B7BF494u}, {0x82333518, 0x7FBF5D2Eu},
      {0x823335D0, bl_word(0x823335D0, kFnFaceTo)}, {0x82333600, 0x927B0000u}, {0x823333F4, 0x929B0000u},
      {0x8233338C, 0x92770000u}, {0x82331C08, 0x616BF470u}, {0x82331C10, 0x2B0B0003u}, {0x82332098, 0x3BBDF4CCu},
      {0x8233220C, 0x935D0000u}}},
```
(n = 4. No `.ground` (no collision), no `.still` (its own code writes its velocity: state 3 sub 0 zeroes it), no `.face`
(state 3 faces by itself; a part send faces as its own code does). 0x823335D0's word is the bl to sub_82242A88 (= kFnFaceTo)
[seen: 0x4BF0F4B9 there].)

```python
    "maze": tuple({"what": "sends out its own part %d (Special %d): it settles, then its own code places, shows and sends "
                           "that part (its voice, animation 5); it no longer has that part afterwards" % (n + 1, n + 1),
                   "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": None, "projectile": None, "lasts": 200,
                   "start": "only while it floats (not while it attacks or dies; it has no hurt state), and only while it "
                            "still has part %d (refused once it has sent it, or when the level turned it off)" % (n + 1)}
                  for n in range(3))
            + ({"what": "starts its own cast: it faces the player and stops, then animations 1, 2 (its own effect and "
                        "sound) and 3 on its own body, then floats again (without the short settling its own cast has "
                        "first)",
                "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 60, "projectile": "cast", "lasts": 270,
                "start": "only while it floats (not while it attacks or dies; it has no hurt state)"},),
```
(lasts: part [inferred, six sub-states with anims 4 / 5: 106 / 63 frames plus the 0.5-1 s windup]; cast: anims 1 + 2 + 3 =
51 + 119 + 99 ≈ 270, the sound at frame 20 of anim 2, ≈ 72 [inferred]. "release" of the cast is its effect; put None if the
preview should not mark it.)

OWN_WAITS / kOwnWait: **none**. Its waits (state 3's cycle ends 0x82333380 / 0x823334CC, its frames 0x82333418, state 4's)
all read its SECOND sprite (obj+0x108 -> [1]), while the engine's `anim` / `attack N` play on the first (sprite0(): [0])
[inferred from sprite0()], so an AI animation cannot freeze or cut them.

Script (basegame_maze.json): its own float starts the attack; the copy's lines map to:
- line 52 `# attack own 1 ...` -> in `state send_part`, before the `if part == 1` block:
  ```
      if part == 1:
          attack own 1
      elif part == 2:
          attack own 2
      else:
          attack own 3
  ```
  (and the copy's own p1 / p2 / p3 clearing stays). Since the engine needs its state 1, it is best issued in `state float`
  instead of `goto windup` (the windup is its own): replace `goto windup` with the same three-way `attack own` (part 0 ->
  `attack own 4`) and `goto attack_wait` (`state attack_wait:` / `    wait 3.5` / `    goto float`).
- line 46 `# attack own 2 ...` -> `    attack own 4`.

Engine needs: the need_* fields (start-only, untracked). Online: the host's own start sends message 0xF via sub_82335718
(writes +0xF4DC..+0xF4EC then calls sub_82441518); the engine's start does not, so online peers' copies would not mirror
an AI-started attack [inferred from the message]. Smallest fix if wanted: none by writes (it is a call); leave it, or
allow these entries offline only.

---------------------------------------------------------------------------------------------------------------------
## minoHD (The Minotaur): four of its five, proposal 1 = state 3, 2 = state 4, 3 = state 5, 4 = state 6; state 7 left out

Decoded [seen]: think 0x82337A00, state +0xF3A4 (table 0x821DF1D0, base 0x82337B84: 3 0x82338390, 4 0x82338C88, 5
0x82339078, 6 0x823391E0, 7 0x82339288), sub-state +0xF3E8 in each. State 2 (walk) on walk frames 5..20 with its
once-per-cycle flag +0xF404 clear (cleared at the cycle end 0x82338088) faces its target (sub_82242A88 0x823380A4), and
then picks (0x82338140..): rand % 3 == 0, then rand % 5: 0 -> state 4 (no ground check), 1 -> 5 (only on the ground,
0x823381F4), 2 -> 6, 3 -> 7, 4 -> 3, each with its own player box (sub_8224EEB8). The start's stores: state
(0x823381DC / 0x8233824C / 0x82338340), +0xF404 = 1 (0x823381E0 / 0x82338348), walk speed +0xF3F0 = 0.0 (r23,
0x82338350), +0xF3E8 = 0, +0xF3F4 = 0.0 (0x82338360 / 0x82338364); f28 = 0.0 (0x821030C4), r28 = 0. Every attack's sub 0
zeroes vx and plays its animation (0x82338C50, 0x82339034, 0x823391A8 anim 8, 0x82339254 anim 4, 0x82339360 anim 9).
Each returns to state 2 itself: 3 at 0x82338898, 4 / 5 at 0x82339018, 7 at 0x82339348, 6 in vt108 (0x823373F4).
- state 3: anims 2 then 3 (126 + 83 frames), sounds JUMP / ONOFURI / CHAKUTI (120 / 121 / 118): its leap with an axe swing
  and landing (its own velocity 0x823384DC.., dust and screen effect [inferred]).
- state 4: anim 10 (158), sound ONOTSUKI (122): its axe thrust, moving with +0xF3F0 [inferred].
- state 5: anim 8 (151): from frame 100 (0x821C4464), sound HORU (119) once, and request +0xF409 every frame while its count
  +0xF3FC < 6 (0x823390C8..0x82339150): vt108 makes a 0x1B4-byte object (sub_824EE250) per request (0x8233770C..0x823377F8):
  six of its own projectiles; at anim 8's cycle end anim 0, state 2.
- state 6: anim 4 (128): vt108 sub 1 aims its object +0xF40C (sub_82454930, 0x8233751C..0x823376F8), sub 2 holds it 2 s or
  to frame 120, sub 3 (vt108 0x823373A4) switches it off (+0x170 = 0), anim 0, state 2 [inferred: its breath].
- state 7: anim 9 (38): close melee (70 px box), a hold on its sprite's +0x4C and obj+0x221 between two frames: left out
  (no own object; `attack 9` plays it with its hit boxes). Alternative: raise kMaxOwnAttacks to 5 (hodai_exe.h and
  enemyai.MAX_OWN_ATTACKS; AttackClass::atk[] follows) and add it as 5 with the same pattern (`W32(0xF3A4, 7)`, busy B(7)).

```cpp
    // Minotaur: its walk (state +0xF3A4 2) faces its target (0x823380A4) and on walk frames 5-20 with +0xF404 clear picks
    // one of five (0x82338140..0x82338364): state 3-7, +0xF404 1, its walk speed +0xF3F0 0.0, sub +0xF3E8 0, timer +0xF3F4
    // 0.0; each attack's sub 0 zeroes vx and plays its animation, each ends in 2 itself (0x82338898, 0x82339018, vt+108
    // 0x823373F4). vt+108 sub_82337340 fires state 5's shots on its request byte +0xF409 (0x1B4 bytes, sub_824EE250, six)
    // and runs state 6's object +0xF40C (subs 1-3). Mode 1: 1 its leap (3), 2 its thrust (4), 3 its volley (5, on the
    // ground as its pick), 4 its breath (6), from 2, turned to its target first (state 7, its short melee, left out)
    {"minoHD", 0x82337340, 4,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 3, .busy = B(3), .idle = B(2),
       .w = {{W8(0xF404, 1), W32(0xF3F0, 0), W32(0xF3E8, 0), W32(0xF3F4, 0), W32(0xF3A4, 3)}}, .face = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 4, .busy = B(4), .idle = B(2),
       .w = {{W8(0xF404, 1), W32(0xF3F0, 0), W32(0xF3E8, 0), W32(0xF3F4, 0), W32(0xF3A4, 4)}}, .face = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 5, .busy = B(5), .idle = B(2),
       .w = {{W8(0xF404, 1), W32(0xF3F0, 0), W32(0xF3E8, 0), W32(0xF3F4, 0), W32(0xF3A4, 5)}}, .ground = true,
       .face = true},
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 6, .busy = B(6), .idle = B(2),
       .w = {{W8(0xF404, 1), W32(0xF3F0, 0), W32(0xF3E8, 0), W32(0xF3F4, 0), W32(0xF3A4, 6)}}, .face = true}},
     {{0x82337360, 0x3BDEF3A4u}, {0x82337370, 0x2B0B0005u}, {0x82337378, 0x2B0B0006u}, {0x82337384, 0x3B5AF3E8u},
      {0x823373E8, 0x39400002u}, {0x823373F4, 0x915E0000u}, {0x82337710, 0x394AF409u}, {0x82337714, 0x896A0000u},
      {0x8233772C, 0x9B8A0000u}, {0x82337774, 0x388001B4u}, {0x8233777C, bl_word(0x8233777C, kFnAlloc)},
      {0x823377F8, bl_word(0x823377F8, 0x824EE250)}, {0x82337B4C, 0x3A52F3A4u}, {0x82337B54, 0x2B0B000Au},
      {0x821DF1D4, 0x011C080Cu}, {0x821DF1D8, 0x110414F4u}, {0x821DF1DC, 0x165C1704u}, {0x82337CB4, 0x3B800000u},
      {0x82337E2C, 0xC399F568u}, {0x82337E88, 0x615BF3F0u}, {0x82338074, 0x7EFFDA14u}, {0x82338078, 0x613EF404u},
      {0x823380A4, bl_word(0x823380A4, kFnFaceTo)}, {0x823380C4, 0x7F1FF214u}, {0x82338150, 0x3AA00003u},
      {0x82338174, 0x3B400005u}, {0x823381D4, 0x39200004u}, {0x823381D8, 0x39000001u}, {0x823381DC, 0x91320000u},
      {0x823381E0, 0x99180000u}, {0x823381F4, bl_word(0x823381F4, 0x82240348)}, {0x8233824C, 0x93520000u},
      {0x8233829C, 0x39200006u}, {0x82338340, 0x92B20000u}, {0x82338344, 0x39200001u}, {0x82338348, 0x99380000u},
      {0x82338350, 0xD3970000u}, {0x82338358, 0x616BF3E8u}, {0x8233835C, 0x614AF3F4u}, {0x82338360, 0x7F9F592Eu},
      {0x82338364, 0x7F9F552Eu}, {0x82338394, 0x3AF7F3E8u}, {0x82338C8C, 0x3AF7F3E8u}, {0x8233907C, 0x3B7BF3E8u},
      {0x823391E4, 0x3BDEF3E8u}, {0x82338C50, 0xD03F0080u}, {0x82339034, 0xD03F0080u}, {0x823391A8, 0xD03F0080u},
      {0x82339254, 0xD03F0080u}, {0x823391B8, 0x38800008u}, {0x82339268, 0x38800004u}, {0x8233914C, 0x616BF409u},
      {0x82339150, 0x7F1F59AEu}, {0x82338898, 0x91320000u}, {0x82339018, 0x91720000u}}},
```
(n = 4. No `.still`: every attack's sub 0 zeroes vx (and state 3 sets its own leap velocity). `.ground` only on 3 (its pick
asks the floor only for state 5); setting it on all four is a safe stricter choice. `.face` = its walk's turn before the
pick.)

```python
    "minoHD": ({"what": "starts its own leap: animation 2 then 3, it jumps with its axe and lands (its own swing, jump and "
                        "landing sounds and its own landing effects)", "modes": OWN_BESIDE, "anim": None, "loop": 0,
                "release": None, "projectile": None, "face": True, "lasts": 210, "waits": True,
                "start": _MINO_START},
               {"what": "starts its own axe thrust: animation 10 (its own sound)", "modes": OWN_BESIDE, "anim": None,
                "loop": 0, "release": None, "projectile": None, "face": True, "stands": True, "lasts": 158,
                "waits": True, "start": _MINO_START},
               {"what": "starts its own roar volley: animation 8; from frame 100 its own sound and six of its own shots "
                        "(one a frame)", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 101,
                "projectile": "debris", "ground": True, "face": True, "stands": True, "lasts": 151, "waits": True,
                "start": _MINO_START},
               {"what": "starts its own breath: animation 4; its own attack object aimed at the player and held about "
                        "2 s, then switched off", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 2,
                "projectile": "breath", "face": True, "stands": True, "lasts": 130, "waits": True,
                "start": _MINO_START}),
# with, before ATTACK_OWN:
_MINO_START = ("only while it walks (not while it waits for a player, attacks, is hurt or dies); it turns to the player "
               "first, as its own walk does")
```
(lasts / release / the names "debris", "breath" are [inferred]; state 4's "stands": its sub 0 zeroes vx but it may move
with +0xF3F0 later [inferred].)

OWN_WAITS / kOwnWait (new): states 3-7 all wait on their animation (cycle ends 0x8233884C / 0x823389B8 / 0x82338FD4 /
0x82339164; frames 0x82338A88, 0x82338CCC, 0x823390B0, 0x8233921C (frame 120), 0x823392B8): whole states (kSubs 2 would
not cover five). Cycle: state 2 picks on frames 5..20 of its walk and clears +0xF404 at its cycle end (0x82338028..0x82338088).
```python
    "minoHD": {"state_off": 0xF3A4, "wait": [3, 4, 5, 6, 7], "cycle": [2], "freezes": True,
               "where": "its five attacks",
               "cycle_where": "while it walks (it picks its attacks on some frames of its walk)"},
```
```cpp
    // Minotaur: states 3-7 (its attacks) on their animation's cycle ends and frames (0x8233884C, 0x823389B8, 0x82338A88;
    // 0x82338CCC, 0x82338FD4; 0x823390B0, 0x82339164; 0x8233921C; 0x823392B8); cycle: state 2 picks on frames 5-20 of
    // its walk (0x82338030) and clears its flag at the cycle end (0x8233807C)
    {"minoHD", {.state_off = 0xF3A4, .wait = B(3) | B(4) | B(5) | B(6) | B(7), .cycle = B(2)},
     {{0x82337B4C, 0x3A52F3A4u}, {0x82337B54, 0x2B0B000Au}, {0x821DF1D4, 0x011C080Cu}, {0x821DF1D8, 0x110414F4u},
      {0x821DF1DC, 0x165C1704u}, {0x82338030, 0x816B0014u}, {0x8233807C, 0x894A004Au}, {0x8233884C, 0x894A004Au},
      {0x823389B8, 0x8963004Au}, {0x82338A88, 0x816B0014u}, {0x82338CCC, 0xE96B0016u}, {0x82338FD4, 0x894A004Au},
      {0x823390B0, 0xE96B0016u}, {0x82339164, 0x894A004Au}, {0x8233921C, 0x814A0014u}, {0x823392B8, 0x814A0014u}}},
```
(0x82338CCC / 0x823390B0 are `lwa r11,0x14(r11)` (0xE96B0016): the frame, read signed.)

Script (basegame_minoHD.json, no commented `attack own` lines in it): in each attack state replace the `attack N` line(s)
by the own attack and a wait, e.g.
```
state attack_e:                  # its state 3: its own leap (attack own 1)
    move stop
    attack own 1
    wait 3.5
    anim 0
    goto walk
```
attack_a (state 4) -> `attack own 2` / `wait 2.6`; attack_b (state 5) -> `attack own 3` / `wait 2.5`; attack_c (state 6) ->
`attack own 4` / `wait 2.2`; attack_d (state 7) keeps `attack 9`; attack_e2 goes.

Doubts: what states 3 / 4 / 6 do frame by frame (moves, object) was read only far enough to know they need nothing
written; their names and lengths are [inferred]. vt+0x84 (its hurt call) sets state 2 from any state (minoHD.md): a hit
during an attack ends it; the tracking then ends the hold (state left busy).

---------------------------------------------------------------------------------------------------------------------
## Engine needs (all four)
- need_off / need_size / need_val / need_ne: maze 1-3 (its part byte still set). Not tracked.
- kMaxOwnAttacks 4 is enough (maze 4, minoHD 4 of 5); raise to 5 only for minoHD's state 7.
- No calls needed. Not replicated: maze's online message sub_82335718 (peers would not mirror an AI-started attack), majo's
  sprite +0x4C hold in attack own 3 (skipped, not written).
- majo 1 needs `.frames = 600` (and "let_go": 600 in its row) for her open-ended flight.
