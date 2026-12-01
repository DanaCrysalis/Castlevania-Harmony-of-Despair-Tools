# R. The Creature (`DLL_FCfranc`), its own AI decoded (2026-11-29)

Read in the module's flat image (Wrexxial's `dll/enemy/DLL_FCfranc.dll` unpacked with `tools/bin/hodxex.exe`, image
base 0x88A00000). [seen] unless marked [inferred]. Used by `tools/hodlib/ai_originals/dlc_DLL_FCfranc.json`. Offsets
decimal (hex in brackets) of the DLL mirror object; units px, px/s, s; dt is the think's f1.

## Object and hooks

- Think 0x88A11B60; OnDamaged 0x88A12B78 sets +17623 [0x44D7], which the think clears every frame and nothing reads
  (no reaction to hits); OnDied 0x88A12B88 sets +17624 [0x44D8] -> state 5. s16 = +560 (Hard; `hard_mode`).
- State +17600 [0x44C0], previous +17604, sub-state +17608 [0x44C8] (dash), timer +17612 [0x44CC], facing side
  +17616 [0x44D0], entered +17620 [0x44D4], done +17621 [0x44D5] (the think returns at once).
- Command +17628 [0x44DC] (the state after the pause), walk time +17632 [0x44E0], walk direction +17636 [0x44E4],
  back-offs in a row +17640 [0x44E8], walks in a row +17644 [0x44EC], target +17648 [0x44F0], pause time +17692
  [0x451C], facing to take +17712 [0x4530].
- Part 0 = body, part 1 = its death picture.

## Activation (0x88A11800) and set-up (0x88A11700)

- Facing from +188: < 0 -> side -1, part 0 flip 0; else +1, flip 2. Part 0 shown, part 1 hidden.
- With +560: part 0 +16 = 2.0 [inferred: its animation speed; the dash writes 4.0 and puts 1.0 back].
- Pause time +17692 = 1.5 (1.0 with +560).

## Target (0x88A128C8) and side (0x88A12AC0)

- With at most one player in its list: the exe's target +17596 when its room +545 == the target's +544, else none (-1).
  With more: the nearest player (squared distance to its position +164/+168) whose room is its own room +545.
- Side = target x - own x > 0 ? 1 : -1; |dx| returned too.

## States

- **0:** state 1. **1 wait** (entry: timer 0, vx 0, anim 0 mode 1): every frame the decision function; offline (or the
  host) when +545 == +544: target, command 3, walk time = trunc(RandFloat(1, 2) x 100) x 0.01 (RandFloat(0.7, 1.5)
  with +560), facing = side, direction = side, or -side when |dx| < 64 (the back-off count is not touched); state 6.
- **2 decide** (entry as state 1; the same frame): target; none -> command 1, state 6 (its facing kept). Else
  `(walks < 7 ? RandInt(0, 10000) : 0) < 3000` -> dash: walks 0, command 4, facing = direction = side. Else walk:
  command 3, walks + 1, walk time as above, facing = side; back-offs < 3 and |dx| < 64 -> direction -side, back-offs + 1;
  else back-offs 0, direction side. State 6.
- **6 pause:** entry: timer 0, vx 0, facing +17616 from +17712 (flip 0 / 2), floor probe (+568, +572) = (facing x 4, 15),
  anim 0 mode 1. Timer += dt; at the pause time: state = command, position = the command's position (+17704/+17708:
  where it stood, or the host's on a guest, where +17716 makes it slide there over the pause).
- **3 walk:** speed 50 (80 with +560). Entry: vx = direction x speed, anim 1 mode 1. Every frame: (direction < 0 ?
  left wall +608 : right wall +612) or no floor +600 -> direction = -direction, floor probe = facing x 4 (the probe stays
  on the facing side), vx = direction x speed. Walk time over -> state 2.
- **4 dash:** entry: timer 0, vx 0, sub 0, anim 1 mode 1, part 0 +16 = 4. Sub 0: 1 s, then sub 1, vx = direction x
  160. Sub 1: wall on the direction's side or no floor -> vx 0, +16 = 1, state 2; 1 s over -> +16 = 1, state 2.
- **5 dying:** entry: v = 0, part 0 hidden, part 1 shown, gravity off (s163 0); when part 1's animation ends (+172) it
  hides part 1 and sets +17621.

## Online

The decision runs only offline or on the host (+17418 / +17416); 0x88A12250 packs the command (state, walk time,
direction, facing, position) into a message; a guest (0x88A12384) takes the next command from its queue (+17720),
pausing 1 s or 1.5 s less the message's age.

## In the script

- Walking backwards: `velocity dir x speed, vy` without turning. Walls ahead (`wall_ahead`, the facing side) when it
  walks the way it faces; backing into a wall has no sensor, so the copy reverses when its x stopped changing.
  `ledge_ahead` is on its facing side, as its floor probe.
- No sounds of its own (no sound queue writes). No placement settings.
