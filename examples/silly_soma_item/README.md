# Prismatic Plodders (a silly example item)

Boots for **Soma only**, sold in the lobby shop for 1 gold. While Soma wears them:

- his jumps reach **half their height**;
- **every stat** the engine can change (STR, INT, DEF, LCK, ATK) **drops by 1**;
- his body **pulses through the rainbow**.

Take them off and all of it goes back. It is an example for mod makers, not a Mod Loader default: add it yourself
with the Mod Loader's Add.

Needs a HoD proxy and tools **newer than 0.6.1-SUPERALPHA** (the body tint, `hod.body_override`'s `tint`). On an older
proxy the script stops at its first `tint` with an error in the log, and nothing else changes.

## Files

| File | What it is |
| --- | --- |
| `hodmod.json` | The manifest: one `item_slots` armour row (a copy of the game's Sandals, row 24 of `data/player/guardset.dat`, made on your PC from your own file), its character mask set to Soma only, its shop price, its name and description; the `behaviour` block |
| `main.lua` | The script: what the boots do, and the pattern that keeps it working across stages |
| `settings.json` | The numbers: who may wear them (`character` 1 = Soma), `jump_height` 0.5, `stat_change` -1, the stats, the rainbow colours and how long one cycle takes |

Pack it with `python examples/wasm/pack_hodmod.py examples/silly_soma_item` (it runs the Mod Loader's own checks)
and check it with `python tools/hodtools.py check examples/silly_soma_item/example-prismatic-plodders.hodmod`.

## How it works

- **Jump:** `hod.modifier{stat = "jump", scale = s}` scales the take-off speed. The height goes with the square of the
  speed, so half the height is a scale of `sqrt(0.5)`, about 0.71.
- **Stats:** one `hod.modifier{stat = ..., add = -1}` per stat.
- **Rainbow:** `hod.body_override(p, {tint = {colours..., period = seconds}})`. The engine blends from each colour to
  the next and multiplies the result into the colour the game draws the body with, so it needs no call per frame and
  the game's own flashes still show. `hod.body_override(p)` with no options clears it.
- **Kept across stages:** the `equip` event fires only for a change (boots already worn when a stage starts send
  nothing), and rules made after the mod's load are dropped when a stage clears. So the script checks what Soma wears
  in `after_update`, forgets what it made at `stage_start`, and makes it again on the next update. Taking the boots off
  withdraws exactly the handles it made (`hod.withdraw`), so other items' modifiers on the same stats keep working.

Not tried in the game yet.
