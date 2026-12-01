# AI copies that behave like the original (plan, 2026-11-29)

Status: step 1 (shared features) in progress in the "Imp AI copy" session. The user's goal: every base-game and DLC
enemy's AI copy (`tools/hodlib/ai_originals/*.json`) behaves like the original, with plain-words report lines.
Decoded notes per enemy: `docs/research/ai_copies/<base>.md` (the Imp first: `imp.md`).

## Steps

1. **Shared features** in the language, both engines and the preview (below), engine version 2 -> 3.
2. **The Imp done exactly:** "Only my AI" for it (the proxy's kReplace), `attack own 1/2/3` = its own swoop, grab and
   shot run by its own code on the copy (mode 2: its think runs while it is in that attack's states), the rest in the
   script with the new features. Game test.
3. **Every other enemy** in batches (Opus decoding): rewrite each script with the new features, re-word each
   `not_expressible` line in plain words (what the player sees, why it can't be done when it truly can't).

## The shared features (one new opcode `EXT id n`, pure functions appended to FUNC)

`EXT` pops n values, calls `Host::ext(id, args, n)` and pushes its result (a statement pops it). Programs that use none
keep bytecode format 1; with any, format 2 (an old engine refuses the program, so the enemy keeps its own AI: never a
half-understood script). Ids are in `enemyai.EXT` (the specification), the same in `hodai_vm.h`.

| Script | What | Base-game copies (hodai_exe.h) | DLC clones (hodai_engine.cpp) |
|---|---|---|---|
| `vx`, `vy` | its velocity, px a frame | +128/+132 | +172/+176 |
| `velocity VX, VY` | a movement setting: that velocity every frame, without turning it | writes +128/+132 | library speed s123 |
| `frame_time` | this frame's length, s | the think's dt | the think's dt |
| `hard_mode` | 1 on Hard | the lobby's difficulty | its +560 (to confirm) |
| `room`, `room(player)`, `room(home)` | the room number there (0 outside a room) | the stage cell word's high byte (`sub_823C3150`) | the same (exe leaf) |
| `hit` | 1 on the frame after it lost HP | HP compare | HP compare |
| `in_water` | its position is in water | cell bit 0x08 (to confirm) | the same |
| `placement(N)` | the level editor's placement setting N of this enemy | per-class field reads the compiler emits (`EXT field`) | per-base fields |
| `offset DX, DY` | its picture drawn that far from its body | first sprite vt+0x38 | library (to find) |
| `opacity P` | 0..100 % | sprite colour / alpha (to confirm) | library (to find) |
| `rotate DEG` | its picture turned | `sub_82240178` | library (to find) |
| `scale S` | its picture's size | (to find) | s192 |
| `show` / `hide` | its picture shown or hidden | sprite vt+0x20 | s187 |
| `sound N` | a game sound at its position | `sub_82250AD8` | (to find) |
| `effect N` | a game effect at its position | (to find) | PushEffect |
| `teleport DX, DY` / `teleport home` | moved at once | +88/+92 | s122 |
| `sin`, `cos`, `atan2` (degrees), `sqrt`, `floor`, `round`, `randint(A, B)` | maths; randint as the game's (whole, B never) | VM | VM |

Not possible, said in the reports: decisions synced online by the original's own messages (our AI can't send network
messages; attacks started with `attack own` keep their own sync), motions of 3D-model enemies (Final Guard, Dullahan,
Treant, Great Armor: their model animation moves them), and everything an enemy's own death code does (it always runs
as its own in every mode: so it is not missing).
