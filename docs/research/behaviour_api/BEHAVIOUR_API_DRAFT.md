# Behaviour API, first draft (plan session, 2026-11-25)

Merged from INVENTORY_GLYPHS_SHIELDROD.md, INVENTORY_FAMILIARS_CATACOMBS.md and INVENTORY_NATHAN.md (this folder).
The one engine both front ends call: Lua scripts and WebAssembly modules (user: "Let's support both LUA and
WebAssembly"). JSON keeps the data (tables, card pairs, stats, art and sound lists).

## 1. What the inventory says

| Mod | As data / tables | Generic kind + a branch | Needs script logic | Must stay engine-owned |
| --- | --- | --- | --- | --- |
| Glyphs, Shield Rod | ~70% of features (cast triggers, timed buffs, heals, element damage, combos, equipment checks, sounds, frame draws); Shield Rod's 13 spell timelines already generated tables | | formulas, timers, trig, rand; the Axe Knight and Medusa's homing beam (per-tick) | vertex rewrites (warped smoke, PSX quads), collider/shape/spawn hooks, online cast replay |
| Familiars | balance/art/audio already generated from JSON | | per-familiar AI (follow, target, strike, heal) | sword-trail vertices, player-attack collider build |
| CotM enemies | ~60% already in the Enemy Maker AI engine (states, wait, every, random, distance, shoot, anim, face, leash) | | "puppet" shots moved by their owner each frame; on_hit/on_death | raw writes into engine objects |
| Nathan's DSS | per-pair numbers already JSON; ~52-55 of 100 pairs table/generic | ~25-28 | ~17-20 bespoke (mostly Pluto) | the move set (Simon's module, 16 overrides), sprite-copy/palette draw internals, collider vtables, Card Swap/Martial Art menus |

So: data alone isn't enough, but a fixed API plus small scripts covers almost everything; a short list stays in our
engine as built-in primitives.

## 2. Draft API (each one a checked engine function; no raw memory access from scripts)

**Events** (a script registers handlers): `on_frame(player)`, `on_cast(kind, index)`, `on_button(combo)`,
`on_equip_change`, `on_hit_landed(target, amount)`, `on_hurt(source, amount, element)` (can cancel or scale),
`on_spawn(object)`, `on_death(object)`, `on_stage_start/end`, stat getters `on_stat(STR|ATK|INT|DEF|...)` (add or scale,
with an order like Dana's hub).

**Reads** (named fields, not offsets: a field catalogue): player position/facing/state/HP/MP/hearts/level/stats,
equipment and card slots, input, element masks; enemies through selectors (`nearest_enemy(range)`,
`enemies_in(box)`), players (`players()`, max 6), map/terrain (`floor_below(x,y)`, `wall(x,y,dir)`, `is_water`).

**Actions:** `damage(target|box, power, element)` and `strike(box, power, element, period)` (the game's collider);
`heal(player, hp)` / `restore_mp` (the game's recovery 8244E268: number popup + online sync); `buff(stat, amount,
seconds)`; `spawn_shot(kind, x, y, vx, vy, params)` with a shot catalogue plus **scripted shots** (`shot:on_frame`
moves and animates it: the puppet pattern); `spawn_effect(sprite, anim, x, y, layer)`; `draw(sprite, frame, x, y,
layer, palette, scale, rotate, opacity)`; `sound(cue)`; `set_anim(object, anim)`; `move(object, vx, vy)`, gravity;
`spend_mp`/`refund_mp`; `with_patch(field, value, fn)` (Nathan's "patch while calling the game's function").

**State and math:** per-entity storage (`object.vars`), timers (`after(t)`, `every(t)`), `rand`, `sin/cos/atan2/sqrt/
lerp/clamp`; loops are the language's own (Lua/WASM), with selectors capped (players 6, enemies 512, actors 96).

**Built-in primitives (engine-owned, exposed as named options, not raw access):** vertex effects (warp, quad,
trail), collider and shape registration, the online cast announce/replay, resource loading with retries, menu text
and summaries, a player module's base move set (a mod's character starts from an existing character's module).

## 3. Next

1. Turn §2 into a spec: exact signatures, units, limits, what fails closed, the field catalogue (from the inventories'
   offsets), one binding layer with a Lua front end and a WASM import list.
2. Prove it with Lua on Refectio and Arma Custos (side by side with today's compiled features), then compile one of
   Dana's glyphs to WASM against the same imports.
3. Then Shield Rod (timelines + scripted Axe Knight/Medusa), the CotM enemies (extend the Enemy Maker AI engine or move
   them onto this API), Familiars, Nathan last.
Proxy work (the engine, both runtimes: a Lua 5.4 interpreter and wasm3, both MIT) is the HoD-proxy session's; the
.hodmod `behaviour` block, its parser, the loader and docs are the plan session's.

## 4. Rule (user, 2026-11-25): nothing specific is hard-wired

"Nothing that is specific to that attack, character or spell should be hard-wired in our engine. If Shield Rod didn't
exist, the LUA/WebAssembly/JSON should have the capability to completely re-create it."

So §2's "built-in primitives" become **generic capabilities**, and the acceptance test for the API is re-creating
each of Dana's mods from scripts and data alone (Shield Rod first, as the user names it), with no feature code of
its own in the proxy:
- vertex effects (Refectio's warp, Shield Rod's PSX quads, the Familiars' sword trail) -> a generic
  `draw_quads(texture, [{x,y,u,v,color}...], layer, blend)` / mesh draw;
- colliders and shapes -> the generic `strike`/`hurtbox` API (box, power, element, period, owner, on-hit callback);
- the online cast announce/replay -> a generic `net_event(name, payload)` that the engine sends and replays for every
  mod the same way;
- menu text and summaries -> generic UI calls (`menu_text`, `status_line`, item description slots);
- resource loading with retries -> a generic `load(sprite|sound|texture)` the engine retries;
- a character's move set -> the API exposes the player's state machine, animations, physics and input, so a script can
  define moves; a new character still starts from an existing character's module as its base (the module itself is
  game code, not ours to replace), and everything that makes it that character comes from the mod.
The engine owns only how each capability is done safely (memory checks, locks, fail-closed), never what a mod does.
The six compiled proxy features (shield-rod, familiars, refectio, arma-custos, nathan-dss, card-icon) are then
re-created as mods on this API and retired from the proxy, after the side-by-side checks.
