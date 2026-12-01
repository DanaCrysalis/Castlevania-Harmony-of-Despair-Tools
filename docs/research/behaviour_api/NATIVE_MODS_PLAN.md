# Native code in .hodmod mods: design plan (plan session, 2026-11-25)

The user (2026-11-25), after "a .hodmod can carry data but not new code": **"Yes we must do this, ML already has warning
for this."** Goal: a mod maker such as Dana can ship a new character, an item with its own behaviour, or enemies with
their own code as a `.hodmod`, with no rebuild of HoD Tools or the HoD proxy. To move into docs/research/ once the
0.5.0 build hold is lifted.

## 1. What "native code" means here (three kinds, all three exist today as built-in exceptions)

| Kind | Today (built-in only) | Why it's fixed today |
| --- | --- | --- |
| A. **Player module** (a playable character: a recompiled guest module + its host library) | Nathan: `player_module`, guest `data/player/dlltest12.dll`, host library built on the player's PC by the clone kit (playerhost.py) | the proxy registers exactly one extra player-module name; the module's code (`code: "nathan"`) is our C++ in tools/nathanmodule |
| B. **Enemy / shot modules** (enemies and projectiles with their own code) | CotM enemies: ten clone slots 0x87600000-0x87F00000, seven shot names (moduleclone.KIT), built by cotmkit.py | the proxy's modules.txt accepts only a fixed name list; the code is our C++ in tools/cotmmodule |
| C. **Host features** (behaviour hooked into the exe: Shield Rod spells, familiars, glyphs, DSS) | proxy features in dxgi.dll (features.h, hub.h): `shield-rod`, `familiars`, `refectio`, `arma-custos`, `nathan-dss`, `card-icon` | compiled into the proxy |

## 2. Proposed design

**One new capability, `native-code`**, for a mod that brings code of any of the three kinds. Third-party mods may use
it, behind the Mod Loader's existing program-code warning, made stronger (section 3).

**The mod carries C++ source, never binaries; the player's PC compiles it** with the clone kit the Enemy Maker already
sets up (Wrexxial's own toolchain + MSVC). Reasons: anyone can read what a mod will run; the build matches the
player's game build (Wrexxial compiles the game per PC, so a prebuilt binary wouldn't fit anyway); it reuses the
machinery Nathan and the CotM enemies already use (playerhost.py / cotmkit.py / moduleclone.py: build in the
background, cache by source hash and runtime, Start waits for the build).

Per kind:
- **A. Player modules: N reserved slots instead of one.** The proxy registers `dlltest12.dll` ... `dlltest1N.dll` (or
  a slot table) at fixed guest bases; the loader gives each character mod a free slot, as it gives packages numbers.
  The mod's `player_module` names its C++ source folder (`files/native/<id>/`) instead of the fixed `"nathan"`.
  Needs: proxy (module list, marks), playerhost (any source, slot choice), modpackage (slot-aware rename), loader
  (slot clashes like package clashes).
- **B. Enemy/shot modules: a reserved slot range, any names.** Generalise CotM's ten clone slots and seven shot names
  into a slot pool the loader assigns; the proxy reads the names from the loader-written modules.txt within that
  pool (refusing anything outside it). Needs: proxy (pool instead of fixed names), cotmkit generalised to any mod's
  module sources, enemymodule/moduleclone (per-mod slots), the editor's mod-enemy palette (already generic).
- **C. Host features: a plugin ABI in the proxy.** The proxy loads per-start mod plugins (DLLs built on the player's
  PC from the mod's source) and gives them a small, versioned C ABI: register a hook on a known exe function (the
  hub's existing chain: `hub::Next`, order numbers), read the mod's settings and data files (as HOD_FEATURE_DATA
  today), guest memory helpers with the SEH-checked access the proxy uses, and logging. The proxy's own features keep
  working as they are; the six built-in ones can move to the plugin form later. Only plugins of mods turned on for
  that start load (the loader lists them, like HOD_FEATURES); every plugin fails closed (a failed load or self-check
  logs `<mod>: off (why)` and the game runs without it).

## 3. Safety (native code runs with full trust: it can't be sandboxed)

- Off until the player turns the mod on, behind a clear dialog: "This mod runs its own program code on your PC with
  your user's rights. Only turn it on if you trust its author." (the existing ⚠ line, made a confirm step).
- Source only, compiled locally; the loader shows the files it will compile and their total size; the build log is
  kept. No downloading during a build; the kit's compiler flags are ours, not the mod's.
- The compiled result is pinned to the source hash: a changed mod rebuilds and asks again.
- No online effect: mods don't restrict online play (user rule); a native mod is still "same-set" by default.
- Turning the mod off unloads nothing at run time (native code can't be unloaded safely): it applies from the next start.
- What we can't promise: a malicious mod can do anything the player can. The dialog says so; that's the trade-off the
  user accepted ("ML already has warning for this").

## 4. Phases (each with high + max reviews, two clean rounds)

1. Format + loader: `native-code` capability, `native` block (`{kind: player|enemy|feature, source: files/native/<id>/,
   entry, slots}`), the confirm dialog, build/caching through the clone kit (generalising playerhost/cotmkit).
2. Proxy (the HoD-proxy session owns it): the plugin ABI (kind C) and the slot pools (A, B), release-built.
3. Port one built-in mod onto it end to end as the proof (Shield Rod as a kind-C plugin, or Nathan as a kind-A slot),
   then document it in HODMOD_REFERENCE_FOR_AI.md and MARKUP_AND_BUILD.md for Dana.
4. Game tests (with the user's OK): a player-made test mod of each kind, built on a clean install's clone kit.

## 5. Decisions for the user

1. Source only, compiled on the player's PC (recommended), or also allow prebuilt DLLs?
2. Should mods with native code need the clone kit (a one-time setup with Microsoft's compiler licence), as Nathan does?
3. How many reserved slots (player characters, enemy/shot modules)?
4. Move the six built-in proxy features to the plugin form, or keep them compiled in?

## 6. Size

Large: about the size of the Nathan port. Phase 2 needs the HoD-proxy session. Not for 0.5.0-SUPERALPHA.

## 7. User decision (2026-11-25): markup, not native code

The user, asked what a mod should carry: "What if we can convert Dana's C++ code into our markup instead. Expand the
capabilities of our mark-up to support what was needed." Slots: "Not yet." Built-in features: later, after it's proven.

So the direction is **behaviour as data**: the mod describes what happens, and code we ship (the proxy, and engines
linked into clone modules) does it by calling the game's own functions. No mod code runs; a mod can only use the
actions we provide. There's a working precedent: the **Enemy Maker's AI engine** (docs/research/ENEMY_AI.md,
tools/enemyai): an enemy's AI is bytecode (hodlib/enemyai.py) interpreted by `hodai_vm.h` in the clone's module,
calling game functions (move, attack, shots); changing an AI needs no rebuild.

Plan (replaces sections 2 and 4 for now):
1. **Inventory Dana's C++** (Glyphs, Shield Rod, Familiars, the CotM enemies, Nathan's DSS): list every primitive it
   uses (hooks on exe functions, read/write fields, spawn a shot or effect, damage/heal through the game's functions,
   draw a sprite frame, play a sound, timers, input, item/equip checks) and how often.
2. **Design the markup** for those primitives: an event → condition → action form (or bytecode like the AI engine),
   interpreted by one generic proxy feature (a "behaviour engine") for host-side behaviour, and by the AI engine
   (extended) for enemies. Each action is ours and checked; unknown actions are refused by the parser.
3. **Prove it** on the simplest mod first: Refectio and Arma Custos (heal over time, a timed buff, a drawn effect) as
   markup, with the same behaviour as the compiled features (tests side by side), then Shield Rod, then the CotM enemies
   on the extended AI engine. Familiars and Nathan's DSS are the largest and come last; a new playable character's
   full move set may stay beyond markup (Nathan's module is Simon's code patched), to be decided after step 1.
4. Docs for Dana's AI (HODMOD_REFERENCE_FOR_AI.md) once the markup exists.

Status: waiting for the weekly usage reset (90% used on 2026-11-25) and the 0.5.0 build hold; step 1 (read-only) is next.

## 8. Language (user, 2026-11-25: "consider if our mark-up should be in a more classic known style like Python, C#, etc.")

Options weighed: Lua (embedded, the classic modding language; sandboxed by leaving out io/os; ~250 KB, MIT), WebAssembly
(Dana keeps C++ compiled to .wasm; memory-isolated, calls only our imports; small runtime such as wasm3, MIT; the
author needs a compiler, the player doesn't), a MicroPython subset (heavier, rare in modding), C#/.NET (too heavy, hard
to sandbox), our own JSON event->action markup (fine for tables, weak for logic). Leaning: JSON for data + one embedded
language for behaviour (Lua or WASM), both over the same "behaviour engine" API (spawn, damage, heal, draw, sound,
read state). Decide after the inventory shows the table-vs-logic split.

**Decision (user, 2026-11-25): "Let's support both LUA and WebAssembly."** Both run over one behaviour-engine API in the
proxy (one set of bindings, two front ends): JSON for data, Lua scripts and/or .wasm modules for behaviour. Order of
work: the API and its named field catalogue first (from the inventory), then Lua (smaller, quickest to prove on the
Glyphs), then WASM (Dana's C++ compiled with clang/wasi-sdk; prove by compiling one of his glyphs nearly unchanged).
