# Character slots: a second new character beside Nathan (design, 2026-11-30)

Design and research; S0 and S1 are built (§8). Plan task 10 in `docs/start_here/MAIN_COORDINATOR_START_HERE.md`.
Inputs: `ITEM_SLOTS_SPEC.md` §10c, `UUID_IDENTITY_DESIGN.md` (§4, §6, §7, §13), `behaviour_api/MOD_SAVE_DATA_DESIGN.md`
§8a-§9, `SAVE_NUMBER_KEYED_FIELDS.md` §3.2, `behaviour_api/NATIVE_MODS_PLAN.md` §1-2 and §7, `NATHAN_PORT.md`,
`DLC_99_AND_HODPATCH.md` §8. Code: `tools/hodlib/playermodule.py`, `playerhost.py`, `enemyproxy.py`,
`tools/nathanmodule/`, `tools/hodproxy/hodproxy.cpp` (`read_modules`). Guest addresses are in
`external/Harmony-of-Despair/generated/default` (v0.6.0). **[code]** = read in the recompiled code; **[game]** = seen
in game before (cited); **owed** = a game check still to do (the user said no game tests for now).

## 0. Summary

- **Seats are ids 12, 13, 14 and 15: four, not five.** Id 16 is taken. The base game's `player_default.def` holds a
  sixth record, **Axe Armor, id 16** (internal name `AxeArmor`, module `dllAxeArmor`, no name text). The game loads
  him when he is asked for **[game, DLC_99 §8]**. The character-select list hides him, and the equipment readers
  refuse an id ≥ 16 (§2). The earlier documents' "12-16" becomes **12-15**.
- **The character-select list can show 16 at most.** It isn't limited to 11. It lists every character record but the
  last one, sorted by id (so Axe Armor is always the hidden one). The screen object has room for 16 rows and doesn't
  check the count (§2). Today, with every official pack and Nathan, it lists 12. With four seats in use it lists 15.
- **A seat is handed out per start, by character UUID, the same way on every PC that has the same character mods on**
  (§3). A character's save rows move with it: the Mod Loader, at the start (game closed, a backup first), moves 290
  bytes per profile save between `savedata.dat` and the mod's save folder. **Nathan is treated like the others**
  (user, 2026-11-30): his rows move too. He is pinned to 12 **for the next release only**, then gets his seat per
  start like everyone (§3, piece S9).
- **A second player module needs a name, an image base and a host library per seat** (§4). Name `dllTest<seat>`
  (from the def's internal name `Test<seat>`), guest path `data/player/dlltest<seat>.dll`. The base comes from a
  small pool in the free guest range 0x85700000-0x86000000 (Nathan keeps 0x836C0000). The proxy accepts the four
  lines `dlltest12`..`dlltest15` instead of one. Each character's own proxy features get their keys (vtable, id) as
  settings computed from its seat.
- **Online:** the profile record carries only the id byte. Another PC shows whatever its own seat holds. A
  deterministic seat rule makes "same mods → same seats" true. A guest without the character is an open risk,
  the same as Nathan's today (§6, owed check G4).
- Build plan: ten pieces (§8). Decisions CS-1..CS-4 settled by the user 2026-11-30 (§9).

## 1. What a new character is, in the game's terms

| Thing | Where | Keyed by |
|---|---|---|
| Character record | a `data/player/*.def` record in a package (808 bytes in the runtime table at `[0x8291D968]` +4/+8, sorted by id at load, `824602B0` from `8245BFA8`) **[code]** | id at +0x04; the internal name at +0x6C names the module (`dll<name>.dll`) |
| Player module | `data/player/dll<name>.dll`, loaded at stage start for each party member (`sub_8245BD98` → `XexLoadImage`) **[game, DLC_99 §8.1]** | guest path, image base (a recompiled module can't move) |
| Equipment permission | `guardset`/`subweaponset` row masks, bit `1 << (id-1)` (u16; Axe Armor is 0x8000) | id |
| Menu art | `data/menu/chara_SEL`, `ui_chara`, `ui_face`, `g_face` + `NN.dds`, NN = id − 1 (Soma 00, Shanoa 05, Nathan 11) | id |
| Save rows | nine per-character rows + the selected-id byte (SAVE_NUMBER_KEYED_FIELDS §3.2) | id − 1 |
| Online profile record | id byte at +1488, the current character's rows (`82477D00`, clamped `c ≤ 15`) | id |
| Lobby | GameData+0xFC0 = **position** in the sorted table, +0xFC1 = id (`82411980`) **[code]**, DLC_99 §8 **[game]** | position / id |
| Proxy features | `nathan-dss` (`player_vtable`, `character_id` settings), `card-icon` (`character_1`, `character_2`) | vtable address, id |

## 2. RE: the lobby, the select list and id 16

All of this is **[code]**, read 2026-11-30, except where marked.

- **The table** is built by `8245BFA8` from every installed package's defs, then sorted ascending by the u32 at +0
  (the id) with `std::sort` (`824602B0`, insertion step `82460828`: `cmplw` on +0). After the sort it stores
  **GameData+60 = entries − 1** (`8245C6A4`..: `addi r11,r31,-1; stw r11,60(r3)`). `8245BE80` resets it to −1.
- **The select screen** (object set up by `824115A8`, filled by `82411668`, run by `82411980`):
  - its row count +316 = GameData+60;
  - its cursor +312 is a table position (`82411980`: `mulli r29,808; lwzx` from the table's begin, then
    `stb 4032`, `stb id,4033`, the colour byte `GameData+4120+13000+id` = save 0x32C8 + id, and the selected id at
    save 0x32C8);
  - its scroll top is +320. Up from the first row goes to the last, down from the last goes to the first, and the
    page step is 2. The list scrolls, so its length is not fixed by the layout.
  - So **the last record after the sort is never listed**. In every install that is Axe Armor (16, the largest id).
    That's why Nathan (12) shows up: he sorts before 16.
- **Hard limit, 16 rows:** the object keeps two per-row arrays of exactly 16 words, +84..+147 and +148..+211. The
  set-up loop runs `mtctr 16`, and a vector starts at +212. `82411668` fills `+84 + 4i` and `+148 + 4i` for
  `i < count` with **no clamp**. A 17th listed row would write into the second array and the vector. So
  **listed ≤ 16, so the table holds ≤ 17 records.** With seats 12-15 the most is 11 + 4 + Axe Armor = 16 records,
  15 listed. There is room to spare, and a seat beyond 15 is never needed.
- **Id 16 is not a seat:**
  - Axe Armor holds it in the base def (record at file offset 0x430: id 16, text ids 0xFFFFFFFF, model
    `axe_pl/p_axe_pl`).
  - The equipment readers check `id < 16` before indexing save row A (`823E6340`, `823E60C8`, `823E5950`, `823EA968`,
    `823EAC40`, `823EB2E0`, `823ED0A0`, `823F36F8`, `823F3E70`, `823F4090`, `824334F8`, `82439678`: `cmplwi id,16;
    bge skip`).
  - So id 16 has no saved equipment. A new character on 16 would also clash with Axe Armor's record, and the
    id → position lookup `8245C6E8` returns the first match.
  - Ids 12-15 pass every check seen.
- **Other id-indexed code:** 68 functions read the current id (GameData+0xFC1). The ones that index with it all
  check `< 16` or clamp to 1..16 (`82419B78`). No table sized 12 was found. That is a scan, not proof: **owed G1**
  plays a character on seat 13 and 15 through the menus, status page and a stage.
- **Duplicate ids:** two records with one id would list both, but every id lookup finds the first. The loader must
  never let two characters share a seat (§3). It must also refuse a def id outside 12-15 in any character mod.

## 3. Seats: assigning ids 12-15 by character UUID

**Identity.** A character is an entry of its mod's manifest with its own UUID (UUID_IDENTITY §1: "characters get
UUIDs"), minted by the tool. Nathan's is a stored UUID in `make_hodmods.BUILTIN_UUIDS`. The registry kind is
`character` in `identity.json` `"numbers"` (UUID_IDENTITY §4), with range **12-15** (correcting "12-16").

**Pins.** Nathan's character UUID is pinned to **12 for the next release only** (user, 2026-11-30: "this will be
the only release he is set to 12, then per start"). The Nathan mod already has a stored UUID
(`make_hodmods.BUILTIN_UUIDS["nathan"]`, `bdfa65ec-5776-56e0-aff3-5faf57048e5b`, and his package
`141c64de-...`); S2 adds a stored UUID for his **character** entry. While the pin holds, a pin is kept whether Nathan
is on or off, so 13-15 are left for others. In the release after, the pin is dropped and Nathan takes part in the
rule below like any character. That needs his module and proxy feature to work at any seat (piece S9: Dana's code
names addresses for base 0x836C0000 today).

**The rule: per start, deterministic from the set of characters that are on.** At `before_start`, with the
characters of the mods that are on and compatible:
1. pinned characters take their pin;
2. each other character, **in UUID order** (the 128-bit value, not the mod order), takes its manifest's `seat`
   (preferred, like `tested_index`) when that seat is free, otherwise the lowest free seat. Nothing from this PC's
   history goes in (no "last start's seat"), so the result depends only on the set that is on;
3. no seat left: the characters that got none are **incompatible** for this start ("all character seats (13-15)
   are in use by Nathan, X, Y: turn one off"). No character mod is ever silently dropped from a running set.

Why per start and not sticky per PC (the item-slots rule): only four seats exist, so a sticky rule would block the
fifth installed character for good. A rule that depends only on the set that is on gives the same seats on every PC
with the same set (§6). That costs a save move whenever the seats change, which §5 does offline. Step 2's
"preferred seat" keeps most sets stable even when a character is added.

**Where the seat goes** (all computed at the start, like item indexes; references resolve in `check(slots=)`):
- `{"character": "<uuid>", "as": "id"}` → 12-15; `"as": "bit"` → `1 << (id-1)`; `"as": "index"` → id − 1. They are
  used in recipe params, feature settings and behaviour rows (ITEM_SLOTS §5's reference form, one more kind).
- The `def-clone` recipe: +0x04 = id, +0x6C = `Test<id>` (so the module is `dllTest<id>.dll`), and the text ids of
  the host package (as today).
- `guardset`/`subweaponset` masks: the permission bit.
- The `menu-art` recipe's output names: `chara_SEL<NN>`, `ui_chara<NN>`, `ui_face<NN>`, `g_face<NN>`, NN = id − 1.
- The player module line (§4), and the character's proxy settings: `character_id`, the vtable key from the seat's
  base, card-icon's character list.
- **The module's own id function.** A clone answers its official character's id: Nathan's module says 12 only
  because Dana patched its id function to `li r3,12; blr` (RVA 0x24018, vtable entries 143/144;
  `playermodule.FUNCTIONS` 0x836E4018). Each seat's build patches the clone's id function (found through those
  vtable entries in the cloned module) to `li r3,<seat>`. It also lists that function, moved to the seat's base, in
  `module_functions.toml` (`functions_text` already shifts by base). Without it the lobby (id from the def) and the
  stage (id from the module) disagree.
- A package whose files depend on the seat is built per seat. The cache key holds the seat, so a set that comes
  back is not rebuilt.

**Registry writes:** `identity.json` `numbers.character` `{uuid: seat}` = this start's seats, written with
`Catalog.update` at `before_start`. Scans compute without writing. It is for display and the build caches only:
**the save move never reads it** (§5 takes each save's holder from that save's own snapshot).

## 4. A second player module

| Item | Nathan (seat 12, pinned) | Seats 13-15 |
|---|---|---|
| Def internal name | `Test12` | `Test13`..`Test15` (set by `def-clone` from the seat) |
| Guest path / PE name | `data/player/dlltest12.dll` / `dlltest12.dll` | `data/player/dlltest1N.dll` / `dlltest1N.dll` |
| Host library | `modules\harmonyrecomp_dlltest12.dll` | `modules\harmonyrecomp_dlltest1N.dll` |
| Image base | 0x836C0000 (Dana's code and the proxy's checks name this base: `nathanmodule.IMAGE_BASE`, `nathan.h`) | **pool**: 0x85700000 + (N−13) × 0x200000 → 13: 0x85700000, 14: 0x85900000, 15: 0x85B00000 (ends 0x85D00000) |
| Call table | right after the image (SDK default) | the same, inside its 2 MB slot |

- **Why that pool:**
  - The gap after the player images (0x836B0000-0x83800000) holds only Nathan, with 0x60000 to spare, which is too
    little for a second module plus its table.
  - 0x85700000-0x86000000 lies between the last shot module and the enemy clone slots (`playermodule.V060_RANGES`,
    `enemyclone.SLOT_FIRST`). It is 9 MB and unused.
  - A 2 MB slot holds the largest official player image and its table. `playermodule.placement()` checks each build
    against all ranges as it does for Nathan.
  - The enemy clone slots right above it have run in game, which is the evidence that nothing else allocates there.
    **owed G2** boots a module at 0x85700000.
- **The module itself:** a `xex-clone` of an official player module, rebased to the seat's base by the clone kit on
  the player's PC (the code is Konami's and is never shipped). Optional patches and code are compiled over it, as
  Nathan's are. A seat change means another base, so another build (cached per base). The seat rule keeps seats
  stable, so rebuilds are rare.
- **Who brings the module (CS-4, user 2026-11-30):** the goal is that the markup can make **a brand-new character
  in Lua/WASM**. So a third-party character mod never carries a player module or module code:
  - The game needs a player module for every character: it loads `dll<name>.dll` for each party member, and the
    character's states, physics, hit boxes and attacks run in it. So a markup character still sits on a module.
  - That module is **ours**: a built-in "character host", the same idea as the Enemy Maker's AI engine linked into
    enemy clones. It is a clone of an official player module (Konami's code, rebuilt on the player's PC as Nathan's
    is) plus our engine, which hands the character's decisions (states, moves, attacks, shots, sounds) to the mod's
    Lua/WASM through the behaviour API, calling the game's own functions to act.
  - The mod brings data only: the character entry (UUID, preferred seat), art, sounds, text, items, and its
    behaviour scripts. One host build per seat serves every markup character.
  - Until the host exists, seats 13-15 are for built-in ports only (as `playerhost` allows today).
  - The host is piece S10. It needs the behaviour API to have a character surface: the Behaviour API's owners
    decide that (it is a spec item, not in this design).
- **The Mod Loader** (`enemyproxy.py`, `playerhost.py`, `playermodule.py`):
  - up to four player modules per start, one per seat;
  - each line must equal `player_line(info)` checked against the seat;
  - two packages naming one seat → both incompatible;
  - a package whose module is for another seat than this start's → rebuilt, or "needs building" (`STATUS`).
  - `playermodule.py` gets `seat_constants(seat)` (name, PE, guest path, base, target) in place of the module-level
    constants. Nathan's are `seat_constants(12)` with base 0x836C0000. Each seat also gets its id-function patch
  (§3), so `FUNCTIONS` becomes per seat.
- **The proxy** (proxy session's area; `tools/hodproxy/hodproxy.cpp` `read_modules`):
  - `kExtra` accepts `data/player/dlltest12.dll` .. `dlltest15.dll` (exactly these four, each with its own PE and
    library name);
  - a new mark `hodplayermodule dlltest12-15` so the tools can tell an older proxy (one seat only) from a newer one;
  - `playerhost.PROXY_MARK` learns both, and seats 13-15 need the new mark;
  - registering all four costs nothing, because the game loads only the party's modules;
  - the runtime itself refuses overlapping images, tables and code (`function_dispatcher.cpp:208`), so the proxy
    adds no address checks.
- **Vtable keys:** a character's proxy features key on its module's vtable address. That is base + a fixed offset in
  its module, so it is a computed setting (`{"character": uuid, "as": "base"}` plus the offset). Nathan's
  `nathan-dss` already takes `player_vtable` and `character_id` as settings and keeps Dana's values.
- **card-icon:** it takes `character_1` and `character_2` (Alucard 2, Nathan 12) and refuses a third. It needs a list
  of up to five (Alucard + the four seats) if another card character comes (proxy change, small).

## 5. Save fields per id, and moving them

The fields (SAVE_NUMBER_KEYED_FIELDS §3.2, **[code]**, c = id − 1): 0x0028 + 60c, 0x2478 + 4c, 0x24B8 + 4c,
0x24F8 + 4c, 0x2538 + 15c, 0x2628 + c (the "equipment initialised" flag), 0x2638 + 200c, 0x32B8 + c, and 0x32C9 + c
(the colour). That is 290 bytes per character. The selected id is at 0x32C8. Inventory bytes (cards, whips) are item
ids and belong to item slots (ITEM_SLOTS §10a, C2), not to the seat. **But the rows hold item numbers too:**
row A (0x0028, 15 u32 equipped ids) and row F (0x2638, mastery by index within its kind). Rows parked outside
`savedata.dat` must be remapped like the save (below).

**The move, offline, at the start.** The Mod Loader runs this with the game closed, after a backup, using C2's
per-profile save code. Settled D2 already allows the loader to rewrite the save at the start.
- **Who holds a seat in a save** is read from **that save's own C2 snapshot** (`numbers.json` per profile,
  `character: {uuid: seat}`), never from `identity.json`. The snapshot is updated **only after that save's move has
  committed**. A move that failed or was cut off leaves the old snapshot, so the next start sees the true holder
  and does the move again.
- For each profile save and each seat 13-15 whose holder changes from A (or nobody) to B (or nobody):
  1. If A was there: copy A's 290 bytes to A's mod save folder, `<A's mod uuid>-SAVES\<xuid>\character_rows.bin`
     (the file name MOD_SAVE_DATA §8a planned, per character UUID inside the file). Store **the item numbers the
     save had** with them (the snapshot's item map, `{item uuid: number}`).
  2. Write B's stored rows from B's `character_rows.bin`, or **zeros** when B has none yet. Before writing, run C2's
     remap on rows A and F: from the item map stored with the rows to this start's numbers. An item that is gone
     becomes an empty slot (0) or mastery 0. A rows file without an item map (written by a build before this
     rule) has rows A and F written as zeros, with a note, and its other rows are kept. A zero flag at 0x2628 makes
     the game give B its default equipment, as for a new character.
  3. If 0x32C8 equals the seat and the holder changed, set it to 1 (Soma). Otherwise the menu would open on another
     character.
- **Nathan is treated like the others** (user, 2026-11-30, CS-3). His rows move too: with Nathan off, seat 12's
  rows go to his folder and `savedata.dat` holds none of his. While he is pinned to 12, only his own rows ever sit on
  seat 12. This replaces the "rows stay in `savedata.dat`" part of MOD_SAVE_DATA §9; R8's runtime hooks stay
  unneeded (the move is offline).
- **First start with S6, migration:** a save with no snapshot yet has holders from its contents. Seat 12 with
  non-zero rows → Nathan; seats 13-15 → nobody (no character used them before). Then the normal move runs.
- A side effect the user wanted for Nathan (R8): a character that is off has nothing in `savedata.dat` (except its
  items, which are C2's). Turning a character back on restores its progress. Removing a mod keeps its `-SAVES`
  (MOD_SAVE_DATA §6).
- **Safety:**
  - The move runs only with the game closed (the start already needs that).
  - It writes the backup and the rows files first, then `savedata.dat` (temp + replace, as C2 does).
  - A failed step leaves `savedata.dat` as it was, and that start is refused with the reason.
  - Rows files carry the character UUID and a CRC, and are checked before they are written back.
- **The online restore** (`82478148`, MOD_SAVE_DATA §8a.4 R8-d) writes rows into the live model during a session,
  and the game saves them to `savedata.dat` as usual. The offline move sees them at the next start, as ordinary rows
  of the seat's holder. No proxy hook is needed.
- **The C2 snapshot:** `numbers.json` (C2's per-profile snapshot) records `character: {uuid: seat}` too. A save
  brought from another PC is then moved by the same rule. The move and the item remap of the same save are one step,
  under one backup: items first, then the rows.
- The same item-number gap is in MOD_SAVE_DATA §8a's plan (`character_rows.bin` keeps item ids). That is for its
  owner if R8 is taken up again.

**As built (S6, 2026-11-30: `tools/hodlib/charsave.py`, `test_charsave.py`).** Decisions made while the user was
asleep (Opus), with the reason:
- **This start's seats** come from the scan `before_start` ran (`Mods.start_seats`, the `charseats.Seats` of the mods
  that are on), not from `identity.json`: that record's write is allowed to fail silently, and a stale seat would put
  one character's progress under another's name.
- **C2's hooks** (`saveremap.remap_profile`) now also run on a save with no record yet (`old` None) and get the
  profile and save path: `fn(data, old, after, xuid, save_path)`. Without that, a first start's character would play
  on rows the next start counts as nobody's, and lose them. The hook sets `after["character"]`, so the record changes
  only with the write that moves the rows (and a cut-off write's pending record already holds the result).
- **A record from before S6 is told by its missing `character` kind** (the Mod Loader never put that kind in C2's
  records before S6), so no extra marker: a missing kind means migration (§5), an empty one means nobody.
- **Rows files live in the content root**, `<root>\hodmods\<mod uuid32>-SAVES\<XUID>\character_rows.bin`, next to the
  mod's store, so each game install keeps its own. One entry per character UUID. A character whose mod is not known
  (not in this start's seats nor in the catalog; Nathan's is fixed) goes to `<root>\hodmods\_characters\<XUID>\`; the
  next move-out of it once its mod is known goes to the mod's folder and the fallback entry is dropped.
- **Rows A/F are remapped to the record written after this start** (this start's numbers plus the entries C2 keeps
  for things that are off), the same numbering C2 leaves savedata's own rows in; an item missing from it becomes 0.
  Mastery moves only for the kinds the character has equipped (C2's rule; no seat is a known user).
- **`store.lock`:** the Mod Loader holds `modstores.StoreLock` for the whole start remap (C2's record moved next to
  the save the same day, UUID_IDENTITY §6), so the move runs under it; `charsave.mover(lock=)` stays for other
  callers. Every rows file the move needs is read and checked first: a damaged one refuses the start with nothing
  written.
- **A start whose numbers can't be read** (C2 only notes that) **is refused when a character is seated**: the rows
  would not be moved, and the next move would file one character's progress under another.
- **No record of holders** (a first S6 start, or a `numbers.json` lost or damaged later): non-zero rows on 13-15 are
  parked in the fallback file as "unclaimed" entries (a fresh key, the seat they were on), never overwritten or filed
  under a character (review round 1). Seat 12's non-zero rows are Nathan's: only he can hold 12 while he is pinned.
- Known limit (rare; noted, not handled): the Mod save data window's Clear of a profile deletes the `<XUID>`
  folder with `character_rows.bin` (after its `_backups` zip), and the proxy's set-aside on a new game save moves it to
  `<XUID>.old-<date>`: for `modstores.py`'s owner to list or keep character rows apart (follow-up).

## 6. Online: what other players see

- The profile record sends the **id byte** and the current character's rows. Each PC shows the character its own
  table holds at that id (MOD_SAVE_DATA §8a.4).
- **Same character mods on both PCs:** the same seats, because the rule in §3 depends only on the set that is on and
  the UUIDs. Everyone sees the right character. Equipment ids can still differ if item numbers differ between PCs
  (accepted in ITEM_SLOTS §6).
- **Different sets:**
  - a PC where the seat holds another character shows that one, with the sender's equipment ids (as with Nathan
    today);
  - a PC where nobody holds the seat: the id lookup `8245C6E8` returns −1. What the game does then is not known.
    It is the same as a guest without Nathan today. **owed G4** (host plays a seat character, a guest without the
    mod joins). If it crashes, the fix is the room-rows warning (below) plus a proxy guard that maps an unknown
    remote id to a fallback character. That guard belongs to the proxy session.
- **No online restriction** is added (user rule). The room rows (UUID_IDENTITY §7) already list each member's mods
  by title. The Mod Loader's room view can mark "plays a character you don't have" from those rows (small, Mod
  Loader).
- Later (out of scope): `hod.net` could send `uuid → seat` so a guest maps seats it has under other numbers.

## 7. The item-side changes (ITEM_SLOTS §10c 3 and 4)

These belong to the item-slots spec and its owner. They are here only so the plan is complete.
- **Nathan's souls and whip onto `item_slots`:**
  - nathan-dss's item settings become `{"item": ..., "as": "id"}`;
  - the soul text ids come from the loader's step;
  - they leave `LEGACY`;
  - souls 90-110 and weapons 0x91-0x92 stay legacy pins until C2 can move a save's bytes (UUID_IDENTITY §4).
- **Martial arts as a kind:**
  - a base-table append whose index the loader assigns (range 11..63, the `martial_art` setting's range), with the
    base text assigned too;
  - Nathan's Tackle is pinned at 11 and text 166;
  - it is needed only when the next character brings a martial art. Until then, a second art at 11 or text 166 is
    refused loudly (text-add), as today.
  - RE first: where the base martial-art table and its text live, and whether the game reads past 11 entries.

## 8. Build plan (independent pieces)

Models follow the user's rules (shared helpers, save layout, game semantics, native code and RE on Opus medium+;
applying a decided pattern on Sonnet). Each piece adds a CHANGELOG line (Unreleased).

| Piece | What | Files | Needs | Model | Area |
|---|---|---|---|---|---|
| **S0 doc fixes** (done 2026-11-30) | "12-16" → "12-15" and the Axe Armor note in ITEM_SLOTS §10c, UUID_IDENTITY §4, MOD_SAVE_DATA §8a.2-8a.3, SAVE_NUMBER_KEYED_FIELDS §3.2 | those four docs | — | Sonnet | each doc's owner |
| **S1 seat registry** (done 2026-11-30: `charseats.py` + tests; the `hodmod.py`/`hodmods.py` hooks below done too, `tools/modloader/test_charslots.py`) | `character` kind: pins, the §3 rule, `numbers.character`, the `{"character": uuid, "as": id/bit/index/base}` reference in `check(slots=)`, refusals | `tools/hodlib/charseats.py` (new), `tools/hodlib/test_charseats.py` (new), `tools/hodlib/hodmod.py` (reference kind), `tools/modloader/hodmods.py` (scan + before_start) | C1 (shares `hodmods.py`, `identity.json` writes) | Opus (shared rules, game semantics) | Mod Loader |
| **S2 manifest** (done 2026-11-30: `nathan.hodmod` v4, HODMOD_REFERENCE §9.1) | a `characters` block: `uuid`, `name`, `seat` (preferred), `pin` (built-ins only), the package and def recipe it belongs to; Nathan's entry with his stored UUID and pin 12 | `tools/hodlib/hodmod.py` (parse), `tools/make_hodmods.py` (+ rebuilt `nathan.hodmod`), `docs/HODMOD_REFERENCE_FOR_AI.md` | S1's reference form (agreed text, not code) | Sonnet | Mod Loader |
| **S3 seat-aware recipes** (done 2026-11-30: a `seat` param on `def-clone` and `nathan-menu-art`; one seat per package in `modpackage.parse`; `test_seat_recipes.py`) | `def-clone` (+0x04, +0x6C `Test<id>`), `menu-art` output names, mask bits from the seat; per-seat package build cache key (the module's id-function patch is S4's) | `tools/hodlib/recipes.py` (def-clone), `tools/hodlib/resrecipes.py` and `tools/hodlib/nathan_menu_art.py` (names), `tools/hodlib/modpackage.py` (cache key) | S1 | Sonnet | Mod Loader |
| **S4 player modules per seat** (done 2026-11-30: `playermodule.seat_constants`, `SLOTS`, `patch_id` and `seat_functions`; `playerhost.seat_of`, `for_seat`, `seat_clashes`, `expected_seats` and `status(seats=)`; seat 12 builds the same library as before. Not yet: the Mod Loader passing this start's seats to `status`/`ensure` with each block moved to its seat by `for_seat`) | `seat_constants(seat)`, the pool bases, `placement()` per seat, the per-seat id-function patch (`li r3,<seat>`) and its `FUNCTIONS` entry; playerhost any seat and the new proxy mark; enemyproxy up to four modules, seat clashes, `player_line(info)` checked against the seat | `tools/hodlib/playermodule.py`, `tools/hodlib/playerhost.py`, `tools/hodlib/enemyproxy.py`, `tools/hodlib/test_playerhost.py` | S1; S5 for a working seat 13+ | Opus (native build, address layout) | Mod Loader / clone kit |
| **S5 proxy** | `kExtra` dlltest12..15, the mark `hodplayermodule dlltest12-15`; card-icon list of up to five characters; (if G4 crashes) the unknown-remote-id guard | `tools/hodproxy/hodproxy.cpp`, `tools/hodproxy/cardicon.h` | — (can start now) | Opus (native) | **HoD-proxy session** |
| **S6 save move** (done 2026-11-30: `charsave.py` + tests, the hook in `modloader.remap_saves`, `Mods.start_seats`; decisions in §5 "As built"; G5 owed) | the §5 move per profile: holder from the save's own snapshot (updated after commit), rows files with their item map, C2's remap of rows A/F, backup, zeros, 0x32C8, refusal on failure; `numbers.json` `character` | `tools/hodlib/charsave.py` (new), `tools/hodlib/test_charsave.py` (new), the C2 start hook in `tools/modloader/modloader.py` | C2 (its backup and per-profile save code), S1 | Opus (save layout) | Mod Loader |
| **S7 UI** (done 2026-11-30: `characters` in the scan's mod entries, `steamtunnel.char_lines`, `tools/modloader/test_charslots_ui.py`; as built below) | the seat in a character mod's details (D4 style), the "no seat left" reason, the room view's "a character you don't have" mark | `tools/modloader/static/loader.js`, `tools/modloader/modloader.py` (status fields) | S1, S6 (`modloader.py` after S6) | Sonnet | Mod Loader |
| **S8 item side** | §7: Nathan's souls and whip onto item slots; then the martial-art kind (RE first) | `tools/hodlib/itemslots.py`, `tools/make_hodmods.py`, ITEM_SLOTS spec | C1 (and C2 before the pins move) | Opus (RE, game semantics) then Sonnet | skill-slot framework |
| **S9 Nathan at any seat** (release after next) | Dana's fixed addresses made base-relative: `nathanmodule.IMAGE_BASE` and its `patch_stubs` refusal, the module data/motion addresses `nathan.h` hard-codes (0x836C1DD0, 0x836F1330, the vtable 0x836C28E8 and patched entries) as settings computed from the seat's base; then the pin is dropped | `tools/nathanmodule/`, `tools/hodproxy/nathan.h` (proxy session), `tools/make_hodmods.py` (settings) | S4, S5 | Opus (native, RE) | clone kit + **HoD-proxy session** |
| **S10 character host** | a built-in player module per seat (clone of an official player module + our engine) that runs a markup character's Lua/WASM; third-party character mods then carry data and scripts only | new `tools/charhost/`, `tools/hodlib/playerhost.py`, the behaviour API spec (character surface) | S4, S5, the behaviour API's character events and actions | Opus (native, spec) | behaviour API + clone kit |

**S1's hooks, for after C1** (done 2026-11-30 with S2. As built: `check(..., slots=, seats=)`, one more argument;
the scan's `char_seats` refuses an added mod's pin or built-in character UUID itself, before `assign`, so a copy never
takes Nathan's seat; `plan["seats"]` holds a mod's own characters' seats for its details. Not yet: character
references in a package's make params and in behaviour rows, and the start's seat written into a package's
`def-clone`/`nathan-menu-art` `seat` param (S3 reads it; whoever installs the package per seat passes it)):
- `hodmod.py` parse: read the `characters` block with `charseats.parse_block(v, builtin=<a built-in mod>)` (S2 adds
  the block's other keys); a character reference goes wherever an item reference may (`charseats.has_refs` next to
  `itemslots.has_refs` when it keeps `raw_settings`/`raw` params; `charseats.probe` next to `itemslots.probe`).
- `hodmod.check(slots=)`: its `resolve` runs `seats.resolve(v, mod uuid, characters, what)` (or `charseats.probe`)
  before the item resolve, `SeatError` becoming `PatchError`; the Mod Loader passes the start's `Seats` with the
  item `Slots` (one more argument, or one object holding both).
- `hodmods.py` scan: `charseats.assign(wanted, known=<the catalog>)` over the mods that are on, before their checks,
  as `_slots` does for items; `seats.errors` make those mods incompatible (and the scan runs again without them,
  as for items); `seats.notes` go in the details. `before_start`: `charseats.record(identity.json, seats)`.
- For S2: Nathan's character UUID is `charseats.NATHAN` = `6e55c659-a89a-5382-a312-6a40a141cc7b`
  (v5(his mod, "character/nathan")): store that value, not a new one. Built: `"plus": n` (0 to 0x1FFFFF) with
  `"as": "base"` gives a vtable key (base + offset in the module); a reference to another mod's character gives
  `"tested"` (the seat it was made with), as item references do. Step 3 as built: a mod is seated whole or not at
  all; mods are taken in the order of their first character's UUID, each joins only if every character taken so far
  still gets a seat, and a later mod that fits still joins (so one refused two-character mod never blocks a
  one-character mod after it).

Order: S0 and S5 can start now. S1 follows C1. S2, S3, S4 and S6 follow S1 and are independent of each other
(different files; S6 also needs C2). S7 comes last. S8 is independent of S1 and S3-S7, but shares
`tools/make_hodmods.py` (and the rebuilt `nathan.hodmod`) with S2: one after the other, never at once. `hodmods.py`: C1, then S1.
`modloader.py`: C1, C2, C3, then S6, then S7. Nothing is usable in game until S1 + S3 + S4 + S5 are in and a second
built-in character exists. Nathan keeps working through every piece (he is `seat_constants(12)` with his pin until
S9). S6 changes where his rows live (CS-3).

**S7 as built** (2026-11-30; decided while the user was away, small UI choices):
- A game mod's scan entry has `characters`: `[{uuid, short, name, seat, preferred, pin, no_seat}]`; `seat` is this
  start's id from the mod's `plan["seats"]` (None when off or unseated); `no_seat` is set only for a mod that is on
  and has no seat (the "all character seats (13-15) are in use" refusal, or the reason it can't be on). The details
  pane shows one line per character (name, "id N on this start", "kept at this id this release" for a pin, "it prefers
  N" when moved, the short UUID with a Copy button, D4) and a red "No seat for X: why" line.
- The room mark travels in the setup summary (`setup` member data), not in the readiness rows: a new `"ch"` key,
  `[[uuid32, id, name]]` of this PC's seated characters (at most 4). Character UUIDs do travel here (§7's "UUIDs don't
  travel" is about the readiness rows): names alone can't tell two characters apart. `read_summary` refuses a bad
  uuid32 or an id outside 12-15; a summary without `"ch"` (an older Mod Loader) gives no mark. For every other player
  (host or not) `char_lines` names each of their seated characters this PC doesn't hold at the same id: "has a
  character you don't have: X (id 13)" or "plays a character you have as another id", each with what this PC shows at
  that id (its holder there, or "nobody holds id N ... not known", the G4 case). Information only.

**Owed game checks** (each needs the user's OK; on a copy, never `game_fresh_v060`):
- **G1** a clone character on seats 13 and 15: select list, status page, equipment, a stage, save, reload.
- **G2** a player module at 0x85700000 boots and loads at stage start.
- **G3** 15 listed characters: the select list scrolls, and Axe Armor stays hidden.
- **G4** online, a guest without the mod while the host plays a seat character: what the guest sees, or a crash.
- **G5** the save move: off → on → off with two characters swapping seat 13. Progress comes back, and a stock start
  has no rows of theirs.

## 9. Decisions (settled by the user, 2026-11-30)

| # | Question | Decision | Why |
|---|---|---|---|
| CS-1 | Seats per start, deterministic from the characters that are on (with the offline save move, §5), or sticky per PC as items are? | **Settled: per start, deterministic**; Nathan pinned to 12 for the next release only, then per start too | only 4 seats: sticky blocks the 5th installed character for good; deterministic gives the same seats online for the same set |
| CS-2 | Use the offline save move (290 bytes per profile at the start, backup first) for characters on seats 13-15? | **Settled: yes** (as recommended) | progress follows the character, not the number; no proxy hooks; it is the R8 goal done offline |
| CS-3 | Nathan: stay pinned to 12 with his rows in `savedata.dat`, as decided? | **Settled: treat him like the others**: his rows move with the save move (§5); pinned to 12 this release, per start after (S9) | the user's answer (recommended was "unchanged") |
| CS-4 | May a third-party character mod carry a player module that is a plain `xex-clone` of an official one (no own code), built on the player's PC? | **Settled: no module from mods.** The goal is a brand-new character in Lua/WASM: the module is our built-in character host (S10), driven by the mod's markup; built-in ports only until then | the user: "our mark-up's goal should be to be able to make a brand new character in LUA/WASM" |

## 10. Not in this design

- More than four new characters, or ids above 15: these need a wider save layout and the online clamp raised (exe or
  runtime changes, which are out). MOD_SAVE_DATA §9 already names this for if recomp part-ownership comes.
- The behaviour API's character surface (events and actions a Lua/WASM character needs): the Behaviour API's own
  spec, which S10 waits for.
- Translating seats between PCs over `hod.net`.

## 11. Changes other files need (owners decide; not edited here)

- MOD_SAVE_DATA §9: "Nathan keeps id 12 with his rows in `savedata.dat`" is replaced: his rows move offline (CS-3), and
  his pin holds for the next release only (CS-1). R8's runtime hooks are not needed.
- ITEM_SLOTS §10c, UUID_IDENTITY §4, MOD_SAVE_DATA §8a, SAVE_NUMBER_KEYED_FIELDS §3.2: seats 12-15, not 12-16 (S0).
- NATIVE_MODS_PLAN §1-2 kind A: "N reserved slots": the seats and the pool of §4; the module is ours (CS-4).
- The behaviour API spec: a character surface, for S10.

## 2026-12-04: seat 12 pooled (the compiled Nathan's pin dropped after 0.7.1)

Dana's request, the user's OK ("Yes on Nathan"). The host Nathan (`a7d99a26-...`, preferred seat 13) replaced the
compiled one (`6e55c659-...`, `charseats.NATHAN`), whose pin kept seat 12 empty for a character no build ships any more.
Decisions (Opus, the drop-the-pin session):
- **`charseats.PINS` is empty**; the pin machinery stays for a future built-in pin. Seat 12 joins the per-start rule, so
  four new characters fit. The retired uuid stays in `charseats.BUILTIN`: an added mod carrying it is refused (Mod
  Loader scan, `shippedmods`), and a reference to it now needs `"tested"` like any other mod's character.
- **Seat 12 keeps its base 0x836C0000** (its room 0x836B0000-0x83800000), not a pool address: every host template's
  clone fits there (`test_charseats`: `playermodule.placement` with `SLOTS[12]` for all 12 templates; the largest,
  Alucard, allocates to 0x837C0000). The proxy takes a seat's base from the live vtable (`charhost.h`), never a table.
- **Saves.** A record that names the compiled Nathan on 12 (a 0.7.1 start) moves his rows to his mod's
  `-SAVES` folder under his uuid when another character takes 12; they come back only to him. The host Nathan's rows
  follow him when his seat changes (UUID order may now give him 12, 14 or 15). A record from before S6 (no
  `character` kind) still names the compiled Nathan for non-zero rows on 12. **No record at all**: seat 12 is treated
  like 13-15, its live rows parked as unclaimed (before, they were filed under the compiled Nathan; with 12 pooled
  they could be anyone's). Tests: `test_charsave` `test_pin_dropped`, `test_charsave_start`.
- **The compiled build** (`make_hodmods.nathan(host=False)`, version 5) is refused: his module and `nathan.h` need
  seat 12. `nathan.h` / `cardicon.h` stay out of the release proxy (`HOD_RETIRED_NATHAN`).
