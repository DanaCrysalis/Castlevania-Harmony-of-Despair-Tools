# The game save's number-keyed fields (P0 research)

Status: 2026-11-29. Reverse engineering (Opus) on the recompiled PowerPC code. One Sonnet review. Not game-checked:
no game was launched. Piece P0 of `UUID_IDENTITY_DESIGN.md` §13, for the save remap (C2, §6, decision D2).

Addresses are guest addresses. They were read in `recomps/wrexxial/HarmonyRecomp/generated/default` (Wrexxial
v0.6.0) and compared with `external/Harmony-of-Despair/generated/default`: all 26 functions cited here have identical
code in both (§5). The real saves read were the six copies under `recomps/wrexxial/` (`game`, `game_bhboot`,
`game_bhproof`, `game_bhstage`, `game_boss`, `game_v060_tag`). They are one file (same MD5), a development save:
every chapter is cleared and characters 1-11 have equipment. `game_fresh_v060` was not touched.

## 1. The file

- `savedata.dat` is 15,104 bytes (0x3B00), big-endian, with no checksum or header. It is the save model in memory, byte
  for byte. The model is at GameData `0x82933588` + 4120 = `0x829345A0`.
  - The load **8259CF98** reads 15104 bytes into the model (file read 82657128).
  - The only writer, **8259CC08**, checks the free space for 15104 bytes and writes them from the model (file write
    826573F0).
  - (Corrected 2026-11-30: these two were swapped here at first. `MOD_SAVE_DATA_DESIGN.md` §8b.1 has the evidence.)
  - The reset, **82224608**, sets every field below to its default. This makes it the field list: every range it
    resets is listed in §2. The few bytes it doesn't touch are listed in §2 as well.
- Below, `id` is a character id (1-16, the character def's +0x04), `c` = `id - 1`, `N` a chapter number (1-32) and
  `h` the difficulty (0 normal, 1 hard: GameData+4036, which many enemy functions also read).

## 2. Every field

Key column: **item** = an item id (`type base + index`, ITEM_SLOTS_SPEC §3); **char** = character id;
**chapter** = chapter number; **enemy** = enemy record index; **none** = holds no number that a registry hands out.

| Offset | Size | What | Key | Default (82224608) | Evidence |
|---|---|---|---|---|---|
| 0x0000 | 9 B | button map (a permutation of 0-8 in the real save) | none | table 0x821D471C, capped at 9 | 82224608 |
| 0x0009 | 1 B | an option | none | 0 | 82224608 |
| 0x000A | 2 B | untouched (0 in the real save) | none | — | — |
| 0x000C | 4 × u32 | four colours (ARGB words in the real save) | none | words from 0x821D4764 | 82224608 |
| 0x001C | 3 B | sound volumes 0-100 | none | table 0x821D4774 | 823DF8A0, 823F28C8 (sound reset) |
| 0x001F | 1 B | sound option | none | 0 | 823F28C8, 823F0158 |
| 0x0020 | 6 B | options 32-37 (signed small values; 35 defaults to -1) | none (see §4) | 3, 0, 2, -1, 3, 1 | options page 824244F0; byte 37: 82427BD8 / 82427EA0 |
| 0x0026 | 2 B | untouched | none | — | — |
| **0x0028** + c·60 | 15 × u32 per char | **equipped slots**: item ids, 0 = empty | **char** row, **item** value | 0 | MODDING_NOTES; 82224DD0, 8245B100, 823EF520/823EF5D0 |
| **0x03E8** + item | 8,331 × u8 | **inventory**: high nibble = copies, low nibble = flags (`0x13` = 1 copy, owned) | **item** (< 0x208B) | 0 | 82224608 (8331-byte loop), 82224DD0 (`id < 8331`, copies = byte >> 4) |
| 0x2473 | 1 B | untouched (padding) | none | — | — |
| 0x2474 | u32 | gold, capped at 99,999,999 (an achievement at 1,000,000) | none | 0 | 82459050, 82460F40, 82432928 |
| 0x2478 + c·4 | u32 per char | play time in seconds | char | 0 | 824132B0 (MOD_SAVE_DATA 8a.1 row B) |
| 0x24B8 + c·4 | u32 per char | a counter on the status page | char | 0 | 824132B0 (row C) |
| 0x24F8 + c·4 | u32 per char | a second counter | char | 0 | 82477D00, 824626F0 (row D) |
| 0x2538 + c·15 + k | 15 B per char | an equipment-menu list position per menu page `k` (a cursor, not an item id) | char | 0 | writer 823EB730 (value = the menu's list index at +484), reader 823EAC40 |
| **0x2628** + c | 1 B per char | **"equipment initialised"**: 0 makes the next selection give default equipment, then 1 | char | 0 | 82224DD0 |
| **0x2638** + c·200 + n·4 | 50 × u32 per char | **mastery** points, capped at 99,999. `n` = the item's **index within its kind** | **char** row, **item index** slot | 0 | 8245D008 → 823C8BE8 (§3.3) |
| 0x32B8 + c | 1 B per char | the quantity of the item in equipment slot 14, kept at most its inventory copies | char | 0 | 82224DD0, 8245B100 |
| **0x32C8** | u8 | **selected character id** | **char** value | 1, or 2 when GameData+19280 is set | 822244B0 (as GameData+17120), 82411980 (character select) |
| **0x32C9** + c | 1 B per char | colour choice 0-7 | char | 0 | 822244B0 (→ GameData+4034), 82411980, 82400140 (clamp 7) |
| 0x32D9 | 3 B | untouched (padding) | none | — | — |
| 0x32DC + 4·(2(N−1)+h) | s32[32][2] | high score, −1 = none | **chapter** | −1 | 82415780 (index `2(N−1)+h`), `modloader.clear_chapters` (game-tested) |
| 0x33DC + 4·(2(N−1)+h) | s32[32][2] | best time in hundredths, 600000 = none | **chapter** | 600000 | 82415780 |
| 0x34DC + 12(N−1) + 4·slot | u32[32][3] | music keys (FNV-1 of a cue name; slot 0 stage, 1 boss, 2 extra) | **chapter** | 0 | 823F27A8, 82593438; `savemusic.py` (`13520 + 12N`) |
| 0x365C + 3(N−1) + slot | u8[32][3] | music-key flags | **chapter** | 0 | same (`13913 + 3N`) |
| 0x36BC + 2(N−1) + h | u8[32][2] | cleared (unlocks the next chapter) | **chapter** | 0 | 8240A058 (loop over N = 1-32, index `2(N−1)+h`; 825926B0 only checks the chapter exists, else the flags read 0) |
| **0x36FC** | u8 | **last chapter**: a chapter number, not a list index | **chapter** value | 1 | 822244B0 (compares it with 82592710(i); unknown → the first stage's number), 82414908 |
| 0x36FD | 3 B | untouched (padding) | none | — | — |
| 0x3700 + 4·r | u32[256] | kill counts, capped at 999,999 | **enemy** record | 0 | 82247990 (`r = 8224B910(name)`, `r < 256`) |

In the real save:
- The equipped ids all have inventory bytes. For example, Shanoa (id 6) has slot 8 = 0x80D, glyph 0, and slot
  12 = 0x811; Maria (id 8) has spirits 0x871-0x873 in slots 8-11.
- 0x2628 is 1 for ids 1-11 **and 16**. Who set id 16 isn't known; it may have been an earlier test
  (id 16 is the base game's Axe Armor, CHARACTER_SLOTS_DESIGN §2).
- High scores sit at index 22 (chapter 12, normal) and 58 (chapter 30, normal).
- Kill counts are set at records 2 and 4.
- 0x32C8 = 1, and every mastery word is 0.

## 3. What keys each field, for the remap (C2)

### 3.1 Items (registry kinds of ITEM_SLOTS_SPEC)

Old id `o`, new id `n`, both `type base + index`:
1. **Inventory:** move the byte `0x3E8 + o` to `0x3E8 + n`, as a whole byte. The copies nibble and the flags nibble go
   together.
2. **Equipped slots:** in all 16 × 15 words at 0x0028, replace each word equal to `o` with `n`.
3. **Mastery:** only for kinds subweapon (type 5), glyph (9), spirit (10) and beast (11). Those are the only kinds
   8245D008 awards: its kinds 1/3/6/7 map to types 5/9/10/11 through the table at 0x821D4878 (+4·type).
   - The slot is the item's index within its kind: 823C8BE8 = id minus the kind's base.
   - The game keeps only indexes below 50. So: old index `i`, new index `j`; move word `[c][i]` → `[c][j]` for each
     character `c` that can use the item.
   - When `j ≥ 50`, the points are lost. The game would never award or read them either, so clear `[c][i]`.
   - When `i ≥ 50`, there is nothing to move.
   - **Which characters:** the slots of the four kinds share one 50-word row per character. So a row means "glyph i"
     for Shanoa but "subweapon i" for Jonathan. Moving one kind's slot must touch only the rows of characters who
     use that kind.
   - The item row's character mask (bit `1 << (id−1)`) says who can use it. Glyph/spirit/beast rows have it at
     +0x2E. **The subweapon row's mask offset isn't known** (ITEM_SLOTS_SPEC §3 "?"): look it up before C2 handles
     subweapon moves, or move subweapon mastery only for the characters whose equipped slots hold a subweapon.
   - The real save has no mastery, so this rule is code-read only.
4. **Equipment-slot quantity (0x32B8)** and **menu positions (0x2538)** hold counts and list positions, not ids:
   leave them.
5. **No other item ids** were found in the save. One **fixed id in code**: 82224DD0 starts by setting the copies
   nibble of item **0xAC** (weapon index 121, official) to 2 (`lbz/rlwimi/stb 1172(r3)`), every time a character is
   selected; the real save has 0x20 there. Official numbers never move, so the remap never touches 0xAC; a registry
   must never hand out 0xAC (it doesn't: official weapons are 0-144).
6. **Fill-in:** an id that a new numbering gives to an item that had none before gets a zero byte and no equip or
   mastery entries, as in §6 ("clear the bytes").

**The game's own clean-up (82224DD0):** every time a character is selected (82411980), each of its 15 slots is
checked:
- An equipped id whose item has no row in the loaded tables (823C8C40 < 0) is replaced by the character's default
  when the def marks the slot as required (def +712 + slot). Otherwise it is cleared.
- The same happens to an item with 0 copies.

So §6's "things that are off keep their bytes at their old numbers" holds for the **inventory**. A mod item
**equipped** by a character is unequipped as soon as that character is picked while the mod is off. Turning the mod
on again brings the item back to the inventory, but it is no longer equipped.
- C2 could keep the equipped ids of off items in `numbers.json` and put them back at the next start that has the
  mod on (only while the slot is still empty or a default).
- Or the Mod Loader can say "re-equip it" in a note. This is a C2 choice, not a blocker.

### 3.2 Characters (a future `character` registry, ITEM_SLOTS_SPEC §10c)

A moved character id `a` → `b` moves **nine** per-character rows and one value:
- the rows: 0x0028 (60 B), 0x2478 / 0x24B8 / 0x24F8 (4 B each), 0x2538 (15 B), 0x2628 (1 B), 0x2638 (200 B),
  0x32B8 (1 B), 0x32C9 (1 B). That is 290 bytes per character.
- the value: **0x32C8**, when it equals `a`.

Corrections to `MOD_SAVE_DATA_DESIGN.md` §8a.1 (owners decide; not edited here):
- It lists seven rows (288 bytes). It misses **0x2628** (it isn't an unused gap: it is the "equipment initialised"
  flag) and **0x32C9 + c** (the colour; not unused).
- **0x32C8** is the selected character's id.
- §8a's Nathan redirect (on hold) would need these two rows too, or Nathan's colour and his
  "initialised" flag would stay in `savedata.dat`. A zero flag only gives him his default equipment again, so it is
  harmless but visible.

Ids stay 1-16 (§8a.2). New characters get **12-15**: id 16 is the base game's Axe Armor (`player_default.def`,
hidden from the select list), and the equipment readers refuse an id ≥ 16 (CHARACTER_SLOTS_DESIGN §2). An id of 16 or more at 0x32C8, or one with no character-table entry (8245C6E8), falls back to the table's first
entry (822244B0 keeps only `id < 16`), so a saved id 16 isn't restored as the selection.

### 3.3 Chapters (chapter numbers by UUID, `identity.json`)

A moved chapter `a` → `b` (1-32) moves these:
- the high score and best time pairs (`h` = 0, 1);
- the music keys and their flags (3 slots each);
- the cleared pair.

The **last-chapter byte (0x36FC)** is rewritten if it equals `a`.
- A number that no installed stage has is reset by the game to the first stage's number (822244B0), so a stale
  value is harmless.
- The music keys are cue-name hashes, and editor and music-pack cue names carry no package number
  (`musicpack.py` cue names are the creator's). So only the row moves; the key value stays.
- 8240A058 also reads chapter **6**'s normal cleared byte (GameData+18142 = save 0x36C6) as a gate for the chapters
  after 6. A chapter moved onto or off number 6 changes that gate with its cleared byte; the remap moves the byte
  like the others.
- Clearing a number that a new chapter takes over: high score −1, best time 600000, keys and flags 0, cleared 0. These
  are the reset values; `modloader.clear_chapters` writes the same ones.

### 3.4 Enemy records (kill counts)

- A kill adds 1 to `0x3700 + 4·r`. Here `r` is the record index that 8224B910 finds by the enemy's name (FNV hash →
  the record map that 8224D090 builds).
- For a DLC package with a `data/enemy` folder, the records are `56 + (pkg − 1)·10 + i` (`DLC_99_AND_HODPATCH.md`
  P6). So an enemy package that moves from number `p` to `q` moves its 10 words by `10·(q − p)`.
- Packages above 20 index past 255, and the game drops those kills (`r < 256`).
- Level packages have no `data/enemy` folder, so they have no counters.

### 3.5 Nothing else

- No package number, mod number or text id is stored.
- Gold, play times, counters, options and the colour don't depend on any registry.

## 4. Not proven

- The meanings of option bytes 0x09 and 0x20-0x25, and of the four colour words, weren't traced to their screens.
  None of them is used as an index into item, character or chapter data in the functions read (824244F0 copies them
  into an options page). They're settings either way, so nothing for the remap.
- Counters C and D (0x24B8, 0x24F8): what they count. They're per character either way.
- The subweapon mask offset (§3.1 item 3).
- Who set 0x2628 for id 16 in the real save.
- The real save has no mastery, no music keys and no hard-mode records, so those rules come from code only. A C2
  game test (the design's "a game test with the user's OK") should cover:
  - a glyph's mastery moved;
  - a chapter's records moved;
  - an equipped mod item moved.

## 5. Confirmed on Wrexxial (piece C4 and DLC C4)

- **`DLC_99_AND_HODPATCH.md` C4 (save arrays) holds on Wrexxial v0.6.0 unchanged:**
  - the same reset (82224608), load (8259CF98, 15104 bytes) and writer (8259CC08, 15104 bytes);
  - the same chapter arrays stopping at 32, and kill counts u32[256] at +14080 ending at the last byte;
  - the real Wrexxial saves are 15,104 bytes.
  - The save can't grow. A chapter above 32 or an enemy record above 255 has nowhere to go.
- The 26 functions compared (asm identical in both codegens): 82224608, 822244B0, 82224DD0, 82411980, 8245D008,
  823C8BE8, 823C8C40, 82415780, 8240A058, 825926B0, 823EB730, 8259CC08, 8259CF98, 82477D00, 82478148, 823DF8A0,
  823F28C8, 824244F0, 8245B100, 8224D090, 8224B910, 82479490, 82414908, 82414380, 82592710, 8245C6E8. 82247990 and
  82459050 were read in Wrexxial's code only.
- **Build-plan piece C4 (mod stores by UUID)** needs nothing from `savedata.dat`. The stores are separate files keyed
  by UUID. The two save hooks its commit relies on (MOD_SAVE_DATA §2.2, §8b.8: the load 8259CF98 and the writer 8259CC08,
  both reached through job vtables) are at the same addresses with the same code on Wrexxial. Confirming that the
  dispatcher hook catches them (MOD_SAVE_DATA R8-e) needs the proxy's hook log in a game run, so it is still open.
- **Outside `savedata.dat`:** saved replays, `save:eplay%03d.dat` (lasting files beside `dchd_savedata`; written by
  8259DA80, read by 8259DE38, 0x300000 bytes; MOD_SAVE_DATA §8a.4, R8-c). If the replay buffer holds the online
  profile record (the current character's rows and the whole inventory, keyed like the save), the remap would need
  replays too. Still open. It doesn't block C2 for `savedata.dat`.
