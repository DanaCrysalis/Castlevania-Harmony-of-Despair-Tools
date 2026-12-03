# Getsu Fuma template RE (character host, R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllFuma` (DLC 16, Getsu Fuma; v0.6.0, Wrexxial). No game run. The template is
`tools/charhost/templates/fuma.json` (`host:fuma`: the name follows the module), checked by
`tools/charhost/test_fuma.py`; the test character is `make_test_character.py --template fuma` (`charhost-fuma13`). The
HoD proxy still needs its `fuma` line in `gen_charhost.py` (§11, the proxy owner's file) before a game can run the
host. Owed game checks: §10. Method, terms and tags as in `SIMON_TEMPLATE_RE.md` and `JULIUS_TEMPLATE_RE.md`; this
file repeats them only where Getsu differs.

**Read first (what differs from Simon and Julius):**
1. **Getsu's module is Simon's code.** Its base player class sits at Simon's rvas (state constructor 0x1C6F8, TryHurt
   0x1C760, no-floor 0x1C8B0, the attack states' start-motion 0x1BEF8, martial query 0x14638, setState 0x14690) and
   283 of the 288 ctrl vtable entries have Simon's code shape (loose fingerprint); 348 of his 374 `.pdata` functions
   match one of Simon's. The five that differ: 1 (init), 95, 249, 261, 274 (§2.2).
2. **He has no states 37-52.** Init makes objects for 1-36 and 53 only (Simon's layout without Simon's 37). **Slots:
   37-52 = 16**, all made by the engine, on a copy of **state 20's vtable** (§4.4). State 29 has an object (TryHurt's
   kind 13), so `hurt` = 26-30, as Simon's.
3. **No native special state, no command table.** His init sets no command table (ctrl+332/336 stay 0 from the base
   constructor) and no capability bit (ctrl+528 = 0). Ctrl entry 267 then answers −1, so the exe (`sub_82449A40`)
   never asks the martial query: the template's `martial_query` hook is **not answerable** and the Mod Loader refuses a
   `host:fuma` entry's `commands`. His specials are inside the attack states 23-25 (§6).
4. **His sword fires a wave, keyed to weapon 144.** Weapon 144 is his own sword (DLC 16's only weapon row, item 0xC3).
   States 23-25's updates fire the wave (a shot request) once per kind-0 swing when the swing's weapon index is 144;
   ctrl entry 261 answers the exe's weapon object a variant for 144. The four `cmplwi rX,0x90` are three **`imm16`
   patches** (`own_weapon_r4`, `own_weapon_r10`, `own_weapon_r11`) taking `package_weapon_index`, as Shanoa's
   `own_weapon`: the host's own copy of the sword (index ≥ 145) keeps the wave. **The request itself must still name
   144** (fixed 2026-12-04, §6 "The wave's shot"): the wave is DLC 16's shot DLL `dllshotFChadouken`, found by
   (type 10, id 144), so the three requests' `lwz r4,0x138(r11)` become `li r4,0x90` (`word` patch `wave_request`).
   **The wave also needs ctrl+752, the wave's level** (`word` patch `wave_level`, same section): the exe sets it only
   for character ids 10-11, so a host kept the init's -1 and its wave never showed. Stock Getsu's damage is the
   wave's, not the blade's.
5. **He is silent.** The module names no voice bank (entry 274 is the shared `li r3,0`) and his 114-word cue table is
   all 0. The template has no voice patches; a mod can't give a Getsu host a voice through the module (check GF13).
6. **ctrl is 848 bytes** (Simon 844): +0x348 the wave timer (f32), +0x34C the wave-fired flag (u8).

Sources and method:
- **One code version.** DLC modules have no TU patch. Every rva is read in the **plain image**:
  `dlc:16/data/player/dllFuma.dll` unpacked with `hodlib.xexclone.unpack_bytes`, 0x80000 bytes, base **0x83630000**,
  `.text` 0x10000-0x2BEC4, 374 `.pdata` entries. Disassembled with capstone.
- **Hashes.** Module sha256 `4d054b61c2cafac97708ec47283d3d362502acf49c95bb0e43584a68896abc83` (192512 bytes). Image
  sha256 `e3a6db35a2142914ea77c5430634647e2551cd2d98cfcc88bc42ccc5f6c61711`. `player_fuma.def` (156 bytes) sha256
  `e8fa5f7d1234afabbf69a9df07b7d6b61c7e8363797b8fa127032148f335246e`. Package folder `4409D8…58` (`package16.dat`).
- **Matching.** The loose fingerprint (words to the first `blr`, branch displacements and immediates masked) against
  Simon's and Julius's images. The four EXTRA functions were also compared in the recompiled code
  (`external/Harmony-of-Despair/generated/dllfuma` and `dllsimon`, and the `-more-dlc` copy): the same instructions,
  word counts 26/84/30/29; only the image base (`lis`) and Getsu's own data offsets differ.
- The exe facts come from `generated/default` (its asm comments).

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2890** (288 entries). Id = entries 143/144 → rva **0x11068** `li r3,11` (private). Motion copy entry 153 (rva 0x110D0, 268 × 8 from rva **0x1D90**). Sprite path 152 (rva 0x11078 → rva **0x1C68** whatever r5 says, *r4 = entry 147). Bank path 274: **none** (`li r3,0`). Voices 276 (rva 0x11328, 114-word table rva 0x25F0, all 0). ctrl is **848** bytes. |
| R2 | The body sprite string in the module (31 chars in a **40-byte** room); text ids, items, id, module name in `player_fuma.def` (one 156-byte record, **3** collection ids). No voice strings. |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x14690). Objects for **1-36, 53**; **37-52 null**. Slots **37-52 = 16** on state 20's vtable copy (§4.4). |
| R4 | X (pressed 0x20, kind 0) → state 23/24/25 → motion 73/74/75; with weapon 144 the update fires the wave. Sub-weapon (pressed 0x80, kinds 2-5) → shot request, motion 239/240 (222/223 for sub-weapon 17). Y (kind 1) → motion 0. No 0x100 path (ctrl+528 = 0), no commands. Off: suppress per button (§6). |
| R5 | Simon's fields and stock values: walk body+316 = 90.0 (rva 0x1D6C), jump object +28 = −290.0 (ctor rva 0x18E38 from rva 0x1D08), entry 10 with 580.0 (rva 0x1D70), one air jump ctrl+598 (TryDoubleJump rva 0x1CFA8). |
| R6 | The exe's box path: body boxes from the body art, the sword's from its art (DLC 16 `wp/p_wpad.opd`, one page). |
| R7 | `TryHurt` rva **0x1C760** (Simon's code); the same 13-byte table at rva **0x2838**. Kind 13 → state 29 (he has it). |
| R8 | As Simon's (shared base and exe paths). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31330 / 0x31334**, allocates **848** bytes (`li r3,0x350`),
  base constructor rva 0x118E0 (it zeroes ctrl+332-348 and ctrl+528), then the vtable rva 0x2890.
- **Init** (entry 1, rva 0x10090): base init rva 0x11C58, then per state 1-36 and 53: allocate, state-object
  constructor rva **0x1C6F8** (jump states 11-14: rva 0x18E38), vtable. At the end (r27 = rva 0x1C94): body+316 =
  [0x1D6C] 90.0, entry 10 with f1 = [0x1D70] 580.0, body+44 = [0x1D88] 1.0, **ctrl+0x34C = 0, ctrl+0x348 = 0.0**. No
  command table, no `ori` into ctrl+528 (Simon's init sets ctrl+332/336/344/348 and ctrl+528 |= 1).
- **Teardown** entry 5 rva 0x11018; delete entry 0 rva 0x10070.

### 2.2 Getsu's vtable (rva 0x2890) against Simon's (rva 0x28E8)

Shared stubs: **0x18FA0 = `li r3,1; blr`** (entry 147, the accept word of most states), **0x19DA8 = `li r3,0; blr`**
(entries 95, 128, 145, 146, 274, 286, 287 and others, the accept word of the rest), state reset 0x1CB18.

| # | Getsu (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x10070, 0x10090, 0x11010, 0x11018 | delete, init, update, teardown |
| 95 | 0x19DA8 (0) | Simon answers r4 == 25 here (role not traced) |
| 143, 144 | **0x11068** `li r3,11` | character id (private: these two words only; no `.pdata` entry, no call) |
| 145, 146, 286, 287 | 0x19DA8 (0) | 287 is asked only after 286 answers true: never for Getsu |
| 147 | 0x18FA0 (**1**) | files from the package: **already 1** (a DLC character) |
| 151 | 0x110C0 | *r4 = float rva 0x1D88 |
| 152 | 0x11078 | **sprite path**: *r4 = entry 147's answer, rva **0x1C68** `data/opd/player/fuma/p_fuma.opd` (no weapon art path) |
| 153 | 0x110D0 | motion table copy 268 × 8 from rva **0x1D90** |
| 235 | 0x11070 | `li r3,3` (role not traced) |
| 249 | 0x11238 | Getsu's own (Simon 0x140B0): fills a record by an id (6, 23-24, 32, 45-46); role not traced |
| 261 | 0x112F0 | **weapon variant**: r4 == 144 → ctrl+308 (air mode) 1 → 2, 2-3 → 1, else 0. Called by the exe's weapon object `sub_8246F5C0` (r4 = the weapon's index, r5 its class) |
| 268 | 0x14638 | martial query (base, Simon's) |
| 274 | 0x19DA8 (0) | **bank path: none** (Simon 0x11358 answers his VX_CIMON paths) |
| 276 | 0x11328 | voice cue by index 0-113 from rva 0x25F0: **every word 0** |
| 284 | 0x11108 | stock motion entry r4: rva 0x1D90 + 8·r4 |
| 285 | 0x13EA0 | group base (the base's 75-196 jump table, Simon's) |

**Base entries the host uses:** 86 setState 0x14690, 112 attack request 0x12EE8, 267 command matcher 0x143D8, 268
martial query 0x14638 (11 words), TryJump 0x1CD88, TryDoubleJump 0x1CFA8, TryBackdash 0x1D008, TryJumpKick 0x1CEF0,
TryHurt 0x1C760, no-floor 0x1C8B0, shot request 0x1CCA0, command block 0x1D600, action-53 check 0x1D4C8.

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x1C68 `data/opd/player/fuma/p_fuma.opd` (31) | **39 + NUL** (zeros to rva 0x1C90, the next data, floats; the only reference is the data word rva 0x1D68 to its start). `chost13/p_ch13.opd` (34) fits |
| Its pages | `p_fuma.opd` names `c_fuma.col`, `f_fuma00.csr`, `f_fuma01.csr` (two pages) | — |
| Voice banks / cues | **none** (entry 274 `li r3,0`; the cue table rva 0x25F0 is 114 zero words) | — |
| Def | `player_fuma.def`, one record of **156** bytes: Simon's layout with 3 collection ids | — |
| Def fields | +0x04 id 11; +0x08/0C/10 text 0x40060000/0x40070000/0x40080000 (package 16 × 4); +0x20 HP 300, +0x22 MP 100; +0x26.. 07 07 04 05 04; +0x2C 0x4FFC; +0x30 weapon **0xC3** (= weapon 144); +0x3C 0x2D8 (an item id; role not traced); +0x50..+0x5C 0x620, 0x622, 0x620, 0x621 (his sub-weapons); +0x6C `Fuma`; +0x7C `fuma/p_fuma`; +0x8C mode 2, +0x8D count **3**, +0x90.. 0x620-0x622 | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | Reached from | Name |
|---|---|---|---|---|---|
| 1-9, 11-19, 21 | 0x3260 … | (Simon's shapes; enters 1 0x16620, 7 0x17380, 11 0x19138, 12 0x19580, 15 0x17BD0, 17 0x17FF0, 18 0x180B0) | 1 | | stand, walk, crouch, jump, fall, landing … |
| 10 | 0x33A0 | 0x18AE8 / 0x18C40 / 0x18D98 | 0 | 19/20's updates | as Simon's 10 (its update calls its exit with a `bl`, rva 0x18D80) |
| **20** | **0x3378** | 0x18470 / 0x18588 / 0x18690 (exit shared with 19) | 0 | 15's update (rva 0x17D18) | as Simon's 20; **the slots' vtable donor** |
| 22 | 0x3418 | 0x198B0 / 0x19AC8 / 0x15FA8 | 0 | TryJumpKick | jump kick |
| **23** | 0x2D10 | 0x11358 / 0x11438 / 0x11510 | 1 | attack request | attack (ground): sword 73, wave |
| **24** | 0x2D28 | 0x11518 / 0x11668 / 0x11730 | 1 | | attack (crouch): sword 74; kinds 2-5 go on to 23 |
| **25** | 0x2D40 | 0x11738 / 0x11810 / 0x118D8 | 1 | | attack (air): sword 75, wave |
| 26-30 | 0x342C … 0x347C | 0x19DB0, 0x19F48, 0x1A0D0, 0x1A220, 0x1A388 (enters) | 0 | `TryHurt` | hurt (29: kind 13) |
| 31 | 0x3490 | 0x1A890 / 0x1AB48 / 0x1ABE8 | 0 | `TryHurt` | death |
| 32-36 | 0x34A4 … 0x34F4 | | | | revive, door, three-part action (Simon's) |
| 37-52 | — | **empty** | | | |
| 53 | 0x3508 | 0x1BA78 / 0x1BB58 / 0x1BCD8 | 0 | rva 0x1D4C8 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

The setState sites were found by scanning every entry-86 call (`lwz r11,0x158(r11)`) for its `li r4,N`: nothing in
the module enters 37-52.

### 4.4 Script-state slots (decided here)

- **K = 16: 37-52.** Null, nothing enters them, setState accepts them. `K_MIN` is 8.
- **Donor: state 20's vtable** (rva 0x3378: acc `li r3,0` 0x19DA8, reset 0x1CB18; enter 0x18470 and update 0x18588
  referenced only by the vtable, exit 0x18690 by 19's and 20's vtables; no `bl`/`b` to any of them). The engine gives
  every slot a copy of it with its thunks (charhost.h's vtable copy), so the native 20 is untouched. **Not state 10**
  (Julius's donor): Getsu's (Simon's) 10 update calls its exit directly (`bl` at rva 0x18D80), and the template schema
  wants `direct_calls` 0. Slot objects: 32 bytes (≥ state 20's 20; the engine writes words 4-16), through the allocator
  word rva 0x31330 (teardown frees through 0x31334).

### 4.5 Motion ids and the free ids **[code]**

- Sword: 73 (0x49) standing, 74 (0x4A) crouching, 75 (0x4B) in the air. Sub-weapons: 239/240 (0xEF/0xF0) standing/air,
  222/223 (0xDE/0xDF) for sub-weapon 17. Kind 1: motion 0.
- **Free** (stock word 0 = 0xFF, never a `li` or compare immediate anywhere in the module, ≥ 197): **197-201, 203,
  205-219, 221, 224-235, 241-243, 245-250, 254, 257, 258, 260-267** (54; fuma.json motions `free`). The same rule
  gives Julius's 45.

## 5. R8 and the exe paths

As Simon's: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1; 0x100 only with ctrl+528 & 512, **off for
Getsu**), `82450C88` the sub-weapon (0x80). `8244FFF8` (guardian, bit 0x80) stays off. The command path:
`sub_82449A40` asks ctrl entry 267 (rva 0x143D8: −1 at once when ctrl+332 is 0) and only for an index ≥ 0 the martial
query (entry 268): never for Getsu.

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → 23/24/25: motion 73/74/75, ctrl+0x348 = 0.0, ctrl+0x34C = 0. Update (23 rva 0x11438, 24 0x11668, 25 0x11810): while ctrl+580 = 0, local (ctrl+556 = 1), kind 0, **ctrl+312 == 144** and ctrl+0x34C = 0: ctrl+0x348 += ctrl+564; once it was ≥ 0.1 (rva 0x1CB0) the shot request (r4 = 144, r5 = 1, r6 = ctrl+752) fires the wave, ctrl+0x34C = 1 | `weapon_x` suppress 0x20 (also 53; with it goes the wave) |
| Y (kind 1) | state 23 with kind 1: motion 0 | `weapon_y` suppress 0x40 (also 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 → `82450C88` → 23-25: shot request (rva 0x1CCA0, ctrl+312, 2), motion 239/240 (222/223 when ctrl+312 = 17); 24 hands it on to 23 | `subweapon` suppress 0x80 |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1D4C8) | `action_53` redirect 53 → 1 |
| Weapon variant | the exe's weapon object `sub_8246F5C0` asks entry 261 (r4 = index): 144 → 1/2 by the air mode | (with the sword) |

**The 144 compares** (`WEAPON_INDEX_CAPS.md`): 0x112F0 `cmplwi r4,0x90` (entry 261), 0x1149C `cmplwi r10,0x90` (23's
update), 0x116B8 and 0x11860 `cmplwi r11,0x90` (24's and 25's updates). The 17 compares at 0x113C0/0x11798 are a
sub-weapon index (kinds 2-5), left as they are. The `imm16` patches write the host character's own weapon index
(`package_weapon_index`, read from its installed package at each host build, `playerhost.host_values`) into the four;
Getsu's own sword (144), if a host equips it through his bit, then swings without the wave.

**The wave's shot (2026-12-04, Opus) [code], game run before the fix.** With only the compares patched, the host's
swing queued the request (ctrl+0x34C 0 → 1) with r4 = ctrl+312 = the package's index (0x9E) and no wave came; a
penned Axe Armor kept 5000 HP (stock Getsu: 4978). The path, in `generated/default` and `generated/dllshotfchadouken`:
- The module's request (rva 0x1CCA0) pushes a 44-byte record (+0 the index, +4 kind 1) on ctrl+420. The exe drains
  it (`8244CE88` → `8244CA98` → `8246C4B0`, kind 1: a 164-byte weapon-shot object, vtable 0x821E9B18; it preloads
  `8248D998(10, index)` for an index outside the built-in list `8248B3F0`). Its launch (vt+88 `8246FB18` →
  `824881C8`, kind 1 → type 10) calls `82487EF8(10, index, …)`: the built-in type-10 shots (`8248A0E0`, a switch over
  base weapon indexes 6 … 142, no 144), then the DLC shot registry (`82486AB0(type, id)`, ENEMY_AI.md §2.3).
- DLC 16's `dllshotFChadouken.dll` registers as **(10, 144)** (its vt+96 info, rva 0x119B0: `li r6,10; li r9,144`).
  So the registry has no (10, 0x9E): the package's index finds no shot. Nothing in the path reads the owner's
  character id as a gate (`8246FB18` only moves the start point for character 16).
- **Fix:** the template's `word` patch `wave_request` writes `li r4,0x90` (0x38800090) over the three
  `lwz r4,0x138(r11)` (0x808B0138) at rvas **0x114E4, 0x11704, 0x118AC**, each just before its `bl` to the request.
  The compares (`own_weapon_r10`/`r11`) still decide whether a swing fires; the request then names 144. Row 144
  (DLC 16) is there whenever the host is (the template needs DLC 16).
- **Stock Getsu's sword blade does no damage of its own** [game, timing]: his first HP drop on a penned Axe Armor comes
  at ctrl+568 ≈ 0.20 s, after the wave leaves at 0.1 s (sweep run `hit2_fuma_stock`, 2026-12-04). His row's +28 is
  0 (weapon rows' +28 feeds the swing's extra effect in `82469D18` → `8246C840`). So a host with the wave hits as
  he does; without it, it hits nothing.
- **The sweep's live `li r4,0x90` check was not valid:** on this runtime a seat's clone is recompiled code (the clone
  kit builds it on the PC), so writing guest code bytes at run time changes nothing. Code changes go through the
  template's patches and a host rebuild (the build key holds the template's patches).
- **`wave_request` alone was not enough: ctrl+752, the wave's level** [code + game, 2026-12-04]. Rebuilt with
  `wave_request` (li r4,0x90 at the three sites in the clone), the swing still made no wave and Axe Armor kept 5000.
  A probe of the object list showed stock Getsu's swing makes a weapon-shot object (vtable 0x821E9B18) and a second
  object (0x821EA188) about 0.09 s in; the host's made neither, though its queued record was stock's but for **+12**:
  0 for Getsu, 0xFFFFFFFF for the host. +12 is ctrl+752 (the request's `lwz r6,752(r11)`), which `8246C4B0` stores
  at the shot's +160. The module's init (rva 0x118E0) sets it to -1 (`li r5,-1` at **rva 0x11A50**, used only by
  `stw r5,0x2F0(r3)` at 0x11ACC); its setter is vt+544 (rva 0x147B8). In the exe, `8244D4E8` calls the setter only
  when the owner's vt+576 (the character id) is 10 or 11: 0, 1 or 2 from his sword's level (`8245D320`: below 20
  → 0). `82450658` also calls it (ctrl+2660, when ctrl+2352 = 1). A host (ids 12-16) kept -1. Writing ctrl+752 = 0
  at run time (data, so it takes effect) gave the wave and 4-5 HP a swing on a penned Axe Armor.
- **Fix 2:** `word` patch `wave_level`: `li r5,-1` (0x38A0FFFF) → `li r5,0` (0x38A00000) at rva 0x11A50: a host
  starts at stock Getsu's first wave. Game run after the rebuild (`fix2`, seat 13 test character): ctrl+752 = 0,
  the wave shows on each standing swing and a penned Axe Armor goes 5000 → 4996 → 4991 → 4987 → 4982, as stock
  Getsu's (5000 → 4996 → 4991 → 4987). Limit: the host's wave doesn't grow with the sword's level (the exe's
  level pick is for ids 10-11 only).

## 8. R6: boxes and the equipment (design 12g)

- **Weapon:** `dlc:16/data/item/weaponset_dlc16.dat` row 0 (index **144**, item 0xC3 = the def's +0x30), mask **0x400**
  (his bit alone), class 17 at +0x08, sprite id **0xAD** in his slot 11. Its text is in DLC 16's
  banks (the template's `text` is null: a mod names it). Art: DLC 16 `data/opd/weapon/wp/p_wpad.opd`, `f_wpad.csr`,
  `c_wpad.col`; the exe's `8246CA28` gives index 144 its package's prefix. The .opd names the body's palette
  `c_fuma.col`, not `c_wpad.col` (check GF6 notes whether that resolves in a host). A host package copies the row (seat
  bit, sprite slot) and the three files.
- **Bits 0x400** [data]: guardset base 141 rows, DLC 2: 4, DLC 3: 4, DLC 4: 1, DLC 7: 5; subweaponset DLC 16: 3 (17-19,
  his own). No row of the base or DLC soulset, glyphset, learningset or beast4set has 0x400 (spiritset and
  darkmagicset not scanned).

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1C760 (Simon's code): the byte table rva **0x2838** (`70705858606060606060000068`), 1-2 → 26, 3-4 →
27, 5-10 → 28, 11-12 → 30, 13 → 29. `hurt_react` stays refused for `host:fuma` (the recompiled switch, as Simon's).

## 10. Owed game checks (the runner; template `checks`)

GF1 (stock Getsu layout: ctrl+0 = 0x83632890, ctrl+528 = 0, ctrl+332 = 0, body+316 90.0, jump +28 −290.0, ctrl+708
580.0, ctrl+0x348/0x34C 0, slot words 0 for 37-52), GF6 (the seat-13 host boots with `charhost-fuma13`: the preload
opens `chost13/p_ch13.opd`, his body draws, X swings with the package's sword art; its `c_fuma.col` name), GF7 (script
state in slot 37; a hit still knocks back; the native 20 still works), GF8 (each native_off group), GF9 (move
scales), GF10 (air jumps), GF11 (air_mode, crouch, in_water), **GF12** (at seat 13: the wave fires once per swing with
the package's sword, standing/crouching/air, and each of his three sub-weapons), GF13 (silent: no bank opened). All
need the proxy's `fuma` line (§11) and the user's OK for a game run.

## 11. Facts for the template and the proxy (summary)

`dllFuma` base 0x83630000 (`.text` 0x10000-0x2BEC4). ctrl 848 bytes. Factory 0x10000, allocator words
0x31330/0x31334, init 0x10090, teardown 0x11018, ctrl vtable 0x2890 (id 0x11068 `li r3,11` behind 143/144), update
entry 3 0x11010, setState 0x14690, attack request 0x12EE8, martial query 0x14638, TryHurt 0x1C760, no-floor 0x1C8B0,
hurt table 0x2838, state ctor 0x1C6F8, jump ctor 0x18E38, sprite 0x1C68 (≤ 39), no banks, voice table 0x25F0 (all 0),
motion table 0x1D90, 144 compares 0x112F0/0x1149C/0x116B8/0x11860. Slots 37-52 on state 20's vtable (0x3378).
`native_off`: `subweapon` 0x80, `weapon_y` 0x40, `weapon_x` 0x20, `action_53`. The HoD proxy's `gen_charhost.py` needs
`"fuma"` in `TEMPLATES` and the EXTRA line
`"fuma": {"ctor": (0x1C6F8, 26), "tryhurt": (0x1C760, 84), "nofloor": (0x1C8B0, 30), "startmotion": (0x1BEF8, 29)}`
(Simon's numbers exactly; no `slotaccept`: state 20's accept word is already 0). Tried offline 2026-12-02: the
generator takes it (7 templates with julius; fuma 23 fields, 4 native_off groups, 54 free motions, slot vtable 0x3378,
32-byte slot objects).
