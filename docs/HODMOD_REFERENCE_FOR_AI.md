# .hodmod reference (for an AI writing or fixing a mod)

_License: CC BY-SA 4.0 (`LICENSE-docs`). The code examples in this guide are free to copy into your own mods without any conditions._

This is the complete syntax of a `.hodmod`, the mod format of the Harmony of Despair tools' Mod Loader, written so an
AI can make a valid mod, or fix one the loader refuses, without reading the loader's code. Every rule here is the
loader's own (`tools/hodlib/hodmod.py` `parse_manifest`, `Patch`, `check`; `recipes.py`, `resources.py`,
`modpackage.py`, `resrecipes.py`; `tools/modloader/hodmods.py`), checked against the code on 2026-11-25 for
0.5.0-SUPERALPHA. Both examples in section 13 parse with the loader's own parser.

The longer guide with background, how to find patch sites and how to test safely is `docs/MARKUP_AND_BUILD.md`. Where
the two differ, the code wins: the error message the loader gives is always the exact rule that failed. What we
fixed or changed in DanaCrysalis's CVHDmods while porting them (with commits) is `docs/research/DANA_HANDBACK.md`.

Contents: 1 the file · 2 top level · 3 options and conditions · 4 builds · 5 groups (memory and code writes) ·
6 overlays (game files) · 7 recipes · 8 resources · 9 packages · 10 features and the HoD proxy · 11 how the loader
checks, hashes and stacks a mod · 12 what a mod made outside the tools can and can't do · 13 examples ·
14 quirks · 15 errors and what they mean.

---

## 1. The file

A `.hodmod` is a **zip** holding:

| Entry | Rule |
| --- | --- |
| `hodmod.json` | required, UTF-8 JSON: the manifest (sections 2-10) |
| `files/...` | optional: files the mod carries. Nothing may sit outside `files/`; no `..`, no leading `/` |

Limits: the zip at most 64 MB, 128 MB unpacked, 64 entries (counting `hodmod.json` and folder entries). `files/` entries are read into memory; a carried
overlay file must match its `sha256` (section 6) or the mod is refused.

`hodmod.build_patch(manifest, {"files/...": bytes})` makes the zip and parses it the way the loader will (it raises
`PatchError` with the loader's message if anything is off). That is the quickest way to check a mod.

## 2. Top level

| Key | Type | Required | Default | Rule |
| --- | --- | --- | --- | --- |
| `format` | string | yes | | exactly `"hodmod"` |
| `format_version` | int | yes | | exactly `1` (higher: "made for a newer Mod Loader") |
| `uuid` | string | yes for a new mod (2.3) | | the mod's identity: what the tools key it by. A random UUIDv4, lower case `xxxxxxxx-xxxx-4xxx-xxxx-xxxxxxxxxxxx`; never changes between versions |
| `id` | string | yes | | `^[a-z0-9][a-z0-9-]{0,39}$`: the mod's file and folder name, not its identity. A mod added with the id of a mod already there that has another `uuid` is refused (2.3) |
| `version` | int or `"0x.."` | no | 1 | 1 to 1,000,000 |
| `needs` | list of strings | yes | | 1 or more capabilities (2.1), each one the mod uses; duplicates dropped |
| `title` | string | no | the id | at most 80 characters, no control characters (an empty title shows the id) |
| `summary` | string | no | `""` | at most 600 characters |
| `author` | string | no | `""` | at most 80 |
| `made_with` | object | no | | `{tool, version, level_format}`, written by the tools that made it; informational (anything else is ignored) |
| `online` | string | no | `"same-set"` | `same-set`, `local-only` or `safe` (2.2) |
| `backup` | list | no | `[]` | only `"saves"`: the loader backs up the saves each time the mod is turned on |
| `warning` | string | no | `""` | at most 600; shown before the mod is turned on |
| `touches` | list of strings | no | `[]` | up to 32 tags of at most 80 each. **Enforced**: two mods that are on sharing a tag can't be on together ("changes X, as Y does"). The built-in mods use tags like `weapon-index-N` and `soul-index-N` for table rows they add: use your own tags, never copy theirs |
| `depends` | list | no | | up to 32 `{"uuid", "name", "min_version"}`: mods that must be on too (2.3) |
| `conflicts_with` | list | no | | up to 32 `{"uuid", "name"}`: mods that must not be on together with it (2.3) |
| `requires` | list of strings | no | `[]` | **legacy** (2.3): up to 32 mod ids that must be on too ("needs the patch X on too"); read only when `depends` is absent |
| `conflicts` | list of strings | no | `[]` | **legacy** (2.3): up to 32 mod ids that must not be on together with it ("can't be on together with X"); read only when `conflicts_with` is absent |
| `loader` | object | no | `{}` | `max_stages` 32-99, `max_packages` 31-99, `shared_chapters` true/false: parsed and checked, but nothing uses it yet |
| `options` | list | no | `[]` | section 3 |
| `builds` | list | no | `[]` | section 4 |
| `groups` | list | see 5 | `[]` | section 5 |
| `overlays` | list | no | `[]` | section 6 |
| `resources` | object | when `needs` has `resources` | | section 8 |
| `packages` | list | when `needs` has `packages` | | section 9 |
| `characters` | list | no | | section 9.1: the new player characters of the mod's packages (needs `packages`) |
| `features` | list | no | `[]` | section 10 (built-in mods only) |
| `stage_time` | object | when `needs` has `stage-time` | | section 10.1 (built-in mods only) |

**Text fields** (title, summary, author, warning, labels, a write's `what`, the strings of `touches`, `requires`,
`conflicts`) may hold no control characters at all: **no newlines** anywhere, not even in `summary` or `warning`.

Any other key is ignored. Numbers in the manifest may be JSON integers or `"0x..."` strings (1-8 hex digits); the
table-edit recipes take `"0x..."` of any length too. Plain JSON integers only: a package's
`built_package`/`max_package`, resource recipe params, feature settings.

### 2.1 Capabilities (`needs`)

A mod must name every capability it uses, and must not name one it doesn't have a block for (`resources`,
`packages`).

| Capability | Lets the mod | A mod added by a player |
| --- | --- | --- |
| `memory-patch` | groups with `guest-module` writes (data in a character module) | yes |
| `file-overlay` | `overlays` | yes |
| `sprite-edit` | the `opd-append` recipe (and `card-icon-art`, which also needs the built-in-only `card-icon` feature) | yes (`opd-append`) |
| `table-edit` | the table-edit recipes (7.2) | yes |
| `resources` | the `resources` block (files from the player's own copy of another game) | yes |
| `sotn-convert`, `ooe-convert`, `cotm-convert` | resource recipes reading a SotN disc, an OoE ROM, a CotM ROM | yes: `rom-sprite` makes your own art and `rom-sound` your own sound banks from an OoE or CotM ROM or the SotN disc, `rom-icon` SotN item icons (7.4-7.6); the named kinds make only the built-in ports' files (7.3) |
| `packages` | the `packages` block | yes, standalone content only (9) |
| `code-patch` | groups with `host-*` writes (the game's program code) | **no** (built-in only) |
| `stage-time` | the `stage_time` block (10.1): the loader sets chapters' stage time limits while the game runs | **no** (built-in only) |
| `survival-arena` | the `survival_arena` block (10.2): the loader makes Survival play an installed arena chapter while the game runs | **no** (built-in only) |
| `collision-shapes`, `nathan-dss`, `card-icon` | HoD proxy features (the Glyphs, Shield Rod and Familiars features are retired: those mods run as behaviour scripts) | **no** (built-in only) |

"Built-in" means a mod shipped in the tools' `tools/modloader/mods/` folder. A mod a player adds that names a
built-in-only capability is listed as **incompatible** (after it parses, before the game is checked).

### 2.2 `online`

HoD's netcode doesn't need players to run the same mods, so **no value blocks online play**. `online` only decides
whether the mod (with its options) goes into a mod list's short *set code* that players compare: only `same-set` mods
do. `safe` and `local-only` differ only in the loader's wording.

### 2.3 Identity: `uuid`, `depends`, `conflicts_with`, item references

The tools key a mod, its items and its packages by **UUID**, never by name: the `id`, `title`, item ids and names are
display text and file names, so renaming any of them breaks nothing (`docs/research/UUID_IDENTITY_DESIGN.md`;
the rules are `tools/hodlib/identity.py`).

- **A new mod** has a top-level `uuid`, and so does each `item_slots` entry (`docs/research/ITEM_SLOTS_SPEC.md`) and each
  `packages` entry (9): make each with `.venv/Scripts/python.exe -I tools/hodlib/identity.py --mint`. Upper case and
  braces are read; the canonical lower-case form is what the loader uses. The mod, its items and its packages may not
  share a UUID. In a mod with a `uuid`, an item or package without one is refused.
- **A new version** of a mod keeps every UUID (raise `version` instead). **A copy made to start another mod gets new
  UUIDs** for everything, and a new `id`: two mods with one UUID are versions of one mod, and only one is used.
- **A mod made before UUIDs** (no top-level `uuid`) is still read in the next release after 0.5.5-SUPERALPHA only:
  the loader gives it the UUIDs `identity.py --migrate <file.hodmod>` prints (the same on every PC) and keeps them in
  `loader_data/identity.json`. A new version of such a mod must write exactly those values in as `uuid`, or the loader
  takes it for another mod. The release after it refuses a mod without `uuid` ("it was made for an older version").
- **Adding a mod** (the Mod Loader's Add): one with the `uuid` and `id` of an added mod replaces it (a new version).
  Refused, naming both mods (title and author): one with the `id` of a mod already there (added, or one that comes
  with the tools) that has another `uuid`, since the mod file, its resources folder and its `touches` tags go by id; and
  one with the `uuid` of a mod there under another `id` (remove that one first).
- **`depends`**: `[{"uuid": "<mod uuid>", "name": "Shield Rod", "min_version": 2}]`: each must be on too, at that
  `version` or later (`min_version` optional, 1 to 1,000,000). **`conflicts_with`**: `[{"uuid", "name"}]`: none may
  be on together with it. Only `uuid` is matched; `name` is what messages show when the mod isn't there. Copy the UUID
  from the other mod's manifest (or `identity.py --migrate` for one made before UUIDs). Neither may name the mod's own
  UUID, one mod twice, or one mod in both. A mod meant for older loaders as well may keep `requires` / `conflicts`
  (ids) next to them: a loader that knows the new keys ignores the old ones when the new ones are there. Without
  `depends` / `conflicts_with`, `requires` / `conflicts` are read by id in the next release only.
- **Item references** (recipe params, feature settings, behaviour `rows` and `items`): in a mod with a `uuid`, name
  items by UUID only. Its own item: `{"item": "<item uuid>"}` (plus `"as"`). Another mod's item:
  `{"item": "<item uuid>", "name": "Refectio", "kind": "glyph", "tested": 8}` (`kind` required, `tested` required in
  recipes, `name` for messages): the loader finds the item among the items of the mods that are on at each start (its
  mod off: "the item <name> is not on this start"). A mod made before UUIDs may still name items by id
  (`{"item": "<item id>"}`, `{"item": "<mod id>/<item id>", ...}`) or by their migrated UUIDs (the item
  slots registry, `item_slots.json` v2, is keyed by item UUID: ITEM_SLOTS_SPEC.md §6).
- **Selling an item in the lobby shop** (`docs/research/SHOP_RE.md` §6.1): an `item_slots` entry of kind `weapon`,
  `armor`, `subweapon` or `consumable` may have `"shop": {"price": 1200, "unlock": "always"}`. `price` is the buy price
  in gold, 1 to 99,999,999 (the game buys it back for a quarter); `unlock` is `"always"` (default: listed from the start)
  or `"unlock"` (listed only once the game unlocks its extra shop stock). The shop lists the item on the tab of its kind
  for every character its row's character mask allows (weapon +0x38, armor +0x14; consumables and subweapons have no
  known mask): a sold weapon or armour whose mask is 0 is refused. **Without `shop` the item is not sold**, even when its
  row was copied from a sold item. The loader writes the shop class and price itself: a `set` on the class (weapon
  +150, armor +78, subweapon +70, consumable +58, u16) is refused, and with `shop` also one on the price (+52, +70,
  +30, +48, u32). Souls, skills (glyph, spell, darkmagic, spirit, beast), martial arts and special items can't be sold.
- **An item's package** (`ITEM_SLOTS_SPEC.md` §5): an `item_slots` entry may have `"package": N` (1-99) when files
  of its own must sit next to its row: the game looks a DLC weapon's sprite up in the package that holds the weapon's
  row, so the Shield Rod's weapon names `"package": 2`, where its sprite overlays go. The loader then makes that
  kind's table in package N only (it must be installed, hold no table of the kind and have a `data/item` folder and
  the text banks); without `package` the loader picks the lowest package that can. Not for martial arts.
- **Who may use an item** (`docs/research/charhost/HOST_CARDS_RE.md` P1): an `item_slots` entry of a kind whose
  character mask is known (weapon, armor, soul, darkmagic, spell, glyph, spirit, beast, martial) may have
  `"characters": [{"character": "<uuid>"}, ...]`, 1 to 4 references: the mod's own characters, or another mod's with
  `"tested"` (the seat it was made with) and `"name"` (no `"as"`: it is always the seat's bit). At each start the loader
  ORs each one's bit (`1 << (seat - 1)`) into the row's mask, after the entry's `set`, so the item follows its
  characters to whatever seats they get (set the mask to 0 to leave it to them; a sold item may then have mask 0). A
  listed character without a seat that start keeps the mod off ("the character X has no seat on this start").
  Refused for subweapon, consumable and special (mask unknown). A character's equipment screen also needs the def's
  equipment-row mask (+0x2C) to show the item's row, e.g. a host def-clone's `"bits": [[0x2C, "u16", 0x3000, 0]]`
  for the RB and Enchanted rows of cards.

## 3. Options and conditions

`options`: up to 8 of

```json
{"id": "speed", "label": "Speed", "choices": [{"value": "fast", "label": "Fast"}, {"value": "slow"}], "default": "fast"}
```

| Key | Rule |
| --- | --- |
| `id` | `^[a-z0-9_-]{1,20}$` |
| `label` | at most 80 (default: the id) |
| `choices` | 1 to 8 `{value, label}`; `value` matches `[A-Za-z0-9_\-. ]{1,40}`; `label` at most 80 (default: the value) |
| `default` | one of the values (required) |

**Conditions** (`enabled_if` on groups and overlays, and the keys of a write's value map) are a string of one or more
`key=value` joined by commas, all of which must hold:

| Form | Where | Holds when |
| --- | --- | --- |
| `<option>=<value>` | groups, writes, overlays | the player chose that value |
| `res.<source>=ready` / `res.<source>=absent` | overlays only | that optional resource source's files are taken (or not) |
| `dlc.<NN>=installed` / `dlc.<NN>=absent` | overlays only | that official DLC package is installed (NN: 01-04, 07, 11-16, 28, 29) |

At most 200 characters. A `res.` key must name an optional source of the mod's own `resources` block. Option
conditions are **not** checked against the declared options and values: a misspelt `power=High` (for the value
`high`) is accepted and silently never holds. In a write's value map the first key that holds wins; when none holds
the write is skipped (there is no default key).

## 4. builds

Which game builds the mod's groups and features were made for. Up to 16 of
`{"name": "...", "family": "wrexxial", "sha256": "<64 hex>", "tested": true}`.

| Key | Rule |
| --- | --- |
| `name` | required, at most 60; the name `host-*` targets key their `rva` by |
| `family` | `wrexxial` or `dojutsu` (Dojutsu is unsupported since 2026-11-22: target Wrexxial) |
| `sha256` | optional, 64 hex: the exe's hash |
| `tested` | true/false; false adds "not yet tested in the game" to a compatible status |

**Which names to list.** Wrexxial's setup compiles the game on each player's PC, so no two players' exes have the
same hash. A player's release build is named from its release tag: **`wrexxial-v0.6.0`**, or
**`wrexxial-v0.6.0-no-title-update`** when the game data has no title update (`default.xexp`). The loader also knows
a few exact exes by hash (`wrexxial-v0.3.1-9255d5a`, `wrexxial-v0.5.1-f966936`, `wrexxial-v0.6.0-2d977c2`, and
Dojutsu's). "compatible" needs the player's build name in `builds`, so list `wrexxial-v0.6.0` (and the
`-no-title-update` name if you tested there), and key `host-rva` offsets by those names; anything else shows
"potential". A mod with only overlays needs no `builds`.

## 5. groups (memory and code writes)

`groups` is a list of 1 to 64 groups, or empty for a mod that only has overlays, features, resources or packages.

| Key | Type | Default | Rule |
| --- | --- | --- | --- |
| `id` | string | | at most 40, unique |
| `when` | string | | `early` (as soon as the game process exists; code writes) or `module:<module>` (each time that character module loads, stage start) |
| `families` | list | both | from `wrexxial`, `dojutsu` |
| `enabled_if` | string | | options only (no `res.`, no `dlc.`) |
| `all_or_nothing` | bool | true | false lets the group's other writes go in when one fails its check |
| `writes` | list | | 1 to 256 writes |
| `late_if_set` | object | | early code groups only (5.3) |

Modules (`module:` and `guest-module`/`host-module-func` targets): `dllalucard.dll`, `dllaxearmor.dll`,
`dllcharlotte.dll`, `dllfuma.dll`, `dlljonathan.dll`, `dlljulius.dll`, `dllmaria.dll`, `dllrichter.dll`,
`dllshanoa.dll`, `dllsimon.dll`, `dllsoma.dll`, `dllyoko.dll` (any case).

### 5.1 A write

| Key | Rule |
| --- | --- |
| `id` | at most 40 (shown as `<group>/<write>`) |
| `target` | 5.2 |
| `expect` | hex bytes the target must hold before writing (1 to 64 bytes; spaces allowed), or a number with `value_kind: "u32be"` |
| `write` | the same length as `expect`: hex bytes, or a number (u32be), or a map `{"<conditions>": value}` of 1 to 8 entries (options only) choosing the value by option, or `{"overlay": "<opd-append overlay id>", "new_anim": n}` (u32be only: the animation number that recipe gave its n-th new animation) |
| `value_kind` | absent or `"u32be"` (4-byte big-endian numbers in `expect`/`write`) |
| `what` | at most 200: what it does (shown to players) |

Each target is checked against `expect` right before it is written, and read back after. With a value map, a write
whose conditions none hold for the chosen options is skipped. With `value_kind: "u32be"`, `expect` and `write` are
numbers (or `"0x.."` strings), never hex byte strings.

### 5.2 Targets

| `kind` | Capability | Fields | Rules |
| --- | --- | --- | --- |
| `guest-module` | memory-patch | `module`, `rva` | data only: `rva` inside the module's image and outside its code; the group's `when` must be `module:<that module>` |
| `host-rva` | code-patch | `rva: {build name: offset}` (0x1000-0x7FFFFFFF, 1-16 builds) | `when: early`; changes 1 to 4 consecutive bytes (one number in an instruction) |
| `host-aob` | code-patch | `aob`, `of`, `occurrence`, `offset`, optional `rva` | as host-rva; found by byte pattern |
| `host-func` | code-patch | `guest_func` (0x82000000-0x8FFFFFFF), `aob`, `of`, `occurrence`, `offset` | the pattern searched inside the recompiled function of that guest address; the write must stay inside that function; up to 64 consecutive bytes |
| `host-module-func` | code-patch | `module`, `guest_func` (inside that module's code), `aob`, ... | goes in when the game loads that module's library; up to 64 bytes |

`aob`: 4 to 64 bytes of hex with `??` for any byte. `of`: how many matches there must be (1-64, default 1);
`occurrence`: which one (1-`of`, default 1); `offset`: bytes from the match to the write (0-63, default 0). Code writes
take plain values (no recipe values).

Module ranges (guest image base, image size, code start, code size), for `guest-module` rva limits:
`dllalucard.dll` 0x83000000 0x90000 0x83010000 0x20244; every other character's image is 0x80000 with its code from
image+0x10000 (sizes: axearmor 0x1BDD4, charlotte 0x1CFD4, fuma 0x1BEC4, jonathan 0x1E0C4, julius 0x1E144, maria
0x1CFC4, richter 0x1E594, shanoa 0x1E0C4, simon 0x1BED4, soma 0x1E044, yoko 0x1BFF4).

### 5.3 `late_if_set` (built-in, early code groups)

`{"guest": "0x8291E35C", "size": 4, "what": "...", "equals": "<write id>", "then_nonzero": "0x...", "fail": "..."}`:
a guest address the game sets from zero once it has run that code. If it is already set at start, the writes would
do nothing, so the mod is not written and says it came too late. `guest` 0x82000000-0x8FFFFFF8, `size` 1-8 (default
4), `equals` one of the group's writes of that size, `then_nonzero` an address set right after (still zero 30 s later:
the code failed, `fail` is the message). Needs at least one `host-rva`/`host-func`/`host-aob` write.

## 6. overlays (game files)

Up to 64 overlays; `needs` must have `file-overlay`.

| Key | Type | Rule |
| --- | --- | --- |
| `id` | string | at most 40 |
| `target` | string | a path under the game's `data/` (`data/[A-Za-z0-9_\-./]{1,200}`, stored lower case; no `.`/`..`/empty parts), or `dlc:NN/data/...` (a file of official DLC NN) |
| `file` | string | `files/...` in the zip: the whole new file (one of `file` or `build`) |
| `build` | object | a recipe (section 7) that makes the file from the player's own copy (one of `file` or `build`) |
| `expect_sha256` | 64 hex | the sha256 of the game's own file it was made from (required unless `new`) |
| `sha256` | 64 hex | the sha256 of the result (a carried `file` must match it) |
| `new` | bool | default false; true for a file the game doesn't have (no `expect_sha256` then) |
| `enabled_if` | string | conditions (section 3) |

Rules:
- **A carried `file` replaces a file the game already has** (its `expect_sha256` is that file's hash). It can't add a
  new file: `new: true` is accepted only for a recipe that makes one (below), and a carried file whose target the game
  lacks makes the mod incompatible ("the game's <target> is missing"). A user mod adds brand-new files only through a
  package (section 9) or a new-file recipe.
- A `dlc:NN/...` target is made only by a table-edit or resource recipe, never a carried file.
- A target ending in `.dll`, `.exe`, `.o` or `.aot` is refused, carried or built: a mod never hands the game native
  code (game modules are made on the player's PC).
- `new: true` must match the recipe: a resource recipe's output says whether it is new; otherwise only `table-row`
  (not in append mode) and `def-clone` make new files, and a new file goes inside an official DLC package
  (`dlc:NN/...`) with its recipe naming the `from_sha256` of what it is made from.
- Two overlays of one mod on the same file apply in order: the second one's `expect_sha256` is the first one's
  result, not the game's file.
- `expect_sha256`/`sha256` are what *you* got on your game files. A player whose game file differs gets
  "potential" (the recipe still runs on their file), not "compatible".

## 7. Recipes (`build`)

### 7.1 `opd-append` (sprite-edit): new frames, hitboxes and animations in an `.opd`

```json
{"kind": "opd-append",
 "frames": [{"copy": 12, "boxes": [[-8, -40, 16, 40]]}],
 "anims": [{"like": 3, "keys": [["new:0", 4], [13, 6]]},
           {"like": 3, "frames": ["new:0", 14], "timing_from": {"file": "data/opd/player/sm/p_sm00.opd", "anim": 7}}]}
```

The target must be a base-game `.opd` (not a `dlc:` file). `frames`: up to 32 `{copy: frame number 0-65535, boxes: up to 8 [x, y, w, h]
(-32768..32767)}` (a copy of an existing frame with new boxes). `anims`: up to 32, each `like` (an existing animation
it copies the settings of) plus either `keys` (1 to 64 `[frame, ticks 0-65535]`) or `frames` (1 to 16) with
`timing_from {file: .opd, anim}`. A frame reference is a number or `"new:<k>"` (the k-th of this recipe's `frames`).
At least one frame or animation. A write may use the number a new animation got (5.1).

### 7.2 Table-edit recipes (table-edit): `{"kind": ..., "params": {...}}` and nothing else

| Kind | Target | Params (short) |
| --- | --- | --- |
| `chest-items` | `data/stage/stageNN_NN_set[_hard].dat` (or `dlc:NN/...`) | `style` (4 = boss chest), `pools` [w2, w3] (optional), `expect_chests` 1-64 (optional; when given it must equal the chests matched), `add` 1-16 `[category, index, chance]`; the chance counts in **thousandths** (the game multiplies it by 10 and rolls out of max(total, 10000), before luck: 30 = 3%) |
| `table-row` | `dlc:NN/data/item/<set>_dlcNN.dat` (new) | `from`, `from_sha256` (`from` may be left out when every row is blank), `magic` (4 ASCII), `version`, `size` 4-4096, `first` (required), `last` (optional: the table's last word), and one row's keys or `rows` (1-32): `row`, `check` (≤64 `[offset, u16/u32, value]`), `set` (≤64 `[offset, u8/u16/u32, value]`), `fill` (≤64 `[offset, length, byte]`), `text_ids` (1-16 offsets of u32 text ids), or `{blank: true, set, fill, text_ids}` |
| `table-row` + `"mode": "append"` | `data/player/<set>.dat` or `dlc:NN/data/item/<set>_dlcNN.dat` | rows added to the target itself: no `from`, no `last`; `first` = the table's next free global index |
| `text-add` | `data/text/textres_<lang>.txrc` (or `dlc:NN/data/text/textresNN_<lang>.txrc`) | `lang` (de, en, es, fr, it, ja; the bank's own; required only with game strings), `strings` 1-64 `[group 0-255, index 0-65535, text or {"game": [group, index]}]`; each index the group's next free one |
| `def-field` | `data/player/<name>.def` | `record` 0-255, `size` 4-4096, `header` 0-4096 (optional, default 0), `offset`, `type` u16/u32, `expect`, `value` |
| `def-clone` | `dlc:NN/data/player/<name>.def` (new) | `from` (a .def), `from_sha256`, `size` (= its length, 8-4096), `check`, `set`, `bits` `[o, type, or, clear]`, `text_ids`, `cut`, `append` (with `cut`); `check`/`set` types u8/u16/u32/`ascii:N`, `bits`/`append` u8/u16/u32 only; it must change something. A host character's record (9.1): `{"from": {"host": "simon"}, "seat": n, "fields": {"hp": 400, "weapon": 196, ...}, "set", "bits", "text_ids"}`, where the template gives `from`, `from_sha256`, `size` and the stock checks (no `cut`/`append`), `fields` names the template's fields a mod sets (`tools/charhost/templates/<host>.json` `def`, clone `mod`) and the seat's module and model names are set from `seat` |
| `enemy-drops` | `data/enemy/enemyparam.dat` (or `dlc:NN/data/enemy/enemyparamNN.dat`) | `drops` 1-16 `[enemy resource name (1-15 of A-Za-z0-9_), category<<16|index, rate 1-1000]`, each enemy+item pair once |
| `table-bits` | `data/player/<set>.dat` (or `dlc:NN/data/item/<set>_dlcNN.dat`) | `magic`, `version`, `size`, `offset`, `type`, `test` (≥1), `set` (≥1), `expect_rows`; optional `copy` `{from, base, index}`: in each matching row the u32 at `from` also goes to `base + 4 × index` (not onto the mask field or `from`; a target holding another nonzero value is refused) |
| `font-glyphs` | `data/arc/font.arc` | `set`: `"arrows"` (← ↑ → ↓ ↖ ↗ ↘ ↙ added to the three Latin fonts, which text in de/en/es/fr/it draws from; a font that has them is left as it is) |
| `text-bank` | package files only (section 9) | `lang`, `groups` 1-64, `strings` ≤256 `[group, {"game": [g, i]} or {"text": "..."}]` |

Text (text-add, text-bank) is under 1024 UTF-8 bytes per string, with no control characters except a newline.
Item categories (chest-items, drop codes): 3 weapon, 4 armour, 5 sub-weapon, 6 soul, 7 dark magic, 9 glyph,
12 martial art, 13 use item; the index is the global item index. Field types are big-endian. Official index ranges
(base, DLC): weaponset 0-134, 135-144; guardset 0-230, 231-249; soulset 0-52, 53-89; glyphset 0-4, 5-7; new rows go
above them. A DLC table's text indexes count within that package's own text bank. Running `chest-items`,
`text-add`, `enemy-drops`, `table-bits`, `font-glyphs` or a `table-row` append on its own result changes nothing.
Across mods: `chest-items`, `table-bits` and `font-glyphs` stack in any order; `text-add` stacks only when the mods add to **different groups**
(two mods adding strings to one group conflict: each needs that group's next free index; the built-in Glyphs and
Familiars mods add to package 01's groups 13/14 and Nathan to the base banks, so pick other groups); `enemy-drops`
stacks until an enemy's two drop slots are full; two mods appending table rows at the same `first` conflict; `def-field` refuses its own result (the field no longer holds `expect`).

### 7.3 Resource recipes: `{"kind", "params", "output"}` (all three keys)

They make files from the mod's `resources` and the player's own game files. One run makes every output of its kind,
and **every output must be claimed** by an overlay (target = the kind's path for that output), a feature's `data`, or
a package's `make`. The kind decides each output's path and whether it is new. Kinds: `sotn-rod-sprite`
(`{"sprite_id": 1-255, "package": NN}`), `sotn-shield-spells`, `sotn-shield-rod-bank`, `sotn-familiar-art`,
`sotn-familiar-bank`, `sotn-card-icon` (SotN's familiar-card icon into cell 81 of the base item sub sheet
`data/gimmick/icon/icon00_sub.dds`), `ooe-refectio-art`, `ooe-arma-custos-art` (params: the glyph's frame layout, which must equal
the feature's settings), `card-icon-art` (`{"files": {"card_slot_icon_source.png": "files/..."}}`), `cotm-nathan-art`,
`cotm-nathan-bank`, `nathan-module`, `nathan-menu-art`, `cotm-worm-art`, `cotm-cerberus-art`, `cotm-bomber-art`,
`cotm-voice-banks`, `cotm-enemy-modules`, `cotm-kit-modules`. **These named kinds only make the built-in ports' files.**
For your own sprite art from the player's Order of Ecclesia or Circle of the Moon ROM, use the generic kind
`rom-sprite` (7.4); for sound banks from those ROMs or the SotN disc, `rom-sound` (7.5); for SotN item icons, `rom-icon`
(7.6); for a SotN weapon's sprite, `rom-weapon` (7.7). `sotn-familiar-art` with `{"behaviour": true}` makes `art.json` (a behaviour data file, by recipe) in place of
familiars.dat. For anything else (other games), make the art yourself and carry it in `files/`, or add it
to a package from the player's dump (`add`, section 9). Several kinds are built-in only in practice: `card-icon-art`
gives the `card-icon` feature's settings, the `ooe-*` kinds need their glyph feature, and `sotn-shield-spells` /
`sotn-familiar-art` make feature data that must be claimed, and features are built-in only. A kind's disc/ROM inputs must all be in the `resources`
block, from one source (a required ps1-disc source, or a ROM source with the right game code; an optional source
only for a kind that runs without it, and such an overlay must name `res.<source>` in `enabled_if`).

### 7.4 Pull art from a ROM: `rom-sprite` (a walkthrough)

`rom-sprite` makes HoD sprites from frames of the player's own ROM, as your params say. No Python is needed and the
mod carries no game art: the player's Mod Loader reads their ROM and their game files at Start. The full spec is
`docs/research/ROM_ART_RECIPES.md`, and three worked recipes are in `tools/hodlib/rom_art/` (`refectio.json`,
`arma_custos.json` and `cotm_worm.json`, the built-in mods' art written this way).

| `rom` | ROM | source formats | capability (`needs`) |
| --- | --- | --- | --- |
| `YR9E` | Order of Ecclesia (USA), `nds-rom` | `ooe-sprite`: `sprite` (`so/*.dat`), `texture` (`sc2/*.dat`), `palettes` `{at, size, skip}` | `ooe-convert` |
| `AAME` | Circle of the Moon (USA), `gba-rom` | `cotm-enemy` (`enemy` index), `cotm-sheet` (part block, tiles, palette offsets) | `cotm-convert` |

1. **Take the ROM's files in `resources` (section 8).** For OoE, take each `sprite`/`texture` file by `path` and the
   palette range by `{offset, size}`. For CotM, take the whole ROM as one range `{"offset": 0, "size": 8388608}`. Every
   file has a sha256 (the recipe's frame numbers are for that exact release).
2. **Name the sources and a container.** `sources` gives each reader a name. `template` names a game sprite whose
   headers the output reuses: an `.opd`, its `.csr` (4-bit) and its `.col` (5-bit). Use a path under `data/`
   (`opd/skill/rbc/p_rbc08.opd`) or an official DLC's (`dlc:04/data/enemy/DLL_FCbat/p_FCbat.opd`).
3. **List the output frames.** Each entry is either `{"src", "frame": n}` or, for OoE, `{"src", "anim", "step"}`. With
   `"pack": "rows"` (the default), each frame becomes one image and the images are packed onto 128x128 pages. A frame
   can add `ops` (`move`, `flip`, `tilt`, `rotate`, `scale`, `crop`), a `palette` number, and a `box` or `false`. With
   `"pack": {"pages": [...]}`, the source texture becomes the page itself (OoE). Those frames keep their parts and can
   use `only`, `dx`, `dy`, `band_of` and `raw`. Pages keep x flips only: a frame with a y-flipped part needs `"pack":
   "rows"`, and x-flipped parts need their page listed again as `{"src", "mirror": true}` (a second page file,
   `f_<name>_1.csr`). `{"empty": true}` gives a blank frame.
4. **Name the files and where they go.** Each sprite has `opd`, `pages` (a stem `f_x`, or a list), `col`, `palettes`
   (`{src, index, clear0}`) and `to`. `to` is either `file:data/opd/<folder>/` or `file:data/enemy/<folder>/` (new game
   files), or `package:data/<folder>/` (files of your package). `anims` and `boxes` are optional. `pictures` makes a
   scaled PNG or DDS from frames, such as a Compendium picture.
5. **Claim every output.** For a `file:` output, add an overlay `{"target": "<to folder><name>", "new": true, "build":
   {"kind": "rom-sprite", "params": {...}, "output": "<name>"}}`. For a `package:` output, use a package `make`.
   Overlays that share params share one run.
6. **Optional: run without the ROM.** Make the ROM source `"required": false` and add a `fallback`. With `{}` the
   recipe makes nothing. With `{"sources": {"x": {"format": "png-pages", "pages": ["files/..."]}}, "sprites": [...]}`
   it uses your own carried indexed 128x128 PNG pages with `raw` frames. Each overlay names `res.<source>` `ready` or
   `absent` in `enabled_if`. A recipe with a fallback writes `file:` outputs only. An optional `"note"` in the fallback
   (1-120 characters of plain text, e.g. "Dana's generated art for the Refectio glyph") is what the Mod Loader tells the
   player they get without the ROM.

A minimal CotM example: two frames of enemy 7 (the Skeleton Bomber) in the 8-bit Bat's container, in your package:

```json
{"kind": "rom-sprite", "output": "p_Mine.opd", "params": {
  "rom": "AAME",
  "sources": {"bomber": {"format": "cotm-enemy", "enemy": 7}},
  "template": {"opd": "dlc:04/data/enemy/DLL_FCbat/p_FCbat.opd", "csr": "dlc:04/data/enemy/DLL_FCbat/f_FCbat.csr",
               "col": "dlc:04/data/enemy/DLL_FCbat/c_FCbat.col"},
  "sprites": [{"opd": "p_Mine.opd", "pages": "f_Mine", "col": "c_Mine.col", "to": "package:data/enemy/Mine/",
               "frames": [{"src": "bomber", "frame": 0}, {"src": "bomber", "frame": 1, "ops": [["flip", "x"]]}],
               "palettes": [{"src": "bomber"}], "rest": 0, "boxes": {"inset": [2, 1], "min": 2},
               "anims": {"count": 1, "tail": 1, "default": [[0, 8], [1, 8]]}}]}}
```

What it can't do: run ROM code (traces), read other releases or games than the table lists, replace a game file that
already exists (`file:` outputs are new), or make sounds. Errors name the sprite, the frame and the reason.

`character-menu-art` (any mod with a character; capability `packages`; reads only the player's game): a character's
four menu textures from your portrait, laid out like a reference character's. Params `{"files": {"portrait.png":
"files/..."}, "reference": "dlc:NN" (an official DLC) | "base", "slot": the reference character's menu number (Simon
in dlc:15: 9; Jonathan in base: 0), "seat": 12-15, "crops" (optional: {"select", "panel", "face"}: [left, top, right,
bottom] fractions of the portrait)}`; no default seat. Outputs `chara_SEL<NN>.dds`, `ui_chara<NN>.dds`, `ui_face<NN>.dds`,
`g_face<NN>.dds` (NN = seat - 1) in the package's `data/menu/` (a package's `make`: `"data/menu/": {"kind":
"character-menu-art", ...}`; when the loader seats the character elsewhere it runs the kind for that seat, as for
`def-clone`). The face panel's frame
is the one shared by the reference's panel and the base game's five; your portrait never touches the frame.
`nathan-menu-art` is this kind with Simon's reference and seat 12.

`module-clone` (any mod; reads only the player's official DLC): one official DLC module cloned into a clone slot.
Params `{"template": "DLL_FCbat" | "DLL_Region" | "dllshotRegionHuman" | "dllshotSoulFCzombi", "name", "slot":
"0x86000000"-"0x87F00000" (1 MB steps), "strings": {name: text}, "set": {name: number}}`; `name` is `DLL_` + 5
letters or digits for an enemy template, `dllshot` + 1-24 letters or digits for a shot template. `strings` renames
the template's own text in place (never longer than the original; `{name}` is the clone's name): DLL_FCbat
`common_sprite`, `sprite`, `module_name`; DLL_Region `pdb_path` (Cerberus's clone uses it as a voice bank name),
`sprite`, `module_name` (`module_name` only with `sprite`: the sprite path holds it); dllshotRegionHuman `sprite`; dllshotSoulFCzombi `common_sprite`, `sprite`. `set` changes
the template's one-number code words: dllshotRegionHuman `shot_id`, `attack`; dllshotSoulFCzombi `category`,
`soul_id`, `attack` (only the encoding is checked: an id the game's tables have no row for misbehaves in the
game). No addresses and no code of your own; the CotM enemies' module names and slots (0x87600000 and up) are
theirs. Output `<name>.dll`: an enemy template's goes in the mod's
enemy kit (today only the CotM enemies' kit places it; a kit any mod can declare is the next step), a shot template's
in a package's `dll/shot/` (shot modules stay the tools' own mods' while the HoD proxy registers only the CotM
enemies' seven names).

### 7.5 Pull sounds from a ROM: `rom-sound` (a walkthrough)

Spec: `docs/research/ROM_ART_RECIPES.md` section 7. One run makes XACT banks (`<NAME>.xsb` + `.xwb`, and an optional
VXJ_ twin for Japanese voices) with your cue names, from the player's own Circle of the Moon (`AAME`) or Order of
Ecclesia (`YR9E`) ROM, or their Symphony of the Night (USA) disc (`"rom": "SLUS_00067"`, its volume id). Capability:
the ROM's (`cotm-convert` / `ooe-convert` / `sotn-convert`).

1. **Resources block:** a `gba-rom` source accepting `AAME` that takes the whole ROM (`{"offset": 0, "size": 8388608}`),
   or an `nds-rom` source accepting `YR9E` that takes `data/sound_data.sdat` (each with its sha256), as for `rom-sprite`;
   for SotN a required `ps1-disc` source accepting volume id `SLUS_00067` that takes `SLUS_000.67`, `DRA.BIN` and, for
   each servant bank a sound names, `SERVANT/<bank>.VH` and `.VB`.
2. **Sounds:** name each one. CotM: `{"format": "m4a-song", "song": N}` (an m4a song number; CotM's effects and voices
   are songs too). OoE: `{"format": "sdat-strm", "sdat": "data/sound_data.sdat", "strm": "STRM_SHA_A01"}` (a stream by
   its symbol name: Shanoa's voices `STRM_SHA_*`, enemy voices `STRM_EN_*`) or `{"format": "sdat-wave", "sdat": ...,
   "swar": "WAVE_SE_00", "wave": 3}`. SotN: `{"format": "sotn-sound", "id": "0x62F", "bank": "common" | "SD_FAIRY"
   ...}` (a sound id of DRA.BIN's sound table, played as the game plays it, scripts and pitch included; rendered at
   44.1 kHz stereo; `bank` common = DRA.BIN's own, else a `SERVANT/` VAB). Optional `"seconds"` (default 10, at most 20).
3. **Conversion** (whole recipe): `rate` (22050 default; an m4a recipe 44100, 22050 or 11025), `channels` (1 default),
   `trim` and `fade` (true: silence trimmed, 5 ms fade-out). Per cue: `cut` (seconds), `gain_db`, `category`. Per
   bank: `peak` (normalise the bank so its loudest sample is this, e.g. 29000), `volume` (XACT byte, 110 default),
   `category` (7 default: voices).
4. **Banks:** `{"name": "VX_ENEMY_X", "to": "package:data/sound/" | "file:data/sound/", "twin": {"name":
   "VXJ_ENEMY_X", "cues": "vxj" | "same"}, "cues": [{"name": "VX_X_ROAR", "sound": "roar"}, ...]}`. Cue names must
   be unique among all loaded banks (the game plays the first match), so prefix them with your mod's tag. `"layout":
   "cvhd"` writes a bank as CVHDmods' SotN ports do (one complex cue a wave, the game's distance attenuation on each
   sound; a cue may then set its own `volume`); the default `simple` is one plain cue a wave.
5. **Claim each output**: a package's `make` (package:) or an overlay per file (file:), output = the file name.
6. **Play them**: an enemy module names its bank; a behaviour script loads it with
   `hod.sound_bank("data/sound/VX_ENEMY_X.xsb", "data/sound/VX_ENEMY_X.xwb")` and plays `hod.sound("VX_X_ROAR", x, y)`.

Limits: 64 sounds and 600 s in all a recipe, 8 banks, 256 cues a bank, 4 MiB per .xwb. All game sound shares one
16 MiB heap (more with "Bigger sound memory"); keep banks short (22050 Hz mono is about 43 KB a second). No loop
points yet (cut a looping sound) and no OoE SSEQ sequences (use streams and waves). Our Nathan, CotM enemy, Shield Rod
and Familiars banks are this kind's data (`tools/hodlib/rom_art/nathan_bank.json`, `cotm_voices.json`,
`shield_rod_bank.json`, `familiar_bank.json`): copy their shape.

### 7.6 Pull item icons from the SotN disc: `rom-icon`

Spec: `docs/research/ROM_ART_RECIPES.md` section 9. `{"kind": "rom-icon", "output": "icon00_sub.dds", "params":
{"rom": "SLUS_00067", "sheet": "sub", "icons": [{"cell": 81, "relic": 18}, {"cell": 90, "icon": 120, "palette": 5}]}}`:
each icon (a relic's, by its relic number 0-29, or any of SotN's 16x16 item icons by icon 0-618 and palette 0-511
numbers) goes into a free cell (0-127) of one base icon sheet (`item`, `sub`, `armor`, `weapon`). The output is the
game's own `data/gimmick/icon/icon00_<sheet>.dds`, changed; claim it with an overlay (no `new`, `expect_sha256` of
the game's sheet). It stacks like `item-icon-art`: a cell that already holds that exact icon is left alone, a taken
cell is refused. Up to 8 icons. Capability `sotn-convert`; resources: a required `ps1-disc` source accepting volume
id `SLUS_00067` that takes `DRA.BIN`. An item draws the cell its row's icon word names (souls: the sub sheet). The
Familiars' card icon is this kind's data (`tools/hodlib/rom_art/sotn_card_icon.json`).

### 7.7 Port a SotN weapon's sprite: `rom-weapon`

Spec: `docs/research/ROM_ART_RECIPES.md` section 11. `{"kind": "rom-weapon", "output": "P_ARSW1B.OPD", "params":
{"rom": "SLUS_00067", "slot": 7, "animations": "0x8017AC28", "count": 1, "template": "opd/weapon/ar/P_ARSW04.OPD",
"palette": "C_ARSW03.COL", "page_header": "opd/weapon/ar/T_ARSW03.CSR", "sprite_id": 27, "package": 2}}` makes
`P_ARSW<id>.OPD` and its page(s) `T_ARSW<id>.CSR` / `T_ARSW<id>B.CSR` (new files: one overlay with `new` each) from
a BIN/WEAPON0.BIN slot (its frames, hitboxes and animation records at `animations`, `count` of them), shaped like the
game sprite `template`, drawn with the template's palette. They go into `dlc:NN/data/opd/weapon/ar/` of the official
package `package` whose weapon table holds your weapon's row, or into the base folder without it. Capability
`sotn-convert`; resources: a required `ps1-disc` source accepting `SLUS_00067` that takes `BIN/WEAPON0.BIN`. The
Shield Rod's sprite is this kind's data (`tools/hodlib/rom_art/shield_rod_sprite.json`).

## 8. resources (the player's own copy of another game)

```json
"resources": {
  "sources": [{"id": "sotn", "label": "Castlevania: Symphony of the Night (USA) disc", "kind": "ps1-disc",
               "required": true, "hint": "Your own USA disc image (.cue + .bin, .iso or .chd).",
               "accept": [{"id": "usa", "label": "USA (SLUS-00067)", "volume_id": "SLUS_00067",
                           "files": {"SLUS_000.67": "<sha256>"}}]}],
  "files": [{"name": "raw/sotn/DRA.BIN", "from": "sotn", "get": {"path": "DRA.BIN"}, "size": 1153136,
             "sha256": "<sha256>"}]
}
```

| Item | Rules |
| --- | --- |
| limits | 1 to 4 sources, up to 8 accept entries per source, 1 to 256 files, 8 check files per accept entry, 256 MB in all |
| source `id` | `^[a-z0-9][a-z0-9-]{0,19}$`; `label` ≤80, `hint` ≤300 |
| source `kind` | `ps1-disc` (.iso, .bin, .cue, .chd), `nds-rom` (.nds), `gba-rom` (.gba); a `.zip` holding one is read too |
| `required` | default true; an optional source may be named in overlay conditions |
| `accept` | the dumps you accept: a disc by `volume_id` + its `files` hashes; an NDS ROM by `game_code` + `files` or whole `sha256`; a GBA ROM by `game_code` + whole `sha256`. Every variant has at least one file taken from it |
| file `name` | `raw/<folder>/<path>` (`<folder>` lower case: `[a-z0-9][a-z0-9_.-]{0,40}`), at most 6 more parts (no part starting/ending with a dot, no Windows device names) |
| file `get` | `{"path": ...}` inside the dump, or `{"offset", "size"}` (a ROM range; GBA: ranges only) |
| file `sha256` | one value, or `{variant id: sha256}` |
| file `size` | optional; counts toward the 256 MB limit |
| accept `id` | distinct, `^[a-z0-9][a-z0-9-]{0,19}$` (default `v<k>`) |
| other keys | unknown top-level keys of the block are refused (unknown keys inside sources, accept entries and files are ignored) |
| `make` | absent or `[]` (converters are resource recipes, 7.3) |

The player picks their dump in the mod's settings (the gear); files go to
`<loader data>/hodmods/<mod id>-RESOURCES-<12 hex of the block's hash>/` and are deleted only with the mod. Until then
the mod's status is **needs-files**. Taken files are never part of a mod list's set code, and the mod never carries
them.

## 9. packages (standalone content, installed like chapters)

```json
"packages": [{"id": "my-items", "uuid": "<identity.py --mint>", "title": "My items", "built_package": 19, "max_package": 63,
              "add": {"data/opd/weapon/ar/T_ARSW1B.CSR": "res:raw/sotn/T_ARSW1B.CSR"},
              "make": {"data/item/weaponset_dlc19.dat": {"kind": "table-row", "params": {"...": "..."}}}}]
```

| Key | Rule |
| --- | --- |
| (count) | 1 to 4 packages; only the keys `id`, `uuid` (2.3), `title`, `built_package`, `max_package`, `add`, `make`, `player_module`, `seat_names` |
| `id` | `^[a-z0-9][a-z0-9-]{0,39}$`, unique in the mod |
| `title` | 1 to 60 characters (default: the id) |
| `built_package` | required, 1-63: the number your files are named for (`textres19_en.txrc`, `weaponset_dlc19.dat`) |
| `max_package` | 1-63 (default 63): the highest number the loader may give it |
| own files | `files/packages/<id>/data/...` in the zip (not `000info/`: the loader writes it) |
| `add` | up to 256 `{"path in package": "res:<a resources file name>"}` (needs the resources block, name declared there) |
| `make` | up to 64 `{"path": {"kind", "params"}}`: `table-row` (new, not append), `text-bank`, `def-clone`, or a package resource kind |
| `make` with `take` | `{"path": {"kind", "params", "take": "<output file name>"}}` (a package resource kind, a file path): one output of that run at this path, e.g. a host character's `data/opd/player/chost/p_body.opd` taking `p_nathan.opd`; with `seat_names` it goes to the seat's name. The same kind and params as another package's entry is one run; a run this package only takes from leaves its other files to that package |
| `player_module` | built-in only (Nathan) |
| `seat_names` | `true`: a host character's package (9.1) carries its body art and voice banks at the host's placeholder names, `data/opd/player/chost/p_body.opd`, `data/sound/VX_CH.xsb`/`.xwb`, `data/sound/VXJ_CH.xsb`/`.xwb` (Simon's host), and they are installed at the seat's names (`chost13/p_body.opd`, `VX_CH13.xsb`), the names the host build patches into the seat's clone. Needs one `def-clone` from a host in the package; at least one placeholder file. The voice bank names its damage cue `VX_CH<seat>_DAM` |

Rules: a numbered file name must carry `built_package`'s number (any other number is refused); the loader picks the
package number and renames numbered files (`package`, `textres`, `*_dlc`, `icon`,
`EnemyParam`, `bgm`, `enemy` names) to it; **contents never carry the number**. No chapter files (`data/stage/`,
`data/arc/stage`, `data/map/`: chapters are `.hodchapter` files) and no `data/enemy/custom_enemies.json`. At least one
`data/` file; two packages of one mod can't carry the same path. A make recipe reading an official DLC file must be
`table-row` or `def-clone` with `from_sha256`, and the mod then needs that DLC installed.

**A mod with packages can't have overlays, groups or features, and can't need memory-patch, code-patch,
file-overlay, sprite-edit, table-edit or any feature.** Packages are for content that works on an unpatched game
(music, items with their text). The one exception is a built-in mod whose package brings a player character
(`player_module`, Nathan): it may also have overlays and features, never groups.

### 9.0 `enemy_kit` (enemies a level can place, made on the player's PC)
A top-level block (needs `packages`; `hodlib/cotmkit.py` reads it): `{"package": "<id of one of the mod's packages>",
"recipes": [{"kind", "params"}], "enemies": {"DLL_xxxxx": {"title", "desc", "boss", "template", "slot", "stats",
"voice", "kit_shots"}}, "shots": {"dllshotXxx": "0x87..."}, "items": [{"type", "index", "name": {lang: text}}],
"templates": [2, 4]}`. `recipes` are resource recipe kinds with files for the kit (`module-clone` for an enemy template
puts `<name>.dll` there; art and sound kinds put sprites, `portrait.png` and voice banks); `slot` and the `shots`
slots are clone slots (1 MB steps, 0x86000000-0x87F00000, none twice); `template` is a `DLL_` template
(`DLL_FCbat`, `DLL_Region`); `kit_shots` name entries of `shots`; `templates` are the official DLC numbers the clones are
made from (the mod needs them installed). The Mod Loader writes the kit to `work/mod_enemies/<mod id>/` (the editor's
mod enemies, `items` for its chest pickers) and builds every module's host library on the PC. A mod you add may
have an `enemy_kit` too: its recipes are `module-clone` only, its art and sounds are files the mod carries, named in
`"files": {"<enemy>/portrait.png" | "<enemy>/sprites/<DLL_folder>/<file>" | "<enemy>/sound/VX[J]_ENEMY_<NAME>.xsb|xwb":
"files/..."}` (the `.opd`, `.png` and sound files), and its enemies' names and clone slots must not be any other
kit's or the CotM modules' (the later mod is refused). Levels name its enemies by the mod's and the enemy's UUID, a
chapter that places them says so in `needs_mods` (`"added": true`, format 11) and Start refuses it while that mod is
off or not added. `shots` (shot, soul or spell modules) may be an added mod's too, through the HoD proxy's shot pool
(`hodshotmodules 3` and `hodshotpool 32` in the proxy; without them the mod says to update the tools): each is a
`module-clone` make entry of a shot template (`dllshotRegionHuman`, `dllshotSoulFCzombi`) in the package `enemy_kit.package`
names (`"dll/shot/<name>.dll": {"kind": "module-clone", ...}`), listed in `enemy_kit.shots` at the slot it clones at, named
`dllshot` + 1-13 letters or digits (not 5 letters: those are made-from-scratch enemies' shots; not an official module's), and
at most 32 shot modules share the pool. A package that brings a shot module any other way is refused.

### 9.1 `characters` (new player characters, seated at ids 12-15)

```json
"characters": [{"uuid": "<identity.py --mint>", "name": "Nathan Graves", "seat": 13, "package": "nathan",
                "def": "data/player/player_test12.def"}]
```

A new player character takes one of the game ids **12, 13, 14, 15** (16 is the base game's hidden Axe Armor). The Mod
Loader hands them out at every start by character UUID, the same way on every PC with the same character mods on
(`tools/hodlib/charseats.py`, `docs/research/CHARACTER_SLOTS_DESIGN.md` §3): pinned characters take their pin, the
others in UUID order take their preferred `seat` when it is free, else the lowest free one. A mod is seated whole or
not at all; one that doesn't fit is incompatible this start ("all character seats (13-15) are in use by ...: turn one
off"), never dropped silently.

| Key | Rule |
| --- | --- |
| (count) | 1 to 4 entries; only the keys below. The mod has a top-level `uuid` and needs `packages` |
| `uuid` | required: the character's identity (its own UUID, unique in the mod, not the mod's or a package's) |
| `name` | display text, at most 80 characters |
| `seat` | optional: the preferred id, 12-15 |
| `pin` | built-in mods only, and only the pin `charseats.PINS` gives that UUID (Nathan: 12, for the next release only) |
| `package` | required: the id of one of the mod's packages |
| `def` | required: a `make` path of that package whose recipe is `def-clone` (the character's record); one character each |

On an added mod, a `pin` or the UUID of a built-in character (Nathan's) makes the mod incompatible. Two mods with one
character UUID: neither is on until one is off.

**Host characters (markup characters, spec v0.23; `docs/research/CHARACTER_HOST_DESIGN.md` §6).** A new character a
mod makes runs on a built-in **character host**: a clone of an official player module (template `simon` now; it needs
Simon's DLC 15 on the player's PC, else the mod can't be on: "needs Simon's DLC (package 15) for its character host")
built per seat on the player's PC, with all of the character's own logic in the mod's behaviour scripts (10.3). The mod
carries data and scripts only: its `characters` entry, a package with the character's record (a `def-clone` with
`"from": {"host": "simon"}`, section 7), its art and voice (`seat_names`), menu art and text, and a `behaviour` block
whose `characters` names the character with `"host"`:

```json
"characters": [{"uuid": "<character uuid>", "name": "Ninja", "seat": 13, "package": "ninja",
                "def": "data/player/player_test13.def"}],
"packages": [{"id": "ninja", "uuid": "...", "built_package": 17, "seat_names": true,
              "make": {"data/player/player_test13.def": {"kind": "def-clone",
                       "params": {"from": {"host": "simon"}, "seat": 13, "fields": {"hp": 400}}}}}],
"behaviour": {"api": 1, "scripts": [{"id": "ninja", "lua": "files/behaviour/ninja.lua"}],
              "data": {"motions": "files/behaviour/ninja_motions.json"},
              "assets": {"sounds": [{"id": "voice", "bank": "data/sound/VX_CH13.xsb"}]}, "families": ["wrexxial"],
              "characters": {"ninja": {"character": "<character uuid>", "host": "simon", "scripts": ["ninja"],
                                       "motions": "motions", "voice_bank": "voice", "native_off": ["subweapon"],
                                       "move": {"walk_speed": 1.1, "air_jumps_max": 1}}}}
```

Rules: the host entry names one of the mod's **own** characters (no `tested`); that character's `def` is a def-clone
from the same template, and a def-clone from a host belongs to a host entry. A host character is placed in a seat like
any other (above); the package's `seat` is the one it was made with (writing each start's seat into the package is
still to be built: CHARACTER_SLOTS_DESIGN.md S1's hooks). **A mod that doesn't come with the tools may have
characters only on a host**: an added mod whose character has no host entry is incompatible ("its character X has no
character host").

**A host character's equipment (CHARACTER_HOST_DESIGN.md §12g).** The game drops every item whose row mask lacks the
character's bit, and no game row has the seat bits, so without these a host character has no weapon and can't attack.
Its package makes its own weapon table, a `table-row` from the host `{"from": {"host": "simon"}, "seat": n, "first":
<weapon index>}` (one row: the template's starting weapon with the seat's bit as its mask and the template
character's sprite ids in the seat's slot, text at index 0 of the package's own bank; `first` is no official
(0-144) or pinned (145, 146, 160) index), plus a `text-bank` per language with the weapon's name and description at
index 0 of groups 0 and 1; the def-clone's `fields` name it (`weapon`, Soma also `equip_1`: item 0x33 + `first`).
The mod's overlays add the character's bit (`"set": {"character": "<uuid>", "as": "bit"}`) with `table-bits` to every
table the template character's bit opens (Simon: armour and sub-weapons; Soma: armour and souls; a DLC's table with
`enabled_if` `dlc.NN=installed`). The template's `equipment` block lists all of it; `tools/charhost/equipment.py`
writes the entries (`package_make`, `def_fields`, `bits_overlays`). Both follow the start's seat. A host character's
mod may carry these overlays (the packages exception, as a player module's), never groups; an added mod may too.
On Soma's weapon tables (base + DLC 3/4/7, the template's bits entries with `"sprites": true`) the `table-bits`
overlay also has `"copy": {"from": 84, "base": 84, "index": {"character": "<uuid>", "as": "index"}}`: each opened row's
Soma sprite ids (+0x54) go into the seat's slot too, so every Soma weapon works for the seat (§12h). **Two mods that
are on may not make the same weapon index** (a host package's `first`, or any old-style `table-row` table of the
same kind): the lower one in the loader's order is incompatible, naming the other ("its weapon index N ... is also
X's"); choose another `first`. Named motions: a host's free motion ids are its template's motions table `"free"`
(Simon 43, Soma 45), so `{"<name>": {"anim": n}}` entries take the next of them.

**Character references.** Wherever an item reference may go (recipe params, feature settings), a number may be
`{"character": "<character uuid>", "as": "id" | "bit" | "index" | "base"}`: `id` the seat (12-15), `bit`
`1 << (id - 1)` (equipment permission masks), `index` `id - 1` (save rows, menu art), `base` the seat's player-module
image base, with `"plus": n` (0 to 0x1FFFFF, `base` only) for an offset inside the module. `name` is for messages. A
reference to another mod's character gives `"tested"`: the seat it was made with (Nathan's: his pin). The mod's own
characters' references are checked with the seats a start with only this mod gives them; each start's check uses that
start's seats, and a reference to a character that has no seat this start (its mod off) makes the mod incompatible.

## 10. features and the HoD proxy (built-in mods only)

`features`: up to 7 of `{"id": <capability>, "families": ["wrexxial"], "settings": {...}, "data": [...]}`; each id
also in `needs`, named once; `families` required and not empty. `settings` are numbers checked against the feature's table (key → lowest, highest,
whole only, required; for example `card-icon` needs `character`, 2-31). `data` is
`[{"file", "build": {kind, params, output}, "sha256"}]` for the features that read a data file (`nathan-dss.dat`),
made by a resource recipe. Some settings are worked out by the loader, never
given: `nathan-dss` `pair_text_first`, `card-icon` `card_frame`/`card_dim_frame`.

**The HoD proxy** is `dxgi.dll` next to `harmonyrecomp.exe` (Wrexxial's HarmonyRecomp v0.6.0), the only native code
the tools ship. It runs features and serves overlay files while the game runs:

| Part | What it does | Builds that have it |
| --- | --- | --- |
| extra modules, base clones, Fast Play, Extended collision | enemies made in the Enemy Maker, collision shapes | every build |
| file redirects (`hodredirects 1`, `new-folders`) | serves overlays' files at run time (needed by `dlc:` targets, `new` files and resource-recipe overlays) | release builds from 0.5.0-SUPERALPHA, and dev builds |
| feature hub | runs `nathan-dss`, `card-icon` (and the engine kinds) | release builds from 0.5.0-SUPERALPHA, and dev builds |

Each part runs only when the Mod Loader's Start sets its variable for that start (`HOD_FEATURES`, `HOD_FEATURE_DATA`,
`HOD_REDIRECTS`, `HOD_COLLSHAPES`), so a game started without the loader runs stock. Every feature fails closed: on an
unknown build or a failed check it logs `<feature>: off (why)` in `<exe folder>\hodmods\hodproxy.log` and the game runs
unchanged. A mod that needs a part the proxy next to the game lacks is listed **incompatible**, with the reason.

**No game file is ever changed on disk** (from the release after 0.5.5). Every mod's files, a mod that only replaces
existing `data/` files too, are served by the redirects, so every mod needs a start from the Mod Loader or the level
editor's Play; the Mod Loader page says so next to it. A mod with overlays is **incompatible** while the proxy next to
the game has no redirects. (Up to 0.5.5 "plain" mods were written into the game, with backups, and worked from Steam or
a shortcut. The loader now puts the game's own files back from those backups by itself; a file still a mod's version
with no backup is named in a banner, and mods that change it can't be on.)

### 10.1 `stage_time` (built-in mods only)

`"stage_time": {"families": ["wrexxial"]}` (no other keys; needs the `stage-time` capability, and is refused in a mod
with `packages`). A mod with it needs no groups. It holds no bytes: while the game runs, the Mod Loader's game-mod
thread sets the stage time limit of every installed chapter that asks for one, as each of its stages starts
(`hodlib/stagetime.py`; research `docs/research/TIME_LIMIT.md`). A chapter asks with `"time_limit": <seconds>` in its
`.hodchapter` manifest (whole minutes, 180 to 5940) and the mod's id in `needs_hodmods`; the loader adds the need when
the limit is there. The loader writes the limit only over the game's own 1800.0 in the stage manager, never in
Survival, and first checks the game's 1800.0 constant (`0x821DC920`). It is guest data every Wrexxial build has, so
the check is **compatible** on any Wrexxial build ("not yet tested in the game" unless `builds` marks that build
`tested`). The built-in **Custom time limit** mod (`time-limit`) is the only one; the Mod Loader must stay open while
the game runs.

### 10.2 `survival_arena` (built-in mods only)

`"survival_arena": {"families": ["wrexxial"]}` (no other keys; needs the `survival-arena` capability, and is refused
in a mod with `packages`). Like `stage_time`, it needs no groups and holds no bytes. Survival always starts stage list
entry 0 (Chapter 1) and reads `data/stage/survival_set.dat` (and `_hard`) from that stage's package. While the game
is in Survival (`0x82933588 + 0xFB8 == 2`) and no stage is running (stage manager `+0x0C == -1`), the Mod Loader's
game-mod thread swaps entry 0 of the list at `[0x8291D9C8] + 0xCC` with the arena chapter's entry. It swaps them
back when the mode leaves Survival, or when the loader lets go of a game still running between stages
(`hodlib/survivalarena.py`; research `docs/research/SURVIVAL_STAGES.md`). An arena is an installed `HoDMod_NN` or
`HoDEditor_NN` package with both Survival set files. With several installed, `loader_data/survival_arena.json`
(`{"stage": "<stage name>"}`, written by the picker on the mod's row in the Mod Loader) picks one; until it does, Survival keeps its own stage. The Level Editor makes arenas from a level's Survival layer. The watcher first checks the
game's own `stage/survival_set.dat` text at `0x821F3CAC`, so the check is **compatible** on any Wrexxial build ("not
yet tested in the game" unless `builds` marks it `tested`). The built-in **Survival arena** mod (`survival-arena`,
`online: same-set`) is the only one; the Mod Loader must stay open while the game runs.

### 10.3 `behaviour` (scripts for the HoD proxy's behaviour engine; dev proxy builds only)

Needs `behaviour`; any mod may have it. Spec: `docs/research/behaviour_api/BEHAVIOUR_API_SPEC.md` (§1, v0.9-v0.21 and
"Mod Loader side, 2026-11-30"); the loader's code: `tools/hodlib/behaviourmod.py`.

| Key | Rule |
| --- | --- |
| `api` | 1 |
| names | script ids and the names in `data`, `bins`, `items` and `characters`: `^[a-z0-9][a-z0-9-]{0,39}$` (lower-case letters, digits and `-`; no `_`) |
| `scripts` | 1-16 `{"id", "lua" \| "wasm": "files/behaviour/..."}`; Lua text ≤1 MB; WebAssembly ≤4 MB, MVP only, imports only from `"hod"` with the API's names and signatures, memory max ≤256 pages, `hod_init` `() -> ()` (`tools/hodlib/wasmcheck.py` says why one is refused) |
| `data` | `{name: "files/behaviour/<x>.json"}`, ≤32, ≤4 MB together; not `items`, `assets`, `characters` (the loader's). A value may instead be `{"build": {"kind", "params", "output"}, "sha256"}`: a resource recipe's output made at each start (its kind named in `needs`; the output must be one the kind makes as behaviour data, e.g. `sotn-familiar-art`'s `art.json`), checked as JSON then. Or `{"computed": "<feature id>"}`: that feature's settings the loader works out at each start (`nathan-dss`: `{"pair_text_first": n}` from the number the mod's package was installed under; `card-icon`: its frames); the mod must name the feature in `features` |
| `bins` | `{name: "files/behaviour/<x>.bin"}` or `{name: {"build", "sha256"}}` (a recipe output the kind makes as data, bin or a feature's data file, e.g. `sotn-shield-spells`' `shield-rod.dat`), ≤8, ≤32 MB together; behaviour.txt gets `bin <name>`, read with `hod.bytes(name)` |
| `rows` | optional: skill rows that work natively (`{"kind", "index", "default": "native"}` or `{"item": ..., "default"}`) or that the loader can't see. The loader finds the rest itself: the mod's `item_slots` items of a cast kind and the rows past the official ones of every item table its overlays and packages make; each is claimed `refuse` until a script claims it. ≤64 in all |
| `items` | `{local name: item reference}`: data file `items` with this start's numbers |
| `assets` | `{"sprites": [{"id", "path": "data/....opd", "names"}] (≤16), "sounds": [{"id", "bank": "data/sound/<n>.xsb", "wave"}] (≤4)}`: data file `assets` (id -> paths) |
| `characters` | `{local name: character reference}` (2.3 / 9.1, without `as`): data file `characters` with this start's `id`, `bit`, `index`, `base` and `uuid`. With `"host": "<template>"` (≤4; the mod's own character, 9.1) it is a host character and takes `scripts` (1-16 of the block's script ids), `motions` (a data name), `states` (script-state ids, ≤ the template's 16 slots), `native_off` (the template's groups: `subweapon`, `weapon_y`, `whip`, `action_53`), `move` (`walk_speed`, `jump_velocity`, `gravity_scale` scales 0.25-3.0; `air_jumps_max` 0-3) and `voice_bank` (a sound id); these go in its data file entry too, and behaviour.txt gets `character <name> <seat> <template>` |
| `enemies` | ≤16 `{"id", "slot" (or `"auto"` with `"module"`: a module of the mod's own `enemy_kit`, whose slot it takes; an explicit slot beside a `module` must equal the kit's), "think": "instead" \| "beside", "base": "bat" \| "legion", "options", "fields", "preload_shots": [{"category", "id"}]}`. `base` is a template of the enemy catalogue `tools/enemyhost/catalogue.json` (kind `enemy`). `fields` (spec v0.30 B): ≤32 field lines `"<moment>[:before\|:after] <name> <op> [<value>]"`, names from the catalogue's base `enemy` fields or the `base` template's (`layer[1..30].shown`, `floor_probe[2]`), ops `set` / `or` / `clear` / `copy <name> [k]`; checked as the proxy checks them. `options` keeps `own_shots_only` (needs a base) and `bank`; its old `poison_touch`, `floor_walker`, `no_collision_dying`, `no_corpses`, `hide_layers` become field lines (spec v0.30 F, before the enemy's own; this release only). A HoD proxy with `hodfields 1` gets `field` lines; an older one gets the old option lines, and a mod with its own `fields` stays off |
| `shots` | `{"id", "slot", "think", "base": "legion_body"}`; with `enemies` ≤16 per mod, 48 in all, slots and ids unique |
| `store_from`, `families` | other mods' stores to take over (≤4 UUIDs); the builds it runs on |
| `collision_shapes`, `gimmick_tags`, `menu_icons` | engine kinds (10.4). A block with any of them may have 0 scripts, and then only `api`, `families` and the kinds |

The loader adds the option `behaviour-debug` (Debug mode) and writes the files for the start into
`HOD_FEATURE_DATA\behaviour\<mod id>\`. Two mods adding one skill row or one clone slot stop the start.

Store version guard (MOD_SAVE_DATA_DESIGN 3.4): only when the placed proxy carries `hodstores 2`, the loader writes
`mod_version <the mod's version>` into each behaviour mod's `behaviour.txt`; the engine then keeps a store written by a
newer version of the mod read-only. The Mod save data table shows each store's version and flags a newer one; Start's
summary names each enabled mod whose store (the test store with `debug_store`) is newer; Import's confirm says so too.
Clear is the way back for a deliberate downgrade.

**Fields, draw options and event answers at a glance** (the engine headers are the full rules: `bh_game_api.h`,
`bh_draw_api.h`, `bh_character_api.h`, `bh_events.h`; an unknown field or option raises):

| What | Names |
| --- | --- |
| `hod.get(p, f)` / `p.f`, a player | `hp`, `hp_max`, `mp`, `is_local`, `alive`, `index`, `x`, `y`, `facing`, `scale_x`, `scale_y`, `guard`, `held`, `int`, `atk`, `weapon_atk`, `character`, `body.frame`, `playtime`, `equip.0`..`equip.14` (hod.get only). `x`, `y` are the point the game computes from the body box (player +0x8EC/+0x8F0: the body's centre, where the glyph art is drawn), not the feet |
| an enemy | `x`, `y`, `vx`, `vy`, `facing`, `hp`, `hp_max`, `alive`, `target_x`, `target_y`, `death_ticks`, `on_floor`, `wall_left`, `wall_right` |
| a shot | `x`, `y`, `vx`, `vy`, `marker`, `owner`, `level`, `struck`, `ends` |
| a host character (the mod's own, 9.1) | the template's fields, plus `velocity.x`, `velocity.y`, `grounded`, `crouching`, `seat`, `move.walk_speed`, `move.jump_velocity`, `move.gravity_scale`, `move.air_jumps_max` |
| `hod.set(p, f, v)` | only a host character of this mod, on its owner's machine: the template's owner-write fields (in range), `velocity.x` / `velocity.y` (-3000..3000 px/s), the `move.*` scales. Not for ordinary players |
| `hod.draw(sprite, frame, x, y, {...})` | `relative` (`after_body` / `before_body`), `blend` (`alpha` / `add`), `scale_x`, `scale_y` (1/64..64), `angle` (radians), `opacity` (0..1), `flip`, `tint` (0xRRGGBB), `pivot_x`, `pivot_y`, `depth`, `list` (0-6), `palette` (0-255), `palette_of`. `hod.draw_quads{source, verts, blend, relative, depth, list, palette, palette_of}` |
| `attack` answer | `{add_elements = mask or names, scale = 0..1000}`; nothing else is read (`cancel` is ignored, and `scale = 0` still leaves 1 damage) |
| `cast` answer | `"native"`, `"handled"`, `"refuse"` |
| `hurt` answer | `{amount, cancel = true, strip_status, absorb, ...}` (spec §5.1) |

**Script calls for familiar-style mods (Familiars G1, G2, G9, G3, G5, G11; proxy ec06885 and ce0c377).** Spec: the
"Familiars G1, G2, G9" and "Familiars G3, G5, G11" sections at the end of `BEHAVIOUR_API_SPEC.md`; the engine headers'
own comments (`bh_draw_api.h`, `bh_game_api.h`, `bh_strike.h`) are the full rules. Worked example: the Lua Familiars
proof `tools/hodproxy/behaviour/proof/proof-familiars/main.lua`. All are generic (nothing names a familiar or a card):

| Call | Rule |
| --- | --- |
| `hod.body_sprite(p)` -> sprite or nil | A sprite value meaning "p's own body sprite as it is when drawn" (p's player number + 1000, the same for every mod). `hod.draw`, `hod.draw_quads`, `hod.frame_rect` and `hod.sprite_ready` take it like a `hod.sprite` value; the draw copies p's body sprite with its own resource, so frames a recipe appended to the body file (e.g. `opd-append`) draw with no sprite file. Frame 0-65535 (one past the file's count draws nothing). Ready while p's last update saw a body. Naming it in the source is enough for the owner-draw hook. nil for a stale p; a non-player raises. WASM `body_sprite(p) -> i32` (0 stale) |
| `p.body.frame`, `hod.get(p, "body.frame")` | The frame the game last drew p's body with (the `anim` event's number); nil right after an animation restart. `p.body` is a new `{frame = n}` table per read |
| `depth`, `list` on `hod.draw` / `hod.draw_quads` | `depth` -1e6..1e6: the draw's depth is the larger of it and the body's own (never below the player's layer base). `list` 0-6: the render list, used only where the body's own is lower (raised, never lowered). Left out: the body's own. 7-10 refused (the game's draw mirrors them); `layer`, `palette` still raise. WASM `draw_placed(...draw's arguments, f64 depth, i32 list)` and `draw_quads_placed(...)` (NaN / -1 = the body's own) |
| `p.character`, `hod.get(p, "character")` | The character id the game runs p as (the select screen's number; a host seat's own id). nil when it can't be read. Compare with a number from your settings or the `characters` data file, not a guess |
| `hod.on("tick", fn)` with `p == nil` | The global tick runs once per 1/60 s of frame time (1 a frame at 60 fps, 2 at 30, at most 4), from the first player update of a frame; the global `frame` once a frame. Neither runs with no player updating (menus). A mod clock that counts these is frame-rate independent |
| `hod.enemy_boxes{x, y, hw, hh [, enemy = e]}` -> array | Up to 64 `{enemy, x0, y0, x1, y1, kind, guard, part}`, nearest (x, y) first: the enemy hurt shapes the game registered in the last 100 ms whose bounds meet the area (with `enemy`: that enemy's, wherever they are). `kind` "rect" / "circle" / "quad" (bounds of the shape); `guard` true where a hit does no damage; `part` 1-255, stable per body part this session. Dead enemies are left out. No guard or immunity policy: the mod decides. hw, hh 0-4096; unknown fields raise. Cost 32 + 16 a box. WASM `enemy_boxes(f64 x, y, hw, hh, i32 enemy, f64* dst, i32 max) -> count` (8 f64 a box) |
| `hod.owned(p, item)` / `hod.owned(p, kind, index)` -> count or nil | Copies in this machine's save inventory (the byte >> 4). p must be this machine's player: nil for a remote player, an item that doesn't exist, or before the save is there. Use the `items` data file's `id`. WASM `owned(p, kind, index) -> i32` (kind -1: index is the item id; -1 nil) |
| `target = e`, `min_y = n` on `hod.strike` | The strike is not submitted at once: each prepare re-centres it on the target's nearest fresh box that meets (x, y) grown by hw, hh (the box's top clipped at `min_y`; a guarding box only when the enemy has no other) and submits it; none found or the target dead: it waits up to its `life`. `target` must be an enemy (raises otherwise), a stale one makes no strike (nil); `min_y` needs a target; not with `regions`. WASM `strike_target(...strike's arguments without regions, i32 enemy, f64 min_y)` |

**Statuses, skill objects, soul orbs, liveness (Familiars G6, G7, G7b, G8; proxy 58dcd25).** Spec: the "Familiars G6,
G7, G7b (A4), G8" section at the end of `BEHAVIOUR_API_SPEC.md`; the full rules in `bh_skill_api.h`. Generic, like the
calls above; the Lua Familiars proof uses all five (the Faerie's cure and Heal, the Ghost's soul steal):

| Call | Rule |
| --- | --- |
| `hod.has_status(p, status)` -> bool or nil | p has the status now: the player component's own query, any player. `status` `"poison"`, `"curse"`, `"stone"` or 0-2. nil outside a hook that runs game code here (treat as no). A bad status raises. WASM `has_status(p, status) -> i32` (1, 0, -1 no call now) |
| `hod.cure_status(p, status)` -> bool | Queued like `hod.heal`: at p's drain the status is asked again and, only if p still has it, cured by the Remedy item's own call. This machine's live player only (false for a remote one). WASM `cure_status(p, status) -> i32` (1 queued) |
| `hod.cast_skill{player = p, kind, index, level = 0, x = p.x, y = p.y, dir = p.facing}` -> handle or nil | The skill object the game's factory makes for p (e.g. Charlotte's Heal: `kind = "spell", index = 2`): no cast pose, no MP, no `cast` event, no claim sees it. `kind` a cast kind (1-11 or a name of `hod.cast_kinds`), index 0-0xFFFF, level 0-98 (0-based), dir 1 or -1; unknown fields raise. Only from p's own update on this machine; nil for a remote p, elsewhere, or when the factory makes nothing (an index the kind has no object for, `martial_art`, the skill's resources not loaded on this stage: keep a fallback, e.g. `hod.skill_power` + `hod.heal`). The handle is a shot's (`hod.exists`, the object events). WASM `cast_skill(p, cast kind, index, level, f64 x, f64 y, dir) -> i32` (0 none) |
| `hod.skill_power(p, kind, index, level)` (G7b) | Now takes every cast kind (was glyph only); a heal answers a negative number |
| `hod.soul_orb(from, to, x, y)` -> handle or nil | The game's soul-steal orb from enemy `from` to player `to`, starting at (x, y). A look, not a heal: heal with `hod.heal` when `hod.exists(orb)` turns false (it arrived), with a time limit (the compiled Ghost: 180 ticks). Only from `to`'s own update on this machine. WASM `soul_orb(enemy, p, f64 x, f64 y) -> i32` (0 none) |
| `hod.exists(h)` -> bool | h is live in the engine and, for a game object (player, enemy, actor, shot), the game still has it (an orb that arrived, a shot that ended: false). nil is false; a non-handle raises. A read, any time. Handles of objects `hod.cast_skill`, `hod.soul_orb` and `hod.spawn_shot` make stay valid (their spawn events see the same handle). WASM `exists(h) -> i32` |

`hod.cast_kinds` (cast kind -> the game's skill kind; `hod.cast_skill`, `hod.skill_power`, `hod.add_mastery`, the
`cast` event and claims): 1 `weapon` (10), 2 `subweapon` (1), 3 `soul` (0), 4 `dark_magic` (2), 5 `spell` (8), 6
`glyph` (3), 7 `spirit` (6), 8 `beast` (7), 9 `weapon_skill` (4), 10 `martial_art` (5: power only, no object), 11
`union` (9). The names `soul`, `dark_magic`, `spirit`, `beast`, `weapon_skill`, `martial_art`, `union` are new.
`hod.add_mastery` takes only `subweapon`, `glyph`, `spirit`, `beast` (another kind raises).

### 10.4 Engine kinds: `collision_shapes`, `gimmick_tags`, `menu_icons` (in `behaviour`; need a proxy with `hodkinds 1`)

Tables the markup fills and the HoD proxy applies natively (no script). Spec v0.28 "level and menu kinds"; plan
`COMPILED_MODS_TO_LUA_PLAN.md` §3, §8, §9 (the mod-maker guide); the loader's code: `tools/hodlib/kinds.py`.
Enhanced Level Editor Features (`collision-shapes`) is the worked example: its six blocks and the HIDE / AUTO / DOOR
mirror tags are `kinds.ELEF_SHAPES` / `ELEF_TAGS` (version 7 of the mod, built with `make_hodmods.py --kinds`).

| Key | Rule |
| --- | --- |
| `collision_shapes` | ≤64 `{"id", "name"?, "kind", "rects" \| "mask", "water"?, "default_code"?}`. `id` `^[a-z0-9][a-z0-9-]{0,39}$`, unique in the mod. `kind`: `solid`, `platform`, `hazard`, `hazard-platform` (`walls` comes with v1b). `rects`: 1-16 `[x0, y0, x1, y1]` in the 16×16 cell, ends exclusive; or `mask`: 16 strings of 16 `#`/`.`; never both. v1 bodies: every column empty, full, rows 0-7 or rows 8-15, and columns 0-7 alike and 8-15 alike; not empty, not the whole cell. `water` (bool) only with `solid` / `platform`; `hazard-platform` has no rows-8-15 column. `default_code` 0x11-0x1F only for levels made before shapes had ids (two enabled mods with one code stop the start). `slopes` is reserved (v3) |
| `gimmick_tags` | ≤32 `{"gimmick": "warpMirror", "tag": 4 printable ASCII, "draw"?: bool (true), "activation"?: "prompt" \| "touch", "prompt_text"?: group << 16 \| line}`. The tag is word 3 of the mirror's params (big-endian); `prompt_text` must be in the game's text table |
| `menu_icons` | ≤5 `{"slot": "enchanted", "characters": [2, 12-15] (1-5, not 1 Soma), "frame", "dim_frame"}` (frame numbers, or a frame named `"<values id>/<key>"`, e.g. `"card-icon/card_frame"`: the number a resource recipe of the mod computes (card-icon-art), worked out at each Start; the mod needs no card-icon feature for it) |

Shapes are identified as `<mod UUID>/<shape id>`. A level gives each shape a room uses a code 0x11-0x1F, then 0x10
(16 per room; no library or official DLC stage uses 0x10-0x1F), and carries the table `collision_shapes: [{room, code,
mod (UUID), shape}]` per stage (`.hodchapter` manifest, installed `mod.json`). At Start the loader merges every enabled
mod's kinds, resolves the installed chapters' tables (a chapter with no table that needs a mod with `default_code`s gets
those codes in every room), and writes `HOD_FEATURE_DATA\kinds\collision_shapes.txt`, `gimmick_tags.txt`,
`menu_icons.txt` (formats in `kinds.py`'s docstring; stale ones go). It names the hub rows `gimmick-tags` /
`menu-icons` in `HOD_FEATURES` when their table has rows. Refused: a proxy without `hodkinds 1` ("update the HoD
proxy"), one tag or one character's icon with other options from two mods (identical rows are fine), a chapter's shape
that no enabled mod defines, two chapters with one stage name. A manifest that still names the old features
`collision-shapes` / `hidden-warp` runs as Enhanced Level Editor Features' kinds on a kinds proxy, with a note (one
release). `needs_hodmods: ["hidden-warp"]` counts as `collision-shapes`. The proxy's `kinds:` log lines show as the
mod's notes.

### 10.5 Your own collision shapes: a mod-maker guide (Enhanced Level Editor Features is the example)

Plan `COMPILED_MODS_TO_LUA_PLAN.md` §9. Any mod can add cell shapes; no script and no native code.

**1. Define the shapes** under `behaviour.collision_shapes`, one entry per cell-sized shape. These are Enhanced Level
Editor Features' own six:

```json
"behaviour": {
  "api": 1,
  "collision_shapes": [
    {"id": "half-left",            "name": "Half block, left",            "kind": "solid", "rects": [[0, 0, 8, 16]],  "default_code": 17},
    {"id": "half-right",           "name": "Half block, right",           "kind": "solid", "rects": [[8, 0, 16, 16]], "default_code": 18},
    {"id": "quarter-top-left",     "name": "Quarter block, top left",     "kind": "solid", "rects": [[0, 0, 8, 8]],   "default_code": 19},
    {"id": "quarter-top-right",    "name": "Quarter block, top right",    "kind": "solid", "rects": [[8, 0, 16, 8]],  "default_code": 20},
    {"id": "quarter-bottom-left",  "name": "Quarter block, bottom left",  "kind": "solid", "rects": [[0, 8, 8, 16]],  "default_code": 21},
    {"id": "quarter-bottom-right", "name": "Quarter block, bottom right", "kind": "solid", "rects": [[8, 8, 16, 16]], "default_code": 22}
  ],
  "families": ["wrexxial"]
}
```

`rects` are `[x0, y0, x1, y1]` in the cell's pixels, (0, 0) top left, ends exclusive. `default_code` is only for
levels made before shapes had ids; a new mod leaves it out. `needs` names `behaviour`.

**2. Or draw the body** as `"mask"`: 16 strings of 16 characters, `#` body, `.` open. An L shape (solid except the
top-right quarter):

```json
{"id": "corner-l", "name": "Corner block", "kind": "solid", "mask": [
  "########........", "########........", "########........", "########........",
  "########........", "########........", "########........", "########........",
  "################", "################", "################", "################",
  "################", "################", "################", "################"]}
```

More: a one-way ledge in the bottom-left quarter `{"id": "ledge-low-left", "kind": "platform", "rects": [[0, 8, 8,
16]]}`; a pool edge `{"id": "pool-half", "kind": "solid", "water": true, "rects": [[0, 8, 16, 16]]}` (solid lower
half, water above); a spike strip `{"id": "spikes-top", "kind": "hazard-platform", "rects": [[0, 0, 16, 8]]}`.

**3. The loader's checks** (v1, 10.4): every body column empty, full, top half or bottom half, in 8-px column groups;
not `rects` and `mask` both; not empty and not the whole plain cell (the game's own codes are those); `water` only
with `solid` / `platform`; `hazard-platform` only with bodies that start at row 0; at most 64 shapes, ids unique in
the mod. A failure names the shape and the rule, and the Level Editor leaves that mod's shapes out.

**4. Use them.** Install the mod in the Mod Loader. The Level Editor's Collision list shows a "Shapes: <mod title>"
group, each shape drawn from its body (water in the open part, platform tops as a line, hazards hatched). Paint them
like any collision; painting one turns the level's Extended collision setting on. The editor gives each shape the code
it already has in that cell's room, or the room's next free code (its `default_code` first when free, then 0x11-0x1F,
then 0x10), so a room holds up to 16 different shapes; the 17th is refused with a message naming the room. Room
changes (Room brush, erasing rooms, Auto rooms, pasted rooms) and copy/paste or saved areas move a shape into the new
room's codes; a room that would go over 16 refuses the change (Auto rooms then changes nothing). The level's file
(format 9) and its `.hodchapter` (format 10) carry the table `collision_shapes: [{room, code, mod, shape}]`; a level
whose shapes are only the six above at their default codes carries none and stays format 8 / 8. The level needs your
mod: a tools' built-in mod by id in `needs_hodmods`, any other mod by UUID in `needs_mods`, and the Mod Loader won't
start the level without it. A shape whose mod isn't installed shows as a red cell with a cross; the level check names
it, and Install, Play and Export chapter are refused until the mod is installed or the cells are repainted.

**5. Test:** Play the level from the editor (Play switches your mod on for that run if it is off in the Mod Loader,
and says so). The proxy's log shows `kinds:
collision_shapes on (stage <name>: N shapes from <mods>)`; `hod.debug`'s cell view shows the shape under the player.

**Players without your mod** can't start the level from the Mod Loader. A game started without the proxy reads code
0x1N like the stock 0x0N (0x10 like 0x00).

## 11. How the loader checks, hashes and stacks a mod

1. **Reading** (`Patch`): the zip limits, `hodmod.json`, `parse_manifest` (every rule in sections 2-10), carried files
   against their `sha256`. Any failure is a `PatchError` and the mod is listed as broken with that message.
2. **Hash**: the mod's identity in records is its `id`; the whole zip's sha256 (`Patch.sha256`) tells versions apart.
   Adding a mod with an existing user mod's id replaces it; a built-in id is refused unless the mod is an update of
   that built-in (11.1). The resources folder is keyed
   by the hash of the `resources` block, so a changed block takes the files again.
3. **Check** (`check`, each time the list is looked at): the allowed capabilities (2.1), the game build (section 4),
   each overlay made from the player's own file (recipes run and their results hashed), the proxy parts it needs.
   Status:

   | Status | Means |
   | --- | --- |
   | compatible | every file came out as tested (`expect_sha256` in, `sha256` out); for groups/features the build is one named in `builds` |
   | potential | "may not work": an unknown build of a known family, or a file made from another version or on top of another mod's |
   | needs-files | the resource files aren't taken from the player's dump yet |
   | needs-clone-building | the player's PC can't build its native modules yet (Nathan, the Catacombs enemies) |
   | incompatible | the reason says why (a built-in-only capability, a missing proxy part, a missing DLC, ...) |

4. **Stacking**: mods that are on change files in the list's order, top first; each overlay starts from the file as
   the mods above left it. A carried whole file throws earlier changes away, so it must be above any mod that changes
   the same file ("put it above X"). Only one mod may add a given new file. `chest-items`, `card-icon-art`,
   `sotn-card-icon`, `text-add`, `enemy-drops`, `table-bits` and `font-glyphs` are designed to stack (with the limits in 7.2: `text-add` only across
   different groups, `enemy-drops` while drop slots are free).
5. **Turning on**: options chosen, the files written or served, groups written at their time (5); turning off puts
   everything back.

### 11.1 Shipping an update to a built-in mod (0.6.1)

A newer version of a mod that comes with the tools reaches players without a tools release: the player adds it with
**Add** (or drops it on the page) like any mod. The Mod Loader takes it as an **update** when all of these hold
(`hodlib/shippedmods.py`, against the tools' record `tools/modloader/mods/shipped.json`):

- the same mod `uuid` and the same `id` as the shipped version;
- a higher `version` than the one in use (the shipped one, or an update added before);
- nothing built-in-only the shipped version doesn't already do: no new `code-patch`/`stage-time`/`survival-arena`
  need or proxy feature, no new `player_module`, pin, built-in character UUID, character without a host, enemy kit
  (only a built-in that ships one may have one), non-`module-clone` enemy kit recipe, shot module outside the 9.x rules or package file made as native code
  (`nathan-module`, `cotm-enemy-modules`). No compiled mod code comes through an update, and the native-file rules
  (no `.dll`/`.exe`/`.o`/`.aot` carried or as an overlay target) hold as for every mod.

Keep every other UUID of the shipped manifest too (items, packages, characters): saves, item numbers, other mods'
`depends` and the player's settings for the mod (kept by `id`) stay valid. The update keeps the built-in's rules, its
place in the list and its on/off state. It is stored in the Mod Loader's own added-mods folder (`loader_data/hodmods`),
so a tools update never overwrites it; it is used while it is newer than the tools' own file, and a tools update that
ships the same or a newer version takes over again (the old update is then shown as not used). The mod's line reads
"built-in v7, update v8 added"; its right-click menu has **Remove the update**, which goes back to the shipped version.

Refused: the shipped `uuid` under another `id`, another `uuid` under a shipped `id`, an equal or lower `version`, and
any new built-in-only power (the message names it). A file copied over the shipped one in `tools/modloader/mods/` by
hand gets the same rules (a higher version is an update; anything else is listed as can't be on); Add is the supported
way. Tools developers: `tools/make_hodmods.py` writes the record with every built-in it builds; commit `shipped.json`
with the `.hodmod` (`modloader/test_builtin_update.py` checks they match).

Limit (0.6.1): the level editor and Enemy Maker still read a built-in's enemy kit, items and music from the shipped
file, so an update of `cotm-enemies` that changes its kit is seen only by the Mod Loader.

## 12. What a mod made outside the tools can and can't do

A mod a player (or an AI) makes and adds is a *user mod*. It **can**: change data in character modules
(`memory-patch`), change game files (`file-overlay` with carried files, `opd-append`, the table-edit recipes; new
files only through `table-row`/`def-clone` inside an official DLC package `dlc:NN/...`, or a package),
take files from the player's own dumps (`resources`, with the built-in converters' outputs only), bring
standalone packages, and seat a new player character on a built-in character host (9.1: its record, art and voice in a
package, its logic in behaviour scripts). It **can't**: change program code (`code-patch`), use any HoD proxy feature,
bring a player character's module or an `xex-clone`, have a character without a host, carry `dll/shot/` modules in a
package, or build native code. Those need to ship in the tools as a built-in mod, which is how the
CVHDmods ports run: Shield Rod, Familiars, the Glyphs, Nathan and the Catacombs enemies, by Dana
(Discord: danacrysalis), ported with permission (their manifests open with that credit, in `author` and the first
sentence of `summary`): their native parts are in the
HoD proxy and in modules the player's PC builds.

## 13. Examples

### 13.1 Minimal (a third-party mod: one chest item, made from the player's own file)

```json
{
 "format": "hodmod",
 "format_version": 1,
 "uuid": "5b0c7e9a-3f1d-4c62-9a8e-1d2f3b4c5d6e",
 "id": "mace-chest",
 "version": 1,
 "title": "A Mace in the first boss chest (Hard)",
 "summary": "Adds a Mace to the boss chest of stage 00_00 on Hard. Made from your own game file.",
 "author": "Example Author",
 "online": "same-set",
 "needs": ["file-overlay", "table-edit"],
 "overlays": [
  {
   "id": "chest",
   "target": "data/stage/stage00_00_set_hard.dat",
   "build": {"kind": "chest-items",
             "params": {"style": 4, "pools": [5, 6], "expect_chests": 1, "add": [[3, 65, 50]]}},
   "expect_sha256": "9b88fd7f68dd96edf226808b02cd7c389696ebee313e31df0d64ba0045578104",
   "sha256": "2d7a125729359e8fb46d7779eef6ca67063efe4017ffed71228201fb6ce8f69f"
  }
 ]
}
```

Zip it alone as `mace-chest.hodmod`. The hashes are Wrexxial v0.6.0's game data on the test machine; on that game the
loader lists it **compatible** (checked with `hodmod.check`).

### 13.2 Full (options, a memory write chosen by option, a carried file, three recipes; `resources` and `packages` are sections 8-9 and can't be combined with groups or overlays in one user mod)

```json
{
 "format": "hodmod",
 "format_version": 1,
 "uuid": "8e2f4a6c-1b3d-4e5f-a7b9-c0d1e2f3a4b5",
 "id": "example-full",
 "version": 3,
 "title": "Example: everything a user mod can do",
 "summary": "A memory write chosen by an option, a carried file, a sprite recipe and two table recipes.",
 "author": "Example Author",
 "online": "same-set",
 "warning": "An example: the bytes below are placeholders.",
 "needs": ["memory-patch", "file-overlay", "sprite-edit", "table-edit"],
 "options": [
  {"id": "power", "label": "Power", "default": "normal",
   "choices": [{"value": "normal", "label": "Normal"}, {"value": "high", "label": "High"}]}
 ],
 "builds": [{"name": "wrexxial-v0.6.0", "family": "wrexxial", "tested": false},
            {"name": "wrexxial-v0.6.0-no-title-update", "family": "wrexxial", "tested": false}],
 "groups": [
  {"id": "alucard-data", "when": "module:dllalucard.dll", "families": ["wrexxial"],
   "writes": [
    {"id": "power", "what": "a value in Alucard's data, chosen by the Power option",
     "target": {"kind": "guest-module", "module": "dllalucard.dll", "rva": "0x40000"},
     "value_kind": "u32be", "expect": 10, "write": {"power=normal": 10, "power=high": 20}},
    {"id": "anim", "what": "points a state at the sprite recipe's first new animation",
     "target": {"kind": "guest-module", "module": "dllalucard.dll", "rva": "0x40004"},
     "value_kind": "u32be", "expect": 7, "write": {"overlay": "sprite", "new_anim": 0}}
   ]}
 ],
 "overlays": [
  {"id": "note", "target": "data/opd/player/aru/c_aru_00.col", "file": "files/readme.txt",
   "expect_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
   "sha256": "33caaee82178130af8f68b7e12b6a977da969d5068115ac64e529e0d6eaa8619"},
  {"id": "sprite", "target": "data/opd/player/aru/p_aru_00.opd",
   "build": {"kind": "opd-append",
             "frames": [{"copy": 12, "boxes": [[-8, -40, 16, 40]]}],
             "anims": [{"like": 3, "keys": [["new:0", 4], [13, 6]]}]},
   "expect_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
   "sha256": "2222222222222222222222222222222222222222222222222222222222222222"},
  {"id": "drops", "target": "data/enemy/enemyparam.dat", "enabled_if": "power=high",
   "build": {"kind": "enemy-drops", "params": {"drops": [["Bat", 393217, 20]]}},
   "expect_sha256": "3333333333333333333333333333333333333333333333333333333333333333",
   "sha256": "4444444444444444444444444444444444444444444444444444444444444444"},
  {"id": "text", "target": "data/text/textres_en.txrc",
   "build": {"kind": "text-add", "params": {"lang": "en", "strings": [[0, 900, "My new line"]]}},
   "expect_sha256": "5555555555555555555555555555555555555555555555555555555555555555",
   "sha256": "6666666666666666666666666666666666666666666666666666666666666666"}
 ]
}
```

The zip also holds `files/readme.txt` containing the one line `hello from a carried file` (with its newline), which is
what its `sha256` is; it stands in for a real replacement of the game's file named in `target` (a carried file always
replaces an existing game file, and its `expect_sha256` must be that file's hash on your game). The other hashes, the rva, the bytes, the enemy name and the text index are placeholders: the
manifest parses, but on a real game the loader would say what does not hold (an rva's `expect` bytes, an
`enemyparam` row, the text group's next free index, each file's real `expect_sha256`). Replace them with what you
find on your own game (section 14 and `MARKUP_AND_BUILD.md` §14-§15).

## 14. Quirks and limitations

- **Hashes are per game copy.** `expect_sha256` is the sha256 of the player's file before the change; a player whose
  copy differs (another version, another mod above yours) gets "potential". Make each hash from a clean copy.
- **Paths are lower case.** Targets are stored lower case (Windows finds files in any case).
- **The stacking recipes are idempotent** (7.2); a carried whole file doesn't stack.
- **Text indexes must be the next free one** in their group, because the records that name them are fixed.
- **New tables go inside an official DLC package** you need (`dlc:NN/...`, `new: true`), above the official ranges,
  and need the proxy's redirects.
- **Package numbers above 63** would show another package's text, so `max_package` stops at 63.
- **The two builds' module addresses are fixed**: a `guest-module` rva is valid on every Wrexxial build; code writes
  are per build (`rva` by build name) or found by pattern.
- **Every resource recipe output must be claimed**; leaving one out is an error even if you don't need that file.
- **Settings of a glyph feature and its art recipe must agree** (the frame layout).
- **A group's `expect` is checked live**: if the game's bytes there differ (another mod, another build), the group is
  not written (`all_or_nothing` defaults to true).
- **Dojutsu is unsupported**: test on Wrexxial.
- **No mod works in a game started another way** (section 10): the game's files are never changed, and everything
  the proxy runs or serves needs a start from the Mod Loader or the level editor's Play.
- **No mod restricts online play.**
- **`item_slots` row offsets start at 4.** A row's `check` / `fill` / `set` offsets run 4 .. size + 3 (a WEPN row: 4 to
  153): the table-row layout's +0..+3 is the row before's last word ("+0x00-0x03 belongs to the row before"), and
  size .. size + 3 is this row's own last word (`ITEM_SLOTS_SPEC.md` §5).
- **Names in a mod are lower-case letters, digits and `-` only** (`^[a-z0-9][a-z0-9-]{0,39}$`, the mod id rule, no
  `_`): behaviour script ids and the names in `data`, `bins`, `items` and `characters` ("bad name 'ooe_glyphs'").
- **`rom-sprite` pack pages keep x flips only.** With `"pack": {"pages": [...]}` a source frame with a y-flipped part is
  refused: use `"pack": "rows"` for it. A frame with x-flipped parts also needs its page listed as `{"src": ...,
  "mirror": true}` (a second page file, `f_<name>_1.csr`, beside the unflipped one).
- **`host-module-func` finds leaf functions too** (since 2026-12-02). About a third of a module's functions have no
  stack frame and no `.pdata` entry; the loader ends them at the next mapped function or `.pdata` entry. Before, they
  were "not found in its library" (dllShanoa 83251310 and 832513A8).

## 15. Errors and what they mean

Messages come from `parse_manifest` unless noted. `<x>` stands for the item named.

| Message | Fix |
| --- | --- |
| `not a .hodmod (it is a zip holding hodmod.json)` / `no hodmod.json inside` | zip the manifest as `hodmod.json` at the zip's root |
| `patch holds a file outside files/: <name>` | move carried files under `files/` |
| `patch file too large` / `patch holds too much` | 64 MB zip, 128 MB unpacked, 64 entries at most |
| `hodmod.json is damaged (...)` | invalid JSON or not UTF-8 |
| `not a .hodmod manifest` | `format` must be `"hodmod"` and the manifest an object |
| `made for a newer Mod Loader (format N...)` / `not a supported .hodmod (format N)` | `format_version` must be 1 |
| `id: lower-case letters, digits and -` | `^[a-z0-9][a-z0-9-]{0,39}$` |
| `needs: the list of Mod Loader functions...` | `needs` is a non-empty list of capability names |
| `needs <x>, which this Mod Loader does not have: update the tools` | a misspelt or newer capability |
| `<x>: uses <cap> without naming it in needs` | add that capability to `needs` |
| `needs resources, but has no resources block` (or packages) | remove it from `needs`, or add the block |
| `<field>: text of at most N characters` | too long, or a control character (no newlines in any text field) |
| `<field>: not a number from A to B` | out of range, or not an int / `"0x.."` (a lower-case `0x` prefix) |
| `online is same-set, local-only or safe` | the three values |
| `option <id>: choices {value, label} and a default among them` | a choice value with odd characters, or `default` not among them |
| `group <id>: when is early or module:<...>` | a module name from 5 (any case), or `early` |
| `<w>: write and expect must be the same length` | equal byte counts (a recipe value counts 4) |
| `<w>: a code write changes 1 to 4 consecutive bytes` | host-rva/host-aob change one number only |
| `<w>: code writes go in early (when: early)` | host-* writes belong in an `early` group |
| `<w>: a dllX write belongs in a group with when: module:dllX` | the group's module must be the target's |
| `<w>: writes must stay in <module>'s data (not its code, not past its image)` | pick an rva outside the code range (5.2) |
| `groups: a list of 1 to 64 (none for a mod that only changes game files...)` | a mod with nothing else needs at least one group |
| `overlay <id>: either a file it carries or a build recipe, one of the two` | exactly one of `file`/`build` |
| `overlay <id>: its file must be in the patch under files/` | the `file` path must exist in the zip |
| `overlay <id>: its file does not match its sha256` (`Patch`) | recompute `sha256` of the carried bytes |
| `overlay <id>: expect_sha256 and sha256 are 64 hex digits` | 64 hex characters |
| `overlay <id>: ... a new file has no expect_sha256` | drop `expect_sha256` on `new: true` |
| `overlay <id>: an official DLC file is only made by a table-edit or resource recipe` | no carried files for `dlc:` targets |
| `overlay <id>: a new file goes inside an official DLC package (dlc:NN/...)...` | new files: `dlc:NN/` target and `from_sha256` |
| `<o> build: a <kind> recipe is {kind, params} and makes <target>` | the kind can't make that target (7.2 table) |
| `<o> build: frames and anims are lists of up to 32` | opd-append limits |
| `<o> build: a new frame is new:0 to new:N` | `new:k` beyond the recipe's frames |
| `<o>: <kind>'s output <x> is made for <path> only` | the overlay target must be the kind's path for that output |
| `<o>: <kind> reads ... which the resources block doesn't take` | add those files (from one source) to `resources` |
| `overlay <id>: <kind> reads the optional source <s>: its enabled_if names res.<s>=ready or res.<s>=absent` | add the condition |
| `packages are only for content that works on its own in the game...` | split: a packages mod can't also patch |
| `package <id> add <path>: res:<name> is not one of the mod's resources` | declare the file in `resources` |
| `features: {id: one of ...}` / `feature <id>: name it in needs` | built-in only; a user mod is incompatible anyway |
| status **incompatible**: "changes the game's program code" / a feature (`hodmods`) | user mods can't use code-patch or features (12) |
| `changes <tag>, as <mod> does` / `needs the patch <id> on too` / `can't be on together with <id>` (Install, Start) | `touches`, `requires`, `conflicts` (2) |
| `needs the mod <name> on too` / `needs version N or later of <mod> (version M is here)` / `can't be on together with <mod>` (Install, Start) | `depends`, `conflicts_with` (2.3) |
| `uuid is not a UUID (...)` / `item <x> uuid is not a UUID` / `depends[N] uuid is not a UUID` | a canonical UUID, `identity.py --mint` (2.3) |
| `item <x>: no uuid (a mod with a uuid gives each of its items and packages one...)` / `package <x>: no uuid` | add a `uuid` to that entry (2.3) |
| `the mod: <a> and <b> have one uuid` | the mod, its items and packages each need their own UUID |
| `mod "<id>" has no uuid: it was made for an older version...` | add the UUIDs `identity.py --migrate` prints (2.3) |
| `<where>: a mod with a uuid names items by uuid ({"item": "<item uuid>"}), not by id` | replace item ids with UUIDs (2.3) |
| `<where>: a reference to another mod's item names its kind (...)` | add `kind` (and `tested` in a recipe) |
| `depends[N]: the mod's own uuid` / `... is named twice` / `depends and conflicts_with both name <x>` | fix the list (2.3) |
| `<mod> can't be added: its id <id> is the id of <other mod>, a different mod ...` (Add) | another mod uses that id: give the new one another `id` (2.3) |
| `<mod> is another version of <mod>, which is added under the id <id> ...` (Add) | one UUID, two ids: remove the added one first, or keep the id |
| `it is another version of <mod> (one uuid, another id ...)` (listed as broken) | two mod files with one UUID: remove one |
| status **incompatible**: the HoD proxy lacks redirects/the hub (`hodmods`) | update the tools (the proxy ships with them from 0.5.0) |
| status **potential** (`check`) | your hashes don't match the player's files: expected for other game versions |
| `put it above <mod> in the list` (`check`) | a carried whole file must be applied before mods that edit the same file |
