# K7 C4 prep: compiled Nathan vs host Nathan (2026-12-01, Opus, HoD proxy writer)

By Dana (danacrysalis), ported with permission. What the compiled Nathan does (the proxy's `nathan-dss` rows in
`tools/hodproxy/nathan.h` + `features.h`, and his compiled player module `tools/nathanmodule/src/*.h`) against what the
host Nathan (template `simon` + this folder's `main.lua`, built by `make_hodmods.nathan_host_behaviour`) does now.
Plan for the port: `DSS_PLAN.md` (steps 2-8). Sources: `INVENTORY_NATHAN.md` (Dana's code), the passed host checks
(held spin, seat 14, A5), `hodlib/nathan_dss_data.py`, the Nathan builder in `make_hodmods.py`.

## Verdict

**The host Nathan is step 1 only (whip, Tackle, held spin, base voice); the DSS (steps 2-8) is not written.** A
side-by-side game check can compare only those, plus an old save loading with both. `nathan.h` cannot be deleted
until the DSS port passes its own side-by-side check: deleting it now would take the DSS away from every player.
G8 (the host seat equipping cards) is done on the Mod Loader side (55e7afa; runner 5 passed host cards 1-2), so
step 2 is not blocked by it.

## The compiled rows (features.h `nathan-dss`) and their host equivalents

| Row (rva) | What it does | Host equivalent | State |
|---|---|---|---|
| spawn_event 8244CA98 (+ boot settings) | remote DSS events (tag NATH), settings | `hod.net` (step 8), data files | engine built; script not written |
| heart_pickup 8245BCA8 | Venus+Manticore heart MP x2 | `hod.modifier{stat="mp_gain", source="hearts"}` | built |
| item_text 823C90C0 | Attribute card text by equipped pair | `hod.item_text` | **missing (engine)** |
| menu_footer 823E4AB0 | "LV n MP n" footer | `menu` event + `hod.menu_text` | event built; text call **missing** |
| martial_page 823ED2E0 | Tackle input row on the Martial Arts page | `menu` screen "martial" (G7) | **missing (engine)** |
| mastery 8245D008 | Pluto+Mandragora +20 % mastery | `mastery` event | built |
| status_summary 8245D9A0 | menu numbers with DSS effects | free (the getters' modifiers show) | built |
| incoming 8244BF10 | immunities, kills, x0.5, element 50 %, shield | `hod.damage_rule` + `hurt` | built |
| physical_defense 82451AA8 | Venus/Pluto DEF | `stat="def"` | built |
| attack_value 82452658 | attack bonus (cards / playtime) | `stat="atk"` + `playtime` (G3) | **built this batch** (playtime) |
| collision locks 823C4C40/823C5098/823C4EC8 | collider guard | the `collision-guard` rows (stay) | built (not Nathan's) |
| owner_draw / frame_draw 824476B8 / 823D2648 | DSS body remap, layers, palette pulse | `draw_body`, `body_override`, `hod.draw` | built; shadow echo `hod.body_history` (G6) built 2026-12-01 (n = 8) |
| weapon_scope / whip_clip 824699B8, 82469D18, 823D31C8, 823D4098 | whip clip per attribute | `hod.weapon_clip` | **missing (engine)** |
| select_draw / palette_lookup 82412880 / 823D7170 | select-screen and portrait palette | `hod.menu_palette` | **missing (engine)** |
| contact 82484918 | Pluto+Cockatrice no contact, DSS shot hits, Black Dog heal | `strike_touched`, `heal`, `damage_rule` | built |

## The compiled module (nathanmodule) and its host equivalents

| Dana's module part | Host equivalent | State |
|---|---|---|
| MP regen 2.0/s at level init (stats +0x2C) | `hod.modifier{stat="mp_regen", add=1}` (G1) | **built this batch** |
| Animations(): 187-192 per attribute/pair, cast pose | `hod.motion_map(p, {...})` | **built this batch** |
| pair level from card copies (save +0x3E8) | `hod.owned` (G2 read half) | built; `hod.equip` (Card Swap's write) **built** (DSS G2, spec "DSS G2") |
| playtime (save +0x2474 + id x 4) | `hod.get(p, "playtime")` (G3) | **built this batch** |
| projectile pool (16 kinds), terrain, homing | Lua pool + `strike`/`wall`/`floor_push`/`nearest_enemy`/`draw` | built (script not written) |
| Uranus summons, levitation | `hod.anchor` | **missing (engine)** |
| Unicorn ally heal-strike | `strike{team="ally"}` (G5) | built 2026-12-01 (spec "DSS G5"; game check pending) |
| RB toggle, Y Card Swap, masks | `input` event, `native_off weapon_y`; `hod.input.claim/suppress` | event built; claim/suppress **missing** |
| Tackle, held spin, base voice | `main.lua`, `held` rules, `mute_native_voice` | built and game-passed (step 1) |

## Built in this batch (proxy, offline-tested)

- `hod.modifier{stat = "mp_regen"}` (G1): stats +0x2C held each player update (no exe reader: a persistent field,
  base re-read whenever the game rewrites it, restored once no modifier applies). Host Nathan: `add = 1` gives Dana's
  2.0/s on Simon's 1.0 and keeps equipment bonuses, as her init did.
- mp_gain source code 2 renamed **"curse"** (it was "regen", but 8244E138 is the curse status's MP drain; natural regen
  never passes 8244E3C8). `source = "regen"` now raises with the reason. No script used it.
- `hod.motion_map(p, {[id] = anim} | nil)`: Dana's per-frame motion table rewrites, held right after `before_update`,
  words given back when an id leaves the map, the map is cleared or the mod falls.
- `hod.get(p, "playtime")` (G3): this machine's player only, u32 seconds from the save; a stage's own time comes on top
  (Dana adds her elapsed time; the save only grows when the game saves).

## Still missing (engine, in DSS_PLAN step order)

1. Step 2: `hod.input.claim` / `suppress` for RB and directions (the `input` event can already replace the masks; a
   claim API is a convenience, not a blocker).
2. Step 3: `hod.weapon_clip` (whip clip per attribute: 2 + attr x 3 + pose).
3. Step 5: `hod.anchor` (`strike{team = "ally"}`, G5: built 2026-12-01).
4. Step 6: `hod.body_history` (G6, Pluto+3's shadow echo): built 2026-12-01.
5. Step 7: `hod.item_text`, `hod.menu_text`, the "martial" menu screen (G7), `hod.menu_palette`.

## Not proxy work

- G8 (card rows name characters, seat bits per start): done, 55e7afa (Mod Loader). G9 (the host's name from his
  own package): done, 8d22968. Neither needed proxy work.
- The DSS script itself (steps 2-8 in Lua; tables from `nathan_dss_data.py`): a script session's work.
- `NATHAN_HOST_IN_MOD` stays False until the release that ships the behaviour engine; Nathan stays id 12 (no exe change).
