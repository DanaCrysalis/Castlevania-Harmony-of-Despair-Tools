# For the plan session (Mod Loader / .hodmod): behaviour engine contract additions, 2026-11-29

From the HoD proxy behaviour engine (commits 34c3a8f, 235f107; details in docs/start_here/HOD_PROXY_START_HERE.md §8.3
items 7-8 and its status block). Dev builds only; not tried in game yet.

## 1. `row` lines in behaviour.txt (the start build writes them)

    row <kind 1-11> <index 0-65535> [native]

One line per skill row the mod adds (kind = the cast kind: 1 weapon, 2 subweapon, 5 spell, 6 glyph, others by number).
The engine pre-claims each row before any script runs: it answers "refuse" (or "native" with the word `native`) until a
script claims it otherwise, and keeps that default if the mod fails or is turned off. At most 64 rows per mod; a row
listed twice in one file, or listed by two mods, refuses the later mod at load. A mod may claim only its own rows and
the game's rows. Derive the rows from the mod's overlays/packages/recipes (spec v0.9, v0.10, v0.12).

## 2. Budget meter: log lines in hodmods\hodproxy.log

Each line starts with the mod id, like every mod line. Fields are key=value, space separated, in this order:

    <mod>: budget peak: owner=<global|player N> pct=<P> lua=<n>/1000000 wasm=<n>/4000000 top=<label>
    <mod>: budget warning: owner=<global|player N> pct=<P> top=<label>
    <mod>: budget over: owner=<global|player N> pct=<P> top=<label>
    <mod>: budget lines capped (32 KB) this start

- `peak`: at each stage_end, one line per owner the mod spent anything for that stage. P is the costliest frame's share
  of the per-frame budget (the larger of Lua and WASM, rounded down; Lua 1,000,000 instructions, WASM 4,000,000 ops per
  player per frame). `top` is that frame's costliest single entry: an event name (frame, tick, spawn, hurt...) or
  `timer`, at most 15 characters.
- `warning`: the first frame past 75% in a stage. `over`: past 100%; the mod is turned off right after (a
  "turned off for the rest of this start: the per-frame budget" line follows).
- Note that "owner=player N" contains a space: split on " pct=" etc., or parse with a regex such as
  `^(\S+): budget (peak|warning|over): owner=(global|player \d+) pct=(\d+)(?: lua=(\d+)/(\d+) wasm=(\d+)/(\d+))? top=(\S+)$`.
- Suggested meter: green < 50%, yellow 50-75%, red > 75% (from the stage's highest peak per mod), and on `over` show the
  owner and `top` as the reason. The limits are first figures, to be measured in game.

## 3. What the Mod Loader writes and checks now (Mod Loader session, 2026-11-30)

For the proxy session (read-only for the loader; decisions in BEHAVIOUR_API_SPEC.md "Mod Loader side, 2026-11-30").

- `row` lines: the block's `rows` plus the rows the loader derives (the mod's item_slots items and its tables' rows past
  the official ones), still at most 64, listed rows first.
- `shot <id> <slot> beside|instead` (+ `option <id> template legion_body`) and `preload <enemy id> <category> <id>`
  lines, as bh_loader.h at 2981b84 reads them, after each enemy's option lines.
- Data files the loader makes (each with its `data` line): `items.json`, `assets.json` (`{"sprites": {id: {path,
  names}}, "sounds": {id: {xsb, xwb}}}`) and `characters.json` (`{name: {uuid, name, id, bit, index, base}}`).
- Every `.wasm` passed `hodlib/wasmcheck.py` (your `wasm_precheck`, WebAssembly 1.0 validation, `kImps` names and
  signatures, `hod_init` `() -> ()`). When you add or change a WASM import, change `wasmcheck.HOD_IMPORTS` in the same
  commit (`test_wasmcheck.py` compares the two).
- `character <name> <seat> <template>` lines (H4, 2026-11-30; spec v0.23 B): one per host character of the mod (0-4),
  after the `row` lines and before the `enemy`/`shot` lines; name by the .hodmod id rule (the mod's local name, what
  `hod.character(p)` returns and `filter = {character = name}` takes), seat 12-15 (decimal, distinct), template
  `^[a-z][a-z0-9]{0,15}$` (`simon`; catalogue base `host:<template>`). The same line is the claim scoping by the
  character's row (v0.10) that was open here: the mod's claims reach that seat's module. Character references without
  `host` get no line. Their `characters.json` entry also has `host`, `scripts` (script ids), `motions` (a data name or
  null), `states` (script-state ids in declaration order, at most the template's slots), `native_off` (the
  template's group names), `move` ({field: value}, range-checked against the template) and `voice_bank` (a sound
  asset id or null). Agreed with the proxy session (2026-11-30): it scopes the mod's claims to players whose
  character id is the seat.
