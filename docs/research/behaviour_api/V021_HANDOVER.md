# Behaviour API: handover for the session that takes it to v0.21 and beyond

Written 2026-11-28 by the CVHDmods plan session before the user deleted it. Read
`docs/start_here/MAIN_COORDINATOR_START_HERE.md` first (the project's entry point), then
`docs/start_here/CVHDMODS_START_HERE.md`, then this file. The spec is `BEHAVIOUR_API_SPEC.md` in this folder.

## 1. What the user asked for (verbatim, 2026-11-25)
- Mods must be able to carry new behaviour without a rebuild of HoD Tools or the proxy: "Yes we must do this, ML
  already has warning for this." As markup, not native code: "What if we can convert Dana's C++ code into our markup
  instead. Expand the capabilities of our mark-up to support what was needed."
- "Let's support both LUA and WebAssembly."
- "Nothing that is specific to that attack, character or spell should be hard-wired in our engine. If Shield Rod didn't
  exist, the LUA/WebAssembly/JSON should have the capability to completely re-create it."
- Icon sheets: "We dont need to fix it now, but make sure the new LUA/WebAssembly version can and does it."
- "Make sure to convert the new Charlotte mods to the new .hodmod using LUA/WASM."
- "Also consider in general what calls modders will need in the LUA/WASM to be able to debug their mods."
- The dive-kick input issue: "This doesnt need to be solved now, we can do it when we can test LUA/WASM mods. Only
  reason think about this now is to make sure we have the calls needed to fix or find the issue."

## 2. How to read the spec (later text overrides earlier)
| Part | Lines (approx.) | State |
| --- | --- | --- |
| v0.2 body (§1-§12) | 1-310 | settled, as amended below |
| v0.3-v0.10 (threads, locks, tables, snapshots, Lua sandbox) | 311-686 | settled |
| v0.11 icon-sheet requirement | 687-705 | settled, clarified by v0.13/v0.15 |
| v0.12-v0.17 (Lua VM limits, time guard, stops, memory, handles) | 706-996 | settled (rounds 12 and 13 clean) |
| v0.18 Charlotte, hook catalogue as data | 997-1032 | **not settled**, mostly replaced by v0.19 |
| v0.19 catalogue entry kinds, motions per player | 1033-1088 | **not settled** |
| v0.20 debugging calls, input words, `hod.input.combo` | 1089-1183 | **not settled** |
| STATUS + round 2 findings (high, max) + engine step 1 corrections | 1184-end | the v0.21 to-do list |

## 3. The v0.21 to-do list (write these as one "v0.21 amendments" section, then review)
**Majors (must be fixed):**
1. `miss=` vs v0.7 A / v0.8 (high r2): v0.8 turns a blocking event's handlers into notifications once a declared form
   exists, so the triple jump's answer function would never decide. Do both: `miss=` is only the fallback, never a
   declared form; and add lock-free declared forms: a check as a field comparison (`{field="air_jumps_used", lt=2}`)
   and a state-enter rule (`{add=1, max=2, keep_native_if=0}`). The triple jump then needs no script.
2. Unmetered C formatting (high r2): `hod.debug.dump`, `hod.log` table formatting, tracebacks with dumped arguments and
   `hod.debug.fields` run in engine C. Cap nodes (256) and output (4 KB per call), charge per node/byte (as v0.10),
   build tracebacks in engine memory (so they work after a budget/memory stop, max r2 #18).
3. Game code from inside a function (max r2): `condition` and state-hook handlers may only read, use `vars`, write
   fields as plain stores and answer; `base_call`, `spend_mp`, statuses and any other game-code call are refused there
   or deferred to the owner's drain (or the catalogue entry certifies the guest context is current at its spot).
**Engine step 1 corrections (facts, ed00b14; from `docs/research/proxy_notes/BEHAVIOUR_ENGINE_STEP1.md`):**
4. wasm3 is pinned to main `28ecb9af` (v0.9.0 has no gas metering, `M3_THREAD_LOCAL`, `d_m3GuardedMemory`).
5. Gas counts in 1/10,000 units: the per-handler budget is 1e8 units (about 2M ops). Restate v0.3 B in these units.
6. The `<close>` guard moves from `luaF_newtbcupval` (breaks lauxlib's buffers) to `OP_TBC`: a generic `for`'s closing
   value must be nil or false; the parser still refuses the `<close>` attribute.
7. The release DLL has a TLS directory from the C runtime: drop "no TLS directory"; the rule is no `thread_local`.
8. `lua_setmetatable` from C also marks finalizers: the `__gc` refusal covers the C API too.
9. Physics exclusion in the CPU guard is wall time only (allowed by v0.17).
10. The proxy's own 3 code majors (wasm3 memory limit 0 = unlimited; a nested Lua call doesn't charge the outer budget;
    Lua raising outside a protected call can `abort()` the game) are code bugs, not spec text, but check the spec says
    the right thing for each: memory limit always set; nested entries charge the outermost (v0.17); every Lua entry is
    inside a protected call (v0.10).
**Minors to apply (one line each; full text at the spec's end):**
- Catalogue: `condition` rows carry patch site and length, yes/no exits, how `native` is formed, what false does
  (0x4CA8F/0x4CAAC cover the `598 == 0` branch; the water test is a later branch); `jump_kick_allowed` is the Down test
  only (input+0 bit 3, the 3rd of TryJumpKick's 5 gates); `pure` refuses shared/merged functions (vt+0x258's target is
  shared by 43 slots); ctrl+580 / ctrl+556 become catalogue fields/flags per module, not engine text; state hooks
  filter by state id; install all of a module's entries at module load (so registrations only at mod load, or entries
  pre-installed); slot restores only while the module is loaded and the word still holds the mod's value.
- `slot` and module-wide scope: say a `slot` answer reaches every character on that module (v0.12 scope can't apply);
  warn in the loader; say how two mods on one slot resolve; `miss` means nothing on a slot.
- `motions`: drop "at each module load", keep "per-player copy right after creation" (after the vt+0x264 call in
  `sub_82445D78`); also write remote players' copies (display); the table row is [code] (`sub_831C1290` copies 268
  entries from 0x831B2390).
- Input: units per game read everywhere; `combo` gets a state filter (`when`), an on/off handle, a rule for a held
  press when the mod fails closed, and a name that doesn't clash with `hod.input.claim{combo}` (v0.7 A); say which word
  (held/pressed) an `input` event's `{buttons=}` return sets; v0.19's "never stores or reorders presses" becomes "only
  when a mod asks"; "widen the kick from history" can't fix the §5.4 order (Down comes after Jump): name `combo` or
  "refuse the air jump on Jump-without-Down, `inject` Jump next read" as the fixes.
- Debug: caps for `hod.debug.record` (under the 1 MB log) and `hod.trace` fields; WASM `.map` size cap; reload covers
  scripts and data only; `reload: "now"` installs no hooks and refuses mods with `motions`/`slot` writes (or re-applies
  them); say v0.20 overrides v0.17's `print` rule; nice to have: `input=true` in `hod.trace`, watch-only hooks for
  unanswerable conditions, a "what does my mod own" listing.
- Names and docs: `air_jumps` -> `air_jumps_used`; the state offset is ctrl+576 (docs also say +572: check in code);
  the Charlotte draft clears `before` after use.

## 4. Review rule now in force (coordinator §5, user 2026-11-28)
Docs, specs and notes get **one** Sonnet reviewer, **one** round; only MAJOR/CRITICAL findings count; ~5 minutes.
(Shipped code: high on Sonnet + max on Opus, diff only, until two clean rounds, at most 3.) So v0.21 gets one review,
not rounds. The earlier "high + max until two clean" history in the spec is from before this rule.

## 5. How each mod maps onto the API (the acceptance tests)
Each is re-created as a mod on the API, checked side by side with today's version, then today's version is retired
(the six proxy features `shield-rod`, `familiars`, `refectio`, `arma-custos`, `nathan-dss`, `card-icon`, and the
Charlotte code/memory patches). Today's mods keep shipping until then.
| Mod | Today | On the API |
| --- | --- | --- |
| Glyphs: Refectio, Arma Custos (**the first proof**) | proxy features | `cast` event; heal over time through the game's recovery (`hod.heal`); STR buff as a declarative `hod.modifier` (order as Dana's hub: Arma Custos outside Nathan's multiplier); the cast art's warp as `hod.draw_quads`; sounds. Lua first, then one glyph compiled to WASM. |
| Shield Rod | proxy feature | 13 spell timelines as `hod.data`; `hod.strike` colliders; guard box (`hod.guard_box`); Axe Knight and Medusa's homing beam as scripted actors (`hod.spawn_actor` + per-tick script); PSX quads; leech heal; the rod's sprite stays a package. |
| Familiars | proxy feature | five familiars as actors with AI scripts (follow, target, strike, heal); sword trail as quads; status cure; owned copies (`hod.owned`); the soul-steal shot (`shots` block); the card icon through the icon merge (§6) and menu tables. |
| CotM enemies (Catacombs) | clone modules + shot modules | enemies on the Enemy Maker AI engine (extended) or this API (§9): puppet shots moved per tick, `on_hit`/`on_death`, hazards via `destroy_hazard`; owner = the attacker's machine for HP. |
| Nathan | player module + proxy feature | `characters[]` row (def-clone, base module Simon's, extension size as data); the 16 overrides as states / `motion_map` / `override_during`; DSS pairs: ~52-55 as data tables, ~25-28 generic kinds, ~17-20 scripts (mostly Pluto); Card Swap / Martial Art menus as menu tables; summons as actors; Pluto+Manticore half cost as an engine-owned refund; terrain through the stage's own probes. Largest, last. |
| Charlotte triple jump | x86 code rewrite (v3) | `condition` catalogue entry `double_jump_allowed` + a declared state-enter rule (script-free after v0.21 major 1). Draft: `CHARLOTTE_MODS_LUA_DRAFT.md` §1. |
| Charlotte jump kick | guest table writes (v3) | JSON only: a `slot` check `can_jump_kick` (her own vtable word 0x831B30F8: 0x831C5560 -> 0x831C5118, as v3) and `motions` for actions 45/46 into each player's copy; the sprite recipe unchanged. Draft §2. |
Catalogue rows for Charlotte: draft §3 (add `jump_kick_allowed` and the trace fields +576/+580/+608/+556).

## 6. The item icon-sheet merge (user requirement)
- Today (0.5.2, abab642): the loader resource kind `sotn-card-icon` writes one cell of the base `icon00_sub.dds`
  (familiar cards: cell 81; Nathan's CotM card could use 80, as Dana did). It works only while no package ships its own
  sheets. It is temporary: the merge replaces it.
- The API's merge (v0.11 + v0.13 + v0.14 + v0.15): a mod declares icon cells by id in its `behaviour` block (`"icons"`:
  id, sheet, art from a carried file or a resources file, with decoder format data); at each start build the loader
  starts from the sheets the game would use (stock, official DLC, whole-sheet packages keep their numbers), assigns
  free cells deterministically, puts the merged sheets in a loader-owned package above every mod package, and resolves
  `hod.icon(id)` / `{"icon": id}` references. Conflicts warn; when cells run out the later mod gets a message and its
  fallback icon. Appended sprite frames (the card-slot frame in `p_ui_equip0.opd`) use the same mechanism
  (`hod.frame(id)`). The DRA.BIN offsets are mod data; the loader holds generic decoders (PNG, 4bpp/8bpp indexed,
  15-bit BGR palettes with index 0 transparent).
- **Check first:** v0.11 names the `icon21_{item,sub,armor,weapon}.dds` sheets; the 0.5.2 route writes `icon00_sub.dds`.
  Confirm in game data which sheets the item menus read and fix the spec's names in v0.21.
- Acceptance: the re-created Familiars shows Dana's SotN card relic icon on the five cards, in the description and in
  the lists.

## 7. Who builds what, and the order
1. v0.21 (this to-do list), one Sonnet review.
2. Proxy (HoD proxy session's area, `HOD_PROXY_START_HERE.md`): fix step 1's 3 majors, then the script API calls in
   the spec's order; boot-check each build.
3. Plan side (this area): the `.hodmod` `behaviour` block (scripts, data, checks, motions, icons, claims), its parser
   and checks in `tools/hodlib/hodmod.py`, the loader's start-build parts (rows, icon and frame merge, hook catalogue
   file next to the proxy), build-time checks, `hodmod test` (the offline runner), and the author docs
   (`docs/HODMOD_REFERENCE_FOR_AI.md`, `docs/MARKUP_AND_BUILD.md`).
4. Proof on Refectio and Arma Custos (Lua), then WASM, then Shield Rod, CotM enemies, Familiars, Nathan, Charlotte.
5. Measure: budgets with Nathan-sized scripts and 6 players, engine-wide caps, stack headroom on the workers, the
   hazard kill-byte lock, enemy AI online, call overlap. Game runs only with the user's OK, via the test lock.

## 8. Open questions for the user (none blocking)
- After tests: should the triple jump or kick mod use `hod.input.combo` (a lone air jump up to one frame late) to fix
  the dive-kick issue? The likely cause, read in code but not tested: the runtime's SDL input history hands the game
  the oldest pad state per read, so Jump can arrive a read before Down (`CHARLOTTE_MODS_LUA_DRAFT.md` §5.4).
- Should Nathan's CotM card icon move to the 0.5.2 icon route now (cell 80), or wait for the merge?
