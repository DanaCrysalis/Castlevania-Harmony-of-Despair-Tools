# Nathan port: design review (CVHDmods Phase 8)

Status: **research only, nothing built.** Written 2026-11-23 from a static reading: no game run, nothing from Dana's
repo executed. Not for the current release.

This is the design review that `docs/research/CVHDMODS_PLAN.md` §3 (M4) asks for before any Nathan code. It sorts
every change Dana's Nathan makes into the user's four bins, in this order of preference:

1. **data**: game data the game already reads (a recipe that makes a file, served by the redirect, M1);
2. **patch**: a `.hodmod` memory patch;
3. **call**: the game's own function, called instead of reimplemented;
4. **proxy**: native code in the HoD proxy, entered through a 14-byte jump at a game function's entry (last resort).

Nathan adds a fifth place the other three ports did not need: **module**, the code of Nathan's own game module
(`dllTest12`), compiled on the player's machine by the clone kit (plan §3, "Code modules"). It is native code, but
it is built from our source and the player's own Simon DLC, never shipped as a binary. Where a piece of Dana's exe
code can move into the module, the proxy gets smaller.

Source snapshot: `work/cvhdmods_dl/x/CVHDmods-main/` (shortened to `dana/`). `dmg.cpp` means
`dana/mods/nathan/src/nathan_dss_damage.cpp`, `dss.cpp` means `dana/mods/nathan/src/nathan_dss.cpp`, and `tools/`
without our prefix means `dana/mods/nathan/tools/`. Our files are `tools/hodlib/...`, `tools/hodproxy/...`.

Tags: **[src]** Dana's source says or does it. **[RE]** must be found in the recompiled code before relying on it.
**[game]** only an in-game test can settle it.

Terms from the earlier reviews (`SHIELD_ROD_PORT.md`, `FAMILIARS_PORT.md`, `GLYPHS_PORT.md`) are reused. User
decisions that shape this port (plan §10.1): **no package** for Nathan; new item rows go in a new
`<set>_dlcNN.dat` served by a `content:` redirect row inside an official package the mod needs; sounds in the mod's
own XACT bank; Python ports only, no helper programs; CotM audio was deferred.

---

## 1. Summary

- **What it is.** Nathan Graves as a 12th character (ID 12): Simon (8-bit)'s module rebased to `0x836C0000` and
  patched, CotM's Dual Set-up System (10 Action + 10 Attribute cards, all 100 pairs), Card Swap, the Hunter Whip and
  the Tackle (`dana/mods/nathan/README.md:1-12`; `mod.json:4-6`). Dana's state: playable, "many pairs untested",
  online harness-tested only (`mod.json:6`; `docs/NATHAN_RELEASE_CHECKLIST.md:6-35`).
- **Most of the bytes are data; most of the logic is module code.**
  - **Data (bin 1): 16 items**: the character record, weapon and card rows, text, every sprite (from the player's
    CotM ROM and HoD files), menu art (Dana's own portrait), card icon, voice banks, the rebased module file itself,
    equipment permission bits, the Tackle row, enemy drops and Hard boss chests (§2.1-2.2).
  - **Module (clone kit): Dana's 16 module overrides plus all the DSS logic** in the guest headers
    (`dss.cpp:99-326`; `nathan_*_guest.h`). About 90 % of Nathan's code already lives in the module in Dana's build
    and stays there. This review moves up to 7 of Dana's exe-side pieces into the module too (3 own overrides and
    4 hub handlers, §2.3).
  - **Proxy (bin 4): 12 to 16 hooks for feature `nathan-dss`**, against Dana's 25 registrations (17 own exe
    overrides + 8 hub handlers, `dmg.cpp:128-760, 766-773`). Plus the shared `card-icon` feature (6 hooks, with
    Familiars) and possibly a guest copy of Familiars' hurt-box cache (§4).
  - **No memory patch (bin 2)** in the exe is confirmed. Dana's 12 module byte patches become part of the module
    file recipe (they patch our own new file, not the game).
- **Biggest risks** (§7): the player needs the **clone kit** (Wrexxial's release zips + MSVC) to play Nathan at all;
  **hosting a character without a package** (a second `.def` inside Simon's package folder) is untested; the weapon
  rows have no free official table to live in; the **823D2648 draw hook** is the hottest function in the game;
  **CotM audio** (`gba-m4a-render`) can't be matched byte for byte against agbplay; the Uranus summons need a
  **Thumb/ARM tracer** (CotM is ARM7TDMI, not MIPS).

---

## 2. Every change Dana makes, sorted into bins

"Input" says where the bytes come from: **CotM** = the player's USA ROM (resources, never shipped), **HoD** = the
player's own game files (Simon's DLC package `2DFBA400...58`, number 15 on this install), **Dana** = Dana's own work
(numbers, text, drawings, code; carried with permission).

### 2.1 Dana's package 17 (`mod.json:10-29`) and where each file goes without a package

Dana clones Simon's package as character 12 (`tools/make_nathan_package.py:51-73`). We get no package
(plan §10.1), so every file below is an M1 **new file inside Simon's package folder**, served by `content:` rows,
the way option 1 serves `<set>_dlcNN.dat` (plan §10.2). Simon's package folder on this install holds `package15.dat`,
`weaponset_dlc15.dat` (one row, first index `0x8F`), `weaponskillset_dlc15.dat`, menu art `*09.dds`, sprites,
`dllSimon.dll`, `player_simon.def`, `VX_CIMON`/`VXJ_CIMON` banks and `textres15_*` (read from
`recomps/wrexxial/game/user/.../2DFBA400...58/`). It has no soul table and no icon sheets. **Whether the game takes a
second `.def` from one package is the first spike** ([game], Q1).

| # | Dana's file | What it does | Bin | Our version | Input |
| --- | --- | --- | --- | --- | --- |
| D1 | `data/player/player_test12.def` | Simon's def with ID 10 -> 12 (+4), text ids moved to package 17 (+0x08/+0x0C/+0x10: high byte = package x 4), internal name `Simon` -> `Test12` at +0x6C, which names the module `dllTest12.dll` (`tools/make_nathan_package.py:64-72`); slot flags `|0x3300 &~3`, starting cards Mercury/Salamander at +0x60, Card Swap in slot 1, the collection list at +0x8C (mode 1, 20 card items) (`tools/nathan_cards.py:320-332`) | 1 | new recipe **`def-clone`** (a `def-field` sibling: clone a record from an official package's def, then set fields): source `dlc:15/data/player/player_simon.def`, sha-pinned; text ids use the **host** package's number (15 here, not 17), filled in by the loader | HoD + Dana (values) |
| D2 | `data/item/weaponset_dlc17.dat` | 2 WEPN rows from `0x91`: Hunter Whip (item `0xC4`, Simon's whip timing, sprite ids `0xF0-0xF2` in character slots 10 and 12, mask `0x800`) and the Card Swap utility row (`0x92`, item `0xC5`, no stats or sprite) (`tools/nathan_whip.py:27-33`; `tools/nathan_cards.py:308-319`) | 1 | `table-row` (exists, `tools/hodlib/recipes.py:21-30`) from Simon's row, 2 rows, first `0x91`. **Host problem:** Simon's package already has `weaponset_dlc15.dat` (first `0x8F`; `0x90` is package 16's), and a package holds one table per kind under its own number (option-1 test, plan §10.2). See Q2 | HoD + Dana |
| D3 | `data/item/soulset_dlc17.dat` | 21 SOUL rows, global souls 90-110 (items `0x6CD-0x6E1`; row 101 is a retired placeholder). Text `0x440D0000|i` / `0x440E0000|i`, permission `0x800`, type 14 (RB) or 3 (passive), icon at +0x34, chest rank/weight at +0x36/+0x38 (all ranks 0) (`tools/nathan_cards.py:241, 285-307`; config `card_chests`) | 1 | `table-row`, 21 rows, first 90, as **`soulset_dlc15.dat` in Simon's folder** (Simon has no soul table, so option 1 fits). Needs `MAX_TABLE_ROWS` raised from 16 (`recipes.py:62`) to 32. Text ids with the host's number (`0x3C` for 15) | Dana (rows are built from scratch) |
| D4 | `data/text/textres17_{de,en,es,fr,it,ja}.txrc` | name and biography (Simon's text renamed, `tools/make_nathan_package.py:108`), whip and Card Swap (groups 0/1), 20 card names (group 13), card rules + 100 pair descriptions (group 14), Tackle (13/14) (`tools/nathan_cards.py:266-283`) | 1 | `text-add` (exists) appending to **Simon's `textres15_*`** at the next free indexes; the rows and def above name those indexes. All Dana's text, carried | Dana |
| D5 | `data/opd/player/nathan/p_nathan.opd` + pages + COL | Nathan's body from ROM table `0xDEA88` (128 resources), palettes at `0x456464`, timing 59.7275 -> 60 Hz, slot map on Simon's `p_simon.opd` template (`tools/nathan_rom_animations.py:1-35`; `dana/core/tools/cotm_extract.py:53-63`); dive kick poses from Dana's own PNGs (`art/dive_kick/`); body/effect palette split (`tools/nathan_palette_layers.py`) | 1 | new resource recipe **`cotm-nathan-body`** (§3), template `dlc:15/.../p_simon.opd`. New files under `data/opd/player/nathan/` in Simon's folder | CotM + HoD + Dana (slot map, dive kick art) |
| D6 | DSS layers and effects in the same folder | fire-whip slots (`tools/nathan_firewhip_assets.py:1-35`), all other DSS art with its own weapon COL bank (`tools/nathan_all_dss_assets.py:1-4`), Salamander, Mercury, the 20 Card Swap illustrations (LZ77 at `0x66CFEC`, palettes `0x66D03C`, `tools/nathan_card_swap_assets.py:21-35`), Uranus summon art (resources 80-89) | 1 | one recipe **`cotm-dss-art`** with several outputs, run after D5 so frame numbers line up; it also writes the frame map the module and proxy read (§5) | CotM + Dana |
| D7 | `data/opd/weapon/wp/p_wpf0-2.opd`, `f_wpf0.csr`, `c_wpf0.col` | invisible whip sprites keeping Simon's whip hitboxes and timing; DSS clips 2-31 hold the per-pair whip geometry (`tools/nathan_whip.py:1-16`; `tools/nathan_whip_hitboxes.py`; `dmg.cpp:446-447`) | 1 | recipe **`nathan-whip-sprite`** from `dlc:15/.../p_wpaa-ac.opd`; hitbox numbers are Dana's | HoD + Dana |
| D8 | `data/menu/chara_SEL11`, `g_face11`, `ui_chara11`, `ui_face11.dds` | menu textures cut from Dana's hand-made portrait, laid out like the other characters' panels (`tools/make_menu_art.py:1-16`; `tools/make_nathan_package.py:89-97`) | 1 | recipe **`menu-art`** (port of `make_menu_art.py`): portrait carried (`art/menu/nathan_menu_art.png`, Dana's), reference panels read from the player's files | Dana + HoD |
| D9 | `data/item/icon/icon17_*.dds` | all four icon sheets, the sub sheet with CotM's card-drop sprite in cell 80; needed because the game takes all four from the highest-numbered package that ships any (`82595678`, `tools/nathan_card_icons.py:1-13`) | 1 | **not a package copy.** No installed official package ships icon sheets, so the game uses the base `icon00_*`. Recipe **`icon-cells`** edits the base `data/gimmick/icon/icon00_sub.dds` by M1, one ordered stack with Familiars' cell 81 (FAMILIARS_PORT #3, R2). [RE] the fallback to the base sheets when no package has any | CotM (sprite) + HoD |
| D10 | `data/sound/VX_NATHN`, `VXJ_NATHN` (.xsb/.xwb) | 22 cues `VX_NAT_S###` / `VXJ_NAT_S###` (jump, whip, DSS, summons, grunts), categories 23 (voice) / 9, volume 90, 48 kHz stereo PCM16 from agbplay; ~5.1 MB of the 16 MB heap (`tools/nathan_audio_assets.py:13-54`; `mod.json:25`) | 1 | **`gba-m4a-render`** (new, §3) + `xact-bank-from-pcm` (`tools/hodlib/xact.py`). New files in Simon's folder: the module's bank-path override returns `\data\sound\VX_NATHN` relative to its package (`dss.cpp:321-323`; `nathan_audio_guest.h:13-14`). **Fix:** render mono at 24 kHz (GBA sources are low-rate), about a quarter of the heap; [game] listen check | CotM + Dana (cue list) |
| D11 | `data/player/dllTest12.dll` | Simon's `dllSimon.dll` rebased to `0x836C0000` (`dana/core/tools/xexrebase.py`), sha `e29700f6...`, then 12 byte patches: a new `.nathan` code section (336 bytes of Dana's own PPC: hold-to-spin), sprite path `nathan/p_nathan.opd`, motion table bytes, vtable entries 86/143/144, character id `li r3,12`; result sha `73d4b527...` (`dana/mods/nathan/data/nathan_module_patches.json`) | 1 + module | recipe **`xex-clone`** in the loader: our `enemyclone.clone` rebase (`tools/hodlib/enemyclone.py:384-470`) must give Dana's rebased sha, else port `xexrebase.py`; patches applied with their original-bytes sha checks. The file goes in Simon's folder; its host library is built by the clone kit (§2.3, §4.4) | HoD + Dana (patch bytes) |
| — | `000info/package17.dat` | package marker | **drop** | no package | — |

### 2.2 Edits outside the package (`mod.json:30-37`)

| # | File | What it does | Bin | Our version | Input |
| --- | --- | --- | --- | --- | --- |
| D12 | `guardset.dat` + DLC 02/03/04/07 `guardset_dlcNN.dat`; `subweaponset.dat` + DLC 02/04 | OR `0x800` (Nathan) into every row whose permission mask has the hunters' bits: guard rows 78 bytes, mask at +0x14, `0x21C`; sub-weapon rows 70 bytes, mask at +0x22, `0x18` (`tools/nathan_equipment_access.py:17-29`) | 1 | new recipe kind **`table-bits`** (set bits in rows matching a mask test), M1 on base files, `dlc:NN` rows for DLC files, each `enabled_if` that DLC is installed. Dana globs every DLC table (`:28`), so package 16's `subweaponset_dlc16.dat` would be included on a player who has it: our manifest lists the packages explicitly | HoD + Dana |
| D13 | `data/player/martialartsset.dat` | Tackle appended as Martial Art 11 (item `0x8B8`), Richter's Tackle row with Nathan's text and mask. The game reads Martial Arts only from the base table (`8246E8E8`; `tools/nathan_card_drops.py:14-17`) | 1 | **`table-row` "append" mode** (new): append rows to an existing table and raise its count, instead of making a new table | HoD + Dana |
| D14 | base `textres_*.txrc` | Tackle name and description (`mod.json:34`) | 1 | `text-add` (exists). Dana also writes the Tackle into the package text (`tools/nathan_cards.py:280-281`): keep the one the Tackle row's text id names, [RE] | Dana |
| D15 | `EnemyParam.dat`, `EnemyParam07.dat` (DLC 07) | 15 cards on base enemies at 25/1000 (Cockatrice 5/1000), Mercury also from Hellmont (`DLL_FuSimon`) in DLC 07 (config `enemy_cards`) | 1 | `enemy-drops` (exists, `recipes.py:44-50`). Shares `EnemyParam.dat` with Familiars (no common enemy). Dana's originals file is not needed (runtime only) | HoD + Dana |
| D16 | Hard boss chests: base `stage00_01/02/05/07/08_set_hard.dat`; DLC `stage00_04` (01), `00_03` (02), `00_09` (03), `00_10` (04), `00_11` (07) | five cards at weight 100 (Saturn, Unicorn, Uranus, Black Dog, Pluto, each twice) (config `boss_chests`) | 1 | `chest-items` (exists, canonical order, `recipes.py:8-20`); DLC files by `dlc:NN`, `enabled_if`. Build from the config: `mod.json:36` lists `stage00_00`, which the config doesn't use (stale). Our canonical order sorts Nathan's category-6 cards by index, so before the familiar cards, not "appended last" as Dana's: different bytes from Dana's, same game behaviour | HoD + Dana |
| D17 | Dana's install copies, backups, recomp rebuild, `setup_nathan.py` | `tools/setup_nathan.py:12-21`, `build_nathan.py:45-52` | **drop** | the Mod Loader does all of it: resources, recipes, redirects, clone kit build | — |

### 2.3 Dana's 16 module overrides (`dss.cpp`) and the guest headers

All of these stay **module** code: an extra source compiled into the clone's host library, the way the Enemy
Maker adds `hodai_engine.cpp` as strong definitions over the generated weak functions
(`tools/hodlib/enemymodule.py:455-483`). The generated header path Dana includes (`dss.cpp:3`) is what our build
produces.

| # | Guest function | What it does | Ours |
| --- | --- | --- | --- |
| K1 | `836D0000` alloc | allocates 8192 bytes instead of 844, inits DSS, summons, projectiles, net state, writes Nathan's vtable `0x836C28E8` (`dss.cpp:124-137`; `nathan_dss_state.h:10,16`) | module |
| K2 | `836D00F8` level init | resets per life; MP regen to Yoko/Charlotte's rate (`dss.cpp:144-155`) | module |
| K3 | `836D11B8` motion table | keeps the table pointer for the DSS clip remap (`dss.cpp:157-162`) | module |
| K4 | `836D1FC8` player update | the DSS: input, RB, Card Swap, casts, MP drain, summons, Saturn shots, projectiles, sounds, online announce/replay (`dss.cpp:164-250`) | module |
| K5 | `836DBEF8` motion set | paid swings, projectiles, Mercury+Unicorn heal, swing sound (`dss.cpp:252-278`) | module |
| K6-7 | `836DC9A0`, `836D7C50` | speed scope for boots (Pluto+Griffin, Jupiter+Cockatrice) (`dss.cpp:282-289`) | module |
| K8-10 | `836D3670` STR, `836D36B8` INT, `836D3790` LCK | pair stat bonuses (`dss.cpp:291-316`) | module |
| K11-12 | `836D1358`, `836D1378` | voice bank paths; Simon's voice callback silenced (`dss.cpp:321-326`) | module |
| K13-16 | `836D4638`, `836D16C8`, `836D17A8`, `836D18B8` | the Tackle as command 0 / state 37 (`dss.cpp:99-122`) | module |
| K17 | guest headers | `nathan_dss_guest.h`, `_state.h`, `_combinations.h` (48 KB together), `_projectiles_guest.h` (24 KB), `_uranus_guest.h`, `_progress_guest.h`, `_card_swap_guest.h`, `_tackle_guest.h`, `_audio_guest.h` | module source, shared with the proxy feature where both need it |

**Moved from Dana's exe code into the module** (fewer proxy hooks; each needs an [RE] check and a [game] test):

| # | Dana's exe override | Why it can move | Ours |
| --- | --- | --- | --- |
| X1 | `824823A0` / `824827F0` hub handlers for Nathan's colliders (`dmg.cpp:45-78, 536-604`) | Nathan's colliders get a copied vtable whose slots +0x1C/+0x24 Dana points back at the shared functions, then catches by tag (`nathan_uranus_guest.h:112-117, 148, 230`). Point those slots at **guest stubs in the `.nathan` section** instead, whose host bodies are module overrides (the handlers' code, unchanged). The module already calls exe functions through the dispatcher (`dss.cpp:27`) | module; 2 stub functions added to D11's patch list and to the codegen function list (as `enemymodule.shifted_overrides` does, `enemymodule.py:319`). Fallback: the proxy's `AllocateThunk` thunks, as Familiars and Shield Rod use (`tools/hodproxy/features.h`, kThunks) |
| X2 | `82451AA8` physical DEF (`dmg.cpp:84-95`) | the exe getter calls the player vtable at +0x314 (Dana's own byte check `82451B08: 816b0314`, `data/nathan_game_reads.json`), which for Nathan is the module's `836D3700` (vtable word `836C2BFC`) | module override of `836D3700`, [RE] that the getter's later terms (armor, CON/2, buffs) don't need the multiplier applied after them |
| X3 | `82452658` STR / attack value (`dmg.cpp:647-651`) | it calls vtable +0x30C (`82452684: 816b030c`), Nathan's `836D3670`, already overridden (K8) | fold `AttackBonus` into K8; same [RE] about order |
| X4 | `8246C408` weapon flags (`dmg.cpp:148-160`) and `8246F5C0` whip hit setup (`dmg.cpp:469-482`) | both only capture the whip hit's base flags (+176) and damage (+364) for `RefreshWhip`, which K4 already runs every update (`dss.cpp:242`; `nathan_dss_guest.h:143-164`) | capture them in `RefreshWhip` when the hit object is new. [game] whether the first frame of a swing resolves before K4 runs |
| X5 | `8246D8E8` generic row lookup (`dmg.cpp:744-760`) | gives Pluto+Golem's half-cost sub-weapons by copying a 70-byte row on **every** table lookup, walking the entity table each time (hot) | refund half the MP after the native update in K4, which already keeps the MP before it (`dss.cpp:232, 237`). Difference: a throw that costs more than the MP left isn't allowed at half cost; minor |

### 2.4 Dana's 17 exe overrides and 8 hub handlers that stay in the exe (bin 4 unless noted)

Fingerprints are Phase 0c's (`work/proxy_spike/static/phase0c_out.txt:4-46`): every function below fits the 14-byte
jump.

| # | Guest | What Dana does | Bin | Ours |
| --- | --- | --- | --- | --- |
| E1 | `8244CA98` spawn event, hub 10 | queue a remote Nathan's "NA" "TH" event on this machine's copy (`dmg.cpp:34-44, 77`); sending is a game call from the module (`dss.cpp:19-28`) | 4 | hook, order 10 (Familiars 20, Shield Rod 30 in `features.h`) |
| E2 | `824476B8` owner draw, hub 10 | sets a per-thread draw scope for Nathan's body sprite (`dmg.cpp:175-183`) | 4 | hook, order 10 (outermost). **Also draws the extra layers after `next`** (projectiles, summon art, Card Swap cards, shadow echo; today inside E3, `dmg.cpp:317-420`), as Familiars and Shield Rod draw theirs, so the hot E3 only remaps |
| E3 | `823D2648` sprite frame draw | for Nathan's body: remaps the frame (summon body, Mars/skeleton frames), sets pulse palette rows, swaps in the effect palette, then draws every extra layer (`dmg.cpp:273-421`) | 4 | hook, **hottest function in the game**: an early exit unless E2's scope names this sprite. Only the frame remap and palette row stay here. [RE] whether the remap can become clip data (extra animations in D5 that K4's motion table points at, `nathan_dss_guest.h:165-182`); then E3 goes away |
| E4 | `82412880` character select, `823D7170` palette lookup | costume 8 uses palette row 96 instead of 7 for Nathan, in the preview and in portraits (`dmg.cpp:187-211`) | 1 (if [RE]) else 4 | if D5's COL can keep Nathan's costume 8 at row 7 (the pulse rows elsewhere), both hooks and E3's `alternate` branch go away. Dana's reason for row 96 isn't written down: [RE] |
| E5 | `8245BCA8` heart pickup + `8244E3C8` MP gain | Venus+Manticore doubles heart MP, scoped to the heart path (`dmg.cpp:117-146`) | 4 | **one hook** (`8245BCA8`): MP before and after `next`, then call `8244E3C8` once more with the gain (bin 3 inside). The popup shows two numbers; minor |
| E6 | `824699B8`, `82469D18`, `823D31C8`, `823D4098` | remap whip clips 0/1 to the pair's clip 2..31 during the weapon's animation start and collision query (`dmg.cpp:423-467`) | 4 | 4 hooks as Dana, or 2 (`823D31C8`/`823D4098` only) if the module can mark the weapon's sprite instance from K4 so no scope is needed, [RE]. `82469D18` is also Shield Rod's guard-rectangle getter (its S4, called, not hooked) |
| E7 | `823C90C0` item description | Attribute Card text shows the pair with the equipped Action Card (`dmg.cpp:486-498`) | 4 | hook (menu, cold) |
| E8 | `823E4AB0` menu footer | "LV. n" / "MP n" for Attribute Cards (`dmg.cpp:508-533`) | 4 | hook (menu, cold) |
| E9 | `823ED2E0` Martial Arts page | input row for the Tackle: the exe table covers 11 base arts only (`dmg.cpp:692-721`) | 4 (2?) | hook; [RE] whether the table in `823ED320` has room for a 12th row (then a guarded `host-rva` patch). Low priority: cosmetic |
| E10 | `82484918` contact callback | Pluto+Cockatrice ignores contact; projectile hits; Uranus heal once per target per wave (`dmg.cpp:605-645`) | 4 | hook |
| E11 | `8245D008` mastery award | Pluto+Mandragora +20 % sub-weapon mastery (`dmg.cpp:724-739`) | 4 | hook (Glyphs only calls this function) |
| E12 | `8245D9A0` status summary, hub 10 | menu DEF/ATK/STR/INT/LCK under Venus and other pairs (`dmg.cpp:99-115`) | 4 | hook, order 10 (Shield Rod 30, Arma Custos 61) |
| E13 | `8244BF10` incoming damage, hub 20 | Neptune resistances, Jupiter shields, Pluto invulnerability, Unicorn heal de-dup (`dmg.cpp:652-691`) | 4 | hook, order 20 (after Shield Rod's 10) |
| — | X1-X5 above | collider prepare/attack, DEF, STR, flags, hit setup, row lookup | module | no exe hook |

### 2.5 Core pieces Nathan depends on (`mod.json:9`)

| # | Piece | Dana | Ours |
| --- | --- | --- | --- |
| C1 | Enchanted/RB row card icon | `core/runtime/equip_card_icon.cpp` (6 overrides, characters 2 and 12, `:15, 44-45`) | the `card-icon` feature planned with Familiars (FAMILIARS_PORT #28-29, Q6): on when either mod is on. Same decision for both mods |
| C2 | Enemy hurt boxes for DSS targeting | Familiars' shape observer fills a guest table; the exe writes its address into Nathan's block at +8176 every player update (`core/runtime/hurt_record_guest.h:1-30`; `nathan_dss_combinations.h:15-26`) | **first try bin 3 in the module:** walk the game's entity table (`*(0x8291D9F0)+0xAC`, enemies have type flag 4, as `FindDssTarget` already tests) for enemy centres. Dana dropped the collision-list walk for racing other threads (`nathan_dss_combinations.h:6-11`); the entity table is what `EntityOf` and `8246D8E8`'s handler already read from the game thread. Fallback: Familiars' cache (`tools/hodproxy/familiars.h:245-310`) copied into a guest block (`hub::block()`) and published by a player-update handler at order 5 |
| C3 | Collision lock + request guard | `core/runtime/hod_overrides.cpp` | `hubcore.h` (exists): listed by `nathan-dss` too, since the module registers areas from the player update |

### 2.6 Generated headers (`mod.json:56-65`)

| Header | Holds | Ours |
| --- | --- | --- |
| `nathan_dss_balance.h`, `nathan_dss_menu.h` | Dana's config (`config/nathan_dss_balance.json`): MP scale, pair growth, costs, menu MP table, crash costs | module: compiled in from the carried config. Proxy: the menu MP and crash-cost tables go into `nathan-dss.dat` (§5) |
| `nathan_dss_assets.h`, `nathan_all_dss_assets.h`, `nathan_salamander_assets.h`, `nathan_card_swap_assets.h`, `nathan_tackle_assets.h` | frame numbers and layouts the art builders hand out | written by `cotm-nathan-body` / `cotm-dss-art` on the player's machine: as headers for the module build (never shipped: they are built where they are compiled) and as `nathan-dss.dat` for the proxy, from one run, checked to agree (as `resrecipes._agree` does, `tools/hodlib/resrecipes.py:143`) |
| `nathan_uranus_assets.h` | summon ticks, particles, cores from the ARM trace | `cotm-summon-trace` output (§3), same two forms |

CotM table values Dana writes as constants (Mercury STR/MP rows, Venus drain, elements; `nathan_dss_state.h:20-34`)
are Dana's numbers in the source: carried as they are.

### 2.7 Game functions Nathan calls (bin 3, kept) and fixes while porting

Kept: positional sound by cue `82239218` (`nathan_audio_guest.h:30`), collider heap `825FC4B0` + init `82481D60`
(`nathan_uranus_guest.h:105-111`), area submit `82484180`, resolve and overlap probe `823C4E00` (`dmg.cpp:570-595`),
spawn event `8244CA98`, whip attack `8245D178`, physical attack `824519C8`, INT `824526D0`
(`nathan_uranus_guest.h:77-101`), sprite lookup `823D2520`, draw `823D2648`, game object `82223348`, local player
`8245CCE8`, item row queries `823C96C8`/`823C98B0` (`nathan_card_swap_guest.h:32-33`), terrain probe `823C2340`
(`nathan_projectiles_guest.h:285`), `82459868` (`nathan_tackle_guest.h:55`).

Fixes (Dana allowed them; the same list as the other reviews):
1. **No `thread_local`** anywhere (memory rule; it crashed the game at boot in the proxy). Dana has four:
   `dmg.cpp:118, 164, 424` and `nathan_dss_guest.h:71` (`replaying`, module side). The draw and weapon scopes become
   one plain global owned by the game thread (checked by thread id); `replaying` becomes a field in Nathan's player
   block, since the replay is per player update.
2. **`Alive` tests `stats+308 == 0`** (`nathan_dss_guest.h:126-129`). Dana found that field is not death and that it
   cut Arma Custos short (GLYPHS_PORT §6.2). Use HP > 0.
3. **`SummonHeal` writes HP and shows the popup itself** (`nathan_uranus_guest.h:154-169`). Use the game's recovery
   `8244E268`, as the Familiars and Glyphs ports do.
4. **MP is written directly** (`dss.cpp:196-198, 210`): the same open question as Shield Rod's `Cast` and Familiars
   Q5 (the game's MP spend).
5. **`MagicPower` copies the spell rule** (`nathan_uranus_guest.h:89-94`): call `82533878` if its arguments allow a
   free base power (Shield Rod's `MagicPower` fix).
6. **One helper set** shared with the other features where the proxy needs them (`Entity`, `PlayerComponent`,
   `Read`/`Write`): the proxy features already have their own (`glyphs.h`, `familiars.h`).

---

## 3. Recipes and converters needed

The CotM source: `{"id": "cotm", "kind": "gba-rom", "accept": [{"game_code": "AAME", "sha256": ...}]}` (plan §4.3;
reader `GbaRom` exists, `tools/hodlib/dumps.py:714-731`; Dana checks SHA-1 `d661b01e...c522`,
`cotm_extract.py:32`). **Take the whole ROM into `raw/cotm/rom.gba` (8 MB)**: the trace runs code from anywhere in
it, and Dana's effect-record finder scans ranges (`cotm_extract.py:185-198`). Every scan Dana does becomes a fixed
offset for the USA ROM in our converter (Glyphs did the same for OoE palette pointers).

| Kind | New? | Inputs | Outputs | Notes |
| --- | --- | --- | --- | --- |
| `def-clone` | new (`recipes.py` family) | `dlc:15/data/player/player_simon.def` | D1 | fields from the manifest; text ids get the host package number from the loader |
| `table-row` | exists | Simon's weapon row; nothing for souls (rows from scratch: needs a "blank row" mode) | D2, D3 | `MAX_TABLE_ROWS` 16 -> 32 |
| `table-row` append mode | new | base `martialartsset.dat` (Richter's row) | D13 | raises the table count |
| `table-bits` | new | base and DLC guard/sub-weapon tables | D12 | match `(mask & test) != 0`, OR the bit; idempotent |
| `text-add`, `enemy-drops`, `chest-items` | exist | as §2 | D4, D14, D15, D16 | |
| `xex-clone` | new (loader, with `enemyclone`) | `dlc:15/data/player/dllSimon.dll`; Dana's patch list (carried) | D11 | rebased sha must equal Dana's `e29700f6...` before patching |
| `cotm-nathan-body` | new | `raw/cotm/rom.gba`; `dlc:15/.../p_simon.opd`; Dana's slot map and dive-kick PNGs | D5 + frame map | port of `nathan_rom_animations.py` with `cotm_extract.sprites` (OAM parts: 8-byte records, shape/size table, flip bits, 16-colour banks, `cotm_extract.py:33-36`); writes with our `hodlib/opd.py`. Pattern: `sotn_sprites.py` |
| `cotm-dss-art` | new | ROM; D5's output | D6 + frame map | ports of the five DSS art builders and `nathan_palette_layers.py`; BIOS LZ77 (`nathan_card_swap_assets.py:8-20`) |
| `cotm-summon-trace` | new, **largest** | ROM (Thumb controllers via the actor table `0x66C1B8`, IWRAM copy `0xC39A8-0xC41D0`) | summon ticks/particles/cores | Dana runs Unicorn in Thumb mode with 10 stubbed entry points (`tools/trace_cotm_summons.py:12-51`). **We need `hodlib/arm7.py`**, an ARM7TDMI interpreter in the style of `r3000.py` (`tools/hodlib/r3000.py:1-30`): Thumb (19 formats) and ARM state (data processing with the barrel shifter, multiply, LDR/STR/LDM/STM, B/BL/BX, CPSR flags; banked modes and interrupts not needed), the GBA memory map Dana maps (EWRAM, IWRAM, I/O, palette, VRAM, OAM, ROM), PC stubs, stop address, and BIOS calls (SWI: Div, Sqrt, CpuSet, LZ77) done in Python if the controllers use them [RE]. Deterministic, 10 pairs x 384 ticks, cached in `out/` |
| `gba-m4a-render` | new (plan §6) | ROM: the m4a song table, voice groups, samples | PCM16 per sound id (22 ids) | the GBA's m4a ("Sappy") engine: track commands (notes, waits, VOICE/VOL/PAN/BEND/TIE/EOT, patterns, loops), DirectSound samples, the four CGB channels (square, wave, noise) and their envelopes, keysplit and drum voices. Dana runs agbplay, which mixes in float and resamples: a byte-exact match is not realistic (Q3). Clean implementation from the engine's public documentation; check agbplay's licence before reading its code |
| `xact-bank-from-pcm` | planned | the 22 clips; Dana's cue names, categories, volume | D10 | `tools/hodlib/xact.py` (`write_soundbank`/`write_wavebank`); Dana's layout in `nathan_audio_assets.py:26-54` |
| `cotm-card-icon` / `icon-cells` | new | ROM card-drop sprite; base `icon00_sub.dds` | D9 | one stack with Familiars' cell |
| `nathan-whip-sprite`, `menu-art` | new | HoD templates; Dana's portrait | D7, D8 | |

Dana's verifiers (`verify_nathan_*.py`, the 26,323-check harness `verify_nathan_dss.cpp`) are reference only: never
compiled or run. Their art checks (`verify_nathan_all_assets.py`, `_dss_layout.py`, `_dss_palette.py`) become our
own recipe tests.

---

## 4. The proxy part: feature `nathan-dss`

### 4.1 Hooks (exe only, bin 4)

| Guest | Role | Size, FNV-1a 64 (Phase 0c) | Order | Shared with | Certain? |
| --- | --- | --- | --- | --- | --- |
| `8244CA98` | spawn event (E1) | `0x1D10`, `0x664AC13DAE06C0F1` | 10 | familiars, shield-rod | yes |
| `824476B8` | owner draw: scope + extra layers (E2) | `0x2F80`, `0xB36FFF222A9B2629` | 10 | refectio, arma-custos, familiars, shield-rod | yes |
| `823D2648` | frame draw remap (E3) | `0x32F0`, `0x22EE0E6D69576403` | own | — | unless clip data works |
| `82412880`, `823D7170` | costume palette (E4) | `0x15E0`, `0x1A1E62DAD576B48D`; `0x370`, `0x36ADFC73C0A2553E` | own | — | unless row 7 works |
| `8245BCA8` | heart MP x2 (E5) | `0x720`, `0x766F7EDDFCBA485A` | own | — | yes |
| `823D31C8`, `823D4098` | whip clip remap (E6) | `0x6F0`, `0xD445ECC6435AF97C`; `0xAF0`, `0x4042D0DBE628C5A9` | own | — | yes |
| `824699B8`, `82469D18` | whip scope (E6) | `0x8E0`, `0x1FF6CE0A0D6738B0`; `0x1B70`, `0xDC0FC6DD351804C0` | own | — | unless the module marks the sprite |
| `823C90C0` | item description (E7) | `0xC20`, `0xC49E480E91A38729` | own | — | yes |
| `823E4AB0` | menu footer (E8) | `0x10B0`, `0x66507802B263956A` | own | — | yes |
| `823ED2E0` | Martial Arts row (E9) | `0x700`, `0x1B1176073E7525C9` | own | — | unless a table patch |
| `82484918` | contact callback (E10) | `0x1610`, `0x8FF1A3F59FE02683` | own | — | yes |
| `8245D008` | mastery (E11) | `0x730`, `0xFA9CF4DDD817E879` | own | — | yes |
| `8245D9A0` | status summary (E12) | `0x2B00`, `0x51BAB8A207D70602` | 10 | shield-rod, arma-custos | yes |
| `8244BF10` | incoming damage (E13) | `0x3590`, `0x7B211E618DEE2AC8` | 20 | shield-rod | yes |
| `823C4C40`, `823C5098`, `823C4EC8` | collision lock, request guard (C3) | `features.h` | 90 / 10 | familiars, shield-rod | yes (`hubcore.h`) |

**Count:** 12 hooks for sure (E1, E2, E5, E6 x2, E7, E8, E10, E11, E12, E13, plus E3 until clip data replaces it),
at most 17 if E4, E6's scope and E9 stay; plus the three shared `hubcore` hooks. Dana: 25 registrations. If X1 fails
and thunks are used instead of module stubs, no hook is added (thunks are not hooks). If X2/X3 fail, the shared
`82451AA8` (order 10, before Shield Rod's 20) and `82452658` (order 62, after Arma Custos's 61, keeping Dana's
relative order) come back.

**`card-icon`** (C1): 6 hooks, `823E0410`, `823E6958`, `823EA810`, `823ED418`, `823F46A8`, `823F47C8` (Phase 0c lines
13-20), one feature for Familiars and Nathan.

### 4.2 What the hub must offer (it does: `tools/hodproxy/hub.h:1-35`)

Chains with order, trampolines, `call()` of guest functions, a guest block per handler, thunks (fallback for X1), the
data folder. Nothing new for Nathan, except that E3 is far hotter than anything hooked so far: its handler must
return to `next` after one comparison when no Nathan draw is in scope.

### 4.3 Fingerprints and guards

- **Exe functions:** the table above, for Wrexxial v0.6.0. A new build switches the feature off until refreshed.
- **Game data Nathan reads:** Dana's own byte checks (`data/nathan_game_reads.json`, 37 exe words, 9 module words):
  for example the collider vtable `821EA0F0 = 824820D0`, the vtable calls at `82451B08` (+0x314) and `82452684`
  (+0x30C) that X2/X3 rely on, `8246EA94` (soul type read). The feature checks them at its first call and stays off
  on a mismatch (one log line).
- **Nathan's module:** the proxy finds the module registered (`hodmods\modules.txt`) and checks the vtable word at
  `0x836C28E8` and the patched entries (`836C2BF4 = 836D3670`, `836C2BFC = 836D3700`) before turning on. Every
  handler first checks `*(player) == 0x836C28E8`, as Dana does, so other characters run native code.
- **Guest addresses Nathan hard-codes:** `0x8291D9F0` (entity table), `0x8291D918`, `0x8291D968` (character
  records), `0x828F57A4` (collider heap), `0x836C1DD0` (module motion table), `0x836F1330` (module data). Valid for
  the v0.6.0 image and Dana's rebased module; pinned by the checks above.

### 4.4 The module's host library (clone kit)

- `enemymodule.build` (`tools/hodlib/enemymodule.py:385`) is made for enemies (engine defines, `dll/enemy/` guest
  path). Nathan needs a **player-module variant**: guest path `player/dlltest12.dll` (Simon's own module path shape),
  image base `0x836C0000` (outside the enemy clone slots `0x86000000-0x87F00000`, `enemyclone.py:29-31`), Nathan's
  sources and the generated headers instead of `hodai_engine.cpp`, and the two X1 stubs in the function list. The
  Enemy Maker session owns `enemymodule.py`/`clonekit.py`; the proxy session owns `modules.txt` reading (unchanged).
- [RE] that `0x836C0000` plus the module's indirect-call table area collides with no module of the v0.6.0 game (Dana's
  build ran there, so likely fine).
- **The player needs the clone kit** (Wrexxial's two release zips and MSVC, `tools/hodlib/clonekit.py:1-40`). The
  mod's status shows "needs clone building" next to "needs files" (Q4).

---

## 5. Feature data and settings

**`<HOD_FEATURE_DATA>\nathan-dss\nathan-dss.txt`** (the `glyphs.h` format: "key number" lines), written by the
loader from the manifest:

| Key | Dana's value | Notes |
| --- | --- | --- |
| `character_id` | 12 | `mod.json:45` |
| `player_vtable` | `0x836C28E8` | follows the module's image base |
| `whip_weapon`, `whip_item` | `0x91`, `0xC4` | where the loader put D2's rows (Q2) |
| `card_swap_item` | `0xC5` | |
| `mercury_item`, `salamander_item`, `venus_item` | `0x6CD`, `0x6CE`, `0x6D9` | D3's first index decides them |
| `martial_art` | 11 | D13 |
| `costume_palette` | 96 | only while E4 stays |
| `card_render_list`, `card_depth` | 6, 60000 | `dmg.cpp:241-242` |
| `mastery_bonus` | 0.2 | E11 |
| `heart_mp_multiplier` | 2 | E5 |
| `net_tag_a`, `net_tag_b` | `0x4E41`, `0x5448` | "NA" "TH" |

**`nathan-dss.dat`** (binary, little-endian, versioned header with counts, every index checked at load, as
`shield-rod.dat`): what the exe-side handlers need from the art build and the config. The frame ranges
(`kAllDssFirst`, `kAllDssBodyFirst`, `kAllDssEnd`, `kBaseFrames`), `kBodyEffects`, `kBodyTintable`, the gold/white
palette bases, card art frames, the moving-shield frames, summon cores/backdrops and Black Dog aura poses, the pair
menu MP table and crash costs, the pair growth constants. Made by `cotm-dss-art` + `cotm-summon-trace` + the
config, in the same run as the module's generated headers.

The module reads nothing at run time: its tables are compiled in on the player's machine.

---

## 6. What is shared with the existing modules

| Shared piece | With | Note |
| --- | --- | --- |
| Hub hooks `8244CA98`, `824476B8`, `8245D9A0`, `8244BF10` (+ `82451AA8`, `82452658` if X2/X3 fail) | Shield Rod, Familiars, Glyphs | orders above |
| `hubcore.h` lock and guard | Shield Rod, Familiars | |
| `card-icon` feature | Familiars | one decision (FAMILIARS_PORT Q6) |
| Hurt-box cache | Familiars | only if C2's entity-table walk fails |
| Thunks pattern | Shield Rod, Familiars | fallback for X1 |
| `chest-items` on `stage00_03_set_hard.dat` (DLC 02) and `stage00_04_set_hard.dat` (DLC 01) | Shield Rod, Familiars, Refectio | canonical order already in the recipe |
| `enemy-drops` on `EnemyParam.dat` | Familiars | no common enemy |
| `icon-cells` on `icon00_sub.dds` | Familiars | cells 80 and 81 |
| Soul numbering 90-110 then 111-115 | Familiars | souls 111-115 assume Nathan's 90-110 (FAMILIARS_PORT R3, Q1): the gap test covers both |
| `gba-rom` reader, `arm7.py`, `gba-m4a-render`, CotM sprite converter | **Catacombs** (CotM enemies, agbplay) | build them once for both |
| `xact.py`, `xact-bank-from-pcm` | Shield Rod, Familiars | |
| Clone kit build | Enemy Maker | player-module variant |
| Fixes (heal via `8244E268`, `Alive`, MP spend, `MagicPower`) | all three ports | one helper set |

---

## 7. Risks

1. **Clone kit for every Nathan player.** The rebased Simon module has to be recompiled on the player's machine,
   because its code is Konami's and can't be shipped. That means Wrexxial's release zips, MSVC (with the
   player accepting Microsoft's licence) and a compile. There is no route around it short of shipping game code.
2. **Hosting a character without a package.** A second `.def`, a second player module, menu art `*11` and banks
   served into Simon's package folder: nobody has tried it. If the game keeps one character per package, Nathan
   needs the package exception (Q1). [game]
3. **Weapon rows have no free table** (D2, Q2). [game]
4. **823D2648 hook cost.** Every sprite draw goes through it. The early exit has to be measured in game; if it shows
   in frame times, the clip-data route (E3) becomes a must. [game]
5. **CotM audio.** No byte-exact reference; acceptance by ear (Q3). Until it exists, Nathan plays silent DSS cues.
   The voice banks are 5.1 MB in Dana's form (plan §9.6): the mono 24 kHz fix and the loader's sound estimate matter.
6. **The ARM tracer** is the largest new piece (like `ps1-mips-trace` was for Shield Rod), but smaller in scope: only
   the summon controllers, 10 x 384 ticks.
7. **Byte checks against Dana.** Most outputs depend on the art layout (frame numbers flow into the module headers and
   `nathan-dss.dat`). Without Dana's output hashes, our first art build defines the layout; Dana's verifiers can only
   guide us.
8. **Untested upstream.** Most of the 100 pairs, the boss chests, card pickup and online DSS await play checks
   (`docs/NATHAN_RELEASE_CHECKLIST.md:6-35, 56-66`). Our port inherits that list as its test plan.
9. **Saves keep the cards and Nathan's slot.** With the mod off, saves hold items `0x6CD-0x6E1`, the Hunter Whip and
   a character-12 save block. What the game does with them must be checked before release; `"backup": ["saves"]` at
   least (Shield Rod risk 4, Familiars R10). [game]
10. **Module hook moves (X1-X5)** each change Dana's tested timing slightly; each needs its own play check. [game]
11. **Dependencies.** Simon (8-bit) DLC is required (module source and host package). Chests need DLC 01/02/03/04/07
    and drop rows DLC 07, all optional (`enabled_if`).
12. **Proxy rules.** No `thread_local` (four in Dana's code), heap state only, tiny `DllMain`, boot check after every
    proxy build (memory notes).

---

## 8. Open questions for the user

**Decided by the user, 2026-11-23:**
- **Q1: one package for Nathan** (Dana's layout), an exception to "no packages for patch mods": a character is the
  closest thing to standalone content. Installed by the Mod Loader's package path (hodlib/modpackage.py), numbered
  by the loader.
- **Q2: as Dana's mod wants**: the two weapon rows go in Nathan's own package's `weaponset_dlcNN.dat` (Dana:
  `weaponset_dlc17.dat`, rows from `0x91`), numbered with the package.
- **Q3: wait for the sounds**: Nathan ships only once our `gba-m4a-render` makes the DSS card sounds (accepted by
  listening plus length and loudness checks); no silent first build.
- **Q4: yes**: Nathan needs clone building; the Mod Loader shows it as a second "needs" status.


- **Q1. Where do Nathan's character files live without a package?** Recommended: as new files inside Simon (8-bit)'s
  package folder through `content:` rows (it's required anyway, and this follows "no packages for patch mods"), after
  a spike shows the game lists a second character from one package. If the spike fails: allow Nathan one package as
  an exception (Dana's layout), since a character is the closest thing to "standalone content".
- **Q2. Where do the two weapon rows (Hunter Whip `0x91`, Card Swap `0x92`) go?** Simon's package already has its
  weapon table. Recommended: first test whether the game loads a weapon table whose file number differs from its
  package's; if not, put them in Chapter 7's package (01, no item tables; Familiars and Glyphs already need it),
  which makes Chapter 7 a requirement for Nathan. If Q1 ends in a package, they go there.
- **Q3. CotM audio acceptance.** agbplay's float mix can't be matched to the sha256. Recommended: our own
  `gba-m4a-render`, accepted by listening plus length and loudness checks against what agbplay documents; ship the
  first Nathan builds with silent DSS cues until it's ready (CotM audio was deferred anyway).
- **Q4. Accept that Nathan needs clone building?** Recommended: yes; the Mod Loader shows it as a second "needs"
  status with a link to the Enemy Maker's setup. There is no way around compiling the module on the player's machine.
- The card icon is the same decision as FAMILIARS_PORT Q6; no new question here. **Decided 2026-11-23 (user): Dana's
  card drawing** (feature `card-icon`, 6 hooks, characters 2 and 12).

---

## 9. Phased build order

Every phase ends with the 3-reviewer rounds. In-game steps only with the user's go-ahead, on a copy, with the
install hash check before and after (plan §8).

| Step | What | Owner | Settles |
| --- | --- | --- | --- |
| **N0 spikes** | [game] (a) a second `.def` + module + menu art served into Simon's folder: does character 12 appear? (b) a weapon table with a non-matching number (Q2); (c) base icon sheet edit shows (D9); (d) soul gap 90-110 with and without Familiars' 111-115; (e) a module registered at `0x836C0000` from `modules.txt` (an unpatched rebase of Simon is enough) | PX + ML | Q1, Q2, D9 |
| **N1 readers and converters** | `xex-clone` (match Dana's rebased sha), `cotm-nathan-body`, `nathan-whip-sprite`, `menu-art`, `def-clone`, `table-row` changes, `text-add` use; tests on synthetic ROM bytes only | ML | |
| **N2 Nathan as a Simon-moveset character** | module built by the clone kit with Dana's byte patches and **no** C++ overrides yet: ID 12, his sprite, his whip, no DSS. [game] select, play a stage, whip hits, menus | ML (+ Enemy Maker session for the player-module build) | risk 2 |
| **N3 the DSS in the module** | K1-K17 with the fixes (§2.7), X1 stubs, X4/X5 moves, C2 entity walk; cards, Card Swap, Tackle; data D3, D4, D6, D13-D14 | ML | X1, X4, X5, C2 [game] |
| **N4 proxy feature `nathan-dss`** | E1-E13 per §4.1, `nathan-dss.txt/.dat`, `card-icon` with Familiars | PX | E3 cost, E4, X2/X3 [game] |
| **N5 summons** | `arm7.py`, `cotm-summon-trace`, Uranus x10 | ML | |
| **N6 audio** | `gba-m4a-render`, banks (Q3) | ML | |
| **N7 acquisition** | D12 permissions, D15 drops, D16 chests | ML | chests and pickups [game] |
| **N8 play checks** | Dana's checklist pair by pair (`docs/NATHAN_RELEASE_CHECKLIST.md` §1-6), online with two machines, mod off = stock start, saves with the mod off | all | risks 8, 9 |

## 10. Counts

| Bin | Items |
| --- | --- |
| 1 data | 16: D1-D16 (D11 is also the module), plus E4 if row 7 works |
| module (clone kit) | Dana's 16 overrides + the guest headers; plus X1-X5 moved from the exe (3 own overrides, 4 hub handlers) |
| 2 memory patch | 0 confirmed (E9's table, if it has room) |
| 3 game function | ~17 calls kept; E5's second MP call; C2's entity walk; 4 fixes |
| 4 proxy | 12 to 17 hooks in `nathan-dss` (Dana: 25 registrations), plus `card-icon` (6, shared) and `hubcore` (3, shared) |
| feature data | `nathan-dss.txt`, `nathan-dss.dat` |
| dropped | package marker, installer and setup scripts, Dana's backups and originals file |
