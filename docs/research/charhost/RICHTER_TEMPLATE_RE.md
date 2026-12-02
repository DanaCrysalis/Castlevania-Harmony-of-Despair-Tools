# Richter template RE (character host, R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllRichter` (DLC 13, Richter Belmont; v0.6.0, Wrexxial). No game run. The
template is `tools/charhost/templates/richter.json` (`host:richter`), checked by `tools/charhost/test_richter.py`; the
test character is `make_test_character.py --template richter` (`charhost-richter13`). The HoD proxy still needs its
`richter` line in `gen_charhost.py` (§11, the proxy owner's file) before a game can run the host. Owed game checks:
§10. Method, terms and tags as in `JULIUS_TEMPLATE_RE.md` and `MARIA_TEMPLATE_RE.md`; this file repeats them only where
Richter differs.

**Read first (what differs from Julius and Maria):**
1. **Richter is Julius's shape** (a DLC character, entry 147 already 1, a private id function `li r3,5`, ctrl 844
   bytes, the whip on the Vampire Killer row), closest in code to Maria (305 of his 417 functions match hers one to
   one, 281 Julius's). His id function is behind **three** vtable words: entries 143, 144 **and 145** (no call, nothing
   outside the vtable). A host clone answers the seat on 145 too; what 145 is for is not traced (other modules answer
   a constant there: Maria 8, Julius 6). Design §12 already lists Richter's 145 as accepted.
2. **His own states 37-42 and 10 stay live.** 37 and 41 are his two command specials (his command table at ctrl+336
   lists 37 and 41), 38 the item crash (pressed 0x100, MP), 39 an air move on the backdash button, 40 a move from state
   10 on jump, 42 the whip hold (Julius's 39), 10 his own (from 19/20). **Slots: 43-52 = 10** (null in his module) on a
   copy of **state 37's vtable** (Maria's donor): his state 10 shares its exit (rva 0x1A4E8) with 12 other states, so
   it can't be Julius's donor here.
3. **No up or diagonal whip.** His state 23-25 enters never ask the stick (his entry 261 is the shared `li r3,0`), and
   his init sets ctrl+528 |= **0x41** (no 512: the exe never starts a whip from 0x100 for him). `native_off` has no
   `whip_alt`; it has `item_crash` (0x100) and `backdash` (0x200) instead.
4. **His body's page names are in capitals** inside `P_0S_RIC.OPD` (`C_0S_RIC.COL`, `S0_RI_00.CSR`, and six as
   `SO_RI_1A.csr`, a letter O), in lower case on disk (`s0_ri_00.csr`) except the six. The stock package works, so the
   game's lookup ignores case there; the test character publishes them under the names the .opd gives (RC6 checks it).
5. **Four flag bytes** at ctrl+0x348-0x34B: the whip hold (as Julius's), command once per jump (0x349), item crash once
   per jump (0x34A), the air move 39 once per jump (0x34B). The update (entry 3) clears 0x349-0x34B while ctrl entry
   163 answers 0 or 1 (on the ground, inferred).

Sources and method:
- **One code version.** DLC modules have no TU patch. Every rva is read in the **plain image**:
  `dlc:13/data/player/dllRichter.dll` unpacked with `hodlib.xexclone.unpack_bytes`, 0x80000 bytes, base **0x83360000**,
  `.text` 0x10000-0x2E594, 417 `.pdata` entries. Disassembled with capstone.
- **Hashes.** Module sha256 `adb65471d516778b035eb23f02dc7192073cd7baa06b501c7ba965f1cd9806b4` (196608 bytes). Image
  sha256 `06a8f7c1982c6a44c5ab0791e955a5cd8ec47167e501bbeecaca3e06000aad1c`. `player_richter.def` (168 bytes) sha256
  `16158621fe7af89414ac7b344317b00af307b70400bf203ced9c46f506db6761`. Package folder `790C6B…58` (package13.dat).
- **Matching.** The loose fingerprint (to the first `blr`, branch displacements and immediates masked). Ctrl vtable
  against Maria's: 282 of 288 entries match (1, 3, 152, 164, 266, 283 differ); against Julius's 278 (1, 3, 38, 151,
  164, 248, 249, 261, 266, 285 differ). Maria's/Julius's constructor, TryHurt, no-floor, attack request, Try*
  functions, jump constructor, command block and action-53 check each have exactly one Richter match.
- The function word counts follow the template rule (the `.pdata` length, else to the first `blr`); the rule gives
  every count in julius.json back on Julius's image.

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2DA8** (288 entries) over base vtable rva **0x34B0**. Id = entries 143/144/145 → rva **0x11420** `li r3,5` (private). Update entry 3 → rva 0x11358 (base update 0x14590, then the flag clear). Motion copy entry 153 (rva 0x114A0, 268 × 8 from rva **0x2240**). Sprite path 152 (rva 0x11428 → rva 0x2094; r5 ≠ 0 → the whip art rva 0x2044, *r4 = 0). Banks 274 (rva 0x11660), voices 276 (rva 0x11680, 114-word table rva **0x2AE0**, 65 named cues). ctrl is **844** bytes. |
| R2 | Strings in the module (sprite 32 chars in a **44-byte** room, en bank 22 in 24, ja bank 23 in 24, cues `VX_RIC_<x>`); text ids, items, id, module name in `player_richter.def` (one 168-byte record, Julius's layout, **6** collection ids). |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x16C68). Objects for **1-28, 30-42, 53**; **29 and 43-52 null**. Slots **43-52 = 10** on state 37's vtable copy (§4.4). |
| R4 | X (pressed 0x20, kind 0) → 23/24/25 → motion 187, ctrl+0x348 = 1 (the hold). Sub-weapon (pressed 0x80, kinds 2-5) → shot request rva 0x1BF40, motion 239. Item crash: pressed 0x100 in his own code → 38. Backdash button 0x200: ground → 6 (base TryBackdash), air → 39. Commands → 37/41. Off: suppress per button (§6). |
| R5 | Julius's fields and stock values: walk body+316 = 90.0 (rva 0x221C), jump object +28 = −290.0 (ctor rva 0x1DE90 from rva 0x20D4), entry 10 with 580.0 (rva 0x2198), one air jump ctrl+598 (TryDoubleJump rva 0x1C248). |
| R6 | The exe's box path: body boxes from the body art, the whip's from its art (`p_wp74`, one page). |
| R7 | `TryHurt` rva **0x1BA00** (84 words, Maria's shape); the same 13-byte table at rva **0x2D28**. Kind 13 → state 29, **which Richter lacks** (as Julius). |
| R8 | As Julius (shared base and exe paths), without the 0x100 whip (no bit 512). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10008 (0x10000 is a `li r3,1; blr`, entries 147 and 283): allocator/free words rva **0x31330 /
  0x31334**, allocates **844** bytes (`li r3,0x34C`), base constructor rva 0x13F10 (base vtable 0x34B0), then the
  vtable rva 0x2DA8.
- **Init** (entry 1, rva 0x10100, 1173 words): base init rva 0x14220, then per state: free (rva 0x11518), allocate,
  state-object constructor rva **0x1B998** (+0 vtable, +4 ctrl, +8 ctrl+88, +12 entry 271, +16 0.0 from rva 0x2118;
  jump states 11-14: rva 0x1DE90), vtable. At the end (r25 = rva 0x2114): body+316 = [0x221C] 90.0, entry 10 with f1
  = [0x2198] 580.0, body+44 = [0x2238] 1.0, ctrl+332/336/348 = rva 0x2AC8 / 0x2AD0 / 0x2AD8, ctrl+340 = 2, ctrl+344 =
  10, **ctrl+528 |= 0x41** (`ori` at rva 0x1131C), ctrl+0x348-0x34B = 0.
- **Teardown** entry 5 rva 0x113D0 (frees ids 0-53); delete entry 0 rva 0x100E0.

### 2.2 Richter's vtable (rva 0x2DA8)

Shared stubs: **0x10000 = `li r3,1; blr`** (entries 147, 283 and the accept word of most states), **0x16E38 = `li
r3,0; blr`** (entries 146, 261, 275, 286, 287 and other states' accept word), state reset 0x1BDB8.

| # | Richter (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x100E0, 0x10100, 0x11358, 0x113D0 | delete, init, update (base 0x14590, then clears 0x349-0x34B while entry 163 answers 0 or 1), teardown |
| 143, 144, 145 | **0x11420** `li r3,5` | character id (private: these three words only) |
| 146 / 147 | 0x16E38 (0) / 0x10000 (**1**) | 147 = files from the package: **already 1** |
| 151 | 0x11488 | *r4 = float rva 0x2D64 |
| 152 | 0x11428 | **sprite path**: r5 = 0 → *r4 = entry 147, rva **0x2094**; r5 ≠ 0 → *r4 = 0, rva 0x2044 (`data/opd/weapon/wp/p_wp74.opd`, base data) |
| 153 | 0x114A0 | motion table copy 268 × 8 from rva **0x2240** |
| 164 | 0x11590 | his own (role not traced) |
| 248 | 0x165C8 | as Julius's 248 shape (floats by air mode; role not traced) |
| 261 | 0x16E38 | `li r3,0`: **no stick direction** (Julius's answers it for class 17) |
| 266 | 0x116B0 | r4 & 0x40 and the current state (entry 240) is 42 (Julius: his hold 39) |
| 274 / 276 | 0x11660 / 0x11680 | bank path (r4 = 0 → 0x2064, else 0x207C) / voice cue by index 0-113 from rva 0x2AE0 |
| 284 | 0x114D8 | stock motion entry r4: rva 0x2240 + 8·r4 |
| 285 | 0x16470 | the base rule (75-196 → the group base), as Maria's |
| 286, 287 | 0x16E38 | `li r3,0` (so the exe never asks 287) |

**Base functions the host uses:** 86 setState 0x16C68, 112 attack request 0x154B8, 268 martial query 0x16C10 (11 words,
the same fingerprint as Julius's), TryJump 0x1C028, TryDoubleJump 0x1C248, TryBackdash 0x1C2A8, TryJumpKick 0x1C190,
TryHurt 0x1BA00, no-floor 0x1BB50, shot request 0x1BF40 (sub-weapons), command block 0x1C9D8, action-53 check 0x1C778,
attack states' start motion vt[5] 0x1B130 (31 words: writes ctrl+584, ctrl+7 = ctrl+8 = 1, the timers; keeps r5 at
obj+0x1C).

### 2.3 Richter's own helpers **[code]**

| rva | Called from | Does |
|---|---|---|
| 0x116F8 | the air states' updates (11-16), 39's and 40's | local, entry 42 false, ctrl+0x349 == 0 → the command block (rva 0x1C9D8) |
| 0x11788 (r4) | almost every state update (r4 = 1 in the air states and 39/40) | local, entry 42 false, (r4: ctrl+0x34A == 0) → rva 0x1C8B0 |
| 0x1C8B0 | 0x11788 | Maria's beast gate (her 0x1B148) for one state: local, entries 42/39 no, ctrl+692 == 0, ctrl+596 set, MP ≥ ctrl+764, **pressed 0x100** → setState **38**, MP spent |
| 0x11810 | the air states' updates (11-16) | local, entry 42 false, ctrl+0x34B == 0, ctrl+0x344(12, 6), **pressed 0x200** → setState **39** |
| 0x118D0 | state 10's update (time in state ≤ [0x2180]) | local, entry 42 false, ctrl+0x344(12, 9), **pressed 0x10** (jump) → setState **40** |

ctrl+0x344 is a function pointer (the base ctrl's last word; Maria and Julius call it too); what it answers for (12,
6) and (12, 9) is not traced (a move-permission query, inferred).

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x2094 `data/opd/player/ric/p_0s_ric.opd` (32) | **43 + NUL** (zeros to rva 0x20C0, the floats; nothing refers inside). `chost13/p_ch13.opd` (34) fits |
| Its pages | `P_0S_RIC.OPD` names `C_0S_RIC.COL`, `S0_RI_00`-`0A`, `0C`-`16`, `19.CSR` and `SO_RI_1A`-`1F.csr` (29 pages) | — |
| Voice banks | rva 0x2064 `\data\sound\VX_RICHTER` (22), 0x207C `\data\sound\VXJ_RICHTER` (23) | 24 each |
| Voice cues | table rva 0x2AE0 (114 words), 65 named `VX_RIC_<x>` (1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-33 WAZA01-14 + START/ANSWER_WAZA, 70-71 ETC, 80-81 WARP, 82-85 and 87-92 partners, 93-106 and 108-113 revive/temp/select/chat/title) | `VX_RIC_` (7) → `VX_C13_` (7) |
| Whip art path | rva 0x2044 `data/opd/weapon/wp/p_wp74.opd` (entry 152 r5 ≠ 0, base data) | left as is |
| Def | `player_richter.def`, one record of **168** bytes: Julius's layout | — |
| Def fields | +0x04 id 5; +0x08/0C/10 text 0x34000000/0x34010000/0x34020000 (package 13 × 4); +0x20 HP 300, +0x22 MP 100; +0x26.. 08 05 05 05 04; +0x2C 0x4FFC; +0x30 weapon **0xAE**; +0x50 0x60F (sub-weapon 0), +0x60 0x8AF (a special; role not traced); +0x6C `Richter`; +0x7C `ric/p_0s_ric`; +0x8C mode 2, +0x8D count **6**, +0x90.. 0x60F-0x614. +0x14-0x1F differ from Julius's (not read by the template) | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | m | Reached from | Name |
|---|---|---|---|---|---|---|
| 1 | 0x33EC | 0x1F798 / 0x13848 / 0x1FAB8 | 1 | | many | stand |
| 6 | 0x3284 | 0x1D240 / 0x123A8 / 0x1D5C0 | 1 | | TryBackdash (pressed 0x200, ground) | backdash |
| 7 | 0x3374 | 0x1F168 / 0x12940 / 0x1F340 | 1 | | | crouch |
| **10** | 0x3298 | 0x12408 (b 0x1D610) / 0x12420 / 0x1A4E8 (shared) | 0 | | 19/20 updates (rva 0x1EDA8, 0x1F060) | his own; its update → 40 |
| 11-14 | 0x32D4, 0x32FC, 0x32E8, 0x3310 | 0x125A8 / 0x125C0 / 0x1E8E0 (11) | 1 | | TryJump, TryDoubleJump | jump, double jump |
| 15, 16 | 0x32AC, 0x32C0 | 0x12490 / 0x124A8 / 0x1DE60 (15) | 1 | | no floor | fall |
| 17, 18 | 0x3324, 0x3338 | 0x127F0, 0x12808 / 0x12820 / 0x1F768 | 1 | | | landing |
| 22 | 0x3990 | 0x18BF8 / 0x18E00 / 0x1A4E8 | 0 | | TryJumpKick | jump kick |
| **23** | 0x3228 | 0x11988 / 0x11A48 / 0x11AD8 | 1 | **187** (kind 0), 239 (2-5) | attack request | attack (ground) |
| **24** | 0x3240 | 0x11B40 / 0x11CA0 / 0x11D28 | 1 | | | attack (crouch) |
| **25** | 0x3258 | 0x11D90 / 0x11E58 / 0x11EC8 | 1 | | | attack (air) |
| 26-28, 30 | 0x39A4, 0x39B8, 0x39CC, 0x39E0 | 0x190E8, 0x192B0, 0x19420, 0x19578 (enters) | 0 | | `TryHurt` | hurt |
| 29 | — | **no object** | | | `TryHurt` kind 13 | |
| 31 | 0x39F4 | 0x19A88 / 0x19D40 / 0x19DE0 | 0 | | `TryHurt` | death |
| 32-36 | 0x3A08 … 0x3A58 | | | | | revive, door, three-part action |
| **37** | 0x3400 | 0x138A8 / 0x13A08 / 0x13B18 | 0 | **217** | the command block (ctrl+336[0] = 37) | command special 1 (sets ctrl+0x349); **the slots' vtable donor** |
| **38** | 0x33D8 | 0x13330 / 0x134C0 / 0x136E0 | 0 | **218** | rva 0x1C8B0 (pressed 0x100, MP) | item crash (sets ctrl+0x34A) |
| **39** | 0x33C4 | 0x12F50 / 0x130C0 / 0x132B0 | 1 | **254** | rva 0x11810 (pressed 0x200 in the air) | air move on the backdash button (sets ctrl+0x34B) |
| **40** | 0x33B0 | 0x12A00 / 0x12B78 / 0x12E20 | 1 | **25** | rva 0x118D0 (state 10, pressed 0x10) | move from 10 on jump; its update may enter 39 |
| **41** | 0x3428 | 0x13BD8 / 0x13CE0 / 0x1A4E8 | 0 | **33** | the command block (ctrl+336[1] = 41) | command special 2 |
| **42** | 0x3270 | 0x11F50 / 0x120D0 / 0x1A4E8 | 0 | 187-189 (recovery 191/192) | 23-25's exits while ctrl+0x348 is set and the next state is 1 | whip hold |
| 43-52 | — | **empty** | | | | |
| 53 | 0x3A6C | 0x1ACA8 / 0x1AD90 / 0x1AF10 | 0 | | rva 0x1C778 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

The setState sites were found by scanning every entry-86 call (`lwz r11,0x158(r11)`) for its `li r4,N`; no site passes
37 or 41 (only the command block, setState(ctrl+356)).

### 4.4 Script-state slots (decided here)

- **K = 10: 43-52.** Null, nothing enters them, setState accepts them. `K_MIN` is 8.
- **Not 37/41** (his command specials), **38** (item crash), **39/40** (his moves), **42** (the whip hold), **29**
  (TryHurt's kind 13).
- **Donor: state 37's vtable** (rva 0x3400: acc `li r3,0` 0x16E38, reset 0x1BDB8; enter 0x138A8, update 0x13A08, exit
  0x13B18, each referenced only by the vtable and `.pdata`, no `bl`/`b`). The engine gives every slot a copy (charhost.h's
  vtable copy), so the native 37 stays live. Slot objects: 40 bytes (37's own is 24), through the allocator word rva
  0x31330 (teardown frees through 0x31334). Not state 10 (Julius's donor): its exit 0x1A4E8 is shared by 13 states (3, 10, 22, 26-28, 30, 32-35, 41, 42).
- A host character's commands come from a script's `commands` data through the martial query hook (entry 268); the
  native table enters 37/41.

### 4.5 Motion ids and the free ids **[code]**

- Whip: 187 (0xBB); the hold 187-189 with recovery 191/192 (0xBF/0xC0); sub-weapon 239; specials 217, 218, 254, 25, 33.
- **Free** (stock word 0 = 0xFF, never a `li` or compare immediate anywhere in the module, ≥ 197): **197-201, 203,
  214-216, 228-233, 242, 245-250, 257, 258, 260-267** (32; richter.json motions `free`).

## 5. R8 and the exe paths

As Julius: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1; **0x100 not**: no bit 512), `82450C88` the
sub-weapon (0x80). `8244FFF8` (guardian, bit 0x80) stays off. Bit 0x40: the exe's 408-byte component
(`sub_82464070`; role not traced, as for Julius).

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → 23/24/25: motion 187 through vt[5]; ctrl+0x348 = 1. Update: released → 0x348 = 0. Exit with 0x348 still set and next state 1 → 42 | `whip` suppress 0x20 (also 53; with it goes 42) |
| Y (kind 1) | state 23 with kind 1: no motion | `weapon_y` suppress 0x40 (also 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 → `82450C88` → 23-25: shot request (rva 0x1BF40, param, 2), motion 239 | `subweapon` suppress 0x80 |
| **Item crash** | pressed 0x100 (input+4) → rva 0x1C8B0 through 0x11788 from almost every state update → 38 | `item_crash` suppress 0x100 |
| **Backdash button** | pressed 0x200: ground → TryBackdash → 6; air → rva 0x11810 → 39 | `backdash` suppress 0x200 (both go) |
| State 40 | pressed 0x10 (jump) in state 10 | (left native: suppressing jump would stop jumping) |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1C778) | `action_53` redirect 53 → 1 |
| Commands (37/41) | the command block (rva 0x1C9D8 → ctrl+356), also in the air once per jump (rva 0x116F8) | (left native; a script's `commands` answer the martial query) |

## 8. R6: boxes and the equipment (design 12g)

- **Weapon:** base `weaponset.dat` row 123 (index 123, item 0xAE = the def's +0x30; Julius's and Simon's row too), mask
  **0x1C** (Richter's 0x10), class 17, sprite id **0x74** in his slot 5 (+0x64), text 129. Art: base
  `data/opd/weapon/wp/p_wp74.opd`, `f_wp74.csr`, `c_wp74.col` (the .opd also names `p74.col`, absent in the base game
  too). A host package copies the row (seat bit, sprite slot) and the three files.
- **Bits 0x10** [data]: guardset base 150 rows, DLC 2: 5, DLC 3: 4, DLC 4: 5, DLC 7: 5; subweaponset base 6, DLC 2: 1,
  DLC 4: 4 (the same rows as Julius's 0x8). No soul, glyph, spell, beast or learning row has 0x10.

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1BA00: the byte table rva **0x2D28** (`70705858606060606060000068`), 1-2 → 26, 3-4 → 27, 5-10 → 28,
11-12 → 30, 13 → **29 (no object)**. `hurt_react` stays refused for `host:richter`.

## 10. Owed game checks (the runner; template `checks`)

RC1 (stock Richter layout: ctrl+0 = 0x83362DA8, ctrl+528 = 0x41, ctrl+344 = 10, body+316, jump +28, ctrl+708 = 580.0,
ctrl+0x348-0x34B = 0, slot words 0 for 29 and 43-52), RC6 (the seat-13 host boots with `charhost-richter13`: the
preload opens `chost13/p_ch13.opd`, his body draws with the capital page names, X whips with the package's art), RC7
(script state in slot 43; a hit still knocks back; the native 37 still works), RC8 (each native_off group), RC9 (move
scales), RC10 (air jumps), RC11 (air_mode, crouch, in_water), **RC12** (at seat 13: the whip hold 42, the item crash
38, backdash 6 and air move 39, the command specials 37/41, the move 40 from 10; names each move). All but RC1/RC9/RC11
need the proxy's `richter` line (§11) and the user's OK for a game run.

## 11. Facts for the template and the proxy (summary)

`dllRichter` base 0x83360000 (`.text` 0x10000-0x2E594). ctrl 844 bytes. Factory 0x10008, allocator words
0x31330/0x31334, init 0x10100, teardown 0x113D0, ctrl vtable 0x2DA8 (id 0x11420 `li r3,5` behind 143/144/145), base
vtable 0x34B0, setState 0x16C68, attack request 0x154B8, martial query 0x16C10, TryHurt 0x1BA00, no-floor 0x1BB50,
hurt table 0x2D28, state ctor 0x1B998, jump ctor 0x1DE90, sprite 0x2094 (≤ 43), banks 0x2064 / 0x207C (≤ 23), voice
table 0x2AE0 (65 × `VX_RIC_`), motion table 0x2240, capability `ori` 0x1131C (0x41). Slots 43-52 on state 37's vtable
(0x3400). `native_off`: `subweapon` 0x80, `weapon_y` 0x40, `whip` 0x20, `item_crash` 0x100, `backdash` 0x200,
`action_53`. The HoD proxy's `gen_charhost.py` needs `"richter"` in `TEMPLATES` and the EXTRA line
`"richter": {"ctor": (0x1B998, 26), "tryhurt": (0x1BA00, 84), "nofloor": (0x1BB50, 30), "startmotion": (0x1B130, 31)}`
(no `slotaccept`: state 37's accept word is already 0). Tried offline 2026-12-02 by monkeypatching the generator (no
file in `tools/hodproxy` written): it takes the template (25 fields with an object, 6 native_off groups, 32 free motions; startmotion
sig 0x38C677216E5B22F7, nofloor the same fingerprint as Julius's).
