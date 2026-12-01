# R. Hunchback = Fleaman (`DLL_FCnomi`), its own AI decoded (2026-11-29)

Read in the module's flat image (Wrexxial's `dll/enemy/DLL_FCnomi.dll` unpacked with `tools/bin/hodxex.exe`, image
base 0x88880000). [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/dlc_DLL_FCnomi.json` and
`tools/hodlib/ai_placement/DLL_FCnomi.json`. Offsets decimal (hex in brackets) of the DLL mirror object; units px,
px/s, s; dt is the think's f1.

## Object and hooks

- Think 0x88891E18: +17672 [0x4508] set -> the Igor think 0x88892A50, else 0x88891E30. OnDamaged 0x88893A60 sets
  +17619 [0x44D3]; OnDied 0x88893A70 sets +17620 [0x44D4] -> state 6. s16 = +560 (Hard; `hard_mode`).
- State +17600 [0x44C0], previous +17604, timer +17608 [0x44C8], side +17612 [0x44CC] (-1 / +1; flip 0 when +1,
  2 when -1), entered +17616 [0x44D0], done +17617 [0x44D1].
- Jump flags: +17660 [0x44FC] keep (no turn next jump), +17661 [0x44FD] turn next jump, +17662 [0x44FE] leap next.
  Out-of-room time +17664 [0x4500].
- Carried mode: +17636 [0x44E4], the eagle's handle +17640 [0x44E8], its position +17644/+17648.

## Placement (s4 0x888917E0, the level editor's Mode)

Bit 0 set -> +17636 = 1 (rides an eagle); else bit 4 (0x10) set -> +17672 = 1 (Igor mode). The activation then puts
state 4 (carried) or 7 (Igor); else state 0. The decoder: `field(17636, u8) + 16 * (field(17636, u8) == 0) *
field(17672, u8)` (0 / 1 / 16).

## Normal think (0x88891E30)

- Preamble: done -> return; died -> state 6; hit (+17619) while in state 0 (normal mode) -> state 1, out-of-room 0.
- **0 wait** (0x88891F08): entry: timer 0, vx 0, anim 0 mode 1. Wakes when +545 == +544 and |target x - x| < 128 and
  |target y - y| < 128 (+156/+160 against +164/+168); the timer then runs, so it leaves for state 1 on that frame.
- **1 pause** (0x88891FF8): entry: timer 0, vx 0, anim 1 mode 1. +545 != +544: out-of-room += dt, > 5 -> state 0;
  else out-of-room 0. Timer > 0.1: +17662 -> clear, state 3; same room and |dx| < 32 and |dy| < 32 -> 3; else 2.
- **2 hop** (0x88892130), entry: +17660 -> clear; elif +17661 -> clear, turn (side and flip); elif s16 or RandInt(0,
  10000) < 4000 -> faces the target (0x88893A00). vx = side x 140, vy = -90, anim 2 mode 0. Every frame: a wall on its
  side (+608 / +612) -> vx = side x 16; vy < 0 and ceiling +604 -> vy = 0; vy > -1e-5 and +67 == 0 (landed): at a
  wall -> +17660 and +17662; state 1. Out-of-room counted (not checked) here.
- **3 leap** (0x88892368): the same with vx = side x 60, vy = -250; landing at a wall sets +17661.
- **4 carried** (0x88892678): v = 0; its per-frame hook 0x88891D28 finds the eagle (0x888925A0: an object named
  `DLL_FCaltair` near its position 26 px up; none -> +17636 = 0). With the eagle: its position = the eagle's + (0, 26),
  side by the way it moved; once its probes are set and free: a target in its room 0 < dy < 256 below and |dx| < 64 ->
  state 5. Without: state 5 when its probes are free, else 6 (dies).
- **5 drop** (0x88892868): entry: v = 0, anim 2 mode 0, gravity on (s163 1), its collision box from its sprite; landed
  (+67 == 0) -> state 1.
- **6 dying** (0x888929B0): v = 0, part 0 hidden, part 1 (death picture) shown, gravity off, probes off; when part 1's
  animation ends it hides it and sets done.

## Igor think (0x88892A50, states 7-12) [read in outline]

- 7 (0x88892C98): anim 1, finds a `DLL_FCfranc` at its position 24 px down and links to it (s293 / s294); linked ->
  state 8; with no Creature it stays here.
- 8/9 (0x888933D0): rides the Creature (anim 1). 10 (0x88892DF0): thrown: vx = side x 120, vy = -350, a 0.7 s turn
  timer, ceiling stop, lands -> 9. 11: 2 s, then 9. 12 (0x888930B8): slides to a point from the Creature's message.
- While hurt it flickers (+17673, part 0 visibility toggled); the Creature's death ends it (+17620).

## In the script

- The jumps set their speed once and let the game's gravity act: `velocity ahead, up` with `up` the speed it set on
  the first frame and `vy` after. The landing test is its own (`vy >= 0` and `on_ground`).
- The side: its own `side`, read once from `facing_player` and dx (the facing it was placed with).
- Mode 1 drops at once (what it does without an eagle); Mode 16 runs the normal states.
- No sounds of its own (no sound queue writes).
