# attack own, group B (oferia, harpy, amala, syoku, boosk) - 2026-11-29

I read TU2's image for this (work/re/default_image.bin, every word below read from it). I did not edit the repo or launch the game.
Tags: [seen] means I read it in the image, [inferred] means it is my reading or an estimate. Everything here is mode 1 only (`.modes = M1`,
`"modes": OWN_BESIDE`).
Engine order in mode 1 [seen hodai_exe.h think()]: its own think, then attack_track, then the AI step (where
attack_own writes), then vt+108 in the base update. So vt+108 sees our writes in the same frame, and the next
attack_track sees what its own think did with them. All five entries depend on this order.
The `need_*` fields already exist in hodai_exe.h's AttackOwn (need_off, need_size, need_ne, need_val, after
gate_closed and before anim, so designated initializers must use that order).

## 1. oferia: attack own 2, its frost breath (state 4)
Summary [seen]: state 1's pick (0x82341EC0..0x82341F18, at a cycle end, RandInt(0,5)) makes three stores. It sets the
wave timer +0xF56C = 0.0 (`stfs f31,0(r25)`: r25 = +0xF56C at 0x823418C4, f31 = [0x821030C4] = 0.0 at 0x82341DD0),
the state = 4 (r10 = 4 at 0x82341F00) and the sub +0xF568 = 0. Then it does `+0xF56C += dt` (harmless: sub 0 sets it
to 0 again). State 4 in the think (0x82341494) works like this:
- Sub 0 slows its wave speed +0xF578 by 0.2 a frame until it is within +-0.2. It writes no velocity until then. Then
  it sets vel 0, anim 1, +0xF56C/+0xF560 = 0, sound/effect 0x48, sub 1 (0x82341640).
- Sub 1 waits for frame 187 (0x82341504), then sets +0xF58C = 0 and sub 2.
- Subs 2 and 3 run in vt+108 (0x823407C4..): effect/sound 0x46, its object +0xF594 aimed (+0x170 = 1) for about
  2 s, anim 3, sub 4 (0x823409D8).
- Sub 4 waits for anim 3's cycle end (0x823414BC), then anim 0, state 1, sub 0 (0x823414E8/0x823414EC). That is the return.
The pick plays no animation (sub 0 plays its own), so `.anim` is none. `still`: sub 0 writes no velocity (as for attack 1).
Length [inferred]: up to about 100 frames to stop, plus 187, plus about 120, plus anim 3. That is about 420-450 frames,
which is more than kAtkMaxFrames (300), so I set `.frames = 540`.

C++ (oferia: `n` 1 -> 2; add after attack 1, and add these sites):
```cpp
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 4, .busy = B(4), .idle = B(1),
       .w = {{W32(0xF56C, 0), W32(0xF3A4, 4), W32(0xF568, 0)}}, .still = true, .frames = 540}
      // (attack 2, its frost breath: vt+108's state-4 branch, subs 2 / 3, its object +0xF594 aimed, sound 0x46, sub 4;
      // the think's state 4 dispatch and its subs, sub 0's anim 1 and sub 1, sub 1's frame 187, sub 4's return; state
      // 1's pick of 4 with its timer +0xF56C (r25) 0.0)
      {0x823407BC, 0x2B0B0004u}, {0x823407C0, 0x409A06FCu}, {0x823407C8, 0x3B9CF568u}, {0x823407D0, 0x2F0B0002u},
      {0x823407D4, 0x419A020Cu}, {0x823407D8, 0x2F0B0003u}, {0x823409A0, 0x616BF594u}, {0x823409B4, 0x994B0170u},
      {0x823409D4, 0x39600004u}, {0x823409D8, 0x917C0000u}, {0x82340A1C, 0x38600046u},
      {0x82340A34, bl_word(0x82340A34, 0x82250AD8)}, {0x82340FE0, 0x2B0B0005u}, {0x82340FE4, 0x419804B0u},
      {0x82341498, 0x3BDEF568u}, {0x823414A0, 0x2B0B0001u}, {0x823414A4, 0x41980098u}, {0x823414A8, 0x419A004Cu},
      {0x823414AC, 0x2B0B0004u}, {0x823414B0, 0x409A0ABCu}, {0x823415A4, 0x38800001u},
      {0x823415B0, bl_word(0x823415B0, kFnSetAnim)}, {0x82341640, 0x39600001u}, {0x82341644, 0x917E0000u},
      {0x82341500, 0x816B0014u}, {0x82341504, 0x2F0B00BBu}, {0x8234151C, 0x913E0000u}, {0x823414BC, 0x8963004Au},
      {0x823414E0, 0x39600001u}, {0x823414E8, 0x91750000u}, {0x823414EC, 0x915E0000u}, {0x82341F00, 0x39400004u},
      {0x82341F08, 0xD3F90000u}, {0x823418C4, 0x3B39F56Cu}, {0x82341DD0, 0xC3FCF4FCu},
```
Python (append to "oferia"):
```python
               {"what": "starts its own frost breath: it slows to a stop (the engine stands it at once), plays its "
                        "animation 1, and at its frame 187 breathes (effect 70, sound 70) at the player for 2 s, then "
                        "animation 3", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 290,
                "projectile": "frost breath", "still": True, "lasts": 450, "let_go": 540, "waits": True,
                "freezes": True, "start": "only while it floats (not while it turns or attacks; it has no hurt state)"}
```
OWN_WAITS / kOwnWait: no change. State 4 subs 1 / 4 are already listed (subs 2 / 3 run on timers in vt+108).
Script (basegame_oferia.json):
- Line 31-32: change `elif r == 2:` / `goto second_attack` to `elif r == 2:` / `attack own 2        # its frost breath: it
  slows to a stop, animation 1, its breath at frame 187 for 2 s, animation 3`.
- Line 33 `anim 0`: move it under an `else:`, so it only plays when nothing is picked. It is harmless either way,
  because sub 0 forces anim 1 at the stop.
- Delete the states second_attack .. second_end (lines 45-79), which nothing reaches any more.
- Line 2 comment: "Its ice shot and its frost breath are its own code (attack own 1 / 2)."
Doubts:
- [inferred] The release and lasts timings are estimates.
- Attack 1 (existing) does not write +0xF56C either. That is harmless: state 3 sub 1 resets it (0x82341704).

## 2. harpy: attack own 2, its throw (state 4, only while carrying)
Summary [seen]:
- State 2's pick at a cycle end (0x822D4CE8..0x822D4D18): RandInt(0,3) == 1, then `lbzx +0xF3D8` != 0 (0x822D4CF0 /
  0x822D4CF8). It calls sprite vt+0xEC (f1 = [r23-0x85C]: its animation rate, which the existing feathers entry does
  not copy either), sets state 4 (0x822D4D48) and sub +0xF3A8 = 0 (0x822D4D4C).
- State 4 (0x822D3CBC, subs 0-5):
  - sub 0 plays anim 3 (0x822D40B8/0x822D40CC) and sets +0xF3D0/+0xF3D4;
  - sub 1 approaches;
  - sub 2 waits 1 s (+0xF3C8), then anim 2 and sub 3;
  - sub 3 winds up (+0xF3D4 x 0.9, 0.5 s);
  - sub 4 spins, then sets the request +0xF3DE = 1, anim 0 and sub 5 (0x822D3E18..0x822D3E3C);
  - sub 5 waits 1 s, then state 2 (0x822D3D2C/0x822D3D38) and sub 0 (0x822D3F78).
- vt+108 at state 4 (0x822D30B4) tests +0xF3DE (0x822D32CC) and clears it. It makes the load (alloc 0x822D34E8,
  `sub_82481D60` 0x822D3508, its name "harpy" at 0x821E1648), then clears +0xF3D8 (0x822D357C). That happens only
  when the allocation succeeded.
- State 4 reads no first run, cycle end or frame (I scanned 0x822D3CBC..0x822D41E8).
- Not `still`: its own state 4 sets its velocity (as for feathers).
The start-only condition goes through `need`: +0xF3D8 (u8) != 0. Length [inferred]: approach up to 120 frames, plus 60,
30, the spin (about 30-60) and 60. So it releases at about 190 at most and lasts up to about 315. I set `.frames = 360`.

C++ (harpy: `n` 1 -> 2):
```cpp
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 4, .busy = B(4), .idle = B(2),
       .need_off = 0xF3D8, .need_size = 1, .need_ne = true, .need_val = 0,
       .w = {{W8(0xF3DE, 0), W32(0xF3A8, 0), W32(0xF3A4, 4)}}, .frames = 360}
      // (attack 2, its throw: vt+108's state-4 branch, its request +0xF3DE, the load's allocation and registration, the
      // carrying flag it clears; the think's state 4 dispatch and sub-states, sub 0's anim 3, sub 4's request, sub 5's
      // return; state 2's pick of 4 with its carrying test)
      {0x822D30B4, 0x2B0B0004u}, {0x822D30B8, 0x419A0210u}, {0x822D32CC, 0x396BF3DEu}, {0x822D32D0, 0x894B0000u},
      {0x822D32E4, 0x9BCB0000u}, {0x822D34E8, bl_word(0x822D34E8, kFnAlloc)},
      {0x822D3508, bl_word(0x822D3508, 0x82481D60)}, {0x822D3578, 0x614BF3D8u}, {0x822D357C, 0x7FDD59AEu},
      {0x822D35DC, 0x2B0B0005u}, {0x822D35E0, 0x419806DCu}, {0x822D3CC0, 0x3B9CF3A8u}, {0x822D3CC8, 0x2B0B0001u},
      {0x822D3CCC, 0x419803BCu}, {0x822D40B8, 0x38800003u}, {0x822D40CC, bl_word(0x822D40CC, kFnSetAnim)},
      {0x822D3E18, 0x616BF3DEu}, {0x822D3E30, 0x7D3F59AEu}, {0x822D3D2C, 0x39600002u}, {0x822D3D38, 0x91730000u},
      {0x822D4CB0, 0x616BF3D8u}, {0x822D4CE8, 0x2F030001u}, {0x822D4CF0, 0x7D7F58AEu}, {0x822D4CF8, 0x41820054u},
      {0x822D4D18, 0x39600004u},
```
Python (append to "harpy"):
```python
              {"what": "starts its own throw: its own approach to 70 px of the player, a 1 s wait, its wind-up and spin, "
                       "then the load it carries thrown at 45 degrees (it carries nothing after)", "modes": OWN_BESIDE,
               "anim": None, "loop": 0, "release": 190, "projectile": "load", "lasts": 250, "let_go": 360,
               "start": "only while it carries something (carrying) and flies about the player (not while it wanders "
                        "before it has noticed one, nor while it attacks; it has no hurt state)"}
```
OWN_WAITS / kOwnWait: no change. The throw waits on no animation.

**`carrying` value (proposal).** The engine needs nothing new: EXT 7 `field(offset, kind)` already reads the clone's
own object, read only and bounds-checked [seen hodai_exe.h case 7]. It is exposed only to placement decoders (the
`fields` flag on _Expr). Add a per-base named value, resolved at compile time the way `placement(N)` is:
```python
# A base's own values, by name (read only, the engine's field read): {base: {name: (offset, kind, what)}}; each a flag,
# compiled as field(OFFSET, KIND) != 0. Only on that base (elsewhere: refused)
OWN_VALUES = {"harpy": {"carrying": (0xF3D8, "u8", "1 while it carries something to throw (its own throw clears it; "
                                                   "set by its activation, not a level-editor setting)")}}
_OWN_VALUE_WORDS = {n for v in OWN_VALUES.values() for n in v}
```
- Parser bare-word branch: add `if v in _OWN_VALUE_WORDS: return ("own_value", v)` before `return ("var", v)`.
  An assignment `carrying = ...` should be refused ("carrying is the Harpy's own value, read only").
- Compiler: add `elif k == "own_value": known = OWN_VALUES.get(base, {}).get(e[1])`. If it is missing, raise
  ScriptError("%s: only the Harpy has it" ...). Otherwise call `_expr(_b("!=", _f(known[0], known[1]), ("num", 0.0)), ln)`.
  That is format 2, as every ext is.
- Preview: SimHost already returns 0.0 for "field", so `carrying` is 0 there. Optionally, the Enemy Maker could add a
  "carrying" preview toggle.
- docs_ai_reference.py and ENEMY_AI.md should list it.

Script (basegame_harpy.json):
- Delete line 9 (`carrying = 0`).
- Lines 6-7 comment: "# carrying: its own value (+0xF3D8, set by its activation, not a level-editor setting): 1
  while it carries something to throw; it then flies with animations 2 / 3 and throws instead of kicking."
- Lines 61-62: change `elif pick == 1 and carrying:` / `goto hover ...` to:
  ```
              elif pick == 1 and carrying:
                  velocity 0, 0
                  attack own 2            # its throw: its own approach to 70 px, wind-up and spin, the load thrown
                  goto throw
  ```
- Add a new state:
  ```
  state throw:                    # its own state 4 runs (its own moves and animations); back to the flight after
      wait 4.2                    # (its own throw lasts about 250 frames)
      v_x = 0
      v_y = 0
      anim 0
      goto hover
  ```
Doubts:
- [inferred] The spin's length (sub 4, +0xF3D0 past 2 pi at a rate from +0xF3D4) was not traced, so release and
  lasts are estimates.
- The pick's sprite vt+0xEC call (its animation rate) is not copied, the same as for attack 1.

## 3. amala: attack own 2, its special (state 9)
Summary [seen]:
- State 5's pick (0x822EF9BC..0x822EFA24): at a cycle end, RandInt(0,60) == 0 and vt+0xB0(300 x4). It makes these
  stores in order:
  - +0xF7F0 = 0.0 (r30, 0x822EF978);
  - +0xF7EC = 0.0 (r27);
  - +0xF7E4 = 0 (r22 = 0, 0x822EF520);
  - state = 9 (0x822EFA0C/0x822EFA1C);
  - the direction +0xF7C8/+0xF7CC = the 8 zero bytes at 0x82931880 (`ld`/`std`; r29 = +0xF7C8 at 0x822EF83C,
    r25 = 0x82930000 at 0x822EF914).
  f31 = [0x821030C4] = 0.0 (0x822EF56C).
- State 9 in the think is at 0x822F0690 (jump-table halfword 0x23F8, the low half of 0x821DF480):
  - sub 0: 5 frames of tip (+0xF7EC, limit 5.0 at 0x821D8700), then sub 1;
  - sub 1: `sub_82242718(1,1)`, anim 5, its helper set going, sub 2 (0x822F076C);
  - sub 4: 60 frames, then anim 0, state 5 (0x822F0710/0x822F071C), sub 0 (0x822F0720). That is the return.
- vt+108 at state 9 (0x822ED5FC):
  - sub 1 makes the 16 shots through `sub_822F0FC0` (0x822EDFE4; alloc 0x1A8 and `sub_82497A20` at
    0x822F10B4..0x822F10EC);
  - sub 2 takes at least 120 frames plus anim 5's cycle end;
  - sub 3 takes 30 frames (+0xF7EC at 60/s to 30.0), then sub 4.
- The pick plays no animation, so `.anim` is none.
- Mode 1 writes come after its think, so vt+108 sees sub 0 that frame and does nothing.
- `still`, as for attack 1: its states set its position, not its velocity.
Length [inferred]: 5 + 1 + at least 120 + 30 + 60, about 216 frames (under 300).

C++ (amala: `n` 1 -> 2):
```cpp
      {.kind = ASTATE, .modes = M1, .state_off = 0xF3A4, .atk_state = 9, .busy = B(9), .idle = B(5),
       .w = {{W32(0xF7F0, 0), W32(0xF7EC, 0), W32(0xF7E4, 0), W32(0xF3A4, 9), W32(0xF7C8, 0), W32(0xF7CC, 0)}},
       .still = true}
      // (attack 2, its special: vt+108's state-9 branch and sub tests, sub 1's 16 shots (sub_822F0FC0: 0x1A8,
      // sub_82497A20); the think's jump table (state 9's entry), state 9's sub tests, sub 1's anim 5, sub 4's return;
      // state 5's pick of 9 (its cycle-end and roll), its stores and their registers)
      {0x822ED5D4, 0x614AF3A4u}, {0x822ED5FC, 0x2B0B0009u}, {0x822ED600, 0x409A0B38u}, {0x822ED608, 0x3AD6F7E4u},
      {0x822ED610, 0x2F0B0001u}, {0x822ED614, 0x419A0924u}, {0x822EDFE4, bl_word(0x822EDFE4, 0x822F0FC0)},
      {0x822EDFEC, 0x2F1D0010u}, {0x822F10B4, 0x388001A8u}, {0x822F10D0, bl_word(0x822F10D0, kFnAlloc)},
      {0x822F10EC, bl_word(0x822F10EC, 0x82497A20)}, {0x822EE268, 0x2B0B000Cu}, {0x822EE278, 0x398CF470u},
      {0x822EE284, 0x398CE298u}, {0x821DF480, 0x22A023F8u}, {0x822F0694, 0x3B5AF7E4u}, {0x822F069C, 0x2B0B0001u},
      {0x822F06A0, 0x41980188u}, {0x822F06A4, 0x419A0084u}, {0x822F06A8, 0x2B0B0004u}, {0x822F06AC, 0x409A0864u},
      {0x822F0754, 0x38800005u}, {0x822F075C, bl_word(0x822F075C, kFnSetAnim)}, {0x822F0710, 0x39600005u},
      {0x822F071C, 0x91740000u}, {0x822F0720, 0x915A0000u}, {0x822EF9BC, 0x896B004Au}, {0x822EF9C8, 0x3880003Cu},
      {0x822EFA0C, 0x39600009u}, {0x822EFA10, 0xD3FE0000u}, {0x822EFA14, 0x7FFFDD2Eu}, {0x822EFA18, 0x7EDFE12Eu},
      {0x822EFA1C, 0x91740000u}, {0x822EFA20, 0xE9791880u}, {0x822EFA24, 0xF97D0000u}, {0x822EF83C, 0x3BBDF7C8u},
      {0x822EF914, 0x3F208293u}, {0x822EF56C, 0xC3F5F8ECu}, {0x822EF520, 0x3AC00000u},
```
Python (append to "amala"):
```python
              {"what": "starts its own special: it tips for 5 frames, then animation 5 and 16 shots of its own all round "
                       "it that spin out and fade, then 1 s before it aims again", "modes": OWN_BESIDE, "anim": None,
               "loop": 0, "release": 6, "projectile": "bullet", "still": True, "lasts": 216, "waits": True,
               "start": "only while it stands aiming (not while it attacks or moves; it has no hurt state)"}
```
OWN_WAITS / kOwnWait: no change (state 9 sub 2 is already listed).
Script (basegame_amala.json):
- Lines 95-96: change `goto special` to `attack own 2            # its special: 16 shots of its own, then 1 s` +
  `goto special`.
- Replace state special (lines 161-174) with:
  ```
  state special:                  # state 9: its own code (tips 5 frames, animation 5, its 16 shots, 60 frames)
      velocity 0, 0
      if time_in_state > 216 / 60:
          anim 0
          goto aim
  ```
- Line 2 comment: "(attack own 1: its aimed shot; attack own 2: its special)".
Doubts:
- [inferred] Sub 2's exact length (120 frames or anim 5's cycle end, whichever is later), so `lasts` is an estimate.
- The original starts it only at a cycle end with the player within 300 px. Our start allows any frame in state 5.
  Sub 0 does not depend on that.
- r29 = +0xF7C8 at 0x822EFA24 on every path [inferred: both branches of 0x822EF98C use it].

## 4. syoku: attack own 2, its second attack's object (+0xF3F6)
Summary [seen]:
- vt+108: when +0xF3F5 == 0, it branches to the +0xF3F6 test (0x8235A820 -> 0x8235A9B8). If +0xF3F6 is set it clears
  it (0x8235A9CC) and makes the 0x178 object (alloc 0x8235AAF4, `sub_824F9D60` 0x8235AB14, its +0x9E = 4). Then
  it increments the byte +0xF3F4 (0x8235AB30..AB38). That byte is the count its attack states read, so the object
  counts toward its own volley.
- The think's attack 2 sets it at 0x8235C810/0x8235C81C.
- It is a request, as with attack own 1: no state and no hold.

C++ (syoku: `n` 1 -> 2):
```cpp
      {.kind = AREQ, .modes = M1, .gate_off = 0xF3F6, .gate_size = 1, .gate_closed = 0, .w = {{W8(0xF3F6, 1)}}}
      // (attack 2: vt+108's path to the +0xF3F6 test, its clear, the 0x178 allocation and sub_824F9D60; its think's
      // own request in its attack 2)
      {0x8235A820, 0x41820198u}, {0x8235A9BC, 0x396BF3F6u}, {0x8235A9C0, 0x894B0000u}, {0x8235A9C8, 0x41820174u},
      {0x8235A9CC, 0x9B6B0000u}, {0x8235AAF0, 0x38800178u}, {0x8235AAF4, bl_word(0x8235AAF4, kFnAlloc)},
      {0x8235AB14, bl_word(0x8235AB14, 0x824F9D60)}, {0x8235C810, 0x6129F3F6u}, {0x8235C81C, 0x7CFF49AEu},
```
Python (append to "syoku"):
```python
              {"what": "makes its own second attack's object at once (its animation stays its own; it counts toward its "
                       "own volley)", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 0,
               "projectile": "second shot", "start": None, "lasts": 0}
```
OWN_WAITS / kOwnWait: none (as before).
Script (basegame_syoku.json):
- Line 40: change `pass_own = 0   # attack own 2 (...)` to `attack own 2                 # its second attack's object
  (+0xF3F6, made in its vt+0x6C)`.
Doubts:
- I could not find a name for the 0x178 class `sub_824F9D60`: no string in its constructor. "second shot" is a
  placeholder.
- An extra shot while it waits raises +0xF3F4. The attack 2 entry zeroes it; whether the attack 1 entry does too
  was not read.

## 5. boosk: attack own 1 (new class entry), its head-shake spit
Summary [seen]:
- vt108 = 0x822F7658 (vtable 0x821E3BD0 + 108). The head shake `sub_822FCD58` is called from the think at
  0x822F9780, only when +0xF43C is set (r19, 0x822F9758) and the state +0xF3A4 is not 7 or 8.
- vt+108 needs +0xF43C and state != 7. At sub 1 with no current shot (+0xF438 == 0) it makes the spit (alloc 0x1B0
  0x822F78D0, `sub_8249A4C8` 0x822F7930, handle +0xF438 0x822F7950). At sub 2 it holds the spit at its mouth.
- +0xF43C is set only by the preamble's timer, and only while +0xF3B0 ("Spit") != 0 (0x822F79A8..0x822F79D4). Nothing
  ever clears it: the only xrefs are 0x822F766C and 0x822F7984.
- The shake's sub-state is +0xF3A8 (u32):
  - sub 0, when +0xF444 < 0, sets sub 1 and +0xF448 = 1.0 x [0x821D8F38] = 2.0 (0x822FCF54..0x822FCF60);
  - sub 1 sets sub 2 (0x822FCEEC);
  - sub 2 swings for 2 s, then sub 3;
  - sub 3 ends the spit, clears +0xF438, sets sub 0, +0xF444 = 5.0 and +0xF454 = 1.0 (0x822FCDB8..0x822FCE54).
- The writes copy sub 0's own start (sub 1 and +0xF448 = 2.0), plus the gate byte. vt+108 then makes the spit in the
  same frame, and its think moves to sub 2 the next frame.
- `need` on +0xF3B0 != 0 (its Spit box): then writing +0xF43C only brings its first spit forward. Without that need,
  one `attack own 1` would leave a boosk without Spit spitting by itself every 7 s from then on.
- Its own think waits on no animation (I found no +0x49/+0x4A/key read in 0x822F7968..0x822F978C or the shake), so it
  needs no kOwnWait.
- No ground, face or still: it has no collision, is never turned, and its own crawl goes on.
Length: 1 + 120 + 1 frames.

C++ (new kAttack entry):
```cpp
    // Spittle Bone, its head-shake spit: its think calls sub_822FCD58 (0x822F9780) while its gate +0xF43C is set (set
    // only by its preamble's timer while "Spit", +0xF3B0, is on; never cleared) and its state is not 7 / 8; its sub-
    // state +0xF3A8: 0 waits +0xF444, then sub 1 and the swing time +0xF448 2.0 (0x822FCF54..0x822FCF60); vt+108
    // sub_822F7658 makes the spit at sub 1 (0x1B0 bytes, sub_8249A4C8, handle +0xF438) and holds it at its mouth in
    // sub 2; sub 3 ends it and sets sub 0, +0xF444 5.0 (0x822FCE30..0x822FCE50). Mode 1: the gate, sub 1, +0xF448 2.0,
    // from sub 0, with its Spit box on
    {"boosk", 0x822F7658, 1,
     {{.kind = ASTATE, .modes = M1, .state_off = 0xF3A8, .atk_state = 1, .busy = B(1) | B(2) | B(3), .idle = B(0),
       .need_off = 0xF3B0, .need_size = 4, .need_ne = true, .need_val = 0,
       .w = {{W8(0xF43C, 1), W32(0xF3A8, 1), W32(0xF448, 0x40000000u)}}}},
     {{0x822F766C, 0x616BF43Cu}, {0x822F7670, 0x7D6358AEu}, {0x822F7678, 0x418202E4u}, {0x822F7680, 0x616BF3A4u},
      {0x822F7688, 0x2B0B0007u}, {0x822F7694, 0x616BF3A8u}, {0x822F769C, 0x2B0B0001u}, {0x822F76A0, 0x419A0178u},
      {0x822F76A4, 0x2B0B0002u}, {0x822F76A8, 0x409A02B4u}, {0x822F781C, 0x3B9CF438u}, {0x822F7828, 0x409A0134u},
      {0x822F7888, 0x388001B0u}, {0x822F78D0, bl_word(0x822F78D0, kFnAlloc)},
      {0x822F7930, bl_word(0x822F7930, 0x8249A4C8)}, {0x822F7950, 0x917C0000u}, {0x822F7984, 0x3A73F43Cu},
      {0x822F79A8, 0x616BF3B0u}, {0x822F79B0, 0x2B0B0000u}, {0x822F79B4, 0x419A0024u}, {0x822F79D4, 0x9AB30000u},
      {0x822F9758, 0x89730000u}, {0x822F9760, 0x41820024u}, {0x822F9768, 0x2B0B0007u}, {0x822F9770, 0x2B0B0008u},
      {0x822F9780, bl_word(0x822F9780, 0x822FCD58)}, {0x822FCD80, 0x2B0B0007u}, {0x822FCD90, 0x38E7F3A8u},
      {0x822FCD9C, 0x81670000u}, {0x822FCDA0, 0x2B0B0001u}, {0x822FCDA4, 0x41980154u}, {0x822FCDA8, 0x419A0144u},
      {0x822FCDAC, 0x2B0B0003u}, {0x822FCDB0, 0x419800ACu}, {0x822FCDB4, 0x409A01ECu}, {0x822FCDBC, 0x3908F438u},
      {0x822FCE00, 0x93C80000u}, {0x822FCE30, 0x93C70000u}, {0x822FCE40, 0x614AF444u}, {0x822FCE48, 0xC00B3394u},
      {0x822FCE50, 0x7C1F552Eu}, {0x822FCEE4, 0x39600003u}, {0x822FCEEC, 0x39600002u}, {0x822FCEF0, 0x91670000u},
      {0x822FCF00, 0x396BF444u}, {0x822FCF3C, 0xC1AA3BCCu}, {0x822FCF54, 0x39400001u}, {0x822FCF58, 0x616BF448u},
      {0x822FCF5C, 0x91470000u}, {0x822FCF60, 0x7C1F5D2Eu}}},
```
Python (new row; boosk is not in OWN_TOUCH):
```python
    "boosk": ({"what": "starts its own head shake: its spit made at its mouth and held there while its head swings 45 "
                       "degrees each way for 2 s", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": 0,
               "projectile": "spit", "lasts": 122,
               "start": "only with its Spit box on, while its head rests between shakes (its own shakes also come "
                        "every 7 s)"},),
```
OWN_WAITS / kOwnWait: none.
Script (basegame_boosk.json):
- Lines 8-10 comment: "Its head shake and spit are its own (attack own 1, with its Spit box on)".
- In start, add:
  ```
      spit = placement(4)
      st = 0
      next = randint(50, 100) * 0.1
  ```
- In floor / ceiling / wall, add:
  ```
      st = st + frame_time
      if spit and st >= next:
          attack own 1                 # its head shake: its spit at its mouth, swung +-45 degrees for 2 s
          st = 0
          next = 7
  ```
  Beside its own AI, its own timer also does this, and a second call while one is under way is refused.
Doubts:
- State 8, which the think's gate excludes, has no handler in the think's switch and I did not find where it is set.
  The engine's dying / activated checks are assumed to cover state 7 (death) [inferred].
- ASTATE holds the AI's moves for the 2 s (its own crawl goes on). AREQ with state_off would not hold them, but no
  existing entry does that, so I kept ASTATE.

## Common
- The Python rows and kAttack must keep the same counts per class (a test compares them): oferia 2, harpy 2, amala 2,
  syoku 2, boosk 1.
- `let_go` = `.frames` where set (oferia 540, harpy 360).
