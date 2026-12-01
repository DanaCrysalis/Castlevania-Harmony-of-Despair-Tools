# Stable identity: a UUID for everything a creator makes (design)

Status: design v1.1 (2026-11-29), no code; one Sonnet review (4 MAJOR taken in: the remap's interrupted case,
per-author migration UUIDs for hand-made mods, share-pack migration, the plan's file order and list validation). Asked by the user: "Can we make a key feature of keeping track of mods,
items, spells, custom enemies, etc through UUIDs?", then (via the coordinator, same day): **code references
everything by UUID, never by name; a name is display text only, so renaming an item, enemy, mod or spell breaks
nothing.** Plan entry: `docs/start_here/MAIN_COORDINATOR_START_HERE.md` §4. Decisions for the user are in §12 (D1-D4
settled 2026-11-29 as recommended; D5, legacy name ids for one release only, added by the user); everything else is settled here.

Read with: `ITEM_SLOTS_SPEC.md` (item registry), `behaviour_api/MOD_SAVE_DATA_DESIGN.md` (mod stores),
`HODMOD_REFERENCE_FOR_AI.md` (mod ids), `start_here/MODLOADER_DLC_START_HERE.md` §8.1 (lists, rooms),
`DLC_99_AND_HODPATCH.md` P6/C4 (save arrays). This doc does not change those files; §11 lists what each would need.

## 0. Summary

- **Three layers.** A **UUID** says *what a thing is*, forever and on every PC: it is the only key code uses. A
  **name** (title, mod id, item id, enemy name) is display text and may change at any time. A **game number** (item
  index, chapter number, package number, enemy record, character id) and a **game-file name** (`DLL_xxxxx`, sprite
  codes, package folders) say *where it sits in this install*. The tools keep a map from UUID to number per install.
  The game never sees a UUID; nothing in the game or the proxy has to change for it.
- **Who mints:** the tool that creates the thing, once, at creation, and writes it into the thing's file. Editing or
  a new version keeps the UUID; a copy ("Save as copy", "Duplicate", "Fork") gets a new one and records
  `forked_from`.
- **Format:** random UUIDv4, written in the file. Name-based UUIDv5 is used **only once, to migrate** a file made
  before UUIDs (so every player migrating the same shipped file gets the same UUID); the result is then written into
  the file and from then on it is an ordinary stored UUID, independent of any name.
- **Every key is a UUID:** registries, references, save snapshots, mod save folders, mod lists. A rename changes a
  display string and nothing else.
- **Numbers stay put on one PC** (append-only registries, as item slots already are). When a number must move
  (another PC, a reinstall, an official DLC installed later), the Mod Loader rewrites the game save's number-keyed
  bytes (inventory, equipped ids, kill counts, chapter arrays) from the per-profile snapshot of the numbers the save
  was played with, after a backup, with the game closed (§6).
- **Item slots' name keys** (`"<mod id>/<item id>"` in `item_slots.json`, `itemslots.SEED` and `{"item": ...}`
  references) migrate to item UUIDs (§9.1, piece C1).

## 1. What gets a UUID

| Thing | Stored in | Minted by | Migration of old files (§9) |
|---|---|---|---|
| Game mod (`.hodmod`, incl. behaviour mods, ports, built-ins) | manifest top-level `uuid` | `make_hodmods.py` (built-ins, ports); a mod-making tool or the author for a hand-made mod | v5(NS_HOD, `hodmod/<id>/<author>`) |
| Item of any kind (weapon, armor, subweapon, soul, darkmagic, spell, glyph, spirit, beast, consumable, special; Nathan's DSS cards are souls) | its `item_slots` entry's `uuid` | the same as its mod | v5(mod uuid, `item/<kind>/<item id>`) |
| Martial art, weapon skill, familiar, card (when they become registry kinds, ITEM_SLOTS §10) | the entry for that kind | the same | v5(mod uuid, `<kind>/<id>`) |
| New character | the mod's character entry (ITEM_SLOTS §10c) | the same | v5(mod uuid, `character/<name>`) |
| Mod enemy (an enemy a game mod offers to levels, `mod:<mod id>/<enemy>`) | the mod's enemy entry | the same | v5(mod uuid, `enemy/<name>`) |
| Content package a mod carries (`packages[]`) | the package entry | the same | v5(mod uuid, `package/<id>`) |
| Level / chapter (editor project, `.hodchapter`, share pack) | project top-level `uuid`; `.hodchapter` manifest; share pack's project | the Level Editor at New / Import | §9.2 |
| Custom enemy in a level (variant, clone, base-game copy, from scratch) | `custom_enemies[].uuid` | the editor when the enemy is added | v5(level uuid, `enemy/<local id>`) |
| Library enemy (`.hodenemy`) | its JSON `uuid` | the Enemy Maker at New | §9.3 |
| Music pack (`.hodmusic`) | `manifest.json` `uuid` | Music Packs at New | v5(NS_HOD, `hodmusic/<id>`) (the id is already a random 12 hex) |
| Mod list (`.hodlist`) | `hodlist.json` `uuid`, plus each entry's thing's uuid | the Mod Loader when it writes a list | none needed |
| Official content (base game, official DLC packages, their items, enemies, chapters, characters 1-11) | nothing | never minted | — |

**Official content** is the exception the rule allows: its game number never moves, so the number is its identity.
A reference to an official thing names `{"official": kind, "number": n}`; where one key shape is handy (the catalog, a
log) the tools use v5(NS_HOD, `official/<kind>/<number>`), computed, never written.

Not given a UUID: options, recipes, overlays, frames, rooms, tiles, sounds inside a pack. They are parts of their
owner, addressed only from inside it. A part that starts being referenced from outside gets a UUID like items.

## 2. Format, minting and copies

- **Text form:** lower-case canonical `xxxxxxxx-xxxx-4xxx-xxxx-xxxxxxxxxxxx` (36 chars) in every JSON file. Upper
  case and braces are accepted on read; the canonical form is written back. Compact form (32 hex, no hyphens) only
  where length matters: folder names, log lines.
- **New ones: UUIDv4** from the OS's random source (`uuid.uuid4()`). Not v7: Python 3.12 has no generator for it and
  it would stamp the creation time into every id (files keep `created` separately where they want it). Not v1 (it
  carries the PC's MAC address).
- **Migration ones: UUIDv5** (SHA-1 name-based) under the project namespace
  **`NS_HOD = e3aba805-1edb-410a-894d-fca76d81b2ad`** (fixed now; never change it). Names are `/` paths like
  `hodmod/glyphs/<author>`, hashed as UTF-8 (every part but the last is non-empty and has no `/`; the last may hold
  anything; only a mod's author is normalised, §9.1; every other part is used exactly as written); a child's name is hashed under its parent's UUID (v5(mod uuid, `item/glyph/refectio`)). A
  migration UUID is computed once, when a file without UUIDs is first read, and is then **written into the file**
  (for a file the tools own: projects, library enemies, music packs) or **frozen in the catalog** (for a file the
  tools don't rewrite: an installed third-party `.hodmod`, an installed `.hodchapter`), keyed by the file's sha256.
  After that nothing recomputes it from a name, so a later rename keeps it.
- **New version vs copy:** saving, re-exporting, raising `version`, rebuilding, renaming: same UUID. "Save as copy",
  "Duplicate", "Fork", making a new mod from an example: new UUID, and the file records
  `"forked_from": {"uuid": ..., "name": ...}` (shown in details; never used to match).
- **A copy made outside the tools** (an Explorer copy of a project or `.hodenemy`): two files with one UUID. The tool
  that lists them notices and asks once on the second file's open (§12 D3). Installed things with one UUID are
  versions of one thing: only one can be installed (§4).
- **Validation:** a UUID that doesn't parse is "damaged file" for files the tools made, and "its uuid is not a UUID"
  for a hand-made `.hodmod` (HODMOD reference §15). Two entries with one UUID inside one file: refused.

## 3. Where it is stored, per file type

**Legacy name ids end after one release (user, 2026-11-29):** "It needs to change to UUIDs, all mods do. Have
legacy support for only the next release." Every mod's identity is its UUID. The old name forms below (a mod's id in
`requires` / `conflicts` / `needed_game_mods` / a level's `needs_hodmods`, `base: "mod:<id>/<enemy>"`, `{"item":
"<name>"}`, files without `uuid`) are read **only in the next release after 0.5.5-SUPERALPHA**, as migration input,
and are dropped in the release after it (`identity.LEGACY_NAMES` switches it off in one place). A mod's `id` stays as a
game-file name (its `.hodmod` file, resources folder, `touches` tags), never as a reference.

- **`.hodmod`:** top-level `uuid`. Each `item_slots` entry, character, mod enemy and package entry: `uuid`. A mod made
  for this version must have them all (the reference says how to make one; a mod-making tool writes them). Mod
  dependencies: `"depends": [{"uuid", "name", "min_version"}]` and `"conflicts_with": [{"uuid", "name"}]` (§5).
  `requires` / `conflicts` (ids) stay only for older loaders, which ignore the new keys; a newer loader reads only
  the new keys when present.
- **Level project (`projects/*.json`):** top-level `uuid`, `forked_from`; `custom_enemies[].uuid`;
  `custom_enemies[].library = {"uuid", "name"}` for a library link; a mod enemy `{"mod": {"uuid", "name"},
  "enemy": {"uuid", "name"}}` in place of `base: "mod:<mod id>/<enemy>"` (the old form is kept next to it for older
  editors, never read by a newer one when the new keys exist); the item map of ITEM_SLOTS §10b keyed by item UUID
  (`item_slots: {"<item uuid>": {"kind", "index", "name"}}`).
- **`.hodchapter`:** manifest `uuid` (= the level's) and `needs_mods: [{"uuid", "name"}]` (mods; + `"features": [ids]`
  when only some features of that mod are needed, + `"whole": true` when the mod itself is needed too; built as C5:
  named `needs_mods`, since `read_manifest` already gives `needs` for music cues; `min_version` not written yet) plus the
  item map. The installed package folder's `mod.json` keeps the same.
- **Share pack (`.hodlevel.zip`):** the project inside carries everything; the pack manifest repeats the level uuid.
- **`.hodenemy`:** top-level `uuid`, `forked_from`; its export pack carries it.
- **`.hodmusic`:** `manifest.json` `uuid` beside the existing `id`.
- **`.hodlist`:** `uuid` for the list, `uuid` on each chapter and game mod entry (not in the set code: §7).
- **Mod Loader data:** `loader_data/identity.json` (catalog + non-item numbers, §4), `loader_data/item_slots.json` v2
  (items, keyed by UUID). Next to the game save, under the content root (user, 2026-11-30; MOD_SAVE_DATA §1.2,
  §6.1), so they follow the save across HoD Tools installs: `<content root>/hodmods/_profiles/<xuid>/numbers.json`
  (per-save snapshot, §6) and `<content root>/hodmods/<uuid32>-SAVES/` (mod stores, §8). Neither is in `loader_data`
  any more (C2's first build kept `numbers.json` there; moved 2026-11-30, §6).

## 4. The registry: UUID -> game number, per install

One module (`tools/hodlib/identity.py`) owns the shared rules; each number kind keeps its own allocator (item slots
has one; chapters and packages are numbered by the Mod Loader's install; enemy records by package and slot).

- **Catalog** (`identity.json` `"known"`): every UUID this install has seen: `{uuid: {"kind", "name" (latest
  display name), "owner" (parent uuid: an item's mod, a custom enemy's level), "migrated": bool, "first_seen",
  "last_version", "legacy_id" (the old name id other files may still name it by, §3 D5: read only by
  `resolve_legacy`)}}`, plus `"frozen": {"<file sha256>": {"<entry path>": uuid}}` for migration UUIDs of files the tools
  don't rewrite. Entries are never dropped (a save or a level may still name them), so every message can name a
  thing that is gone. "Which mod owns this item" is `owner`, never a prefix of a key string.
- **Numbers** (`identity.json` `"numbers"`, plus `item_slots.json` for items): `{kind: {uuid: number}}` for
  `chapter` (1-32, the save's arrays: never two chapters one number), `package` (content package number),
  `enemy_record` (`56 + (package-1)*10 + slot`: the kill-count index; packages <= 20), `character` (12-15: this
  start's seats; 16 is the base game's Axe Armor; CHARACTER_SLOTS_DESIGN §2-3, `hodlib/charseats.py`), and the item
  kinds (in `item_slots.json`).
- **Game-file names** derived from a number or made at random (`DLL_xxxxx` module names, sprite codes, `VX_ENEMY_*`
  banks) are install artifacts like numbers: each is recorded against its UUID, never used as a reference.
- **Stability** (the item-slots rules, for every kind): a registered UUID keeps its number unless that number is now
  taken by something that can't move (official content installed later, a legacy pin); a new UUID takes its
  tested/built number when free, else the lowest free; entries are kept for things that are off or removed; only a
  full kind reuses the numbers of things no longer installed, lowest first, and the remap (§6) then clears the save
  bytes of a reused number so the newcomer doesn't inherit old copies. **Except `character`:** its seats are worked
  out at each start from the set of characters that are on (pins, then UUID order), nothing is kept for one that is
  off (but a pin), and the save move carries the rows (CHARACTER_SLOTS_DESIGN §3, §5; decision CS-1).
- **Legacy pins:** numbers fixed by hand today (Nathan's souls 90-110, whip 0x91-0x92, Tackle 11, character 12;
  Shield Rod 0xA0; the glyphs seed 8/9) are pinned entries for their items' UUIDs, so they are tracked like the rest
  while they still can't move.
- **Same UUID, new name:** the same thing renamed. It replaces the installed version and keeps its numbers, saves and
  references. **Same name, another UUID:** two different things. Two installed mods with one `id` are refused
  (§12 D1) because the game-file side still uses the id in a few places (the `.hodmod` file name, resources folder,
  `touches` tags); everything keyed by data uses the UUID.
- **Writes:** at a start (`before_start`) and at install/remove, atomic replace, as `item_slots.json` today. Scans
  compute without writing. Several tools may write it (the Mod Loader, the editor): `Catalog.save` takes an OS lock
  (`identity.json.lock`, released when the holder exits or dies), reads the file again and merges (entries it doesn't
  have are kept; UUIDs frozen on disk first win; a section such as `numbers` it didn't change since it loaded is taken
  from disk), so no tool's writes are lost. A section two tools both change (`numbers`) is changed with
  `Catalog.update(path, fn)`: load, change and save under one lock.

## 5. References between things

Every reference is `{"uuid": ..., "name": ...}` (plus kind-specific fields). Code matches on `uuid` only. `name` is
what the referring file's author saw, used only in messages when the target is missing ("needs the mod Shield
Rod"); then the catalog's latest name; then the short UUID (first 8 hex).

| From -> to | Today (by name) | Now (by UUID) |
|---|---|---|
| Mod -> own item (recipe params, feature settings, behaviour rows) | `{"item": "<item id>"}` | `{"item": "<item uuid>"}` (+ `as`) |
| Mod -> another mod's item | `{"item": "<mod id>/<item id>", "kind", "tested"}` | `{"item": "<item uuid>", "name", "kind", "tested"}`: the catalog says which mod owns it |
| Mod -> mod | `requires`, `conflicts` (ids) | `depends`, `conflicts_with` (`{uuid, name, min_version}`) |
| Level -> custom enemy (own copy) | `custom_enemies[].id` | `custom_enemies[].uuid` (its kill-count number from the registry; the local `id` stays as the game-file-name seed) |
| Level -> library enemy | the 5-char id | `library: {"uuid", "name"}` |
| Level -> mod enemy | `base: "mod:<mod id>/<enemy>"` | `mod: {uuid, name}`, `enemy: {uuid, name}` |
| Level -> mod item | numbers + ITEM_SLOTS §10b map by key | the map keyed by item UUID; the editor rewrites the words when a number moved |
| Chapter -> mods it needs | `needed_game_mods` ids | `needs: [{uuid, name, min_version}]` |
| Behaviour script -> item | `hod.data("items")` `{"<local name>": {...}}` | each entry gains `"uuid"`; the block maps local names to item UUIDs (local names are the script's own variable names, not identities) |
| Mod store -> mod | folder `<id>-SAVES` | folder `<uuid32>-SAVES` (§8) |
| Mod list -> chapter / mod | sha256 + numbers / id | plus `uuid` |

- **Authoring:** the tools write UUID references. For a hand-made mod, the reference doc tells the author to copy the
  UUID from the target's details pane (§12 D4) or from the target mod's manifest. An `{"item": "<name>"}` reference
  is read only in a file being migrated (§9), never in a file that has UUIDs.

## 6. When numbers move: remapping the game save

The save (`savedata.dat`, 0x3B00 bytes; `DLC_99_AND_HODPATCH.md` C4) is keyed by number in these places:

| Field | Keyed by | Where |
|---|---|---|
| Inventory | item id (`base + index`) | one byte per id at +0x3E8 (copies in the high nibble) |
| Equipped slots | item id (u32) | 15 u32 per character at +0x28 + (id-1)*60 (`SAVE_NUMBER_KEYED_FIELDS.md`) |
| Mastery | item index within its kind (subweapon, glyph, spirit, beast; < 50) | 50 u32 per character at +0x2638 + (id-1)*200; only the rows of characters who can use the item (`SAVE_NUMBER_KEYED_FIELDS.md` §3.1) |
| Kill counts | enemy record index | u32[256] at +14080 |
| High score, best time, BGM keys/flags, clear flags | chapter number | +13020, +13276, +13532, +13916, +14012 |
| Last chapter | chapter number | u8 +14076 |
| Character-keyed data | character id | selected id u8 +0x32C8; nine per-character rows, 290 bytes each (`SAVE_NUMBER_KEYED_FIELDS.md` §3.2) |
| Nathan's own save, DSS card copies | his fixed numbers | being researched by the Nathan own-save session (MOD_SAVE_DATA R8) |

- **Where the snapshot lives (2026-11-30, MOD_SAVE_DATA §6.1):** `<content root>/hodmods/_profiles/<xuid>/numbers.json`,
  next to the save. The registry is per HoD Tools install, but the snapshot records the numbering **the save file**
  is in, so it must sit with the save: kept per install, install B would trust its own old snapshot after install A
  remapped the shared save, and mis-remap it. The content root already tells one save from another, so no save key
  is needed there. The start's remap holds `store.lock` (MOD_SAVE_DATA §1.6, `modstores.StoreLock`): it refuses while
  the lock is held or any `harmonyrecomp.exe` runs (`game_running` only sees this install's exe), and it releases the
  lock before the launch. The remap's game-save backup stays in `loader_data/save_backups`. **Built** (2026-11-30,
  after S6): `saveremap.snapshot_path` gives `<content root>/hodmods/_profiles/<XUID>/numbers.json` for a save in the
  game's layout (`<root>/<xuid>/58410A7A/00000001/<folder>/savedata.dat`; another shape keeps the old per-install
  place); `migrate_snapshot` moves C2's first `loader_data/hodmods/_profiles/<xuid>/<save key>/numbers.json` there
  once (renamed `.moved`; `.unused` when another install's copy got there first: the one next to the save wins). The
  Mod Loader's start remap and the Saves dialog's Export/Import hold `modstores.StoreLock` (refused while it is held
  or any game runs); the lock is released before the launch. Known limit of the one-time move: when two installs each kept a copy, the
  first to start after the update wins, even if the other played last (the save is then remapped once from an older
  numbering; rare, and only at that first start).
- **Snapshot:** `numbers.json` per profile with a save:
  `{"numbers": {kind: {uuid: number}}, "save_sha256"}` = **the numbering the save file is in now**. The invariant is
  kept by the start itself, not by the game: numbers change only at a start, and the start remaps the save into the
  new numbering **before** the game launches (the game is closed then). So whether the game later runs, saves,
  crashes or is never launched, the save stays in the snapshot's numbering (the game writes ids it read from that
  same numbering). No proxy hook at the game's commit is needed (this replaces MOD_SAVE_DATA §6.1's proxy snapshot,
  §11).
- **The remap, at each start** before launch: per profile, the old numbering B is the snapshot's, the new one N this
  start's. If they differ for some UUIDs: (1) write `numbers.json` with `"pending": {"to": N, "save_sha256_before"}`
  beside B; (2) build one permutation per field (old -> new), apply all moves from a copy at once (swaps and chains
  work), clear the bytes of numbers N hands to a UUID that had none, keep the old file as
  `loader_data/save_backups/<xuid>-<date>-remap.dat`, write the save with temp + replace; (3) write `numbers.json` =
  N with the new save's sha256 (no `pending`). Things that are off keep their bytes at their old numbers (those
  numbers aren't reused, §4).
- **An interrupted remap** (crash, power loss): at the next start a `pending` entry is resolved first by the save's
  sha256: equal to `save_sha256_before` -> the save was not replaced, B is still its numbering; anything else -> the
  replace happened, N is. Then the normal remap runs. A start cancelled before step 1 changes nothing.
- **No snapshot** (the first start with this feature, a save from elsewhere without one): nothing is remapped; the
  snapshot starts from this start's numbers (the registry kept the old numbers on this PC, so they match) and the
  Mod Loader says once "no number record for this save: items of mods were not checked". A save imported with the
  Mod Loader's "Import a save" takes the other PC's `numbers.json` along and is remapped from it.
- **Notes:** the Mod Loader says what moved ("Refectio moved from glyph 8 to 12; your save was updated, backup
  kept"), §12 D2.
- Mod stores keyed by UUID need nothing. Level projects: the editor rewrites item words on open (ITEM_SLOTS §10b).

## 7. Online

- **Mod lists:** `.hodlist` entries gain `uuid` (and the list its own). The set code stays as it is (files and
  numbers must match to play the same setup). Older loaders drop the key (`validate` keeps known keys) and work.
- **Matching an imported list** (`check_list`): by UUID first. The same UUID with another sha256 is the same thing in
  another version (row kind "version", which exists), or under another name; the same UUID at other
  package/chapter numbers is a move the import plans instead of a second copy. An entry without a UUID (an older
  list): by sha256, then by id, as now. No match: "missing", as now.
- **As built (C3, 2026-11-30; decided while the user was away):**
  - the list's own `uuid` is a new v4 at every export: a list is one snapshot of a setup, not a thing that has
    versions; nothing matches on it yet (it names the list in notes and later tools);
  - an entry's chapter uuid is the installed `mod.json` uuid; an install from before uuids gets v5 of its pack
    hash only when the pack is the very file (a repack's hash is not the one install() used), else none;
  - a game mod entry with a uuid is matched by uuid only: the same id with another uuid is another mod ("missing",
    the row says so), since D1 already treats it so at Add; without a uuid, by id as before;
  - a chapter with the same uuid in another of the player's files is "other-version" (room row "version") and
    is planned at the listed numbers: the loader can't tell a newer version from the maker's repack of their
    install, and the set code after Install says whether it matches. The list's own file ("in-file") still wins.
- **Room rows:** unchanged (`[[title, kind]]`, names only, never why; under 2400 bytes). UUIDs make the rows right;
  they don't travel in member data. No online restriction is added.
- **Numbers between PCs:** two players may still have the same item at different numbers (accepted in ITEM_SLOTS §6;
  HoD's netcode doesn't need the same mods). A later proxy piece could exchange `uuid -> number` tables over
  `hod.net` to translate items handed between players (§10).

## 8. Mod save data keyed by UUID

- The store folder is `<content root>/hodmods/<uuid32>-SAVES/<xuid>/store.json`: next to the game save under the
  content root (user, 2026-11-30), named by the mod's UUID instead of its id, with `owner.json` `{"uuid", "name",
  "id"}` for display. A rename of the mod's id or title changes nothing; `store_from` is then only for taking over
  another mod's data, and its entries are UUIDs.
- Migration: none. The store was built keyed by UUID from the start (2026-11-30, `tools/hodlib/modstores.py`;
  MOD_SAVE_DATA §9 item 11), so no `<id>-SAVES` folder is ever made and C4 has no rename to do.
- The per-profile `numbers.json` (§6) sits under `_profiles` and goes along with Export/Import of a profile's stores.
- The "Mod save data…" table shows the mod's latest name from the catalog (a removed mod: its last name).

## 9. Backward compatibility and migration

**Name-based migration is legacy support for the next release only** (user, 2026-11-29, §3 D5): a `.hodmod` or
`.hodmusic` without `uuid`, its entries without one, and name references (mod ids, `mod:<id>/<enemy>`, `{"item":
name}`, `"<mod id>/<item id>"` keys) are migrated in that release; the release after it refuses them ("made for an
older version: it has no uuid"; `identity.LEGACY_NAMES`). What isn't keyed by a name stays: a project or `.hodenemy`
without a uuid still gets a random one, and packs still get theirs from a content hash (`hodchapter`, `hodlevel`,
`hodenemy`). UUIDs already computed (written into files or frozen in the catalog) stay valid for ever.

### 9.1 Mods and item slots

- A `.hodmod` with no `uuid` gets v5(NS_HOD, `hodmod/<id>/<author>`) (`author`
  exactly as `identity.normalise_author`: Unicode NFC, split on any white space and joined with one space (so trimmed),
  then lower case; empty when absent; e.g. `"  Café  Team "` -> `café team`), frozen in the catalog by the file's
  sha256. The author is in the name so that two unrelated hand-made mods that picked one id get two UUIDs (and D1 refuses the second) while versions of one author's mod
  agree. Its items,
  characters, enemies and packages get v5(mod uuid, `<kind path>/<name>`), frozen the same way. Every player gets
  the same UUIDs for the same file. A new version of that mod written with UUIDs must keep those values (the
  reference doc gives a one-line command to print them: `identity.py --migrate <file>`).
- **Built-in mods and Dana's ported mods** (glyphs, Shield Rod, Nathan, familiars, collision shapes, triple jump,
  …): `make_hodmods.py` writes their migration UUIDs into their manifests and items from the next build, then
  they are ordinary stored UUIDs. Their legacy fixed numbers become pins (§4).
- **Item slots** (f7740f4) moves from name keys to UUID keys:
  - registry `item_slots.json` v1 `{kind: {"<mod id>/<item id>": index}}` -> v2 `{"version": 2, kind: {"<item
    uuid>": index}}`; each v1 key migrates to v5(<the mod's migration uuid>, `item/<kind>/<item id>`), or to the
    installed mod's stored item UUID when that mod already has one (the same value for built-ins, by construction);
  - `itemslots.SEED` becomes `{glyph: {<refectio uuid>: 8, <arma custos uuid>: 9}}` with those values written out;
  - references `{"item": "<id>"}` / `{"item": "<mod id>/<id>"}` are read only from migrated mods and turned into
    UUIDs at load; the code that splits keys on `/` (owner = prefix) uses the catalog's `owner` instead;
  - the behaviour `items` data file gains `uuid` per entry.
- Older loaders reading a new mod: `depends` and the entry `uuid`s are ignored; a mod meant for them also keeps
  `requires` ids.

### 9.2 Levels and chapters

- A project with no `uuid` gets a random one on first open and saves it (a project is one creator's file). A project
  imported from a share pack or a `.hodchapter` takes the package's UUID, so two players who import the same pack
  agree; a package without one: v5(NS_HOD, `hodchapter/<pack_sha256>`) for a `.hodchapter`, v5(NS_HOD,
  `hodlevel/<sha256 of the project file inside>`) for a share pack.
- An installed `.hodchapter` with no UUID: v5(NS_HOD, `hodchapter/<pack_sha256>`) at install (the pack hash is the
  same on every PC: `modlist.py`), kept in the installed `mod.json`.
- `custom_enemies[]` entries without one: v5(level uuid, `enemy/<local id>`), saved into the project.
- `base: "mod:<mod id>/<enemy>"`: resolved once to the mod's and the enemy's UUIDs and saved as the new keys.

### 9.3 Library enemies and music packs

- `.hodenemy` without one: a random UUID written at first sight, unless it came in an export pack: then
  v5(NS_HOD, `hodenemy/<sha256 of the pack's enemy file>`) so two importers of one pack agree. (The 5-char ids are
  random per PC and could repeat between creators, so an id alone is not used.)
- `.hodmusic` without one: v5(NS_HOD, `hodmusic/<id>`), written into the installed copy's manifest.

### 9.4 Official content

Nothing changes: official numbers are fixed identities, always "taken" in every registry, never remapped.

## 10. Not in this design

- Translating item numbers between PCs online (a proxy `hod.net` table exchange, §7).
- A central server or directory for UUIDs (random v4 doesn't collide; none is needed).
- Authorship proof (a UUID is an identity, not a signature: anyone can copy one into a file).
- The character and martial-art registry kinds themselves (ITEM_SLOTS §10c); this design only keys them.

## 11. Changes other files would need (owners decide; not edited here)

- **`docs/research/ITEM_SLOTS_SPEC.md`** (skill-slot framework session):
  - §5: `uuid` required on each `item_slots` entry (migration as §9.1); references `{"item": "<item uuid>"}`, the
    foreign form `{"item": "<uuid>", "name", "kind", "tested"}`; name forms only as migration input.
  - §6: `item_slots.json` v2 keyed by item UUID; SEED by UUID; "a mod no longer in the loader" by catalog owner.
  - §8: the behaviour `items` data file gets `uuid` per entry; the block maps local names to UUIDs.
  - §10a: the remap is §6 here; the snapshot is written by the Mod Loader at start.
  - §10b: the level's map keyed by item UUID (`name` for display).
  - §10c: character slots keyed by character UUID; Nathan's 12 a legacy pin.
- **`docs/research/behaviour_api/MOD_SAVE_DATA_DESIGN.md`** and the v0.22 spec text (behaviour / proxy sessions):
  - §1.2 / §6: folder `<uuid32>-SAVES` with `owner.json`; `store_from` by UUID; the id-rename case disappears.
  - §6.1: the snapshot is `numbers.json` (all kinds), written by the Mod Loader at each start, not by the proxy.
  - Spec: `hod.data("items")` entries gain `uuid`; optionally `hod.mod.uuid` (read-only).
  - (Done there, 2026-11-30: stores under the content root, `stores.txt`, `store.lock`; Mod Loader side built in
    `tools/hodlib/modstores.py`.)
- **`docs/HODMOD_REFERENCE_FOR_AI.md`:** `uuid` (top level and entries), `depends`, `conflicts_with`, UUID item
  references, the errors in §15, "a copy of a mod made to start another needs new UUIDs".
- **`tools/hodlib/version.py` / `LEVEL_FORMAT`:** no bump if the older editor keeps unknown top-level and per-enemy
  keys when it saves (check the `editor.js` save path); if it drops them, a level re-saved by an older editor loses
  its UUIDs: then bump to 9 for levels that have them. Share pack version: same rule.
- **`.hodchapter` FORMATS:** a bump only for packs whose `needs` lists a mod by UUID alone (an older loader would not
  know the mod is needed); writing `needed_game_mods` ids beside it avoids the bump.

## 12. Decisions for the user (via the coordinator)

**Settled 2026-11-29: the user accepted D1-D4 as recommended and added D5.**

| # | Question | Decision (settled 2026-11-29, as recommended) | Why |
|---|---|---|---|
| D1 | Installing a mod whose `id` is used by an installed mod with another UUID | **Settled: refuse**, naming both (title, author) | data is keyed by UUID, but the installed `.hodmod` file, its resources folder and `touches` tags still go by id |
| D2 | A number moved (another PC's save, a reinstall, an official DLC installed later): rewrite the save | **Settled: automatically at the start, with a backup and a note** | the player loses nothing and needn't understand numbers; the backup makes it undoable |
| D3 | A project or `.hodenemy` found with a UUID another file already has (copied in Explorer) | **Settled: ask once on open:** "Is this a copy? Give it its own identity / It's the same one (moved)" | only the player knows whether they meant a fork |
| D4 | Show UUIDs to players | **Settled: in details panes only** (mod, item, level, enemy), short form with a Copy button; never in lists | hand-made mods reference by UUID and need to copy them; players shouldn't need them |
| D5 | How long old name ids (mod ids, `mod:<id>/<enemy>`, `{"item": name}`, a `.hodmod` / `.hodmusic` without `uuid`) are read | **Settled (user, 2026-11-29): in the next release only**, then dropped (`identity.LEGACY_NAMES`); random and content-hash UUIDs (projects, `.hodenemy`, packs) are not name ids and stay | "It needs to change to UUIDs, all mods do. Have legacy support for only the next release." |

## 13. Build plan (independent pieces)

Wave A first; Wave B pieces are independent of each other (different files); Wave C needs the pieces it names. Model
per the user's rules: shared helpers, save layout and game semantics on Opus medium+; applying the format in a tool's
own files on Sonnet.

| Piece | What | Files | Needs | Model | Area |
|---|---|---|---|---|---|
| **A1 identity core** (**done**, 0d1faea: 186 checks; `Catalog.update` for shared sections) | `NS_HOD`, mint v4, migration v5 (name rules of §2), parse/normalise, the catalog with `frozen`, owner lookup, duplicate detection, `--migrate` CLI | `tools/hodlib/identity.py` (new), `tools/hodlib/test_identity.py` (new) | — | Opus (shared helper) | main / Mod Loader |
| **P0 save fields** (**done** 2026-11-29) | equipped-slot offsets per character, character-keyed fields, anything else number-keyed; confirm C4 on Wrexxial | `docs/research/SAVE_NUMBER_KEYED_FIELDS.md` (new) | — (can start now) | Opus (RE) | proxy / RE |
| **B1 .hodmod uuids** (**done** 2026-11-29: stored `uuid` on built-ins via `make_hodmods.BUILTIN_UUIDS`, frozen catalog UUIDs, D1 at Add, `test_hodmod_uuid.py`; characters and mod enemies have no manifest entries yet) | parse `uuid` (top level, entries), `depends`, `conflicts_with`, UUID references; migration of old mods via A1; built-ins and ports get stored UUIDs; the reference doc | `tools/hodlib/hodmod.py`, `tools/make_hodmods.py` (+ rebuilt `tools/modloader/mods/*.hodmod`), `docs/HODMOD_REFERENCE_FOR_AI.md` | A1 | Sonnet (Opus for the reference-resolution rules if they touch `check(slots=)`) | Mod Loader |
| **B2 levels** (**done** 2026-11-29: no LEVEL_FORMAT bump, enemy uuids always v5(level, enemy/id); `test_level_identity.py` 25, `tests/identity.js` 28) | project `uuid`/`forked_from`, Save as copy, enemy entries' `uuid`/`library`/`mod`+`enemy`, D3 ask, `.hodchapter` and share pack carry them; the LEVEL_FORMAT check of §11 | `tools/editor/static/editor.js`, `tools/editor/server.py`, `tools/hodlib/chapterpack.py`, `tools/hodlib/sharepack.py` | A1 | Sonnet (Opus for the format call) | Level Editor |
| **B3 Enemy Maker** (**done** 2026-11-29: `uuid`, Duplicate, twins, `test_enemylib_uuid.py`) | `.hodenemy` `uuid`, Duplicate mints, export/import keep it | `tools/hodlib/enemylib.py`, Enemy Maker UI files | A1 | Sonnet | Enemy Maker |
| **B4 Music Packs** (**done** 2026-11-29: draft + manifest `uuid`, v5 migration, `test_musicpack_uuid.py`) | manifest `uuid`, migration | `tools/hodlib/musicpack.py`, Music Packs UI | A1 | Sonnet | Music Packs |
| **C1 item slots to UUIDs + registries** (**done** 2026-11-30: registry v2 + v1 migration, SEED/pins by UUID, owner by catalog, `identity.json` numbers, one level installed once; 3 Sonnet rounds, last 2 clean; glyph game check owed) | `item_slots.json` v2 + v1 migration, SEED by UUID, references by UUID, owner by catalog (the `key.split("/")` sites); chapter/package/enemy-record numbers by UUID in `identity.json`; D1 install rule; legacy pins | `tools/hodlib/itemslots.py`, `tools/hodlib/behaviourmod.py` (items data), `tools/modloader/hodmods.py`, `tools/modloader/modloader.py` (install numbering), `tools/modloader/test_itemslots.py` | A1, B1; the ITEM_SLOTS spec change first | Opus (shared rules, game semantics) | skill-slot framework / Mod Loader |
| **C2 save remap** (**done** 2026-11-30: `saveremap.py`, the start hook at the end of `start_setup` (Start and Play), Saves dialog Export/Import a save (`.hodsave` = save + `numbers.json`); mastery moves for KNOWN_USERS (glyph: Shanoa) plus characters with an item of that kind equipped; `hooks` for S6; equipped mod items of off mods are not restored; game check owed; `numbers.json` moved to `<content root>/hodmods/_profiles/<xuid>/` under `store.lock`, 2026-11-30, §6) | per-profile `numbers.json` at start, the §6 remap, backup, notes, "Import a save" with `numbers.json` | `tools/hodlib/saveremap.py` (new), `tools/modloader/modloader.py` (start hook, routes), `tools/modloader/static/loader.js`, tests | C1, P0 | Opus (save layout; a game test with the user's OK) | Mod Loader |
| **C3 mod lists** (**done** 2026-11-30: list `uuid` minted per export, entry uuids from the install / mod; game mods by uuid before id (one id, other uuid: another mod), a level by uuid in another file: "other-version", planned at the listed numbers; `test_readiness.py` C3 checks) | `.hodlist` uuids: `modlist.validate` keeps `uuid` on the list and each entry (a malformed one is dropped, never "damaged list"; not in `set_code`); `check_list` matches by UUID ("version", "move") | `tools/modloader/modlist.py`, `tools/modloader/modloader.py` (`check_list`), `tools/modloader/test_readiness.py` | B1, B2, C2 (shares `modloader.py`) | Sonnet | Mod Loader |
| **C4 mod stores** (**done in the store build**, 2026-11-30: `modstores.py` keys stores by UUID from the start, under the content root, `owner.json` written by the start, `store_from` by UUID; no rename needed; the proxy's part is the proxy session's) | `<uuid32>-SAVES`, `owner.json`, `store_from` by UUID | the proxy's store code (proxy session), `tools/modloader/hodmods.py` (folder rename), MOD_SAVE_DATA doc | B1, C1 (shares `hodmods.py`); external: the mod store build itself (coordinator §4 task 6, not started) | Sonnet (loader); proxy session | proxy + Mod Loader |
| **C5 level references** (**done** 2026-11-30: `tools/hodlib/levelrefs.py`; `needs_mods` beside `needs_hodmods`, whose ids `read_manifest` works out from the UUIDs on this PC; mod enemies' bases from their UUIDs in the build; item words rewritten on open/save/Play/Install/Export; `test_levelrefs.py`, `tests/levelrefs.js`; game checks owed; the Mod Loader's own rewrite of an installed chapter's set files and its uuid matching are not in it) | item map by UUID, needs by UUID, rewrite on open/Play/export, mod enemies by UUID in the build | `tools/hodlib/items.py`, `tools/hodlib/build_package.py`, `tools/hodlib/customenemies.py` (mod enemy lookup), `tools/editor/static/editor.js` | B2, C1 | Sonnet | Level Editor |

`modloader.py` is touched by C1, C2 and C3: in that order, one session at a time. `hodmods.py` by C1 and C4: C1
first.
B2 and C5 share `editor.js`: the same session, B2 then C5. Every piece adds a CHANGELOG line (Unreleased).
