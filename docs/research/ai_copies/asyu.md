# Astarte (`asyu`), her own AI decoded (2026-11-29)

Read in TU2's image (`tools/ppc.py`, an annotating disassembler over it) lined up with the recompiled C
(`harmonyrecomp_recomp.118.cpp` for the back leap). [seen] unless marked [inferred]; [game-tested] marks facts from the
boss-copies session's game tests (its notes: `astarte-wake.md` in the group side-session notes). Used by
`tools/hodlib/ai_originals/basegame_asyu.json`. Units: px, px/s, s; dt is the think's f1. Her record, ctor and the
kBaseClasses row are in `boss-re-astarte-dracula.md` (same notes folder). No `ai_placement/asyu.json`: the level editor
has no FLAG_FIELDS entry for her (her one placement value is below).

## Object and vtable

- Vtable 0x821E1CD8: vt+0x08 0x8225FD98 first update, vt+0x1C 0x82260D70 (online damage applied), vt+0x24 0x82260FF0
  (online event: sets the whirlwind/death states), vt+0x4C 0x82261910 placement, vt+0x58 0x82260F50 death start,
  vt+0x68 0x8225FF18 activation, vt+0x6C 0x82260368 per-frame extras, vt+0x70 0x82260CC8 think, vt+0x84 0x82260DD0 hit,
  vt+0x88 0x82260EB0 death, vt+0x9C 0x82267720 (room/collision work, can set 0x82264E88: not traced).
- **Think** 0x82260CC8 [game-tested]: skips while loading (`sub_82242798`) or while her extra sprites +0xF438/+0xF43C are
  missing; when dying (+0x1D2) calls vt+0x58; then calls the **state function in +0xF420** (f1 = dt).
- A state change writes: +0xF424 = old +0xF420, +0xF420 = new, +0xF40C (state timer) = 0, +0xF428 (first-frame) = 1.
  +0xF42C = the state after the pause; +0xF464 = the state after a walk, +0xF468 = after a turn (0 = back to ready).
  +0xF430 = her last move number; +0xF414 = target handle; +0xF410 = facing (+1 right with sprite flip 2, -1 left,
  `sub_82261E40(f)`, which also flips her sprites).
- First update 0x8225FD98 [game-tested]: +0xF358 = 0x1A (sound bank 26, VX_ASH), makes her two extra 0x48 objects from
  `data/opd/boss/asyu/p_asyu.opd` (+0xF438, +0xF43C), first state 0x82262378.
- Activation vt+0x68: facing from +0x78's sign; finds the floor under her (`sub_823C2D80`, 100 steps of 5 px); animation 6.
- Animations: `sub_82261F40(obj, N, loop)` plays N on her first sprite and N+1 on her second.
- Placement vt+0x4C: nibble 0 -> +0xF48C = n * 10.0, 0 -> 15.0 (the charm's hold time base, below).

## Target and tests

- Target `sub_82266820` [game-tested]: a random live player (not held: player+0x93C) whose room equals hers, aimed at
  (x, y-16). Re-picked every frame of the ready state.
- Wake / "target in her room" `sub_82266250` [game-tested]: the room (high byte of the stage cell, `sub_823C3150`) at
  her ground point +0x58/+0x5C (the floor cell under her) must equal the target's. With no floor under her, or another
  room's, she stays a dormant picture that can't be hit.
- Player in front `sub_82266318`: (target.x - x) * facing > 0.
- Charmable player `sub_82266630`: some player in her room, not held, whose form object (player+0x924) vt+0x248 is false.
- Blocked ahead `sub_822664A0`: a 16 px probe ahead (`sub_8224EAF8`) or a floor test (`sub_8224E7C0`, mask 0x10): a wall
  or a drop [mask meaning inferred].

## States (online numbers are the ones her messages carry: receive 0x82260908, send 0x82261D20)

- **0x82262378 start:** waits for +0x116, loading and her two parts -> **0x82262450** (vx 0) -> idle.
- **0x822624B8 idle (online 0):** animation 6 loop; target; when in her room: +0xF42C = intro, state pause, sends 0.
- **0x822625D0 intro (1):** animation 8; `sub_82599F08(0)` + `sub_82224210(5, 0)` (boss music, game mode 5); 1.05 s -> ready.
- **0x822626C8 ready (2):** animation 10, +0x11D = 1, vx 0; (+0xF490 -> +0xF476 = 1); online only the host decides;
  target; when in her room the **picker 0x82261F98**:
  - last != 6 and a charmable player and RandInt(0, 100) < 30 -> 6 (target = that player; no walk).
  - else RandInt(0, 3): 0 -> 9 (8 if last was 9), 1 -> 8 (7 if last 8), 2 -> 7 (9 if last 7). Reach (|dx| beyond
    it: walk first): 7 50 px (0x821C4524), 8 40 px (0x821D8F34), 9 180 px (0x821DB888).
  - behind = not in front. +0xF430 = move; +0xF42C = the move's entry; far: +0xF464 = it, +0xF42C = walk; behind:
    +0xF468 = +0xF42C, +0xF42C = turn; state pause; sends (move, far, behind).
- **0x82262798 pause (3):** +0x11D = 1, vx 0, animation 10 unless it came from idle; waits 1.0 - +0xF450 s (+0xF450:
  the online message's delay) -> +0xF42C.
- **0x82262878 walk (4):** animation 12; vx = facing * 64 (0x821D6C94); length +0xF460 = random(0.5, 1.5) on each entry
  (unless +0xF490); its timer +0xF45C reset unless it came from a turn. Blocked ahead: +0xF468 = walk, state turn.
  At the end vx 0 -> +0xF464 (or ready).
- **0x82262A30 turn (5):** animation 14 (once), 0.56 s; animation 10; facing = -facing -> +0xF468 (or ready).
- **6 charm** 0x82262B50: animation 18, voice VX_ASH_WAZA_D, +0xF46C = 1 (vt+0x6C makes her heart, class 0x1B0
  `sub_824FB160`, 2/20 px ahead x facing, size 0.5 x +0xA8; handle +0xF470), 1.84 s -> **0x82262C38**: animation 20,
  VX_ASH_TEMP, +0xF491 = 1 (the heart is let go: its state 0x824FB9F0), 0.78 s -> **0x82262D08**: animation 22, 0.07 s ->
  **0x82263690**: animation 10, 3 s; if +0xF475 (a player caught) -> **0x82263790** laugh: animation 34, VX_ASH_WARAI,
  1.33 s, then `sub_82263858` (each held player in her room is put in player state 0x46, or 0x47 with several held)
  -> **0x82263A70**: animation 36, 1.12 s; online -> **0x82263DB8**: animation 38, VX_ASH_WAZA_A, 0.51 s, marks every hold
  record (+0xC = 1) -> ready; offline -> `sub_82263B30`: the held player in her room: |dx| >= 24 and a random bit clear
  -> back leap, else whirlwind (reach 128); walk (length (|dx| - 128) / 64) and turn as the picker -> pause. No catch
  -> ready.
  - The catch `sub_82262DC0` (called by the heart, 0x824FC738, which plays sound 0x137 on touch): one hold at a time
    (+0xF484); online only on the touched player's own machine (a 10-kind message, `sub_82441518`). `sub_82262EE0`: player
    alive (`sub_82451DF8`), not held, form vt+0x248/0x9C/0xA8 false -> hold record (16 bytes, +0xF484: player, timer =
    +0xF48C + 5.96 s), a 0x9C object on the player (`sub_8225E028`, +0xF488), player +0x93C = 1, +0xA90 = 1, player state
    0x5E; +0xF475 = 1.
  - Each frame `sub_82263140`: timer -= dt; while timer > +0xF48C nothing; then the hold object updates; at 0, or when
    the player's form says freed/dead, the player is let go (state 0x5F, +0x93C/+0xA90 = 0). `sub_82263490` (death,
    +0xF476) lets every hold go.
- **7 back leap** 0x82263F08: animation 24, SE_BS_ASH_AIR_AGE, 0.62 s -> **0x82263FD0**: animation 26, 0.37 s; then
  animation 28, VX_ASH_ATK1 or 2 (a random bit), SE_BS_ASH_JUMP; a wall line test (`sub_823C37D0`, mask 3) up to 150 px
  **behind** her (from 5 px up): dist = 150 or the hit's; vx = -facing * dist * 0.7 * 2.2727, ax (+0xF49C) = -1.125 vx,
  vy = -240 -> **0x82264348**: 0.8 s of vy += 300 dt, vx += ax dt (about 0.7 x dist back, 96 px up); every 0.15 s
  after 0.2 s +0xF492 = 1 (vt+0x6C: an afterimage, class 0x194 `sub_82501960`, 31 px ahead, at 20 degrees); then a
  braking ax from +0xF494 x 0.3 [exact form inferred] -> **0x822645C8**: falls (vy += 192 dt), afterimages, until
  `sub_82240348(obj, 5, 0)` says landed -> **0x82264768**: animation 30, SE_BS_ASH_CHAKUTI, vx 0, 0.37 s -> ready. Whole:
  about 3.2 s [inferred]. Direction: backward [seen sign; the reading "a leap away" inferred].
- **8 sleeve swipe** 0x82264850: animation 40, 0.67 s -> **0x822648F8**: animation 42, SE_BS_ASH_SODE_FURI, VX_ASH_ATK1/2,
  0.36 s -> **0x82264A28**: vx = facing * 160 (0x828F6034), vx += facing * -320 dt for 0.5 s, then 0 -> **0x82264B28**:
  animation 44, 0.47 s -> ready.
- **9 whirlwind** 0x82264BE0: animation 46, SE_BS_ASH_AIR_AGE, 0.43 s -> **0x82264CA8**: animation 48, 0.3 s ->
  **0x82264D60**: animation 50, VX_ASH_ATK1/2, SE_BS_ASH_AIR_FURI, +0xF4A4 = 1 (vt+0x6C: class 0x194 `sub_82500728`
  60 px ahead, size 1.25 x +0xA8; +0xF4A8 = its +0x188 (5) x 0.1 = 0.5), 0.4 s -> **0x82264E88**: animation 52,
  +0xF4A8 - 0.4 s -> **0x82264F50**: animation 54, 0.27 s -> ready. About 1.5 s.
- **10 death:** vt+0x88: generic death `sub_82247990`, sends 10, vt+0x58 -> **0x82265008** (lets the held player go;
  animation 56, 0.33 s) -> **0x82265148** (animation 58, 1.05 s, body pieces: class 0x8C objects from p_asyu.opd, random
  -25..25, -300/-40 speeds) -> **0x82265478** (VX_ASH_OUT, SE_BS_ASH_OUT, effects, class 0x98 and 0x6C objects) ->
  **0x82265CA0** (SE_GM_KABE_KOWARERU) -> **0x82265D68** (sparks, alpha 255 -> 0 over 3 s), then removed.
- **Hit** vt+0x84: in ready, pause or walk, RandInt(0, 10) < 1 and HP > 0 -> voice VX_ASH_DAM. No flinch, no hurt state.
- No HP phases and no Hard-mode reads in her think, picker or moves [seen: none found].

## Sounds

Everything is by name (`sub_825993B0(name, pos, 0)`, bank 26): VX_ASH_DAM, VX_ASH_WAZA_D, VX_ASH_TEMP, VX_ASH_WARAI,
VX_ASH_WAZA_A, VX_ASH_ATK1, VX_ASH_ATK2, VX_ASH_OUT, SE_BS_ASH_AIR_AGE, SE_BS_ASH_JUMP, SE_BS_ASH_CHAKUTI,
SE_BS_ASH_SODE_FURI, SE_BS_ASH_AIR_FURI, SE_BS_ASH_OUT, SE_GM_KABE_KOWARERU. By number only the heart's touch, 0x137
(311), in the heart's own code.

## Proxy needs

Base-game boss copies are data only today (kDataOnly); these entries are what `attack own 1 / 2 / 3` would need. Start
each one only in ready (0x822626C8), pause (0x82262798) or walk (0x82262878), when not dying (+0x1D2) and not loading.

- **State field** +0xF420 (a function pointer, not a number). Start: +0xF424 = old +0xF420, +0xF420 = the entry,
  +0xF40C = 0.0, +0xF428 = 1, +0xF430 = the move number, +0xF42C = +0xF464 = +0xF468 = 0, vx (+0x80) = 0. Returns when
  +0xF420 is 0x822626C8 again. Waits: yes.
- **attack own 1** = charm: entry 0x82262B50, move 6; target +0xF414 = a charmable player (`sub_82266630`). Runs
  0x82262B50, 0x82262C38, 0x82262D08, 0x82263690, then on a catch 0x82263790, 0x82263A70, 0x82263DB8 or the follow-up
  (back leap / whirlwind through pause/walk/turn). **Longer than the engine's 5 s limit** (5.7 s on a miss, about 9-12 s
  on a catch): needs a longer let-go or the copy loses control early.
- **attack own 2** = whirlwind: entry 0x82264BE0, move 9; runs 0x82264CA8, 0x82264D60, 0x82264E88, 0x82264F50.
- **attack own 3** = back leap: entry 0x82263F08, move 7; runs 0x82263FD0, 0x82264348, 0x822645C8, 0x82264768.
- Her own picker runs from ready on its own (`bl 0x82261F98` at 0x8226278C, word 4BFFF80D): with "only my AI" it must
  be kept from running (and her pause/turn/walk chain then belongs to the script).
- Online: her picker sends each choice (`sub_82261D20(obj, move, far, behind)`); an entry started by the proxy sends
  nothing unless the proxy calls that too, so other machines would not see it.
- Code words to check: 0x82262244 `addi r11,r11,0x2B50` (396B2B50), 0x82262258 `addi r11,r11,0x3F08` (396B3F08),
  0x82262280 `addi r11,r11,0x4BE0` (396B4BE0), 0x822621D4 `stw r27,0(r26)` (+0xF430, 937A0000), 0x82262364
  `stw r5,0(r11)` (+0xF420 = pause, 90AB0000), 0x82260D44 `ori r11,r11,0xF420` (616BF420, the think's call).

## New shots

None in `enemyai.SHOTS`: her heart (class 0x1B0, `sub_824FB160`), whirlwind (0x194, `sub_82500728`) and afterimages
(0x194, `sub_82501960`) are her own objects, left to `attack own`.

## Open

- The heart's own flight (speed, range: 600.0 is read in 0x824FC738) and the whirlwind's motion and damage: not traced.
- The back leap's descent brake (+0xF494, set in the ctor and at 0x8226858C) and its exact landing.
- vt+0x9C 0x82267720 and vt+0x24 0x82260FF0: not traced beyond the states they set.
