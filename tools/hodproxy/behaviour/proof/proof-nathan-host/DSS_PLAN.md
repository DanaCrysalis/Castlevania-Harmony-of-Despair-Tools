# Nathan's DSS on the character host: the plan (H6 steps 2-8)

By Dana (danacrysalis), ported with permission. Written 2026-11-30 (Opus; the user away). Source of every fact:
`docs/research/behaviour_api/INVENTORY_NATHAN.md` (her code read in full: §1d is the per-frame order, §3 the
primitives P1-P14, §4 the pair table) and the compiled port (`tools/nathanmodule/src/*.h`, `tools/hodproxy/nathan.h`
"nathan-dss"). Step 1 (whip, Tackle, base voice) is this folder's `main.lua`; README.md has Q1-Q10.

## 0. Shape

- **One Lua mod, one character** (`nathan`, host `simon`), with its numbers as data, never in the script: a `dss`
  data file made by `tools/make_hodmods.py` from the same generators the compiled port uses (`hodlib/nathan_dss_data.py`,
  `nathanmodule.balance_header`, the DSS art build's tables; `nathan-dss.dat` sections 1-15 as JSON). Porting the tables
  is Sonnet work; the rules below are Opus.
- **Card ids from item references** (S8, 7f0b74e): his 20 cards are `item_slots` souls at fixed indexes 90-110 but 101;
  the script reads them from the loader's `items` data (`{"mercury": {"index", "id"}, ...}`), never as constants. The
  whip rows (weapons 0x91-0x92) and the Tackle (martial 11) stay pins; the Tackle's art number goes into the command
  table (README Q2), as an item reference once it moves onto item slots.
- **State in `hod.vars(p)`** (Dana's 8192-byte block is gone: design §2 group 3): `dss` {enabled, action, attribute,
  cast_remaining, fade, pulse, paid_swing, previous_rb, hold}, `pool` (16 projectiles), `summon`, `progress`, `net`.
- **Order per frame** (Dana's §1d, mapped): `input` (steps 2-4, 13-14: buttons, card swap, masks) -> `before_update`
  (5-12: select, RB edge, drain, direct cast, hold time, summon, Saturn, motion remaps) -> native update (15) ->
  `after_update` (16-24: second subweapon, anchor, progress, whip refresh, all-DSS frame, projectiles, sounds, announce).
- **Owner vs copies:** MP, heals, strikes, grants and net sends only for `p.is_local` (Dana's ReplayScope); copies run
  the same `before/after_update` for drawing and sounds with the owner's announced state (§8).

## 1. Cards, toggle, MP (step 2: "DSS core")

| Dana | Host |
|---|---|
| action / attribute = equipment slots 12 / 13 (owner+0x9C8) | `hod.get(p, "equip.12")`, `"equip.13"` (built) -> card index through `items` |
| RB (0x100) edge toggles; gate on `mp >= cost`; off at 0 MP for timed pairs | `input` event: claim RB (`hod.input.claim`), edge in `hod.vars` |
| per-use costs (`kMercuryMp` ... `kCrashCost`, scale .25, ceil, min 1), timed drains 16.16 per frame | `hod.spend_mp` (built; deferred inside handlers that defer); drains per second x dt from the `dss` data |
| MP regen raised to 2.0/s at level init (stats+0x2C) | **gap G1**: `hod.modifier{stat = "mp_regen"}` (spec §5.4 names it; not built) |
| pair level = average of the two cards' copies, capped 9 (save +0x3E8 + item, high nibble) | `hod.owned(p, kind, index)` (built, Familiars G5) |
| mask RB / Y / directions out of the native input while a pair needs them | `input` -> `{buttons = ...}` / `hod.input.suppress` (v0.21 E words), `native_off` for Y |

## 2. Casts and motions (step 2)

- Direct casts (Apollo, Pluto+Salamander) on the RB edge; cast pose = motion slot `kCastSlot` for `cast_remaining`.
- Dana's `Animations()` rewrites 187-192 per frame (Mercury fire slots, Diana+Cockatrice, Mars slots) and 193 -> 26:
  `hod.motion_map(p, {[187] = slot, ...})` from `before_update`, only when the wanted map changes (the tables:
  `kMercurySlots`, `kAllMarsSlots` from the art build). 193 is `motions.json`'s `tackle` (README Q7).
- Mars wind-up (hold attack, release fires), Skeleton single press: `input` handlers with a charge timer in `hod.vars`.

## 3. Modifiers and rules (step 3)

| Pairs | Dana's hook | Host call |
|---|---|---|
| Venus STR %, Mercury STR x PairDamage, Venus+Mandragora INT x1.25, Venus+attr2 LCK x1.25 | module STR/INT/LCK getters | `hod.modifier{stat = "str"/"int"/"lck"}` + `set_modifier` per frame (built) |
| Venus/Pluto DEF tables, Venus+3 card count, Pluto+4 playtime | X2 physical DEF | `stat = "def"` (built); playtime **gap G3** (save +0x2474+48: a read-only `playtime` field) |
| attack bonus (Venus+7 cards, Pluto+7 playtime) | X3 attack value | `stat = "atk"` (built) |
| Pluto+8 immune, Pluto+9 any hit kills, Jupiter+3 4 s invulnerable after a hit, Jupiter+7 x0.5, Neptune 50% by element, moving shield | E13 incoming damage | `hod.damage_rule` (built) for the fixed ones; `hurt` for Jupiter+3's timer and the moving shield |
| Jupiter+4 poison immune | E13 | `hurt` -> `strip_status` |
| Venus+Manticore heart MP x2 | E5 heart pickup | `hod.modifier{stat = "mp_gain", source = "hearts", scale = 2}` (built) |
| Pluto+Manticore half subweapon cost; Pluto+Mandragora +20% mastery | 8246D8E8, 8245D008 | `subweapon_cost`, `mastery` events (spec; check built) |
| Pluto+Griffin boots +100, Jupiter+Cockatrice -50 | DssSpeedScope (+388/+392 around the movement calls) | `move.walk_speed` scale while active (v0.23 D), the scope gone |
| Mercury element on the whip hit, held-spin damage scale (attr 6 x.63, attr 7 x.01) | 8246C408 + RefreshWhip | `attack` event `{add_elements, scale}` / `hod.attack_rule` |
| whip clip per attribute (2 + attr x 3 + pose; Mars/Skeleton 32) | 823D31C8 / 823D4098 | `hod.weapon_clip(p, clip)` (spec §5.3; check built) |
| status page numbers | E12 status summary | free: the getters' modifiers already show |

## 4. Shots: the projectile pool (step 4)

Dana's pool: 16 slots, 16 kinds (Shot, Arc, Blast, Orbit, Familiar, Puff, Crash, CrashOrbit, Rock, Homing, Sticky, Field,
Ground, AllFamiliar, AllOrbit, Spawner), ~40 recipes `Shot(x, y, vx, vy, art, phase, power, element, life) + tweaks`.
- A Lua pool in `hod.vars(p).pool` (max 16 as Dana's): moved per frame in `after_update` (linear, gravity 400 when
  0xB0, orbit, homing steer, familiar follow), terrain with `hod.wall` / `hod.floor_push` / `hod.ceiling_push` (built;
  Dana's 4-px sweep with 5 probes), targets with `hod.nearest_enemy` (built, ≤2000 px; Dana's 400).
- Damage: `hod.strike` every `period` at the projectile (built: `key` per projectile family, `hod.strike_touched` for
  Dana's "struck an enemy" probe -> DieOnHit / Puff / Sticky).
- Drawing: `hod.draw` of the DSS art sprite (`hod.sprite` of his art opd), Dana's art id and phase tables from `dss`.
- Power: MagicPower = P + (P/64 + .25) x INT with P = whip ATK x scale x PairDamage (`p.int` built; whip ATK **gap G4**,
  as README Q3's `p.atk`).
- Why not `hod.spawn_shot`: Dana's shots are not game shots (no guard learns them); script actors keep her behaviour
  exactly. Budget: 16 x ~60 instructions a frame, well inside the character class (2,000,000).

## 5. Summons: Uranus (step 5)

448-tick timeline (enter 0.5 s, float, exit): `hod.anchor(p, x, y, seconds)` (spec §5.2; Dana's AnchorSummon), the
levitating body through `draw_body` / `body_override` (built), the particle table (`kSummonTicks`/`kSummonParticles`)
as one `hod.strike` per particle per tick, power x the attribute's mult; Unicorn's 16% heal at pulse 0 = `hod.heal`
(built) plus an ally strike (`power < 0, team = "ally"`, v0.3 A: **gap G5** if not built); Black Dog's 8 contact
auras in `hod.vars`; the 3 sounds per attribute through `hod.sound`.

## 6. Drawing (step 6)

Dana's 823D2648 override: body frame remap (summon, Mars, Skeleton, Pluto sequences), extra layers (backdrop .65, body
effect frames, summon core with scale, Mars effect, Neptune flash, Black Dog auras, the pool, Pluto+3's shadow echo,
the Card Swap cards), palette pulse (gold 128-tick triangle, white fade 32 ticks) on tintable frames.
- Frame remap and palette: `draw_body` -> `{frame, palette}` / `body_override` (built).
- Layers: `hod.draw(sprite, frame, x, y, {relative = "before_body"|"after_body", opacity, scale_x, palette, list,
  depth})` (built draw API); shadow echo from `hod.body_history(p, 8)` (G6 built 2026-12-01, spec "DSS G6": n = 8 is
  the compiled echo's entry, 8 updates before the latest).
- The FX palette from the invisible weapon resource "p_wpf0": `hod.palette` on the DSS art sprite instead.

## 7. Card Swap and menus (step 7)

- Y held shows the owned cards of the slot's class above him, D-pad cycles, release equips: `input` (Y claimed,
  `native_off weapon_y`), `hod.draw` list 6 / depth 60000 at scale .5, `hod.equip(p, slot, item)` and `hod.owned`
  (both built: G2 `hod.equip` does the equip menu's check + setter, which also writes the save-model loadout), the save copy by the game's own equip path (the engine's job, not the script's).
- Start items (Mercury, Salamander, Card Swap, Tackle): the def-clone's start items (S3/S8) + README Q9.
- Footer "LV n  MP n": `menu` + `hod.menu_text` (footer slot); card description by pair: `hod.item_text`; Martial
  Arts page input row ("345" + button glyph): `menu` (screen "martial", **gap G7**: not in the fixed screen list);
  select-screen costume palette: `hod.menu_palette`.

## 8. Online (step 8)

Dana announces On/Off/Cast/Swing/Attack/Subweapon as 16-bit ids per event through 8244CA98 (tag "NATH"); copies replay
without MP, heal or save. On the host:
- `hod.net.send` (≤8 bytes, ≤4/s per player, best effort): the DSS state (enabled, action, attribute, pair level) on
  change and every 2 s (Dana's resend), a cast with its random roll (the 1-in-16 big bone: the owner rolls).
- Swings are **not** sent: the copy sees the native whip (PAAT) and its motion, so its `after_update` derives the
  swing's effects to draw (fast whip combos would pass 4 a second).
- Script states reach copies by the engine's state record (`display`), the Tackle included.

## 9. Order, tests, retirement

1. Step 1 (done offline): whip, Tackle, voice. Game check once H5 is in: the smoke mod, then Tackle side by side with
   the compiled Nathan (seat 12 compiled, seat 13 host; Dana's numbers: 4-tick windup, 0.35 s dash at 4 walks, brake,
   65 ticks).
2. Steps 2-3: core + modifiers/rules (tables only; most pairs). 3. Step 4: shots (Diana, Apollo, Saturn, Mars ring,
   Item Crash). 4. Step 5: Uranus. 5. Step 6: draws. 6. Step 7: Card Swap and menus. 7. Step 8: net, a two-machine check.
8. One state also in WASM (design H6): the Tackle, `hod_state` (v0.23 C).
9. Side-by-side pass in game -> `nathan-dss` (tools/hodproxy/nathan.h) and `dllTest12`'s own patches retire, S9 is
   dropped (CH-6); `nathan.hodmod` moves to the host entry (README's manifest line).
Each step: the offline smoke grows (`offline/test.lua`, Dana's numbers frame by frame), one Sonnet high review.

## 10. Gaps for the engine (beyond README Q1-Q10; to send with the step that needs them)

G1 `mp_regen` modifier; G2 `hod.owned` / `hod.equip`; G3 a read-only `playtime`; G4 whip ATK (= Q3); G5 ally strikes;
G6 `hod.body_history`; G7 the Martial Arts page as a `menu` screen.

**Checked against the engine as built (2026-11-30, H5 parts 1-4; Opus):** G4 is built (`p.atk`, H5-20). Not built:
G1 (`hod.modifier` lists `mp_regen` as "later"; `mp_gain` with `source = "regen"` scales the gain, not Dana's fixed
2.0/s), G2, G3, G5 (no `team`), G6, G7, and these calls the steps name: `hod.motion_map` (step 2's per-frame remaps of
187-193), `hod.weapon_clip` (step 3), `hod.anchor` (step 5), `hod.menu_text` / `hod.item_text` / `hod.menu_palette`
(step 7), `hod.input.suppress` / `claim` (the `input` event itself is there). Built and usable: `equip.<n>` reads,
`hod.modifier` str/int/def/lck/atk/mp_gain, `damage_rule`, `attack_rule`, the `hurt`/`attack`/`mastery`/
`subweapon_cost` events, `spend_mp`/`restore_mp`/`heal`, `strike`/`strike_touched`, `nearest_enemy`, `wall`/
`floor_push`/`ceiling_push`, `draw`/`sprite`/`body_override`/`draw_body`, `hod.net`, the state record.

**G8 and G9: done (Mod Loader).** G8 since 55e7afa: an `item_slots` item may list `"characters"` (each start ORs
their seat bits into its mask), his 20 cards name both Nathans, and the host def-clone opens the card rows and starts
with Mercury + Salamander; runner 5 passed host cards 1-2 in game. G9 since 8d22968: his name, biography and short
name come from his own package (def-clone text ids). Card Swap as a start item waits for G2 (`hod.equip`). So step 2
is no longer blocked: it needs G2 for Card Swap only (the pair can come from the menu) and `motion_map` for the cast
poses. The rest of this paragraph is the original finding, kept for history.

*(Before G8)* His 20 cards are `item_slots` souls whose rows carry only the
compiled Nathan's bit (12); the host's seat changes per start and items take no character reference yet (§12g's open
item), so the equip menu never offers a card to the host and `equip.12` / `equip.13` stay empty. Every step 2-8 needs
an equipped pair, so none can be checked in game until a card row can name a character (`{"character", "as": "bit"}`
on item rows, resolved per start, as the equipment overlays do). Also owed for the host: G9 his name and start items
(the def-clone keeps Simon's text ids; a def's text ids name its own package's bank, and his name is in the compiled
package's). Order once G8 is in: step 2 needs G2 for Card Swap only (the pair can come from the menu), and
`motion_map` for the cast poses.

**Built 2026-12-01 (K7 C4 prep, HoD proxy writer; `K7C4_INVENTORY.md`):** G1 (`hod.modifier{stat = "mp_regen", add = 1}`),
G3 (`p.playtime`, this machine's player only), `hod.motion_map` (step 2's remaps of 187-193). mp_gain source 2 is now
"curse" (it was "regen": the curse drain, not regeneration). G2's read half is `hod.owned` (Familiars G5). G2's write half `hod.equip` is built too (spec "DSS G2"). Still open:
G5, G6, G7, `weapon_clip`, `anchor`, `menu_text`/`item_text`/`menu_palette`, `input.claim`/`suppress` (G8 and G9 are done on the Mod Loader side: 55e7afa, 8d22968).
G6 is built too (2026-12-01): `hod.body_history(p, n)` (spec "DSS G6").
G5 is built too (2026-12-01): `hod.strike{power < 0, team = "ally"}`, also for a remote owner (spec "DSS G5"); heal
the caster himself with `hod.heal`.

## Status (2026-12-01)

- Steps 2-3: `dss.lua` (ef9dbfc). **Step 4 (shots): in `dss.lua`** (the pool, Apollo and Item Crash direct casts, Diana
  and Mars swings, Jupiter orbits, Saturn familiars, Pluto's bone and shadow, Pluto + Serpent's second sub-weapon, the
  pool drawn from his body sprite); its art tables come from the art run's `dss_art.json` ("poses", "all":
  `resrecipes.nathan_dss_art_json`). Offline only (`offline/run.cmd`); not game-checked. The section's header lists the
  differences from the compiled port. Engine gaps found in step 4: a magic-power ATK field (8245D178: the weapon's ATK
  without STR's share; `p.atk` stands in), a self-damage call (Jupiter + Black Dog's 1 %/s HP drain), and an
  enemy-shot clear (Jupiter + Unicorn's holy barrier).
- DSS gaps 2 in use (0cc8180): the character filter on input / attack / hurt / mastery, the held spin's attack
  `scale` (Griffin x.63, Thunderbird x.01: the compiled attributes 6 / 7), Pluto + Mandragora's +20 % through the
  `mastery` event (hundredths carried per sub-weapon), the speed pairs as `at_least` 200 / `at_most` 50.
- **Step 5 (Uranus): in `dss.lua`** (section "step 5"): `hod.anchor` for the 448 ticks, the 1 s sound, Unicorn's heal
  + ally strike, the particle strikes from dss_art.json "summon" (`resrecipes.nathan_dss_art_json` now writes the
  summon tables: body poses, effects, beam, aura, cores, particles, ticks), Black Dog's auras and heals. Offline only.
- Step 4's engine gaps in use (1b874c5): magic power from `p.weapon_atk`, Jupiter + Black Dog's `hod.drain_hp`,
  Jupiter + Unicorn's `hod.clear_enemy_shots(p, 32, 0, -26)`.
- **Step 6 (drawing): in `dss.lua`** (section "step 6", its own `do` scope): `hod.body_override` from `p.body.frame`
  (cast / Mars / Skeleton frames, costume 8 rows, gold / white pulse rows; the summon body hidden and drawn 60 px up),
  the layers through `hod.draw` (Unicorn beam, effect layer, summon core and effect, moving shield, Mars effect, Neptune
  flash, Black Dog auras, the pool, Pluto + Golem's echo from `hod.body_history`). dss_art.json "body" (and seven more
  pose lists) from `resrecipes.nathan_dss_art_json`. Palettes since 8bffaa9: effect frames `palette_of = "p_wpf0"`, the
  summon body his costume row, the echo row 1 (an engine without them: row 0, one warning). Offline only.
- **Step 7 (Card Swap, menus): in `dss.lua`** (section "step 7"): Y held shows both cards (list 6, depth 60000, half
  scale), D-pad presses cycle the owned cards through `hod.equip` (left / right Action, up / down Attribute); per
  Attribute card `hod.menu_footer` (pair level, pair menu MP; Pluto + Salamander: the B sub-weapon's Item Crash cost) and
  `hod.item_text` (the data file "dss-text" `{"pair_text_first"}`, written by the Mod Loader at Start: session
  local_bbfc1d1a); the Tackle's Martial Arts row `hod.menu_text("martial.11", "345{attack}")`; the whip clip limited to
  row 0x91. Offline only.
- **Step 8 (online): in `dss.lua`** (section "step 8"): `hod.net` "dss" (on / pair / level x 2, on change and every 2 s),
  "cast" (direct casts), "bone" (the big bone roll); a copy's pair, level and on / off from them (Uranus only on an
  edge), its swing derived from the native whip motion. Offline only; a two-machine check is owed.
- Not in the host yet: the WASM state (§9 item 8); the side-by-side game pass (§9 item 9) retires nathan.h.
