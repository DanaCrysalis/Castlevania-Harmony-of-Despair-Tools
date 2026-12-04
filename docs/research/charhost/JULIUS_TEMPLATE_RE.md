# Julius template RE (character host, a sixth template: R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllJulius` (DLC 11, Julius Belmont; v0.6.0, Wrexxial). No game run. The
template is `tools/charhost/templates/julius.json` (`host:julius`), checked by `tools/charhost/test_julius.py`; the test
character is `make_test_character.py --template julius` (`charhost-julius13`). The HoD proxy still needs its `julius`
line in `gen_charhost.py` (§11, the proxy owner's file) before a game can run the host. Owed game checks: §10. Method,
terms and tags as in `MARIA_TEMPLATE_RE.md`, `SIMON_TEMPLATE_RE.md` and `SOMA_TEMPLATE_RE.md`; this file repeats them
only where Julius differs. Why: Dana's Rusty (PC-98 Rondo) character mod; on a Simon host Rusty loses the up and
diagonal whips, the Magnes swing and the hold pose, which Julius's module keeps (DANA_REQUESTS item 9).

**Read first (what differs from Maria and Simon):**
1. **Julius is Maria's shape** (a DLC character, entry 147 already 1, a private `li r3,4` id function), with his own
   whip code. The id function is behind **three** vtable words: entries 143, 144 **and 287**. `patch_id` and the
   template's `id_function` patch both accept that (no reference outside the vtable). The exe asks entry 287 only after
   entry 286 answers true (`sub_822510C8`, `sub_82256500`), and Julius's 286 is the shared `li r3,0`.
2. **His native states 37-41 and 10 stay live.** 37/38 are his two command specials (his command table at ctrl+336
   lists 37 and 38), 39 the whip hold, 40/41 the Magnes swing, 10 his own (entered from 19/20 and 39). **Slots: 42-52 =
   11** (null in his module), on a copy of **state 10's vtable** (acc 0, its own enter/update/exit referenced only by
   the vtable, 40-byte object): the engine copies the vtable (charhost.h), so the native 10 is untouched (Shanoa's live
   donor model).
3. **State 29 has no object** (as Soma): `TryHurt` still sends hurt kind 13 there. `hurt` = 26-28, 30.
4. **The directional whip needs weapon class 17.** State 23-25's enter asks ctrl entry 261 for the stick direction only
   when ctrl+320 (the weapon's class) is 17, the Vampire Killer's class (weaponset row 123, +0x08 = 17; Simon's whip row
   has 17 too). The host package's own weapon row is a copy of row 123, so it keeps class 17.
5. **His whip art has three pages.** `wp/p_wpa9.opd` names `f_wpa9_00.csr` … `f_wpa9_02.csr` and `c_wpa9.col`. The
   template schema's art names now take a paged `f_<stem>_NN.csr` (`template.ART_GAME_RE`, generic); a sprite then
   needs at least one page.
6. **ctrl is 844 bytes** (Maria 840): +0x348 is his whip-hold byte. **ctrl+528 |= 0x241**: 1 (martial query), 0x40
   (the exe gives the player a 408-byte component in `sub_82464070`; role not traced) and **512** (the exe's
   `82450860` also starts the kind-0 whip from pressed 0x100). So `native_off` has a `whip_alt` group (0x100).

Sources and method:
- **One code version.** DLC modules have no TU patch. Every rva is read in the **plain image**:
  `dlc:11/data/player/dllJulius.dll` unpacked with `hodlib.xexclone.unpack_bytes`, 0x80000 bytes, base **0x832D0000**,
  `.text` 0x10000-0x2E144, 395 `.pdata` entries. Disassembled with capstone.
- **Hashes.** Module sha256 `4ecdfeb4ea98ad5b019616fd26d81b4a24feba4d3b04560ba87dc2c0af20cb95` (196608 bytes). Image
  sha256 `a741745432cd43cc4c2249362fe1989fa7cefeb2adf52c2966d8eb440af4d3dd`. `player_julius.def` (168 bytes) sha256
  `9e4a805d719c99ac9e3876a97214f33cc940e9c029afb8e6ad32593c8db78443`. Package folder `6B3288…58`.
- **Matching.** The loose fingerprint (words to the first `blr`, branch displacements and immediates masked) against
  Maria's image: 285 of 288 base vtable entries match (38, 248, 249 differ, as Maria's against Simon's). Maria's
  constructor, TryHurt, no-floor, attack request, the Try* functions, jump constructor, base ctor/init/update/teardown,
  command block and action-53 check each have exactly one Julius match. Julius's attack-state start (vt[5], rva
  0x1DDE8, 29 words) matches Simon's `startmotion` 0x1BEF8.
- The exe facts come from `generated/default` (its asm comments).

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2E40** (288 entries) over base vtable rva **0x33A8**. Id = entries 143/144/287 → rva **0x116D8** `li r3,4` (private). Update entry 3 → base update rva 0x14020. Motion copy entry 153 (rva 0x11308, 268 × 8 from rva **0x22B8**). Sprite path 152 (rva 0x11298 → rva 0x2100; r5 ≠ 0 → the whip art rva 0x20B0, *r4 = 0). Banks 274 (rva 0x11688), voices 276 (rva 0x116A8, 114-word table rva **0x2B58**, 67 named cues). ctrl is **844** bytes. |
| R2 | Strings in the module (sprite 33 chars in a **48-byte** room, en bank 21 in 24, ja bank 22 in 24, cues `VX_JUL_<x>`); text ids, items, id, module name in `player_julius.def` (one 168-byte record, **6** collection ids). |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x166E8). Objects for **1-28, 30-41, 53**; **29 and 42-52 null**. Slots **42-52 = 11** on state 10's vtable copy (§4.4). |
| R4 | X (pressed 0x20, kind 0) → state 23/24/25 → motion 187, or 193/194 by the stick (entry 261, weapon class 17); 0x100 too (ctrl+528 & 512). Sub-weapon (pressed 0x80, kinds 2-5) → motion 239. Held X after a whip → 39 (hold) or, at a swing point, 40 → 41 (Magnes swing). Off: suppress per button (§6). |
| R5 | Maria's fields and stock values: walk body+316 = 90.0 (rva 0x2294), jump object +28 = −290.0 (ctor rva 0x1AE98 from rva 0x21A8), entry 10 with 580.0 (rva 0x2254), one air jump ctrl+598 (TryDoubleJump rva 0x1EE98). |
| R6 | The exe's box path: body boxes from the body art, the whip's from its art (`p_wpa9`, three pages). |
| R7 | `TryHurt` rva **0x1E650** (exact match of Maria's); the same 13-byte table at rva **0x2DA0**. Kind 13 → state 29, **which Julius lacks**. |
| R8 | As Simon/Maria (shared base and exe paths), plus the 0x100 whip (bit 512). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31498 / 0x3149C**, allocates **844** bytes (`li r3,0x34C`),
  base constructor rva 0x139A0, then the vtable rva 0x2E40.
- **Init** (entry 1, rva 0x100F8): base init rva 0x13CB0, then per state: allocate, state-object constructor rva
  **0x1E5E8** (jump states 11-14: rva 0x1AE98), vtable. At the end (r27 = rva 0x2134): body+316 = [0x2294] 90.0, entry
  10 with f1 = [0x2254] 580.0, body+44 = [0x22B0] 1.0, ctrl+332/336/348 = rva 0x2B40 / 0x2B48 / 0x2B50, ctrl+340 = 2,
  ctrl+344 = 10, ctrl+0x348 = 0, **ctrl+528 |= 0x241** (`ori` at rva 0x11218).
- **Teardown** entry 5 rva 0x11240; delete entry 0 rva 0x100D8.

### 2.2 Julius's vtable (rva 0x2E40) against the base (rva 0x33A8)

Shared stubs: **0x1AB38 = `li r3,1; blr`** (entry 147, the accept word of most states), **0x1AE90 = `li r3,0; blr`**
(entries 146, 275, 286, other states' accept word), state reset 0x1EA08, pure virtual 0x209C8.

| # | Julius (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x100D8, 0x100F8, 0x11238 (`b` 0x14020), 0x11240 | delete, init, update, teardown |
| 143, 144, 287 | **0x116D8** `li r3,4` | character id (private: these three words only) |
| 145 | 0x11290 `li r3,6` | a constant (Maria 8; role not traced) |
| 146 / 147 | 0x1AE90 (0) / 0x1AB38 (**1**) | 147 = files from the package: **already 1** |
| 151 | 0x112F8 | *r4 = float rva 0x22B0 |
| 152 | 0x11298 | **sprite path**: r5 = 0 → *r4 = entry 147, rva **0x2100**; r5 ≠ 0 → *r4 = 0, rva 0x20B0 (`data/opd/weapon/wp/p_wpa9.opd`, base data) |
| 153 | 0x11308 | motion table copy 268 × 8 from rva **0x22B8** |
| 248 | 0x11570 | Julius only (floats by air mode; role not traced) |
| 261 | 0x11470 | **stick direction** for r5 == 17 (the weapon class): ground 3/4, air 1-8, else 0 |
| 266 | 0x116E0 | pressed 0x40 and state 39, or 0x200 and state 40 (role not traced) |
| 274 / 276 | 0x11688 / 0x116A8 | bank path / voice cue by index 0-113 from rva 0x2B58 |
| 284 | 0x11340 | stock motion entry r4: rva 0x22B8 + 8·r4 |
| 285 | 0x11650 | group base: 0xBD → 0xBB, 0xC3 → 0xC1, 0xC4 → 0xC2, else 0 (Maria: the base's 75-196 rule) |

**Base entries the host uses:** 86 setState 0x166E8, 112 attack request 0x14F40, 268 martial query 0x16690 (11
words), TryJump 0x1EC78, TryDoubleJump 0x1EE98, TryBackdash 0x1EEF8, TryJumpKick 0x1EDE0, TryHurt 0x1E650, no-floor
0x1E7A0, shot request 0x1EB90 (sub-weapons), command block 0x1F4F0, action-53 check 0x1F3B8.

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x2100 `data/opd/player/julius/p_juli.opd` (33) | **47 + NUL** (next data, floats, at rva 0x2130; nothing refers inside). `chost13/p_ch13.opd` (34) fits |
| Its pages | `p_juli.opd` names `c_juli.col` and `f_juli00`-`f_juli22.csr` without `1e` (34 pages) | — |
| Voice banks | rva 0x20D0 `\data\sound\VX_JULIUS` (21), 0x20E8 `\data\sound\VXJ_JULIUS` (22) | 24 each |
| Voice cues | table rva 0x2B58 (114 words), 67 named `VX_JUL_<x>` (1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-34 WAZA01-15 + START/ANSWER_WAZA, 70-72 ETC, 80-81 WARP, 82-92 partners, 93-113 revive/temp/select/chat/title) | `VX_JUL_` (7) → `VX_C13_` (7) |
| Whip art path | rva 0x20B0 `data/opd/weapon/wp/p_wpa9.opd` (entry 152 r5 ≠ 0, base data; read once per player by the exe's `82464FE8` for the whip-hold / Magnes-swing components) | patch `whip_art` (kind `weapon_art`, 2026-12-04): the package's own `p_wp<id>.opd` and `li r11,1` at rva 0x112D4 (the package's device) when the package carries that art; else as is (CHARACTER_HOST_DESIGN §12k) |
| Def | `player_julius.def`, one record of **168** bytes: Simon's layout with 6 collection ids | — |
| Def fields | +0x04 id 4; +0x08/0C/10 text 0x2C000000/0x2C010000/0x2C020000 (package 11 × 4); +0x20 HP 300, +0x22 MP 100; +0x26.. 07 07 04 04 05; +0x2C 0x4FFC; +0x30 weapon **0xAE**; +0x50 0x60F (sub-weapon 0), +0x60 0x2083 (a special; role not traced); +0x6C `Julius`; +0x7C `julius/p_juli`; +0x8C mode 2, +0x8D count **6**, +0x90.. 0x60F-0x614 (his six base sub-weapons) | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | Reached from | Name |
|---|---|---|---|---|---|
| 1-9, 11-21 | 0x3888 … | (shared shapes; enters 1 0x18670, 11 0x1B1A8, 12 0x1B5B0, 15 0x19C50, 17 0x1A070, 18 0x1A1D0) | 1 (20: 0) | | stand, walk, crouch, jump, fall, landing … |
| **10** | **0x331C** | 0x12538 / 0x125E8 / 0x12750 | 0 | 19/20 updates (`li r4,10`), 39 (rva 0x1EAE8) | his own (motions 24/27); **the slots' vtable donor** |
| 22 | 0x3A2C | 0x1B908 / 0x1BB20 / 0x1C270 | 0 | TryJumpKick | jump kick |
| **23** | 0x32C0 | 0x117D8 / 0x118D8 / 0x119A0 | 1 | attack request | attack (ground) |
| **24** | 0x32D8 | 0x11A08 / 0x11B58 / 0x11C20 | 1 | | attack (crouch) |
| **25** | 0x32F0 | 0x11C88 / 0x11D98 / 0x11E60 | 1 | | attack (air) |
| 26-28, 30 | 0x3A40, 0x3A54, 0x3A68, 0x3A7C | 0x1BE00, 0x1BF98, 0x1C120, 0x1C278 (enters) | 0 | `TryHurt` | hurt |
| 29 | — | **no object** | | `TryHurt` kind 13 | |
| 31 | 0x3A90 | 0x1C780 / 0x1CA38 / 0x1CAD8 | 0 | `TryHurt` | death |
| 32-36 | 0x3AA4 … 0x3AF4 | | | | revive, door, three-part action |
| **37** | 0x3330 | 0x12758 / 0x12888 / 0x1C270 | 1 | the command block (ctrl+336[0] = 37) | command special 1 (motion 40) |
| **38** | 0x3344 | 0x12A10 / 0x12B10 / 0x1C270 | 0 | the command block (ctrl+336[1] = 38) | command special 2 (motion 33) |
| **39** | 0x3308 | 0x11EE8 / 0x121F0 / 0x1C270 | 0 | 23-25's exits while ctrl+0x348 is set and the next state is 1 | whip hold (the stick picks its direction through entry 261) |
| **40** | 0x3358 | 0x12C20 / 0x12E28 / 0x1C270 | 0 | 23-25's updates when rva 0x11748 finds a swing point (ctrl+328 == 8, ctrl+532 ≠ −1, ctrl+536/540) | Magnes swing (motion 258) |
| **41** | 0x336C | 0x133C0 / 0x133F0 / 0x1B7B0 | 1 | 40's update | after the swing (motions 34/32) |
| 42-52 | — | **empty** | | | |
| 53 | 0x3B08 | 0x1D968 / 0x1DA48 / 0x1DBC8 | 0 | rva 0x1F3B8 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

The setState sites were found by scanning every entry-86 call (`lwz r11,0x158(r11)`) for its `li r4,N`.

### 4.4 Script-state slots (decided here)

- **K = 11: 42-52.** Null, nothing enters them, setState accepts them. `K_MIN` is 8.
- **Not 37/38** (his command specials: the command table lists them; replacing either would drop a native special a
  Rusty port may want), **not 39-41** (the whip hold and the Magnes swing, the point of this template), **not 29**
  (TryHurt's kind 13).
- **Donor: state 10's vtable** (rva 0x331C: acc `li r3,0` 0x1AE90, reset 0x1EA08; enter 0x12538, update 0x125E8, exit
  0x12750, each referenced only by the vtable and `.pdata`, no `bl`/`b`). The engine gives every slot a copy of it with
  its thunks (charhost.h's vtable copy), so the native 10 stays live. Slot objects: 40 bytes (state 10's own size),
  through the allocator word rva 0x31498 (teardown frees through 0x3149C).
- A host character's commands come from a script's `commands` data through the martial query hook (entry 268); the
  native table enters 37/38.

### 4.5 Motion ids and the free ids **[code]**

- Whip: 187 (0xBB) forward, 193 (0xC1) / 194 (0xC2) by the stick (entry 261 → 3/4), 191 (0xBF) the recovery passed to
  vt[5]; the air variants 189/195/196 map to their ground ones through entry 285. Sub-weapon 239. Magnes swing 258.
- **Free** (stock word 0 = 0xFF, never a `li` or compare immediate anywhere in the module, ≥ 197): **197, 198, 205-213,
  216-219, 221, 223-231, 234, 235, 241-243, 245-248, 250, 253, 254, 257, 261-267** (45; julius.json motions `free`).

## 5. R8 and the exe paths

As Simon/Maria: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1, **0x100 kind 0 with ctrl+528 & 512 — on
for Julius**), `82450C88` the sub-weapon (0x80). `8244FFF8` (guardian, bit 0x80) stays off. Bit 0x40: `sub_82464070`
makes a 408-byte component (vtable 0x821E9408) for players with it (role not traced; owed J12 reads it beside the
swing).

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → 23/24/25: ctrl+320 == 17 → entry 261 → motion 187/193/194; vt[5](motion, 191); ctrl+0x348 = 1. Update: held near a swing point → 40; released → ctrl+0x348 = 0. Exit with 0x348 still set → 39 | `whip` suppress 0x20 (also 53; with it go 39-41) |
| **0x100 (kind 0)** | `82450860` with ctrl+528 & 512 → the same kind-0 whip | `whip_alt` suppress 0x100 |
| Y (kind 1) | state 23 with kind 1: no motion | `weapon_y` suppress 0x40 (also 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 → `82450C88` → 23-25: shot request (rva 0x1EB90, param, 2), motion 239 | `subweapon` suppress 0x80 |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1F3B8) | `action_53` redirect 53 → 1 |
| Commands (37/38) | the command block (rva 0x1F4F0 → ctrl+356) | (left native; a script's `commands` answer the martial query) |

## 8. R6: boxes and the equipment (design 12g)

- **Weapon:** base `weaponset.dat` row 123 (index 123, item 0xAE = the def's +0x30), mask **0x1C** (Julius's 0x8 and
  two other characters'), class 17 at +0x08, sprite id **0xA9** in his slot 4 (+0x60), text 129. Art: base
  `data/opd/weapon/wp/p_wpa9.opd`, `f_wpa9_00-02.csr`, `c_wpa9.col` (the .opd also names `p_juli.col`, a name the base
  game's copy carries too). A host package copies the row (seat bit, sprite slot) and the five files.
- **Bits 0x8** [data]: guardset base 150 rows, DLC 2: 5, DLC 3: 4, DLC 4: 5, DLC 7: 5; subweaponset base 6 (his six),
  DLC 2: 1, DLC 4: 4. No soul, glyph, spell or beast row has 0x8.

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1E650 (Maria's code): the byte table rva **0x2DA0** (`70705858606060606060000068`), 1-2 → 26, 3-4 →
27, 5-10 → 28, 11-12 → 30, 13 → **29 (no object)**. `hurt_react` stays refused for `host:julius`.

## 10. Owed game checks (the runner; template `checks`)

J1 (stock Julius layout: ctrl+0 = 0x832D2E40, ctrl+528 = 0x241, ctrl+344 = 10, body+316, jump +28, ctrl+708 = 580.0,
slot words 0 for 29 and 42-52), J6 (the seat-13 host boots with `charhost-julius13`: the preload opens
`chost13/p_ch13.opd`, his body draws, X whips with the package's art), J7 (script state in slot 42; a hit still knocks
back; the native 10 still works), J8 (each native_off group), J9 (move scales), J10 (air jumps), J11 (air_mode,
crouch, in_water), **J12** (at seat 13: the whip hold 39, the Magnes swing 40/41, the up whip 193 and the diagonal
whip 194, as for the real Julius). All need the proxy's `julius` line (§11) and the user's OK for a game run.

## 11. Facts for the template and the proxy (summary)

`dllJulius` base 0x832D0000 (`.text` 0x10000-0x2E144). ctrl 844 bytes. Factory 0x10000, allocator words
0x31498/0x3149C, init 0x100F8, teardown 0x11240, ctrl vtable 0x2E40 (id 0x116D8 `li r3,4` behind 143/144/287), base
vtable 0x33A8, base update 0x14020, setState 0x166E8, attack request 0x14F40, martial query 0x16690, TryHurt 0x1E650,
no-floor 0x1E7A0, hurt table 0x2DA0, state ctor 0x1E5E8, jump ctor 0x1AE98, sprite 0x2100 (≤ 47), banks 0x20D0 /
0x20E8 (≤ 23), voice table 0x2B58 (67 × `VX_JUL_`), motion table 0x22B8, capability `ori` 0x11218 (0x241). Slots 42-52
on state 10's vtable (0x331C). `native_off`: `subweapon` 0x80, `weapon_y` 0x40, `whip` 0x20, `whip_alt` 0x100,
`action_53`. The HoD proxy's `gen_charhost.py` needs `"julius"` in `TEMPLATES` and the EXTRA line
`"julius": {"ctor": (0x1E5E8, 26), "tryhurt": (0x1E650, 84), "nofloor": (0x1E7A0, 30), "startmotion": (0x1DDE8, 29)}`
(no `slotaccept`: state 10's accept word is already 0). Tried offline 2026-12-02: the generator takes it (6 templates,
22 fields, 5 native_off groups).
