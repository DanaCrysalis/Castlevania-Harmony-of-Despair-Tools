# attack own, group A: frdm, sedm, sakyu, troop (helper, 2026-11-29)

Read in TU2's image (`tools/ppc.py`, work/re/default_image.bin). [seen] unless marked [inferred]. All words below were
read from the image by script (address, word, disassembly checked). Read-only: no repo file touched.

## Common pattern (all four): state in a function pointer

`kind = AENTER`, `state_off = 0`, `gate_off` = the function-pointer field, `gate_size = 4`, `gate_closed` = its rest /
hover / walk function. Checked against hodai_exe.h (working copy): attack_own skips idle/busy when state_off is 0, reads
the gate (must equal gate_closed), then `need_*`; attack_track sets `open = gate != gate_closed` each think and `busy`
stays false (st false), so it is tracked until the pointer is back at the rest function, or kAtkMaxFrames [seen]. A hit
during the attack (its own hurt state) keeps it tracked until it is back at rest (at most ~2 s here, under 300 frames):
fine. AENTER != AREQ, so atk_holds() holds the AI's moves while it runs [seen]. No `.anim`, `.still` false everywhere:
their own states write their velocity every frame (`.still` would zero it).

---------------------------------------------------------------------------------------------------------------------
## frdm (Fire Demon): attack own 1 = close attack, 2 = dive

- vt+108 = slot 0x821E4188+108 = **0x8231C830** [seen]. It fires on request byte +0xF45C (0x8231C870; cleared
  0x8231C8D8): kills the old object at +0xF458, allocates 0x19C bytes (kFnAlloc 0x8231C99C) and builds its attack
  object with sub_824CA6A0 (0x8231C9FC); +0xF45D kills it again (thrown back). Both bytes are set by its own states
  (attack 0x8231F210 sets +0xF45C at 0x8231F284; thrown back 0x8231F380 sets +0xF45D) [seen]. So its hit is its own
  object from its own code.
- Think 0x8231CCE0 runs the function at +0xF430 (0x8231CD40 r29 = obj+0xF430, call at 0x8231CF58) [seen].
- Its own pick sub_8231F9A0 (called from hover 0x8231E1B8 at 0x8231E45C, once the hover time > +0xF3D0 and within 30
  px): fn -> +0xF430 (0x8231FA38), 1 -> +0xF434 (entry byte, 0x8231FA54), 0.0 (0x821030C4) -> +0xF3BC (state timer,
  0x8231FA58). Close in = 0x8231EE40, dive = 0x8231E478 [seen].
- Chains [seen, by every function-pointer store in 0x8231D970..0x8231FA70]: close in EE40 -> stop F0B0 -> attack F210
  -> thrown back F380 -> wait F508 -> hover E1B8 (0x8231F620/F648). Dive E478 -> (climb) / brake E7B8 -> wind-up
  E8F0 -> dive EB50 -> hover (0x8231EE00/EE1C). Every state's entry runs on the byte +0xF434 and clears it (close in:
  0x8231EE74 / 0x8231EF18). No state reads its sprite's +0x49 / +0x4A / frame / keys (scanned 0x8231D970..0x8231FC00):
  no OWN_WAITS / kOwnWait.
- `need`: +0xF434 == 0 (hover's own entry already ran: it sets +0xF3E8 = 1, which its hit pause reads to choose
  appear or hover; starting on the frame hover was just entered would skip that). Start-only, not tracked.
- No collision of its own (kNoCollision): no `.ground`. It faces the player itself in close in: no `.face`.

```cpp
    // Fire Demon: its state is the function in +0xF430 (entry byte +0xF434, timer +0xF3BC). vt+108 sub_8231C830 makes
    // its attack object on +0xF45C (0x19C bytes, sub_824CA6A0), set by its own attack state 0x8231F210. Its pick
    // sub_8231F9A0 (from its hover 0x8231E1B8) stores fn, 1, 0.0: close in 0x8231EE40 (-> F0B0 -> F210 -> F380 ->
    // F508 -> hover) or dive 0x8231E478 (-> E7B8 -> E8F0 -> EB50 -> hover). Mode 1: the pick's stores, only while it
    // hovers with hover's entry done (+0xF434 0); tracked until it hovers again
    {"frdm", 0x8231C830, 2,
     {{.kind = AENTER, .modes = M1, .gate_off = 0xF430, .gate_size = 4, .gate_closed = 0x8231E1B8u,
       .need_off = 0xF434, .need_size = 1, .need_val = 0,
       .w = {{W32(0xF430, 0x8231EE40u), W8(0xF434, 1), W32(0xF3BC, 0)}}},
      {.kind = AENTER, .modes = M1, .gate_off = 0xF430, .gate_size = 4, .gate_closed = 0x8231E1B8u,
       .need_off = 0xF434, .need_size = 1, .need_val = 0,
       .w = {{W32(0xF430, 0x8231E478u), W8(0xF434, 1), W32(0xF3BC, 0)}}}},
     {{0x8231C85C, 0x3929F45Cu}, {0x8231C870, 0x89090000u}, {0x8231C8D8, 0x9B490000u}, {0x8231C980, 0x3880019Cu},
      {0x8231C99C, bl_word(0x8231C99C, kFnAlloc)}, {0x8231C9FC, bl_word(0x8231C9FC, 0x824CA6A0)},
      {0x8231CD40, 0x3BBDF430u}, {0x8231CF58, 0x817D0000u},
      {0x8231E45C, bl_word(0x8231E45C, 0x8231F9A0)}, {0x8231F9F4, 0x396BF430u},
      {0x8231FA00, 0x3D408232u}, {0x8231FA04, 0x394AE478u}, {0x8231FA10, 0x3CE08232u}, {0x8231FA14, 0x38E7E478u},
      {0x8231FA20, 0x394AEE40u}, {0x8231FA2C, 0x3CE08232u}, {0x8231FA30, 0x38E7EE40u}, {0x8231FA38, 0x90EB0000u},
      {0x8231FA44, 0x6129F434u}, {0x8231FA48, 0x614AF3BCu}, {0x8231FA4C, 0x38C00001u}, {0x8231FA50, 0xC00830C4u},
      {0x8231FA54, 0x7CDF49AEu}, {0x8231FA58, 0x7C1F552Eu},
      // (the entry bytes: hover's and close in's; the chain to the attack's request and back to hover)
      {0x8231E1D8, 0x3BBDF434u}, {0x8231E1EC, 0x88FD0000u}, {0x8231EE60, 0x3B5AF434u}, {0x8231EE74, 0x88FA0000u},
      {0x8231EF18, 0x9BBA0000u}, {0x8231F06C, 0x394AF0B0u}, {0x8231F1C8, 0x3929F210u}, {0x8231F24C, 0x6124F45Cu},
      {0x8231F284, 0x7CE321AEu}, {0x8231F340, 0x38C6F380u}, {0x8231F630, 0x3CE08232u}, {0x8231F640, 0x3967E1B8u},
      {0x8231F648, 0x91690000u},
      // (the dive's chain back to hover)
      {0x8231E508, 0x394AE7B8u}, {0x8231E528, 0x3908E7B8u}, {0x8231EE00, 0x394AE1B8u}, {0x8231EE1C, 0x3929E1B8u}}},
```

```python
    "frdm": ({"what": "starts its own close attack: it closes in to 30-75 px beside the player at their height, brakes "
                      "for 0.4 s, strikes with its own attack (made by its own code) for 0.5 s, is thrown back for "
                      "0.3 s and waits 1 s, then hovers again", "modes": OWN_BESIDE, "anim": None, "loop": 0,
              "release": None, "projectile": None, "lasts": 165,
              "start": "only while it hovers (not while it appears, attacks, dives or is hurt); it flies through walls"},
             {"what": "starts its own dive: half the time it first climbs above the player's far side, brakes, backs "
                       "off from the player's spot for 1 s, then dives at that spot (up to 600 px/s, sound 209) and "
                       "brakes back to hovering", "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": None,
              "projectile": None, "lasts": 200,
              "start": "only while it hovers (not while it appears, attacks, dives or is hurt); it flies through walls"}),
```
`lasts` [inferred]: close in has no timer (until within 15 px of the player's height, ~0.5 s) + 2.2 s timed; the dive
~3-3.5 s (positions and speeds, no timers but the 1 s wind-up). No `waits` (its states wait on no animation).

Script (basegame_frdm.json, state close_attack): the line
`    # attack own                (not yet an attack the AI can start: docs/research/ai_copies/frdm.md, Proxy needs)`
becomes
`    # (its attack is its own object: attack own 1 starts this whole close attack from its hover, beside its own AI)`
and in hover_loop, to use its own attacks, the pick becomes:
```
        if randint(0, 5) < 2:   # 2 in 5: the dive
            attack own 2        # its own dive (beside its own AI; refused unless it hovers)
            goto dive
        attack own 1            # its own close attack (beside its own AI; refused unless it hovers)
        goto close_in
```
(and in not_expressible: "Its close attack and dive are left to its own code (attack own 1 / 2), which works only
beside its own AI.")

---------------------------------------------------------------------------------------------------------------------
## sedm (Sea Demon): attack own 1 = strike (dive possible as 2, the same way)

- vt+108 = slot 0x821E4E30+108 = **0x8234D9F0** [seen]. The same layout as frdm (same author): request byte +0xF45C
  (0x8234DA30; cleared 0x8234DAAC) allocates **0x150C bytes** (0x8234DB8C) and builds its jointed strike body with
  **sub_82503558(obj, &place, &dir, 5)** (0x8234DBA8, its only caller), the handle kept in +0xF458; +0xF45D (its
  thrown-back state) drives it back [seen].
- **The parts' damage:** made inside that object, which only its own vt+108 builds, from its own request byte, which
  only its own strike state 0x823507E8 sets (0x8235085C). The engine writes only the pick's three fields; its own code
  then sets the request in its own time, as when its own pick chose the strike. So the damage is the game's own, the
  same as an un-started strike [seen for the chain; the object's hit code itself not read, and need not be]. **Safe.**
- Think 0x8234E1B0: +0xF430 call at 0x8234E428 (r29 from 0x8234E210) [seen].
- Pick sub_82351028 (from hover 0x8234F7C0 at 0x8234FA48): fn, 1 -> +0xF434, 0.0 -> +0xF3BC; strike 0x823503F0, dive
  0x8234FA68 [seen]. Strike chain 3F0 -> 688 -> 7E8 (request) -> 958 (+0xF45D) -> AC0 -> hover (0x82350BD8/0x82350C00)
  [seen]. Dive chain FA68 -> FD68 -> FEA0 -> 0100 -> hover (0x823503B0/CC) [seen].
- Same `need` as frdm (+0xF434 0). No collision: no `.ground`. No OWN_WAITS.

```cpp
    // Sea Demon: as the Fire Demon (+0xF430 / +0xF434 / +0xF3BC). vt+108 sub_8234D9F0 builds its jointed strike body on
    // +0xF45C (0x150C bytes, sub_82503558), set by its own strike state 0x823507E8. Its pick sub_82351028 (from its
    // hover 0x8234F7C0): strike 0x823503F0 (-> 688 -> 7E8 -> 958 -> AC0 -> hover). Mode 1: the pick's stores, only
    // while it hovers with hover's entry done
    {"sedm", 0x8234D9F0, 1,
     {{.kind = AENTER, .modes = M1, .gate_off = 0xF430, .gate_size = 4, .gate_closed = 0x8234F7C0u,
       .need_off = 0xF434, .need_size = 1, .need_val = 0,
       .w = {{W32(0xF430, 0x823503F0u), W8(0xF434, 1), W32(0xF3BC, 0)}}}},
     {{0x8234DA1C, 0x3908F45Cu}, {0x8234DA30, 0x88A80000u}, {0x8234DAAC, 0x9AC80000u}, {0x8234DB70, 0x3880150Cu},
      {0x8234DB8C, bl_word(0x8234DB8C, kFnAlloc)}, {0x8234DBA8, bl_word(0x8234DBA8, 0x82503558)},
      {0x8234E210, 0x3BBDF430u}, {0x8234E428, 0x817D0000u},
      {0x8234FA48, bl_word(0x8234FA48, 0x82351028)}, {0x8235107C, 0x396BF430u},
      {0x823510A4, 0x3D408235u}, {0x823510B4, 0x3CE08235u}, {0x823510B8, 0x38E703F0u}, {0x823510C0, 0x90EB0000u},
      {0x823510CC, 0x6129F434u}, {0x823510D0, 0x614AF3BCu}, {0x823510D4, 0x38C00001u}, {0x823510D8, 0xC00830C4u},
      {0x823510DC, 0x7CDF49AEu}, {0x823510E0, 0x7C1F552Eu},
      {0x8234F7E0, 0x3BBDF434u}, {0x8234F7F4, 0x88FD0000u}, {0x82350410, 0x3B5AF434u}, {0x82350424, 0x897A0000u},
      {0x823504C8, 0x9B9A0000u}, {0x82350824, 0x6124F45Cu}, {0x8235085C, 0x7CE321AEu},
      {0x82350BE8, 0x3CE08235u}, {0x82350BF8, 0x3967F7C0u}, {0x82350C00, 0x91690000u}}},
```
(Dive as attack own 2, if wanted: n = 2, a second atk with `W32(0xF430, 0x8234FA68u)`, and sites {0x82351098,
0x3CE08235u}, {0x8235109C, 0x38E7FA68u}, {0x823503B0, 0x394AF7C0u}, {0x823503CC, 0x3929F7C0u}.)

```python
    "sedm": ({"what": "starts its own strike: it closes in on a spot 70-115 px beside and 70-130 px above the player, "
                      "then strikes with its jointed body (its own code's, its own damage) in steps of 0.4, 0.5 and "
                      "0.3 s, then 1 s more, and hovers again", "modes": OWN_BESIDE, "anim": None, "loop": 0,
              "release": None, "projectile": None, "lasts": 165,
              "start": "only while it hovers (not while it appears, attacks, dives or is hurt); it flies through walls"},),
```
Script (basegame_sedm.json, hovering's pick): before `goto strike_close` add
`        attack own 1            # its own strike (beside its own AI; refused unless it hovers)`; not_expressible:
"Its strike is left to its own code (attack own 1), which works only beside its own AI." (The json has no commented
`attack own` line today.)

---------------------------------------------------------------------------------------------------------------------
## sakyu (Succubus): attack own 1 = leap and bite

- vt+108 = slot 0x821E4CF0+108 = **0x82347AA8** [seen]. Think 0x82348210 calls the function at +0xF3A8 (0x82348258 /
  0x8234825C); her states' sub-state is +0xF3AC (no entry byte) [seen].
- Her own way in: walk 0x82348B10 -> sub_8234B6A0 (30% leap back, 70% approach 0x82348D98, **sound 191**) -> the
  approach, after 1.3 s, calls sub_8234BA28 (0x82348DD8): 50% claw 0x82348FD0 with **sound 192**, else leap 0x823498B8
  with **sound 194** (sub_82250AD8, 0x8234BAFC), then +0xF3AC = 0 (0x8234BB1C), +0xF3A8 = fn (0x8234BB20) [seen].
- Leap 0x823498B8 by sub +0xF3AC: 0 (0x82349D34): anim 4 (forced, 0x82349D54), vx 0, +0xF3B0/+0xF3B4/+0xF3C0 0.0,
  +0xF3BC 1, sub 1. 1: waits until anim 4's position (sprite vt+0x98 +0x68) > 0.27, then the lunge (+0xF3B0 = +-speed
  by her flip), sub 2. 2: lunge; her own touch test sub_8234ADC8 (0x82349A3C), the target player (+0x2C handle) not
  busy (its vt+0x9C) and standing / walking (its vt+0x28C 0 or 1) -> **+0xF3A8 = bite 0x82349DA8**, sub 0
  (0x82349AC4..0x82349AD4), and on the host sub_823497F8 (online). After 0.8 s: sub 3; 3 -> walk (0x82349974) [seen].
- **The bite's effect on the player [seen, vt+108]:** while +0xF3A8 is the bite (0x82347BF0 / 0x82347BF8), with the
  player handle in +0xF418 (type 2), not busy, standing / walking and not held by anyone (+0x97C 0), vt+108 calls the
  game's own hold **sub_82449328(player, her handle)** (0x82347FDC); its ticks make an object and play **sound 193**
  (0x82347F84). Whenever +0xF3A8 is **not** the bite (and on her death, 0x82347B54..0x82347BAC) it lets go with
  **sub_824493F0(player)** (0x82348014 / 0x82347BA8) and clears +0xF418. The bite ends by itself (0.9 s, then spring
  back as its own sub-states) and returns to walk (0x82349E48, 0x8234A2D4). So the hold always ends with her own
  code, whatever ends the state (a hit, death, the engine letting go of its tracking). **Safe**, like the Imp's grab.
- The engine skips the approach (her own approach only leads in with a player within 70 px in front): from farther
  she lunges ~45 px and misses, back to walk. `.face`: she is turned first (her turn is TURN_FLIPS +0xF3CC, kTurn).
- **Not writable:** sound 194 is played by her picker, not by the leap. Smallest way: the script plays it
  (`sound 194` before `attack own 1`); or an engine field `AttackOwn::sound` played through the format-2 sound service
  (kFnSound, already checked) when the attack starts. Recommended: the script line (no engine change).
- OWN_WAITS: leap sub 1 waits on 27% of anim 4 (and sub 3 on 0.43-0.51): a wait on her animation inside a
  function-pointer state, which OwnWait (u32 state field) can't express. Engine need (optional, MINOR): OwnWait for
  pointer states (a list of function addresses + sub_off). Without it the AI's `anim` during the leap can cut it short
  (no freeze: any animation passes 0.27). Until then: no OWN_WAITS / kOwnWait entry.

```cpp
    // Succubus, her leap and bite: her state is the function in +0xF3A8, its sub-state +0xF3AC. Her approach's roll
    // sub_8234BA28 stores +0xF3AC 0 and +0xF3A8 = the leap 0x823498B8 (its sub 0 plays anim 4); its lunge's touch sets
    // the bite 0x82349DA8, during which her vt+108 sub_82347AA8 holds the player (sub_82449328) and lets go whenever her
    // state is no longer the bite (sub_824493F0). Mode 1: the roll's stores, from her walk 0x82348B10, turned to her
    // target first, not in the air; tracked until she walks again
    {"sakyu", 0x82347AA8, 1,
     {{.kind = AENTER, .modes = M1, .gate_off = 0xF3A8, .gate_size = 4, .gate_closed = 0x82348B10u,
       .w = {{W32(0xF3AC, 0), W32(0xF3A8, 0x823498B8u)}}, .ground = true, .face = true}},
     {{0x82348258, 0x616BF3A8u}, {0x8234825C, 0x7D7F582Eu},
      {0x82348DD8, bl_word(0x82348DD8, 0x8234BA28)}, {0x8234BB00, 0x3D208235u}, {0x8234BB04, 0x392998B8u},
      {0x8234BB10, 0x614AF3ACu}, {0x8234BB14, 0x616BF3A8u}, {0x8234BB18, 0x39000000u}, {0x8234BB1C, 0x7D1F512Eu},
      {0x8234BB20, 0x7D3F592Eu},
      // (the leap: its sub-state, sub 0's anim 4, its return to walk, the bite)
      {0x823498D8, 0x3B7BF3ACu}, {0x823498DC, 0x817B0000u}, {0x82349D48, 0x38800004u},
      {0x82349D54, bl_word(0x82349D54, kFnSetAnim)}, {0x82349D90, 0x917B0000u}, {0x82349968, 0x3D408235u},
      {0x82349970, 0x616BF3A8u}, {0x82349974, 0x394A8B10u}, {0x82349978, 0x7D5F592Eu}, {0x82349AC0, 0x3D208235u},
      {0x82349AC4, 0x39299DA8u}, {0x82349AD0, 0x7D3F592Eu}, {0x82349AD4, 0x93DB0000u},
      // (vt+108's hold and its let-go; the bite's returns to walk)
      {0x82347B64, 0x615FF418u}, {0x82347BE8, 0x3D408235u}, {0x82347BEC, 0x616BF3A8u}, {0x82347BF0, 0x394A9DA8u},
      {0x82347BF8, 0x7F0B5040u}, {0x82347FDC, bl_word(0x82347FDC, 0x82449328)},
      {0x82348014, bl_word(0x82348014, 0x824493F0)}, {0x82349E48, 0x396A8B10u}, {0x8234A2CC, 0x3D408235u},
      {0x8234A2D4, 0x394A8B10u}}},
```
(`.ground`: her walk is on the floor; her own leap starts there. `.face`: needs her kTurn entry, which exists.)

```python
    "sakyu": ({"what": "starts her own leap: animation 4, a lunge of about 45 px; if her body touches the player "
                       "(standing or walking) she bites: she holds on to them for 0.9 s with her own bite (its own "
                       "damage and sound 193), springs back for 1 s and walks again; a miss walks again after 0.8 s "
                       "(her leap's sound 194 is her approach's: play it with `sound 194`)",
               "modes": OWN_BESIDE, "anim": None, "loop": 0, "release": None, "projectile": None, "ground": True,
               "face": True, "lasts": 190, "waits": True,
               "start": "only while she walks (not while disguised, attacking, hurt or in the air); she turns to the "
                        "player first"},),
```
`lasts` [inferred]: bite path ~0.3 + 0.2 + 0.9 + 1 s; a miss ~75 frames. `waits: True` is honest about the leap but
the Enemy Maker wording reads OWN_WAITS (none here): see the engine need above. Remove "sakyu" from OWN_TOUCH (she now
has an attack own; OWN_TOUCH is read only for bases without one, but docs_ai_reference.py lists it).

Script (basegame_sakyu.json, approach's roll): `goto leap` stays (her copy's own leap); to use her own, in walk__loop
before `goto approach`:
```
        sound 194   # SE_EN_SACUBAS_TOBITSUKI (her own leap's sound is her approach's)
        attack own 1             # her own leap and bite (beside her own AI; refused unless she walks)
```
not_expressible: "Her bite's hold on the player is left to her own code (attack own 1), which works only beside her
own AI."
Also possible later: her claw 0x82348FD0 as attack own 2 (the same two writes with 0x82348FD0, sound 192) [not read].

---------------------------------------------------------------------------------------------------------------------
## troop (Gurkha Master): attack own 1 = attack A, 2 = attack B

- vt+108 = slot 0x821E5368+108 = **0x82364338** [seen]: only records its position in +0xF37C; its attacks run in its
  state functions, not in vt+108. Think 0x823643D8 calls +0xF3C8 (0x82364518 / 0x8236451C) [seen].
- Setter **sub_82364788(obj, fn)** [read in full, seen]: returns if +0xF3C8 == fn; +0xF3C8 = fn (0x823647A0); +0xF3B4
  = 0.0 (0x823647C4); +0xF3CC = 1 (entry byte, 0x823647C8); returns if dying (+0x1D2); then, when its model +0xF3A4
  has part 24 (model +0xCC -> +0x60) with flag 8 set, tail-calls sub_823CF638(model) (0x82364800), which re-attaches
  that part (clears its flags 4 / 8 and the parts' 0x20). Part 24 is its blade: attack A / B detach it with
  sub_823CF568 (sets flag 8; 0x823656BC, 0x8236602C; also 0x823668C8 in state 0x82366808) and re-attach it themselves
  (0x823653DC, 0x82365A6C).
- **The call, replicated by writes:** from rest only, the tail call never happens: every way into rest 0x82364CF0 is
  through the setter (0x82364CC8, 0x82365188, 0x8236535C, 0x823659C4: all stores of the rest function are setter
  arguments), which re-attaches the blade when flag 8 is set, and rest's own code (decide sub_82364808) detaches
  nothing [seen]. So in rest, flag 8 of part 24 is clear and the setter is exactly its three stores, in order
  [inferred from the call sites; the model's flags are not read live]. No call needed.
- Decide (called by rest at 0x82364DB4, walk, step back; not a state) passes attack A 0x823651A8 (0x82364C04) or B
  0x82365880 (0x82364B8C, 0x82364C40) to the setter (0x82364C48) [seen]. A's entry (byte +0xF3CC, 0x823651D4) puts
  model animation 4 (0x82365208), B's 5 (0x823658E4); both end in rest through the setter (0x8236535C, 0x823659C4)
  once the model's animation is over (+0x48 bit, 0x82365348) [seen].
- **Engine need (blocking for troop):** attack_own refuses when `sprite0()` is 0, and troop has no generic sprite
  (kNoSprites "troop"; its own code reads no +0x108) [seen for its code, inferred for its +260 vector]. So every
  `attack own` on troop is refused today. Smallest fix: an `AttackOwn::no_sprite` flag (skip the sprite0() check; its
  vt+108 reads no sprite and `.anim` is -1). Its +0x117 check stays (unknown whether troop sets it [inferred: set, as
  every enemy's base update]).
- No `.face` (no kTurn entry for troop; its decide turns it to the player itself). `.ground` true (it attacks from the
  floor; B moves 500 px/s with its own cell checks). No OWN_WAITS: it waits on its model's animation, which the AI's
  `anim` (sprite) can't touch.
- Optional `need`: awake byte +0xF3C0 != 0 (`need_off = 0xF3C0, need_size = 1, need_ne = true, need_val = 0`) if it
  should not attack before its own AI has woken; harmless either way (after the attack it rests, asleep again).

```cpp
    // Gurkha Master: its state is the function in +0xF3C8, set by sub_82364788 (fn, its timer +0xF3B4 0.0, entry byte
    // +0xF3CC 1; then its blade re-attached when detached, never so in rest: every way into rest passes that setter).
    // Its decide (from rest) passes attack A 0x823651A8 (model animation 4) or B 0x82365880 (5); both end in rest
    // through the setter. Mode 1: the setter's three stores, only while it rests 0x82364CF0, not in the air; tracked
    // until it rests again. Needs AttackOwn::no_sprite (it has no sprite)
    {"troop", 0x82364338, 2,
     {{.kind = AENTER, .modes = M1, .gate_off = 0xF3C8, .gate_size = 4, .gate_closed = 0x82364CF0u,
       .w = {{W32(0xF3C8, 0x823651A8u), W32(0xF3B4, 0), W8(0xF3CC, 1)}}, .ground = true /*, .no_sprite = true */},
      {.kind = AENTER, .modes = M1, .gate_off = 0xF3C8, .gate_size = 4, .gate_closed = 0x82364CF0u,
       .w = {{W32(0xF3C8, 0x82365880u), W32(0xF3B4, 0), W8(0xF3CC, 1)}}, .ground = true /*, .no_sprite = true */}},
     {{0x82364518, 0x616BF3C8u}, {0x8236451C, 0x7D7F582Eu},
      // (the setter, whole: its compare, its three stores, the dying return, the blade test and its tail call)
      {0x8236478C, 0x396BF3C8u}, {0x82364794, 0x7F0A2040u}, {0x82364798, 0x4D9A0020u}, {0x823647A0, 0x908B0000u},
      {0x823647B0, 0x614AF3B4u}, {0x823647B4, 0x6108F3CCu}, {0x823647B8, 0x38E00001u}, {0x823647C0, 0xC00B30C4u},
      {0x823647C4, 0x7C03552Eu}, {0x823647C8, 0x7CE341AEu}, {0x823647CC, 0x4C820020u}, {0x823647E4, 0x816300CCu},
      {0x823647E8, 0x816B0060u}, {0x823647F4, 0x816B0000u}, {0x823647F8, 0x556B0739u}, {0x82364800, 0x4806AE38u},
      // (decide's attacks and its setter call; rest's call of decide)
      {0x82364B88, 0x3D608236u}, {0x82364B8C, 0x388B5880u}, {0x82364C00, 0x3D608236u}, {0x82364C04, 0x388B51A8u},
      {0x82364C3C, 0x3D608236u}, {0x82364C40, 0x388B5880u}, {0x82364C48, bl_word(0x82364C48, 0x82364788)},
      {0x82364DB4, bl_word(0x82364DB4, 0x82364808)},
      // (A's and B's entries and model animations, their returns to rest)
      {0x823651BC, 0x3908F3CCu}, {0x823651D4, 0x88A80000u}, {0x823651DC, 0x3BC00004u}, {0x82365208, 0x93CB006Cu},
      {0x82365898, 0x3908F3CCu}, {0x823658B0, 0x88A80000u}, {0x823658B8, 0x3B600005u}, {0x823658E4, 0x936B006Cu},
      {0x82365350, 0x3D608236u}, {0x82365358, 0x388B4CF0u}, {0x8236535C, bl_word(0x8236535C, 0x82364788)},
      {0x823659B8, 0x3D608236u}, {0x823659C0, 0x388B4CF0u}, {0x823659C4, bl_word(0x823659C4, 0x82364788)}}},
```

```python
    "troop": ({"what": "starts its own attack A: its model's animation 4, its blade thrown out (300 px/s) and caught "
                       "again by its own code, with its own sounds, then it rests", "modes": OWN_BESIDE, "anim": None,
               "loop": 0, "release": None, "projectile": None, "ground": True, "lasts": 120,
               "start": "only while it rests between its moves (not while it walks, lunges, attacks or is hurt)"},
              {"what": "starts its own attack B: its model's animation 5, a rush at 500 px/s that its own code stops at "
                       "walls, with its own sounds, then it rests", "modes": OWN_BESIDE, "anim": None, "loop": 0,
               "release": None, "projectile": None, "ground": True, "lasts": 120,
               "start": "only while it rests between its moves (not while it walks, lunges, attacks or is hurt)"}),
```
`lasts` [inferred, placeholder]: its model animations' lengths are in its model data, not read. Remove "troop" from
OWN_TOUCH (as sakyu).

Script (basegame_troop.json): in attack_a, the line
`    pass_own = 0   # attack own 1 (its own attack: comes with its proxy entry, docs/research/ai_copies/troop.md)`
becomes
`    attack own 1   # its own attack A (beside its own AI; refused unless it rests)` followed by
`    wait 2         # (its model animation's length: not read)`; in attack_b likewise `attack own 2` and `wait 2`.
not_expressible: "Its two attacks are left to its own code (attack own 1 / 2), which works only beside its own AI."

---------------------------------------------------------------------------------------------------------------------
## Engine needs (summary)
1. **troop:** `AttackOwn::no_sprite` (skip the sprite0() refusal); without it troop's entries never start. MAJOR for
   troop only.
2. **need_off / need_size / need_ne / need_val**: used by frdm / sedm (+0xF434 == 0); already in the working copy's
   hodai_exe.h and attack_own (lines ~210-215, ~1843).
3. **sakyu, optional:** sound 194 (script line recommended), OwnWait for function-pointer states (MINOR).

## Open doubts
- frdm/sedm `need` +0xF434: a judgement call (it only guards a rare appear-again after a hit); safe to drop.
- troop: that its +260 sprite vector is empty and that +0x117 is set were not read live [inferred].
- `lasts` values are estimates (no timers on the approach parts; troop's model lengths unread).
- Whether the claw (sakyu) and sedm's dive should also be offered: not asked; both follow the same pattern.
