# proof-familiars: Dana's Familiars as a Lua behaviour mod

Plan `docs/research/behaviour_api/FAMILIARS_BEHAVIOUR_PLAN.md` §3 (files, layout) and §5 (the checks that retire the
compiled `tools/hodproxy/familiars.h`). Offline only so far: not tried in the game, and the compiled feature stays on
until the side-by-side check (§5 steps 3-4) passes.

| File | What |
| --- | --- |
| `behaviour.txt` | `api 1`, `lua main`, data `settings`, `items`, `art` |
| `main.lua` | the mod: familiars.h's logic on the behaviour API (its header lists what it uses, the stubs and the differences) |
| `settings.json` | familiars.h's keys and Dana's defaults (no `*_item` keys: the cards come from `items`), plus `alucard_character` (2) |
| `offline/engine.cmd` | the offline run: art.json from the loader's `familiars.dat`, `check_block.py`, then `engine_test.cpp` in the real engine against a mock game |
| `offline/make_art_json.py` | `familiars.dat` -> `art.json` (the frame map; made from the player's own disc, so never committed) |
| `offline/check_block.py` | the behaviour block passes the Mod Loader's `behaviourmod` checks; every `hod.*` call is registered in the engine |

Data the Mod Loader writes for a start: `items` (ghost, bat, faerie, demon, sword -> `{id, ...}`) and, until the art
recipe writes it, `art.json` from `make_art_json.py`.

## Engine parts

Uses only built calls: G1 `hod.body_sprite`, G2 `depth`/`list`, G9 `p.character`, the global tick, G3
`hod.enemy_boxes`, G5 `hod.owned`, G11 `target`/`min_y` on `hod.strike`, G6 `hod.has_status`/`hod.cure_status` (the
Faerie's cure), G7 `hod.cast_skill` (her Heal object) with the G7b `hod.skill_power` fallback, G8
`hod.soul_orb`/`hod.exists` (the Ghost's soul steal heals when the orb arrives, 180 ticks at most), and the older API.
No stubs left. Sword Brothers strikes use `repeat = 0` and no key: runner 9's game check (2026-12-01) showed that lands
the compiled run's hits per enemy, so plan §2 G10 (per-sword keys 0-63) is not needed. A wheel strike aimed at a box
found when it is released is made without a target, so it is submitted at once, as the compiled `hit()` does.

## Offline run

```powershell
& "tools\hodproxy\behaviour\proof\proof-familiars\offline\engine.cmd"
```

`engine.cmd --head` builds against HEAD's committed engine headers instead of the checkout's (use it while the proxy
writer's uncommitted edits don't compile). Needs the toolchain (as proof-bench) and a `familiars.dat` (default `tools/modloader/loader_data/features/familiars/`,
made by building the Familiars mod's resources in the Mod Loader). 2026-12-01: 136 checks pass (G6-G8 against a mock
of the status query, Remedy cure, skill factory, skill power and soul orb); the Sword Brothers
wheel against 32 enemies costs at most 31,205 / 50,177 / 93,861 Lua instructions a frame at 60 / 30 / 15 fps (the
handler budget is 200,000; plan §3.3 asks under 150,000).
