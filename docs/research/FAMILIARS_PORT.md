# Familiars port: design review (CVHDmods Phase 6, second target)

> **Update 2026-11-23 (user decision): no packages for this mod.** Packages are only for standalone content that works
> on a normal game (chapters, music packs, some DLC characters). This mod needs patches and proxy features, so it gets
> **no DLC package**. Every "package file" below instead becomes a runtime file edit (M1):
> - item, soul and glyph rows are appended to the game's own base tables (weaponset.dat, soulset.dat, glyphset...);
> - text is appended to the base text banks (textres_*.txrc);
> - new sprite pages and sound banks are served as new files;
> - official DLC chest edits use `dlc:NN/...` targets.
>
> The global indexes of appended rows must not clash with the official DLC's. Read "package N" below as "its
> runtime-appended data".


Status: **research only, nothing built.** Written 2026-11-23 for the CVHDmods plan
(`docs/research/CVHDMODS_PLAN.md`, §3 M4 rule, §4.3, §5.3). Not for the current release.

Source read as data, nothing run: `work/cvhdmods_dl/x/CVHDmods-main/` (Dana's repo, commits of 2026-11-22). Paths
below are relative to that folder unless they start with `tools/` or `docs/` (ours).

The parallel Shield Rod review is `docs/research/SHIELD_ROD_PORT.md`; this note uses its terms and refers to its
item numbers (P1-P5 package, E1-E7 edits, O1-O5 own overrides, S1-S10 shared hooks, G1-G3 headers) where the two
mods share something. Plan terms: **M1** redirect (a built or new file served by the proxy), **M2** package
(installed like a chapter, number picked by the loader), **M3** `.hodmod` memory patch, **M4** proxy feature (hub
hook, `HOD_FEATURES`), and the user's four bins:

1. **data**: game data the game already reads (a recipe that makes a file, or a package file);
2. **patch**: a `.hodmod` memory patch;
3. **call**: the game's own function, called instead of reimplemented;
4. **proxy**: native code in the HoD proxy, entered through a 14-byte jump at a game function's entry.

---

## 1. The feature in game

Five SotN familiar cards (Bat, Ghost, Faerie, Demon, Sword) are new souls for **Alucard's Enchanted equipment row**
(row 13, which Alucard normally lacks). While one is equipped, its familiar follows him and acts on its own
(`mods/familiars/README.md` lines 5-13):

| Card (item) | What it does | 1 to 9 copies owned |
| --- | --- | --- |
| Bat (0x6E2) | dives at the first enemy in its lane | power 8 to 30 |
| Ghost (0x6E3) | clings to an enemy, attacks with SotN's orb ring; soul steal from 8 copies | power 10 to 40 |
| Faerie (0x6E4) | cures poison, curse and stone; casts Charlotte's Heal below 33% HP | cooldowns 12 to 4 s, 45 to 20 s |
| Demon (0x6E5) | fire, ice and lightning spears in turn | power 14 to 48 |
| Sword (0x6E6) | rotations and a rush; **Sword Brothers** on ↓ ↘ → ↗ ↑ ↓ + X/Y for 30 MP | power 12 to 44 |

- The cards drop from the Bat (armc02), Ghost (sf_bor) and Imp (imp), and sit in the purple chests of Chapter 7 Hard
  (Faerie) and Chapter 8 Hard (Sword) (`config/alucard_familiars.json`, `drops`).
- Copies owned (the save's inventory byte, high nibble) scale power and cooldowns; the game's spell rule adds INT
  (`src/alucard_familiar.cpp` 428-438).
- Online: every machine runs every Alucard's familiar; the attack areas belong to that Alucard, so only his machine
  applies damage (cpp 21-23). Sword Brothers is sent to peers through the player spawn event (cpp 922-930, 1975-1987).
- Art and sound come from the player's own SotN USA disc; nothing from SotN is in Dana's repo.
- Dana's state (`mod.json` line 6): all five confirmed in game on 2026-11-18; later targeting fixes "built but not all
  retested"; online co-op untested. The handoff notes mark several fixes untested
  (`docs/ALUCARD_GHOST_HANDOFF.md` 203-262) and one open problem, draw order against enemies (same file, 5-45).

---

## 2. Every change Dana makes, sorted into the bins

"Input" says where the bytes come from: **SotN** = the player's disc (resources, never shipped), **HoD** = the
player's own game files, **Dana** = Dana's own work (numbers, text, drawings, code), which we may carry (permission,
plan line 20).

### 2.1 Package 21 and game files

| # | Dana's change (where) | What it does | Bin | Our version | Input |
| --- | --- | --- | --- | --- | --- |
| 1 | **Package 21: `soulset_dlc21.dat`** (`tools/alucard_familiars.py` 103-121) | 5 SOUL rows, global souls 111-115 (items 0x673 + index = 0x6E2-0x6E6). Row: own text 0-4, permission 0x2 (Alucard only), type 3 (Enchanted row), +0x2C 1, icon cell 81 at +0x30, 9 tiers, chest rank/weight 0, rarity stars | 1 | **M2** package file, carried in `files/packages/familiars/data/item/soulset_dlcNN.dat` (`tools/hodlib/modpackage.py`). The loader picks NN. The soul indexes are global and fixed by the mod, so the loader must refuse an overlap with another package's soul range (§5, R3) | Dana |
| 2 | **Package 21: `textres21_{de,en,es,fr,it,ja}.txrc`** (`alucard_familiars.py` 171-181) | names in group 13, descriptions in group 14 | 1 | **M2**, carried (Dana's text). The Sword Card text uses arrows (see #12) | Dana |
| 3 | **Package 21: `icon21_{item,sub,armor,weapon}.dds`** (`alucard_familiars.py` 23-34, 129-169) | copies of the *highest other* package's four sheets, plus SotN's card relic icon (DRA.BIN icon 265, palette 272) in sub cell 81. Needed because the game takes all four sheets from the highest-numbered package that ships any (82595678) | 1 | **M2**, but made by the **loader for the whole set**, not per mod: one merged set of sheets (stock + every mod's declared cells) goes into whichever mod package gets the highest number. The mod only declares `{"sheet": "sub", "cell": 81, "from": "res:out/card_icon.bin"}`. Dana's "copy the highest package" breaks as soon as the loader picks numbers | SotN (DRA.BIN icon and palette); HoD (sheets) |
| 4 | **Package 21: `000info/package21.dat`** (`alucard_familiars.py` 189) | the package marker | 1 | written by the loader (`modpackage.py` docstring) | none |
| 5 | **`player_default.def`**: Alucard's row mask 0x4FFF to 0x6FFF (`alucard_familiars.py` 36-39, 204-244; `mod.json` 25) | turns on equipment row 13 for Alucard | 1 | **M1** built file, `table-rows` (a def-field row: the record found by `"Alucard\0" - 0x6C`, check ID 2 at +4, u16 at +0x2C, expect 0x4FFF, write 0x6FFF). Not M3: the def is read into a heap block with no fixed guest address, and `.hodmod` guest writes only reach module data (`tools/hodlib/hodmod.py` docstring, Targets) | HoD |
| 6 | **`P_ARU_00.OPD`**: frames appended (Ghost 20 parts + orb, Bat 10, Demon 17, Sword 2 + trail, Faerie's used parts), 4 new texture pages added to its page list, palette name switched to `C_ARFM.COL` (`tools/familiar_art.py` 210-338; `mod.json` 26) | the familiars are drawn through Alucard's own sprite instance | 1 | **M1** built file, recipe `opd-append-art` (new pages, new frames with parts, palette reference). The recipe also writes the **frame map** (first frame of each familiar, the Faerie's part-to-frame table) to the feature's data, the way `new_anim` already reaches a write (`hodmod.py` docstring). Dana's absolute frame numbers (284...) would break when another mod appends to the same file | SotN (`SERVANT/TT_000-004.BIN`, `FT_000-004.BIN`, `BIN/F_GAME.BIN` orb); HoD (P_ARU_00, T_ARU_00 header); Dana (layout, the 4x4 ribbon tile and its palette, `familiar_art.py` 252-257, 313) |
| 7 | **`C_ARFM.COL`** (new) (`familiar_art.py` 32-39, 313-325) | Alucard's `C_X2BASE.COL` plus servant palettes in free slots 20, 21, 25-31, 94 | 1 | **M1** new file, same recipe (or a small `col-add-palettes` step): start from the player's `aru/C_X2BASE.COL`, check each slot is empty, add the disc palettes | SotN (servant CLUTs from TT_00x); HoD (C_X2BASE); Dana (slot choice, ribbon colour) |
| 8 | **`T_ARFM01.CSR`-`T_ARFM04.CSR`** (new; names to 06 reserved) (`familiar_art.py` 38, 221-227, 239-278) | 128x128 4-bit pages: the Ghost's page as on the disc (plus the orb and the ribbon tile), then the other familiars' pieces shelf-packed | 1 | **M1** new files from the same recipe, in the resources folder's `out/` | SotN; Dana (packing rule) |
| 9 | **`SE_FAMILIAR.xsb` / `.xwb`** (new) (`tools/build_familiar_audio.py` 33-46, 131-193; `mod.json` 28) | 17 cues `SE_FM_<id>`: Faerie, Demon and Sword voices (categories 30), Ghost ring, Bat screech, Sword sweep/flap/swoosh/chime, soul-steal heal (category 9). `mod.json` says 13: stale | 1 | **M1** new files: `ps1-spu-render` + `xact-bank-from-pcm` (plan §4.3, §6 option b), plus a VAB reader for `SERVANT/SD_FAIRY/SD_DEVIL/SD_SWORD.VH/.VB`. How the bank gets **loaded** is #18 | SotN (DRA.BIN sound table and bank 0, SERVANT VABs, SLUS_000.67 pitch table); Dana (cue list, categories, volumes) |
| 10 | **`EnemyParam.dat`** drops (`tools/familiar_drops.py` 1-10, 70-101; config `drops.enemies`) | Bat card on armc02 (rate 10/1000), Ghost card on sf_bor (10), Demon card on imp (25), each in a free item slot (code 0x60000 \| soul) | 1 | **M1** built file, `table-rows` (enemy-drop row: match by resource name at +0x50, take a free slot, refuse if both are used). `mod.json` 29 says 2.5% for all three: stale. The originals file still lists a DLC `DLL_FCbat` entry the config no longer uses (`data/alucard_familiar_drop_originals.json`): our recipe needs no originals file at all (runtime only: the stock file is never changed) | HoD; Dana (enemies, rates) |
| 11 | **Ch 7 Hard chests** `stage00_04_set_hard.dat`, official DLC 01 (`familiar_drops.py` 11-15, 111-137; `mod.json` 30) | Faerie card (category 6, weight 300) in all 5 purple chests (type 5) | 1 | **M1** redirect of that DLC package's file, `table-rows` (chest-item row). Order inside a chest: before Refectio's glyph and Nathan's cards (`familiar_drops.py` 126), so the shared file builds the same in any mod order. Enabled only when DLC 01 is installed (Dana's tool refuses to run without it, line 175) | HoD DLC; Dana |
| 12 | **Ch 8 Hard chests** `stage00_03_set_hard.dat`, official DLC 02 (`mod.json` 31) | Sword card (weight 300) in all 4 purple chests | 1 | as #11. Same file as Shield Rod's boss chest (type 4) and Nathan's chests: one ordered build stack (plan risk 5) | HoD DLC; Dana |
| 13 | **`font.arc`** arrow glyphs (`tools/font_arrows.py` 1-26, 40-42; `mod.json` 32) | adds ← ↑ → ↓ ↖ ↗ ↘ ↙ to the three Latin fonts (garricob, arrab, mlscv), drawn from geometry, so the Sword Card description can show the command | 1 | **M1** built file, `font-glyphs` (port of Dana's DXT1 cell writer). Or drop it: write the command as text ("Down, Down-Fwd, ...") and change no font (Q4). Japanese text already uses ↓ ＼ → ／ ↑, which its fonts have | HoD; Dana (glyph geometry) |
| 14 | **Card icon art**: `p_ui_equip0.opd` frames 180/181 and the empty strip of `f_ui_equip1a.csr` (`core/tools/equip_card_icon.py` 1-17, 58-87) | the Enchanted-row icon for Alucard and Nathan (normal and dimmed palette) | 1 | **M1** built files, `opd-append-art` (same kind as #6) with Dana's own drawing `core/art/equip_slot/card_slot_icon_source.png` carried in the mod. Shared with Nathan: whichever mod builds first adds the frames, the other finds them (frame numbers by `new:` reference, never 180 hard-coded) | HoD; Dana (the drawing) |

### 2.2 Generated headers

| # | Header (made by) | What it holds | Bin | Our version | Input |
| --- | --- | --- | --- | --- | --- |
| 15 | `alucard_familiar_balance.h` (`alucard_familiars.py` 249-300, from `config/alucard_familiars.json`) | item ids, powers, cooldowns, Ghost tuning, targeting box, Sword Brothers MP/power/radius, Faerie cooldowns and Heal row | data for 4 | a JSON file carried in the mod, read by the feature at start (`HOD_FEATURE_DATA\familiars\`, `tools/hodproxy/hub.h` `data_path`). Balance can change without a proxy build | Dana |
| 16 | `alucard_familiar_art.h` (`familiar_art.py` 264-312, 334-336) | first frame of each familiar, the Faerie's 126-entry part-to-frame table, her animation steps (from TT_002's animation table) | data for 4 | written by the `opd-append-art` recipe into the resources/built folder, read by the feature. The Faerie's animation table comes from the disc, so it is a resource output, never carried | SotN; the built OPD |
| 17 | `alucard_familiar_audio.h` (`build_familiar_audio.py` 186-191) | bank paths and the 17 cue names | data for 4 | cue names are fixed strings (`SE_FM_<id>`): constants in the feature or its JSON. The bank paths disappear if #18 goes to bin 1 | Dana |

### 2.3 Runtime code (`src/alucard_familiar.cpp`, `core/runtime/equip_card_icon.cpp`)

The familiars join 8 hub registrations (cpp 2060-2067; `core/hooks.json`). Dana's own split: 6 for the feature, 2 as
"core".

| # | Dana's piece | What it does | Bin | Our version |
| --- | --- | --- | --- | --- |
| 18 | **Sound bank loading** **Decided 2026-11-23 (user): Dana's own bank, loaded by the feature (not the boot-bank append).**, `EnsureFamiliarSounds` (cpp 1406-1428) | every familiar update queues `SE_FAMILIAR.xsb/.xwb` through the game's job table (82590680, then 82590878), re-queued when the audio queue changes | 1, else 3 | **Preferred, bin 1:** append the 17 cues to a bank the game already loads, recipe `xact-bank-append`, served by M1, so no loading code is needed. Use **the same target as Shield Rod** (its E7: the boot effect banks `SE_Presets.xsb` + one SE `.xwb`, resident in every stage), so both mods build one bank in one ordered stack; each sound keeps its own category (30 for voices, 9 for effects, `build_familiar_audio.py` 48-54). Alternative target: Alucard's `VX_ALUCARD` / `VXJ_ALUCARD`, which each Alucard player loads (`docs/research/SOUND_HEAP.md` §7, `sub_824537B8`), cheaper for stages without Alucard. Either needs a check that positional play by cue name (82239218) finds the cue there (Q2). **Fallback, bin 3:** Dana's own bank (#9) loaded by the feature with 82590680/82590878, once per stage |
| 19 | `kPlayerUpdate` 8244FFF8, order 10 (cpp 2041-2046, 1802-1871) | the familiar's whole tick: equip check (owner +0x9C8, word 13), spawn/despawn, copies owned, AI for each familiar, Sword Brothers input | 4 | **M4** hook, feature `familiars`. The AI (SotN's servant behaviour, Sword Brothers) has no place in HoD's code. Inside it, every game action is a bin-3 call (#25) |
| 20 | `kOwnerDraw` 824476B8, order 40 (cpp 2053-2057, 1873-1901) | draws the familiar after Alucard's body through a copy of his sprite instance and the game's frame draw 823D2648 (cpp 1553-1590) | 4 | **M4** hook. The draw itself is the game's (bin 3). The draw-order problem Dana left open (handoff 5-45; list 5, depth 40000, cpp 1549, 1877) comes with it |
| 21 | `kColliderPrepare` 824823A0, order 30 (cpp 2002-2006, 1730-1769) | for colliders tagged `FMLG` (+0x190): submit the attack area (82484180); everyone else passes through | 4, **no hook** | Dana builds each familiar collider with its **own copy** of the collider vtable (cpp 476-485) and points slot +0x1C at the game's 824823A0, then hooks 824823A0 to catch it again by tag. Ours: point that slot at a **proxy thunk** (a host function given a guest address by `FunctionDispatcher::AllocateThunk`, already used by base clones, `tools/hodproxy/hodproxy.cpp` 615-642; this answers Shield Rod's open question 3 and its S2/S3). Only familiar colliders reach our code, nothing is hooked, and the tag test goes away. Fallback if a thunk is refused: hook 824823A0 as Dana does (shared with Shield Rod and Nathan) |
| 22 | `kColliderAttack` 824827F0, order 20 (cpp 2007-2011, 1771-1790) | for `FMLG` colliders: resolve the request once (823C4E00) | 4, **no hook** | as #21: slot +0x24 points at a second thunk |
| 23 | `kEnemyHp` 82246DF0, order 20 (cpp 2020-2039, 1953-1972) | when an enemy really loses HP to a familiar hit, record it (Ghost soul steal, Sword Brothers hit count) | 4 (maybe 3) | **M4** hook, shared with Shield Rod. Possibly avoidable: if the damage lands synchronously inside our own resolve call (823C4E00 in #22), the thunk can read the enemy's HP (+152) before and after and no hook is needed (Q3, a static read of 823C4E00 / 8224E700 settles it) |
| 24 | `kSpawnEvent` 8244CA98, order 20 (cpp 1997-2001, 1975-1987) | a remote Alucard's Sword Brothers: event kind 11, sub 1, item 0x6E6, r9/r10 "SB" "RO" | 4 | **M4** hook, shared with Shield Rod (order 30) and Nathan (10). The sending side is a bin-3 call of the same function (cpp 922-930) |
| 25 | **Game functions already called** (all in cpp) | damage: alloc 825FC4B0, collider init 82481D60, area submit 82484180, resolve 823C4E00 (465-523, 1730-1790); INT 824526D0 (428-438); positional sound 82239218 (391-401); soul-steal orb 8253D6D0 and recovery 8244E268 (529-565); Faerie: skill factory 82487EF8 (Charlotte's Heal), spell power 82533878, cure 8244DCA0, status query vtable +328 (1327, 1383-1481); damage popup 82454000; draw 823D2648; game context 82223348 | 3 | keep every call. **Fixes** (Dana allowed), the same kind Shield Rod's review lists in its §2.6: (a) the Faerie's fallback heal writes HP directly and shows the popup itself (cpp 1446-1459): use 8244E268, the native recovery with the green number and the PARC sync record (handoff 257-262), as the Ghost already does (cpp 533-536); Shield Rod's `Recover` has the same flaw, so both should use the one heal path. (b) Sword Brothers takes MP by writing stats +8 directly (cpp 940): find and call the game's MP spend (Q5; Shield Rod's `Cast` has the same open question). (c) `Power` copies the game's spell rule P + (P/64 + 0.25) x INT (cpp 428-438) next to a call of INT: call the spell-power function 82533878, which the file already uses for the Faerie (cpp 1446-1449), if its arguments allow a free base power (Shield Rod's `MagicPower` fix). (d) `EntityOf` walks the entity table at 0x8291D9F0 itself (cpp 80-87): a game lookup if one exists, as for Shield Rod. **Cleanup:** `SubmitContactHit` (cpp 441-462) is dead code; drop it |
| 26 | **Shape observer** on 823C4C40, "core", order 20 (cpp 2015-2019, 1903-1948) | every enemy hurt shape registered (under the collision lock) goes into a 512-slot cache the familiars target from, and into a guest copy for Nathan's module | 4 | **M4** hook (a chain handler that calls next first, then reads the result). Shield Rod's review hopes to drop its own two uses of 823C4C40 (its S4 guard rectangle and S5 nearest enemy, both to bin 3), so the familiars may be the **only** feature on this hot function. Bin-3 alternative to check first: walk the game's live enemy list and ask each enemy for its current hurt shapes, if such a query exists (Q10). The familiars need hurt **boxes**, not enemy centres: Dana's notes show targets chosen by body part (Dracula's heads vs his guarding hands, cpp 1918-1927; `docs/ALUCARD_SWORD_TARGETING_HANDOFF.md` 46-61). The guest copy for Nathan is not needed by Familiars: it goes to the Nathan port |
| 27 | `kPlayerUpdate` 8244FFF8, "core", order 5: `PublishHurtRecord` (cpp 2047-2051, 1794-1800; `core/runtime/hurt_record_guest.h`) | writes the hurt table's guest address into Nathan's player block | none here | **not ported with Familiars**: it serves only Nathan's module. Nathan's port takes it |
| 28 | **Card icon**: 823E0410 (display slot, dim) to frame (`core/runtime/equip_card_icon.cpp` 63-71) | for Alucard (2) and Nathan (12) only, slot 3 answers frames 180/181 instead of 14/65 | 4 (alt. 2) | **M4** feature `card-icon` (plan §5.3), shared with Nathan; a whole-function chain handler. Bin-2 alternative: a `host-func` patch making slot 3 answer the card frames for **everyone**, which changes Soma's icon too: not acceptable unless the user wants it (Q6) |
| 29 | **Card icon**: 5 icon-column draws 823E6958, 823EA810, 823ED418, 823F46A8, 823F47C8 (equip_card_icon.cpp 4-17, 50-58, 73-77) | set the screen's "current character is Soma" byte (+216/+456/+224) only while the column draws, so slot 3 is drawn for card characters | 4 (alt. 2) | **M4**, 5 hooks in `card-icon`. Bin-2 alternative: 5 `host-func` patches that drop the byte test inside each column loop, so slot 3 draws whenever the row exists (other characters do not have row 13, so nothing would show for them; to be checked). Combined with frame 14 for Alucard (Soma's soul icon), that makes the card icon feature unnecessary at the cost of the custom drawing (Q6) |

### 2.4 Counts

| Bin | Pieces | Which |
| --- | --- | --- |
| 1 data | **14** (+1 preferred) | #1-14; #18 if the VX-bank check passes |
| 2 patch | **0** (2 alternatives) | #28, #29 only if the user accepts a generic or all-characters icon |
| 3 call | **1 group** (~17 game functions, 4 fixes) + #18 fallback; #26 if Q10 finds a query | #25 |
| 4 proxy | **7** pieces: 5 hooks for `familiars` + 2 thunks; 6 hooks for `card-icon` | #19-24, #26, #28-29 |
| data for 4 | 3 | #15-17 become feature data files |
| dropped | 1 | #27 moves to Nathan |

Dana's familiars join 8 hub registrations on 6 game functions. Our version needs **5 hooks** (8244FFF8, 824476B8,
8244CA98, 823C4C40, 82246DF0), 3 at best (Q3, Q10), plus 2 thunks. Four of them are also on Shield Rod's list
(its §4); 823C4C40 stays only if Shield Rod keeps it too or Q10 finds no game query.

---

## 3. Recipe kinds Phase 4 needs for Familiars

| Kind | Used for | Overlap with Shield Rod |
| --- | --- | --- |
| `opd-append-art` | #6 (P_ARU_00: new pages, frames, palette name), #14 (p_ui_equip0 strip) | **yes**: spell frames in `P_ARSH00-0B.OPD` (plan §5.2). The familiars additionally need "switch palette file" and "write a frame map for the feature" |
| `col-add-palettes` (or part of `opd-append-art`) | #7 `C_ARFM.COL` | **yes**: `C_ARSH00/01.COL` |
| `ps1-servant-sprites` (new converter) | #6, #8, #16: SotN servant overlays (TT_00x part tables, three CLUTs after the parts, the Faerie's own part and animation tables, the 4-bit FT_00x banks, flip/trim flags) (`familiar_art.py` 58-175) | partly: Shield Rod's `ps1-vram-to-csr` reads `F_GAME.BIN`, which the Ghost's orb also uses (`familiar_art.py` 241-251) |
| `ps1-item-icon` (small; or inside the icon merge) | #3: DRA.BIN relic table, 16x16 4-bit icon and 15-bit palette (`alucard_familiars.py` 126-145) | only if Shield Rod's rod gets an item icon (its package lists no icon sheets, `mods/shield-rod/mod.json` 16-20) |
| loader icon-sheet merge (not a mod recipe) | #3 | no; Nathan (package 17 sheets) and any later item mod |
| `ps1-spu-render` + VAB reader | #9: DRA.BIN bank 0 and `SERVANT/SD_*.VH/.VB` | **yes**: the renderer and DRA.BIN path are Shield Rod's (`build_familiar_audio.py` 13-14, 24, 109: Dana reuses `build_shield_audio`); the VAB reader is Familiars-only |
| `xact-bank-from-pcm` | #9 | **yes** (`SE_SHIELDROD`) |
| `xact-bank-append` (if #18 goes to bin 1) | #18: the boot SE banks (or VX_ALUCARD / VXJ_ALUCARD) | **yes**: Shield Rod's preferred E7 is the same append into the boot SE banks; one target for both, one ordered build |
| `table-rows`: def field | #5 | no |
| `table-rows`: enemy drop | #10 | no (Nathan yes) |
| `table-rows`: chest item | #11, #12 | **yes**: Shield Rod's Ch 8 Hard boss chest is the same file as #12 |
| `font-glyphs` | #13, unless dropped (Q4) | no |
| `txrc-add` | not needed: package text is the mod's own carried file | Shield Rod: same |

---

## 4. Proxy hooks Phase 5 needs (bin 4 only)

Fingerprints (host size and FNV-1a 64 for Wrexxial v0.6.0) come from `work/proxy_spike/static/phase0c.py`, as in
`tools/hodproxy/features.h`; Phase 0c found all 43 functions Dana hooks fit the 14-byte jump (plan, Phase 0 result).

**Feature `familiars`**

| Guest address | Function | Chain use | Shared with |
| --- | --- | --- | --- |
| `8244FFF8` | player update (f1 = frame seconds) | after next: the familiar tick | Refectio, Arma Custos, Nathan (hubtest uses it today: size 0xB60) |
| `824476B8` | owner draw (body and afterimages) | after next: draw the familiar | Shield Rod, Refectio, Arma Custos, Nathan |
| `8244CA98` | player spawn event (online kind 11) | before next: start a remote Sword Brothers | Shield Rod, Nathan |
| `823C4C40` | collision shape registration (under the collision lock) | after next: feed the hurt-box cache (observer); unless Q10 finds a game query | Shield Rod only if its S4/S5 game calls are not found |
| `82246DF0` | enemy HP transaction | around next: HP before/after for familiar hits (only if Q3 says the resolve is not synchronous) | Shield Rod |

**Thunks, not hooks** (`AllocateThunk`, as base clones): 2 guest addresses for the familiar colliders' vtable copy,
slot +0x1C (prepare: submit) and slot +0x24 (attack: resolve). Fallback: hooks on `824823A0` and `824827F0`, shared
with Shield Rod and Nathan. The same pattern would remove both collider hooks from Shield Rod too.

**Feature `card-icon`** (shared with Nathan; on when either mod is on, character 2 tied to Familiars, 12 to Nathan, as
`equip_card_icon.cpp` 38-48)

| Guest address | Function | Chain use |
| --- | --- | --- |
| `823E0410` | (display slot, dim) to icon frame | consume for slot 3 of a card character; else next |
| `823E6958` | icon column (flag at screen +216) | set the flag around next |
| `823EA810` | icon column (+456) | same |
| `823ED418` | icon column (+216) | same |
| `823F46A8` | icon column (+224) | same |
| `823F47C8` | icon column (+224) | same |

Proxy rules that apply (plan risk 4; memory: no `thread_local`, 4 KB frames): Dana's state is a static
`std::array<Familiar, 6>` holding `std::vector`s and a `std::mutex` (cpp 364-388). In the proxy it must be heap state
created at first use, with no dynamic initialisation in `DllMain`.

---

## 5. Risks and open questions

### Risks

- **R1. Frame numbers.** Dana hard-codes the familiar frames from a fixed P_ARU_00 (Ghost from 284) and the card icon
  at 180/181. Any other mod appending to these files moves them. Our recipe must hand the feature its frame map; the
  feature must refuse to draw if the map is missing or does not match the loaded sprite.
- **R2. Icon sheets and loader numbering.** The game takes all four item sheets from the highest-numbered package that
  has them. With loader-picked numbers, a per-mod copy hides either this mod's card or another mod's icons. This needs
  the loader-level merge (#3) before Familiars and Nathan can be on together.
- **R3. Global soul indexes.** Souls 111-115 assume Nathan's 90-110 (`alucard_familiars.py` 20-21, 103-108). The loader
  must check soul and item ranges across all mod packages, and we must know whether the game accepts a gap (Nathan
  off: souls 90-110 missing) (Q1). The item ids also key the save's inventory bytes: a renumbering would move
  players' cards.
- **R4. Shared files.** `stage00_03_set_hard.dat` (Shield Rod, Familiars, Nathan), `stage00_04_set_hard.dat`
  (Familiars, Refectio), `EnemyParam.dat` (Familiars, Nathan), `p_ui_equip0.opd` (Familiars, Nathan), possibly
  `VX_ALUCARD` (Familiars, Shield Rod). All need the ordered build stack and Dana's fixed entry order.
- **R5. Hot path.** The hurt-box observer runs for every shape registration of every enemy, every frame, under the
  collision lock and on game threads other than the player update. Port it lock-light and allocation-free.
- **R6. Interactions.** Shield Rod overrides INT total 824526D0 (Shaman buff); the familiars call it for power, so
  their power differs with Shield Rod on. Intended in Dana's build, but it must be listed in both mods' notes.
- **R7. Untested upstream.** Several fixes are marked untested (handoff 203-262), the draw order problem is open, and
  online was never tried. Our port inherits these; Phase 6's in-game tests (plan §8) must cover them, including two
  machines.
- **R8. Sound heap.** 17 more cues, either in their own bank or in Alucard's VX bank, count against the 16 MB heap
  (`docs/research/SOUND_HEAP.md`); with the VX route every Alucard player loads them, card or not. The loader's sound
  estimate must include them.
- **R9. Collision lock and crash guard.** The familiars submit attack areas from the player update (cpp 512-518), as
  Shield Rod does. In Dana's build that relied on the core lock around shape registration and list traversal and on
  the invalid-request guard (`core/runtime/hod_overrides.cpp` 33-41, 76-95; Shield Rod risk 3). Same decision for
  both mods: prove the stock threading safe, or add the lock to the hub (two more shared hooks).
- **R10. Saves keep the cards.** With the mod off, saves still hold items 0x6E2-0x6E6 in the inventory and possibly
  one in Alucard's Enchanted slot (save +0x64 block, word 13; `alucard_familiars.py` 379-392). What the game does
  with an unknown soul item, and with an equipped one in a row the def turns off again, must be checked before release
  (Shield Rod risk 4); `"backup": ["saves"]` at least.
- **R11. Stale upstream metadata.** `mod.json` says 13 cues (17 in the tool) and 2.5% drops (config: 1%, 1%, 2.5%);
  `user_inputs` lists only FT/SD files (the tools also read TT_00x, DRA.BIN, F_GAME.BIN, SLUS_000.67). Our manifest's
  `resources.files` must be built from the tools, not from `mod.json`.

### Open questions

- **Q1.** Does the game accept a gap in global soul indexes (souls 111-115 with no package covering 90-110)? A static
  read of the soul table loader (8246EA48 area) or a test with Nathan off.
- **Q2.** Does positional play by cue name (82239218) find cues in a `VX_` bank? If yes, #18 becomes bin 1 and the
  feature loads no bank. Also: is `VX_ALUCARD` loaded once per Alucard player (4 copies online)?
- **Q3.** Does the familiar's resolve call (823C4E00, owner machine) apply the HP loss synchronously? If yes, the
  enemy-HP hook (82246DF0) is not needed.
- **Q4.** Keep the font edit (`font-glyphs`, three fonts in `font.arc`) for one line of description, or write the
  command in words? Recommended: words first; glyphs only if another mod needs arrows.
- **Q5.** Which game function spends MP for a spell (for Sword Brothers instead of a direct write)?
- **Q6.** Card icon: keep Dana's custom card drawing (6 proxy hooks, shared with Nathan), or accept Soma's Enchanted
  icon for Alucard through 5 small `host-func` patches (bin 2, no proxy)? Needs a check that no other character shows
  slot 3 once the byte test is gone.
  **Decided 2026-11-23 (user): Dana's card drawing.** Feature `card-icon` with Dana's 6 hooks (characters 2 and 12
  only), shared with Nathan; no `host-func` patch, Soma's icon stays as it is.
- **Q7.** Chapter 7/8 Hard chests need official DLC 01/02. Recommended: those two rows are `enabled_if` the DLC is
  present; the mod works without them (cards from enemies only).
- **Q8.** Why does Dana make `C_ARFM.COL` instead of adding the palettes to `aru/C_X2BASE.COL`? The comment
  (`familiar_art.py` 11-13) says weapons keep their own palette; if no other sprite in `aru/` names C_X2BASE, editing
  it in place would save the palette switch. Kept as Dana does until checked.
- **Q9.** Online: the Bat, Demon and Sword read copies owned only on the local machine (cpp 1835-1838, remote peers use
  1), so a peer's animation can differ from the owner's. Accept, or carry the copy count in the spawn event?
- **Q10.** Is there a game query for an enemy's current hurt shapes (or a live enemy list to walk) that the familiars can
  call from the player update instead of observing 823C4C40? It must give boxes per body part, with the guard flag.
