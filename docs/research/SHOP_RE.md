# The lobby shop: how the list is built, buying, selling, and mod items (RE + proposal)

Static reading only, 2026-11-30 (Opus; no game run, no code changed). Source: Wrexxial HarmonyRecomp v0.6.0
generated code (`recomps/wrexxial/HarmonyRecomp/generated/Default/harmonyrecomp_recomp.N.cpp`, cited `recomp.N:line`).
Labels: **CONFIRMED** read in code; **INFERRED** follows from code but not read end to end; **RUN** needs a game check
(§6). The exe image is encrypted on disk, so its strings could not be searched. The shop screen was found from its
gold writes (the save's gold word, `game+13452` = `save+4120+9332`). Companion doc: `ITEM_EVENTS_RE.md` (item use and
pickups).

**Summary:** the shop has **no list file and no hard-coded list**. Each time a tab opens, the game walks every row of
the tab's item tables (base and DLC) and lists a row when four tests pass:

1. the current character can use it;
2. the row exists;
3. its **shop class** u16 is 1, or 2 when an unlock byte is set;
4. it has a name.

The price is a field in the row. So a mod item made through item slots shows up and can be bought **with no hook**,
as long as its row has shop class 1 and a price. The loader can write both.

---

## 1. The screen object (CONFIRMED)

The shop screen's methods sit together in recomp.19 (0x82432xxx-0x8243Bxxx). The constructor is `82438580`
(recomp.19:68763). Fields used below:

| field | content |
| --- | --- |
| +356 | the current tab, 0-7 |
| +360.. | per-tab cursor words; the cursor is `(90 + tab) * 4` |
| +396 | the scroll |
| +400..+412 | the **buy list**, a vector of global item ids (begin +404, end +408) |
| +444 | the inventory object purchases go to |
| +448 | sell mode; then the list shown is the vector at +500 (+504 / +508) |
| +528 | the dialog state (0 browse, 1 the count prompt) |
| +536 | the old gold, for the counter animation |

## 2. Building the list: `82435418(screen)` (recomp.19:61297, CONFIRMED)

It is called on a tab change (`82434BF8` stores +344 and calls it, via `824351A8`).

1. `r24 = (game+18142 != 0)`: the **unlock byte** = **Chapter 6 cleared on Normal** (§5). `r25 = game+4033`, the
   current character.
2. It clears the list (`82523E48(screen+400)`), then switches on the tab:

| tab | ids walked (base id .. base + row count) | extra test |
| --- | --- | --- |
| 0 | consumables 0x911 (2321) .. + `8246D6A8(useset)` | none |
| 1 | weapons 0x33 (51) .. + count | also builds the weapon-category filter at +416 (`823E0590(id)` → the table at 0x821CB3A8) |
| 2-6 | armor 0x227 (551) .. + count | `823C96C8(id)` (the armor kind from `8246E588`, plus 1) == 2, 3, 5, 4, 6 for tabs 2, 3, 4, 5, 6 |
| 7 | nine ranges in turn: subweapon 1551, soul 1651, darkmagic 1851, spell 1861, glyph 2061, spirit 2161, beast 2211, martial 2221, and the type starting at 8321 | none |

3. **For each id**, the tests run in this order:
   - `823C98B0(id, character)`: the character mask (canUse, `LUCK.md` §3);
   - `823C8C40(id) >= 0`: the row exists. Through `8246D740` this returns 0 for a base row, the DLC package for a
     row in a registered DLC table, and -1 when no table covers the index;
   - `823CA840(id)`: the **shop class** must be 1, or 2 when the unlock byte is set (0 = not sold);
   - the name: `823C8D50(id)` (text id) formatted by `823DC188` must not be empty.

   Then it pushes the id (`824B96F8(screen+400, &id)`). The order is id order, with no sort.
4. The row count `8246D6A8(table, dlc list)` is the largest of the base count and every registered DLC table's end,
   so rows the loader adds in a DLC table are walked like official ones. CONFIRMED (code). That the loader's mod
   tables are registered as DLC tables of their kind: `ITEM_SLOTS_SPEC.md` §7.
5. Afterwards: +440 = "list not empty", +392 = the count. Sell mode copies the vector at +500 (the inventory
   list, built elsewhere).

### 2.1 The row fields (CONFIRMED; game-record offsets, i.e. the pointer `8246D8E8(table, index, size)` returns)

| kind (type) | row size | **shop class** u16 (`823CA840`) | **price** u32 (`823C9C98`) |
| --- | --- | --- | --- |
| weapon (3) | 150 | +146 | +48 |
| armor (4) | 78 | +74 | +66 |
| subweapon (5) | 70 | +66 | +26 |
| consumable (13) | 58 | +54 | +44 |
| special (14) | 54 | none (not in 823CA840's switch: never sold) | +44 |
| soul (6) | 60 | none (the switch's default: **never sold**) | none: 0 |
| glyph (9) | 62 | +58 (table [0x8291D980]) | none: 0 |
| darkmagic / spell / spirit / beast | 62 | +58 (darkmagic via `8246E3B0`, spell or spirit via `8246EDE0`, beast via `8246E328`) | none: 0 |
| martial (12) | 60 | +56 (via `8246E8E8`, **base table only**, `ITEM_SLOTS_SPEC.md` §10d) | none: 0 |
| money (1) | | | a fixed table by index (for pickups) |

- `823C9C98` returns 0 for every kind without a price field. So a glyph, spell or other skill with shop class 1
  would be listed **for free** (souls can't be listed at all). Whether any official skill row has a nonzero class: RUN (check 3).
- A mod martial art can't be sold, because the game reads only the base martialartsset (§10d).
- Item-slots recipes write the table-row layout, whose offsets are shifted against these game-record offsets
  (`ITEM_SLOTS_SPEC.md` §5: "Offsets run 4 .. size + 3"). The loader converts. Check 4 confirms the mapping on one
  official row of each kind.

## 3. Buying: `82432928(screen)` (recomp.19:54971, CONFIRMED)

1. **Choose** (state 0, confirm pressed): item = `list[cursor]`. It refuses (sound 3) when gold (`game+13452`) <
   `823C9C98(item)` or the inventory already holds 9 or more (`82459238(screen+444, item) >= 9`). Otherwise it opens
   the count prompt (state 1).
2. **Count** (state 1, `823DF810` returns n in 1..9):
   - `82459050(screen+444, item, n)` adds n to the inventory;
   - gold -= price × n, clamped to 0..99,999,999, written to `save+4120+9332`;
   - reaching 1,000,000 gold calls `82227480(10)` (an achievement, INFERRED);
   - +540 / +541 = 1 and `82434480(screen)` refreshes the screen. A count of 0 cancels.
3. Nothing else is written. The save in memory changes (gold, inventory bytes), and reaches the disk at the next save
   commit (`MOD_SAVE_DATA_DESIGN.md` §8b.9 item 2 lists "shop" among the commits to observe).

## 4. Selling: `82438A78(screen)` (recomp.19:69527, CONFIRMED)

The same structure in sell mode:

- `82459188(screen+444, item, n)` removes n;
- gold += **(price >> 2)** × n, the same clamp;
- `8243B5A0` / `8243AD20` / `8243A600` rebuild the inventory list and the cursor.

So a sale returns a quarter of the price.

## 5. Per character, unlocks, online

- **Per character:** the character mask (`823C98B0` with `game+4033`) filters the list. The inventory and gold are
  the save's (one inventory byte per item id at save +0x3E8: `ITEM_SLOTS_SPEC.md` §10a). The 9-per-item cap is that
  byte's limit.
- **Unlocks:** only shop class 2, gated by the byte `game+18142`. There is no per-item unlock and no "found" test.
  **The byte is Chapter 6's "cleared on Normal" flag** (CONFIRMED by layout):
  - `game+18142` = save block (`game+4120`) + 14022. The save keeps clear flags as `u8[32][2]` at +14012, indexed
    `2(N−1) + h` (h 0 Normal, 1 Hard; `DLC_99_AND_HODPATCH.md` C4). 14022 = 14012 + 2·(6−1) + 0.
  - `822252D0` reads the same array as two 32-bit masks (Normal, Hard). It uses the pair at 14012 + 2i for chapters
    1-6, and **the Chapter 6 Normal byte for every chapter above 6**. 8240A058 / 8240B550 (chapter select) and
    82479998 test it too: it is the base game's "story beaten" flag, which also opens the DLC chapters.
  - So class-2 rows join the shop once Chapter 6, the last base chapter, has been cleared on Normal on this save. No
    direct store to +18142 exists because the clear code writes the array by index.
  - Online: the flag comes from each player's own save, so two players can see different shops.
- **Online (INFERRED):** the shop is a lobby screen that edits the local save only. No call in the buy/sell paths
  reaches the net send (`82441518`). Other players see a bought item only when it is equipped (the equipment packet).
  RUN check 6.
- **Thread (INFERRED):** a menu screen, so the menu/frame thread, the same as the `menu` event's footer hook. There
  is no player object in the lobby.

---

## 6. Proposal

### 6.1 The data way: an item-slots key `shop` (recommended; no proxy change)

```json
{"id": "sweet", "kind": "consumable", ...,
 "shop": {"price": 120, "unlock": "always"}}
```

- `price`: an integer from 1 to 99,999,999. It is the buy price; the game sells the item back for a quarter.
- `unlock`: `"always"` (shop class 1) or `"story_cleared"` (class 2: listed once Chapter 6 has been cleared on Normal
  on this save, §5).
- The Mod Loader writes the class u16 and the price u32 at the kind's offsets (§2.1, converted to the recipe layout)
  **after** the item's `set` lines. A `set` on those offsets in the same item is refused, the same rule as the text
  fields.
- Allowed kinds: weapon, armor, subweapon, consumable. Refused, with a reason, for special (the game never sells it),
  martial (base only), and the skill kinds (soul, darkmagic, spell, glyph, spirit, beast), which have no price field:
  they would be free. A later version may allow the skill kinds with `"price": 0` written explicitly ("free").
- With no `shop` key, the loader leaves the copied row's class alone. Note: a row copied from an official item that
  is sold keeps class 1 and **appears in the shop** at that item's price. The loader should write class 0 unless
  `shop` is given. **Recommended default: not sold.**
- The item's character mask (its existing field) decides who sees it, as for official items. Its text gives the name
  the list needs (test 4).
- Saves: buying stores the item in the save by its number, like every item (`ITEM_SLOTS_SPEC.md` §10a). The registry
  keeps the number stable on this PC. A save moved to another PC needs the remap that design already describes. No
  new save fact.
- Online: nothing to do. A purchase is local. A mod item must be in every player's mod set to be equipped online
  anyway (`needs`).

### 6.2 The script way: `shop_list` event + `hod.shop_add` (needs proxy hooks; only for dynamic shops)

Use it for stock that changes at run time: rotating stock, prices by progress, items tied to a mod's save data.

- **`shop_list`** (screen event, Lua and WASM): `(character, tab)` → nil, or `{add = {item, ...}, remove = {item,
  ...}}`. Hook **82435418 after**:
  - remove the ids by rebuilding the vector in place;
  - append each added id with the game's own push `824B96F8(screen+400, &id)` (copy the engine);
  - then set +440 / +392 as the function's tail does.

  `tab` is the tab number (0 consumables, 1 weapons, 2-6 armor kinds, 7 skills). Items are global ids or
  `{"item": uuid}` references resolved by the loader.
- **`hod.shop_add{item, price, tab = auto, character = nil, unlock = nil}`** (load or `stage_end` only, so it is set
  before the lobby): a declarative row the engine applies in the same after-hook with no script call (v0.7 A: lock-free
  declared answers; a busy mod lock can't empty a shop). `hod.shop_remove{item}` hides an item.
- **Price:** `hod.shop_add`'s price is served by a hook on **`823C9C98` before**, for registered mod ids only. The
  buy, the sell (÷4) and the list draw all read it there. 823C9C98 is also the money value of pickups (type 1), which
  mod ids never are, so the filter by id is safe.
- **Purchase notice:** `shop_buy` / `shop_sell` (non-blocking notifications: item, count, gold after). Hook
  `82459050` / `82459188` **only while 82432928 / 82438A78 is on the stack** (a thread-scoped flag set by hooks on
  those two). An answer to refuse a purchase is not offered: refusing would need the count prompt undone.
- **Threads:** the menu thread. Handlers run under the mod's lock with the `menu` event's rules (no player object;
  `hod.owned` reads the save inventory).
- **Online:** local only, as the shop. **Saves:** the purchase lands in the game's save; a mod that wants its own
  record uses `hod.store` (spec v0.22) from `shop_buy`.

The data way covers the request ("put their own custom items and equipment into the shop") on its own. The script way
is optional and can come later.

---

## 7. In-game checks (Wrexxial, offline; one online look)

1. **List rule.** Log 82435418's pushes per tab. Every id should pass the four tests of §2. Compare with the visible
   list (tab 0: the consumables you can buy).
2. **Unlock byte.** Read `game+18142` before and after clearing Chapter 6 on Normal: it should go from 0 to nonzero,
   and the class-2 rows (list them from the tables) should then appear in the shop.
3. **Skill rows.** Dump the shop class of every glyph / spell / subweapon row. Expected: 0 except some
   subweapons. Does tab 7 show anything?
4. **Offset mapping.** For one official sold row of each kind (weapon, armor, subweapon, consumable), find the price
   and class in the `.dat` file and confirm the +4 shift the item-slots recipes use.
5. **A mod item.** Install an item-slots consumable with `shop: {price: 120}`. It appears in tab 0 for the characters
   its mask allows, costs 120, sells for 30, stops at 9, and stays in the inventory after a save and reboot.
6. **Online.** Two machines in a lobby. A buys an item: nothing is sent (net send log), and B's view of A is
   unchanged until A equips it.
7. **Threads.** The thread id of 82435418 / 82432928 compared with the `menu` footer hook's.

## 8. Address summary

| address | what |
| --- | --- |
| 82438580 | shop screen constructor |
| 82435418 | build the buy list for the current tab (the hook point for `shop_list`) |
| 824B96F8 | vector push (list, &id) |
| 82432928 / 82438A78 | buy / sell (state machine: choose → count prompt → apply) |
| 823DF810 | count prompt result (1-9) |
| 823C98B0 | character mask test |
| 823C8C40 → 8246D740 | row exists (0 base, DLC package, -1 none) |
| 823CA840 | shop class u16 |
| 823C9C98 | price u32 (also money value) |
| 823C96C8 / 8246E588 | item UI category / armor kind (tabs 2-6) |
| 823E0590 | weapon category (tab 1 filter) |
| 82459050 / 82459188 / 82459238 | inventory add / remove / count |
| `game+13452` (= save+4120+9332) | gold; cap 99,999,999 |
| `game+18142` (= save+14022) | Chapter 6 cleared on Normal; gates shop class 2 |
| `game+4033` | current character |
