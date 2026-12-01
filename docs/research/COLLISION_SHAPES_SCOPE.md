# Scope: left/right half and quarter collision blocks (a "Collision shapes" game mod)

Status: scope only (2026-11-22). Nothing built. Facts marked **[code]** were read in the recompiled code
(`external/Harmony-of-Despair/generated/default`); **[data]** from the shipped stages in the editor's library;
**[design]** is a proposal.

## 1. What the game can do today

- Collision is one byte per 16×16 cell. On a plain (non-slope) cell, 0x20 = half cell and 0x10 picks which half:
  0x23/0x33 top/bottom solid, 0x21/0x31 jump-through ledges. **[code, game-tested 2026-11-15]**
- The wall probe (`sub_823C2468`, mirrored by `sub_823C2720`) decides a half by the **vertical** position in the
  cell only (y & 15 above or below 8); x is used only for the push-out distance (`16 - (x & 15)`). The floor and
  ceiling probes follow the same rule. **No code splits a cell left/right, and no flat height other than 0 and 8
  exists.** Slopes are the only in-between heights (offset 0/4/8/12 px + a gradient of 1, 1/2 or 1/4). **[code]**
- So left/right halves and quarters need new game logic, not data. They cannot be "overlapped" either: the stage's
  collision is a fixed cell grid (by tile), never a free position.

## 2. Who reads collision **[code]**

Only the main program (exe). No player, enemy or shot module calls these functions directly (they reach them
through exe code). Distinct calling functions in the exe:

| Function | What it is | Callers |
|---|---|---|
| `sub_823C2D80` | floor probe | 123 |
| `sub_823C2720` / `sub_823C2468` | wall probes (two sides) | 62 / 51 |
| `sub_823C29C8` | ceiling probe | 46 |
| `sub_823C2340` | in-water test | 8 |
| `sub_823C31D8` | raw cell read (returns the byte) | 95 |

The four probes are where shapes must be taught. The 95 raw readers (enemy edge checks, items, shots, effects)
interpret the byte themselves and **cannot all be changed**: whatever byte a new shape cell carries is what they see.

## 3. Mechanism **[design]**

All probe calls are direct calls (`bl` → a direct C++ call to `sub_X`). The HoD proxy's current redirect
(`FunctionDispatcher::SetFunction`, used by fast Play and base clones) only catches **indirect** calls
(docs/research/FAST_PLAY.md §1.1), so it cannot reach them. The mod therefore needs:

1. **A detour in the HoD proxy (`dxgi.dll`)** at the entry of the 4 probes' host functions (found with the
   dispatcher's `GetFunction`, which the proxy already uses): a 14-byte jump to the proxy's own versions.
2. **Full C++ ports of the 4 probes** in the proxy, with the new shapes added. A full port (not a trampoline) avoids
   decoding the compiled prologues. Safety net: at boot, before the detour goes in, the proxy calls the **original**
   functions and its ports on a scratch map for every existing code × every in-cell position and compares; any
   difference keeps the mod off (logged). Existing collision then provably behaves as before.
3. **Off unless asked:** the detour is installed only when the built-in .hodmod is on (a flag file in `hodmods\`),
   and new shapes are read only for stages that carry a shape map (below). Base-game stages never change.

This is the biggest runtime change so far: core movement for every character and enemy goes through it. The proxy
belongs to the Enemy Maker session (its rules: boot-check every proxy build, no `thread_local`), so that part is its
work, with this session doing the editor, packages and Mod Loader.

## 4. Where the shapes live **[design]**

Two options:

- **A. A shape map per stage (recommended).** The level package carries a small file: one shape id per cell (0 =
  none). The cell's normal byte stays a sensible fallback chosen by the editor (a left half → 0x03 solid, a quarter
  ledge → 0x31 or 0x01), so the 95 raw readers and enemy AI see something close. The proxy loads the map at stage
  start (it already hooks the stage enter, `kStageEnter` 0x82479490). Unlimited shapes; nothing in the byte space
  changes.
- **B. Reuse unused codes 0x10–0x1F.** No shipped stage uses them **[data: all 33 library stages]**, and on a plain
  cell 0x10 without 0x20 does nothing today. Simpler (no extra file), but only one of them (0x13) looks solid to the
  raw readers; the others alias floor-only, hazard or water bytes, so enemies would misjudge most shapes.

## 5. Shapes for v1 **[design, to confirm]**

Dry only (no water, hazard or slope mixes):

- Left half, right half (8 px wide, full height): walls on the inner edge, floor and ceiling only over their half.
- Quarter-height ledges: solid bottom quarter (top at 12 px) and a jump-through quarter ledge (top at 4 or 12 px).
- Quarter squares (8×8): the four corners, for small steps and ledges.

Open point: whether a 4 px step should be walked up or act as a wall. Today a bottom half (0x33) is a wall you must
jump onto.

## 6. Level dependency **[design]**

- **Editor:** a Level settings switch "Collision shapes (needs the Collision shapes game mod)", off by default. Only
  then the palette shows the new pieces. The level saves the shape map; level format +1. Turning the switch off with
  shapes painted asks first, then puts each cell's fallback byte back.
- **Package / .hodchapter / share pack:** the shape map file, plus `needs_hodmods: ["collision-shapes"]` in the
  chapter info (next to the existing `needs_proxy`, `needs_dlc`).
- **Mod Loader:** a chapter that needs a game mod that is off shows a warning and an "Enable it" button. Start refuses
  until it is on (the same pattern as chapters that need the proxy). Mod lists carry it. Online: same set.
- **.hodmod:** built-in `collision-shapes`, needs a new capability "collision-shapes" (the loader's own function: it
  switches the proxy feature on). Wrexxial only (Dojutsu is dropped).

## 7. Work and order

1. Research (this session): each probe's exact contract (which body points call the wall probe, how the floor snap
   uses the returned value), the 95 raw readers' bit tests (to pick fallbacks), the shape-map coordinates (one cell
   grid per stage in world pixels; confirm fg/bg tile layers and the second byte layer at map+24).
2. Proxy (Enemy Maker session): detour + ports + boot self-check + shape-map load; boot-check on v0.6.0 and v0.5.1.
3. Editor, packages, Mod Loader, .hodmod (this session).
4. Game tests on Wrexxial: player on every shape from every side, slopes next to shapes, enemies walking onto them,
   two players online.
5. 3-reviewer rounds until two are clean.

Risk: a mistake in a port breaks movement everywhere; the boot self-check and the off-by-default flag contain that.
