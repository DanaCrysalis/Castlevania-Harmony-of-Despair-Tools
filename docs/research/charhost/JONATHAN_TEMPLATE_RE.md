# Jonathan template RE (character host, a seventh template: R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for the base game's `dllJonathan.dll` (Jonathan Morris; v0.6.0, Wrexxial). No game
run. The template is `tools/charhost/templates/jonathan.json` (`host:jonathan`), checked by
`tools/charhost/test_jonathan.py`; the test character is `make_test_character.py --template jonathan`
(`charhost-jonathan13`, weapon index 0x9B). The HoD proxy still needs its `jonathan` line in `gen_charhost.py` (§11,
the proxy owner's file) before a game can run the host. Owed game checks: §10. Method, terms and tags as in
`JULIUS_TEMPLATE_RE.md`, `CHARLOTTE_TEMPLATE_RE.md` and `SOMA_TEMPLATE_RE.md`; this file repeats them only where
Jonathan differs.

**Read first (what differs from Julius and Charlotte):**
1. **Jonathan's module has Julius's shape, but he is a base-game character.** His init matches Julius's in layout: 844-byte ctrl, the
   whip-hold byte ctrl+0x348, a command table, the whip art path in entry 152. His def and files are the base game's,
   as Charlotte's. So the template needs Charlotte's two base-game parts: the def `record` (record 2 of
   `player_default.def`) and the `package_files` patch (entry 147 answers 0 → the shared `li r3,1`).
2. **The id function is behind three vtable words** (143, 144, 287), as Julius's: private `li r3,3` at rva 0x117D8.
   Entry 286 is the shared `li r3,0`, so the exe never asks 287.
3. **He keeps eight native states of his own: 10 and 37-43.** 37-40 are his four command specials (his command table
   at ctrl+336 lists 37, 38, 39, 40). 41 (ground) and 42 (air) are an **MP skill on pressed 0x100**: TryMpSkill
   rva 0x1CB98 has Charlotte's TryCharge shape (§6). 43 is the whip hold (Julius's 39). **Slots: 44-52 = 9** (null in his
   module), on a copy of **state 38's vtable**. State 10, Julius's donor, is not used here: its exit is also called
   directly from its own update (rva 0x192A8).
4. **His X is the whip and nothing else.** State 23's kind 0 always plays motion 187 (188 crouching). No stick
   direction applies (unlike Julius's 193/194); the stick picks the direction only in the hold (43). The weapon tables have
   one row with his bit 0x4: base weapon 123, the Vampire Killer, which Julius's template uses too (mask 0x1C). The
   brief's "other weapon types" are his **sub-weapons**: all 12 base `subweaponset` rows, plus DLC 2 (1) and DLC 4 (4).
   The sub-weapon throw plays 239 (240 in the air), or 222 when ctrl+320 is 1.
5. **His weapon art needs no rename** (§8). The exe's `8246CA28` builds the special `ar/` form only for id 2 and
   `p_rap` only for id 6. Every other id, his 3 and any host seat included, gets `wp/p_wp%02x.opd` with the
   row's sprite byte for that id. His sprite byte is 0x75, so the host package ships `p_wp75.opd`, `f_wp75.csr` and
   `c_wp75.col` under their own names (Julius's paged form isn't needed).
6. **No exe whip on 0x100**: ctrl+528 |= **0x41** (1 martial query, 0x40 the exe's 408-byte component), without
   Julius's 512. Only his module reads pressed 0x100 (TryMpSkill). So `native_off` has `mp_skill` in place of Julius's
   `whip_alt`.

Sources and method:
- **The plain image.** `data/player_dll/dllJonathan.dll` unpacked with `hodlib.xexclone.unpack_bytes`: 0x80000 bytes
  at base **0x83120000**, `.text` 0x10000-0x2E124, 411 `.pdata` entries. Disassembled word by word with capstone.
  `generated/dlljonathan` (the TU2 recompile) was not used for rvas.
- **Hashes.** Module sha256 `3c2f7739925804d04a270c9655911eef14a51c6f2572d73bf527ce8a6c28b37d` (200704 bytes). Image
  sha256 `000a3f57b2df7fcbfb08c84f057ec5d4781a3aaacabc50f4a003f6d11363f060`. `player_default.def` sha256 `ca8970c0…22fb2a`
  (Soma's, Charlotte's and Shanoa's file).
- **Matching.** The loose fingerprint (words to the first `blr`, branch displacements and immediates masked) against
  Soma's image: 284 of 288 base vtable entries match. Against Julius's image, his constructor, TryHurt, no-floor,
  start motion, jump constructor, Try* functions, attack request, martial query, setState, shot request, command
  block and action-53 check each have exactly one Jonathan match (§11).
- **setState sites** were found by scanning every entry-86 call (`lwz r11,0x158(r11)`) for its `li r4,N`.
- The scratch scripts that made `jonathan.json` (`gen_jonathan.py` and friends) are in the session's scratchpad, not
  in the repo. The JSON is the record; `template.py` re-checks it against the image (`ok jonathan: every vtable word,
  stock byte and fingerprint holds`).
- The exe facts come from `generated/default` (its asm comments).

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2E18** (288 entries) over base vtable rva **0x3548**. Id = entries 143/144/287 → rva **0x117D8** `li r3,3` (private). Entry 147 → 0x16A88 `li r3,0` (patched to 0x16468 `li r3,1`). Motion copy entry 153 (rva 0x11398, 268 × 8 from rva **0x2298**). Sprite path 152 (rva 0x11320: r5 = 0 → rva **0x20EC**; r5 ≠ 0 → the whip art rva 0x2098; *r4 = entry 147 either way). Banks 274 (rva 0x116E8), voices 276 (rva 0x11710, 114-word table rva **0x2B68**, 70 named cues). ctrl is **844** bytes. |
| R2 | Strings in the module (sprite 29 chars in a **36-byte** room, en bank 23 in 24, ja bank 24 in 28, cues `VX_JON_<x>`); text ids, items, id and module name in **record 2** of `player_default.def` (file 0x1F8-0x2B3, 188 bytes, **12** collection ids). |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x168B8). Objects for **1-28, 30-43, 53**; **29 and 44-52 null**. Slots **44-52 = 9** on state 38's vtable copy (§4.4). |
| R4 | X (pressed 0x20, kind 0) → 23/24/25 → motion 187 (crouch 188), recovery 191 (192); exit with ctrl+0x348 set → 43 (the hold). Sub-weapon (pressed 0x80, kinds 2-5) → 239 / 240 / 222. Pressed **0x100** with MP → 41 / 42 (his module's TryMpSkill). Commands → 37-40. Off: suppress per button (§6). |
| R5 | Julius's fields and stock values: walk body+316 = 90.0 (rva 0x2264), jump object +28 = −290.0 (ctor rva 0x1DA30 from rva 0x2124), entry 10 with 580.0 (rva 0x21E8), one air jump ctrl+598 (TryDoubleJump rva 0x1C540). |
| R6 | The exe's box path: body boxes from the body art, the whip's from its art (`p_wp75`). |
| R7 | `TryHurt` rva **0x1BCD0** (Julius's code by fingerprint); the same 13-byte table at rva **0x2DB0**. Kind 13 → state 29, **which Jonathan lacks** (as Julius and Soma). |
| R8 | As Julius/Simon (shared base and exe paths), without the 0x100 exe whip (no bit 512). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31330 / 0x31334**, allocates **844** bytes (`li r3,0x34C`),
  base constructor rva 0x13B60 (sets the base vtable 0x3548), then the ctrl vtable rva 0x2E18.
- **Init** (entry 1, rva 0x10090, 0x1230 bytes): base init, then per state: free the slot (`li r4,<id>; bl` rva
  0x11410), allocate, the state-object constructor rva **0x1BC68** (jump states 11-14: rva 0x1DA30), vtable. At the
  end (r26 = rva 0x2144): body+316 = [0x2264] 90.0, entry 10 with f1 = [0x21E8] 580.0, body+44 = [0x2280] 1.0,
  ctrl+332/336/348 = rva 0x2B38 / 0x2B48 / 0x2B58, ctrl+340 = **4**, ctrl+344 = 10, ctrl+0x348 = 0, **ctrl+528 |=
  0x41** (`ori` at rva 0x112A4).
- **Teardown** entry 5 rva 0x112C8; delete entry 0 rva 0x10070.

### 2.2 Jonathan's vtable (rva 0x2E18) against Soma's

Shared stubs: **0x16468 = `li r3,1; blr`** (entry 263, the accept word of most states), **0x16A88 = `li r3,0; blr`**
(entries 95, 146, 147, 234, 280, 286, the command and hurt states' accept word), state reset 0x1C088, the shared `blr`
0x22638 (the exit of 40-43 and the hurt states).

| # | Jonathan (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x10070, 0x10090, 0x112C0 (`b` 0x14248), 0x112C8 | delete, init, update, teardown |
| 139 | 0x15378 | stores r4-r7 at ctrl+756/760/764/768 (base code; the module never calls it: the exe does, §6) |
| 143, 144, 287 | **0x117D8** `li r3,3` | character id (private: these three words only) |
| 145 | 0x11318 `li r3,2` | a constant (Julius 6; role not traced) |
| 146 / 147 | 0x16A88 (0) / 0x16A88 (**0**) | 147 = files from the package: **patched to 0x16468** (§2.3) |
| 151 | 0x11388 | *r4 = float rva 0x2280 |
| 152 | 0x11320 | **sprite path**: *r4 = entry 147; r5 = 0 → rva **0x20EC** `data/opd/player/tpm/p_tpm.opd`, r5 ≠ 0 → rva 0x2098 `data/opd/weapon/wp/p_wp75.opd` (base data) |
| 153 | 0x11398 | motion table copy 268 × 8 from rva **0x2298** |
| 248 | 0x11608 | Jonathan only (role not traced; Julius has his own too) |
| 261 | 0x11590 | his own (Soma: the shared `li r3,1` stub); the plain whip doesn't call it (state 23 reads no stick) |
| 266 | 0x117E0 | his own (tests r4 & 0x40; role not traced) |
| 268 | 0x16860 | martial query (base code, 11 words) |
| 274 / 276 | 0x116E8 / 0x11710 | bank path / voice cue by index 0-113 from rva 0x2B68 |
| 279 | 0x11740 | his own (voice cue picker the states call, `0x45C`) |
| 283 | 0x11500 | his own (role not traced) |
| 284 | 0x113D0 | stock motion entry r4: rva 0x2298 + 8·r4 |
| 285 | 0x160C0 | the base rule (75-196 → group bases) |

**Base entries the host uses** (fingerprint matches with Julius's): 86 setState 0x168B8, 112 attack request 0x15108,
268 martial query 0x16860, TryJump 0x1C2F8, TryDoubleJump 0x1C540, TryBackdash 0x1C5A0, TryJumpKick 0x1C488,
TryHurt 0x1BCD0, no-floor 0x1BE20, shot request 0x1C210 (sub-weapons), command block 0x1CCD0, action-53 check 0x1CA60,
attack start motion 0x1B468 (23-25's sixth vtable word).

### 2.3 Entry 147 and the package drive **[code]**

As Charlotte's §2.5: entry 152 stores entry 147's byte at *r4, and the exe puts the player's package drive in front
of the body-sprite and voice-bank paths only when it is non-zero. Jonathan's 147 is the shared `li r3,0` (his files
are on the disc). The template's `package_files` (`vtable_word`) changes the word at rva 0x2E18 + 4·147 = **0x3064**
from image base + 0x16A88 to image base + **0x16468** (`li r3,1; blr`, entry 263's). `check_image` checks both
targets' two words.

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x20EC `data/opd/player/tpm/p_tpm.opd` (29); data word rva 0x2254 also points at it | **35 + NUL** (zeros from 0x2109 to the first float, 480.0, at rva 0x2110; no immediate or base-relative load touches 0x20ED-0x2117: the lowest read there is the jump ctor's 0x2118, and no data word points inside). `chost13/p_ch13.opd` (34) fits |
| Its pages | `P_TPM.OPD` names `C_TPM.COL` and `f_tpm00`-`f_tpm19.csr` plus `f_tpm1A.csr` (27 pages, one with a capital A) | — |
| Voice banks | rva 0x20B8 `\data\sound\VX_JONATHAN` (23, room 24), rva 0x20D0 `\data\sound\VXJ_JONATHAN` (24, room 28) | `\data\sound\VX_CH13` (19) / `VXJ_CH13` (20) fit |
| Voice cues | table rva 0x2B68 (114 words), 70 named `VX_JON_<x>` (1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-27 and 30-37 WAZA01-18, 28-29 START/ANSWER_WAZA, 70-71 ETC, 80-81 WARP, 82-92 partners, 93-113 revive/temp/select/chat/title) | `VX_JON_` (7) → `VX_C13_` (7) |
| Whip art path | rva 0x2098 `data/opd/weapon/wp/p_wp75.opd` (entry 152 r5 ≠ 0; data word rva 0x2260) | left as is |
| Def | **record 2** of `data/player/player_default.def`: file 0x1F8-0x2B3 (188 bytes; Soma 0x004, Alucard 0x158, Jonathan 0x1F8, Shanoa 0x2B4, Charlotte 0x350, Axe Armor 0x434). `def.record` 0x1F8, `cut` 0xC0 | — |
| Def fields (moved bytes, record start = +0x04) | +0x04 id 3; +0x08/0C/10 text 0x00060002/0x00070002/0x00080002 (package 0, index 2); +0x14 1; +0x18 0x13; +0x1C 0x01BD0001; +0x20 HP 300, +0x22 MP 100; +0x26.. 05 03 07 04 06; +0x2C 0x4FFC; +0x30 weapon **0xAE**; +0x3C 0x2C8; +0x50 0x60F (sub-weapon 0), +0x60 0x8B7 (role not traced); +0x6C `Jonathan`; +0x7C `tpm/p_tpm`; +0x8C mode 2, +0x8D count **12**, +0x90.. 0x60F-0x61A (his twelve base sub-weapons) | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | Sz | Reached from | Name |
|---|---|---|---|---|---|---|
| 1-9, 11-21 | 0x3498 … | shared shapes (1: 0x1F2F8 / 0x13768 / 0x1F648; 7: 0x1ED20 / 0x13318; 11: 0x12958 / 0x12970; 15: 0x123F8 / 0x12410) | 1 (20: 0) | 20-56 | | stand, walk, crouch, jump, fall, landing … |
| 10 | 0x32F4 | 0x19010 / 0x19168 / 0x192C0 | 0 | 32 | 19/20 updates (through rva 0x1E930 / 0x1EB60) | his own; its exit is also called from its update |
| 22 | 0x33BC | 0x18848 / 0x18A60 / 0x22638 | 0 | 20 | TryJumpKick | jump kick |
| **23** | 0x3298 | 0x11828 / 0x11940 / 0x11A38 | 1 | 48 | attack request | attack (ground): kind 0 → 187 (rec. 191), kinds 2-5 → 239 (222 if ctrl+320 = 1) |
| **24** | 0x32B0 | 0x11AA8 / 0x11C08 / 0x11C68 | 1 | 44 | | attack (crouch): 188 (rec. 192) |
| **25** | 0x32C8 | 0x11CD0 / 0x11E10 / 0x11E70 | 1 | 44 | | attack (air): sub-weapon 240 |
| 26-28, 30 | 0x3A28, 0x3A3C, 0x3A50, 0x3A64 | 0x19460, 0x195F8, 0x19780, 0x198F8 (enters) | 0 | 20, 40 | `TryHurt` | hurt |
| 29 | — | **no object** | | | `TryHurt` kind 13 | |
| 31 | 0x3A78 | 0x19E00 / 0x1A0B8 / 0x1A158 | 0 | 24 | `TryHurt` | death |
| 32-36 | 0x3A8C … 0x3ADC | | | | | revive, door, three-part action |
| **37** | 0x33D0 | 0x12AC8 / 0x12C48 / 0x12ED8 | 0 | 44 | the command block (ctrl+336[0]) | command special 1 (motion 218) |
| **38** | 0x3484 | 0x13420 / 0x134C8 / 0x136C0 | 0 | 32 | ctrl+336[1] | command special 2 (motions 224/226); **the slots' vtable donor** |
| **39** | 0x3434 | 0x130F0 / 0x13220 / 0x132F8 | 0 | 24 | ctrl+336[2] | command special 3 (motion 217); its exit may start 41 (TryMpSkill) |
| **40** | 0x34C0 | 0x13820 / 0x13948 / 0x22638 | 0 | 20 | ctrl+336[3] | command special 4 (motion 33) |
| **41** | 0x3344 | 0x124F0 / 0x125F8 / 0x22638 | 0 | 20 | TryMpSkill (ground states), 42's update | MP skill, ground (motion 234) |
| **42** | 0x3358 | 0x12748 / 0x12848 / 0x22638 | 0 | 20 | TryMpSkill (air states), 41's update | MP skill, air (motion 235); falls to 15 |
| **43** | 0x32E0 | 0x11EF8 / 0x120C8 / 0x22638 | 0 | 52 | 23-25's exits while ctrl+0x348 is set | whip hold (motions 187/188/189/193, recoveries 191/192, by the stick) |
| 44-52 | — | **empty** | | | | |
| 53 | 0x3AF0 | 0x1AFE8 / 0x1B0C8 / 0x1B248 | 0 | 24 | rva 0x1CA60 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

### 4.4 Script-state slots (decided here)

- **K = 9: 44-52.** Null, nothing enters them, setState accepts them. `K_MIN` is 8.
- **Not 37-40** (his command specials: the command table lists them), **not 41/42** (the MP skill), **not 43** (the
  whip hold), **not 29** (TryHurt's kind 13), **not 10** (his own; reached from 19/20).
- **Donor: state 38's vtable** (rva 0x3484: acc `li r3,0` 0x16A88, reset 0x1C088; enter 0x13420, update 0x134C8, exit
  0x136C0, each referenced only by the vtable and `.pdata`, no `bl`/`b`). The engine gives every slot a copy of it
  with its thunks (charhost.h's vtable copy), so the native 38 stays live. Its accept word is already 0, so the proxy
  needs no `slotaccept`. State 10 can't be the donor: `bl 0x192C0` at rva 0x192A8 (its update calls its exit), and a
  state_replace needs `direct_calls` 0. Slot objects: 40 bytes (≥ state 38's 32), through the allocator word rva
  0x31330 (teardown frees through 0x31334).

### 4.5 Motion ids and the free ids **[code]**

- Whip: 187 (0xBB) ground, 188 (0xBC) crouch; recoveries 191/192 passed to vt[5] (0x1B468); the hold 43 adds 189
  and 193 by the stick. Sub-weapon 239 / 240 (air) / 222. Commands 218, 224, 226, 217, 33. MP skill 234 / 235.
- **Free** (stock word 0 = 0xFF, never a `li`, `cmpwi` or `cmplwi` immediate anywhere in the module, ≥ 197): **197-201,
  203, 214-216, 228-233, 242, 245, 247, 249, 250, 258, 260-267** (29; jonathan.json motions `free`). Left out though
  art-less: 202, 204, 244, 246, 251, 259 (immediates in the module).

## 5. R8 and the exe paths

As Julius/Simon: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1; **0x100 kind 0 only with ctrl+528 &
512, which Jonathan lacks**), `82450C88` the sub-weapon (0x80). `8244FFF8` (guardian, bit 0x80) stays off. Bit 0x40:
`sub_82464070` makes a 408-byte component for players with it (role not traced, as for Julius).

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → 23/24/25: motion 187/188 (no stick), vt[5](motion, 191/192); ctrl+0x348 = 1. Exit with 0x348 still set → 43 (the hold) | `whip` suppress 0x20 (also 53; with it goes 43) |
| Y (kind 1) | state 23 with kind 1: no motion | `weapon_y` suppress 0x40 (also 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 → `82450C88` → 23/25: shot request (rva 0x1C210, ctrl+312, 2), motion 239 / 240, or 222 when ctrl+320 == 1 | `subweapon` suppress 0x80 |
| **MP skill** | TryMpSkill rva **0x1CB98**, called from the updates of 1-9 and 17-21 (r4 = 41) and 11-16 (r4 = 42). It needs: local (ctrl+556 = 1), entries 42 and 39 say no, hurt kind 0, ctrl+596 set, MP (entry 36) ≥ **ctrl+764**, **pressed 0x100** (input+4). Then setState(r4) and MP −= ctrl+764 (entry 37). 41 ↔ 42 by ground/air; 42 falls to 15. ctrl+764 is written only by entry 139 (rva 0x15378), which the module never calls: the exe's writer is not traced (N13) | `mp_skill` suppress 0x100 |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1CA60) | `action_53` redirect 53 → 1 |
| Commands (37-40) | the command block (rva 0x1CCD0, ctrl+336 = 37, 38, 39, 40, ctrl+340 = 4) | (left native; a script's `commands` answer the martial query) |

## 8. R6: boxes, equipment and the weapon art (design 12g)

- **Weapon:** base `weaponset.dat` row 123 (index 123, item 0xAE = the def's +0x30), mask **0x1C** (Jonathan's 0x4,
  Julius's 0x8 and 0x10), class 17 at +0x08, sprite id **0x75** in his slot (+0x5C = `sprite_offset(3)`), text 129.
  The only row with bit 0x4: no DLC weapon table has it.
- **Weapon art naming [code, exe `8246CA28`]:** the exe takes the sprite byte from the row's word for the player's id
  and formats `wp/p_rap%.2x.opd` only for id 6 and the `ar/` forms only for id 2 (by weapon class); every other id
  gets `wp/p_wp%.2x.opd`. Stock Jonathan (id 3) and a host seat (12-15) both ask for **`data/opd/weapon/wp/p_wp75.opd`**,
  a base file (`p_wp75.opd` names `f_wp75.csr` and `c_wp75.col`). So `equipment.weapon.art` lists the three files under
  their own names (no rename form, no paging). The module's own entry-152 path (rva 0x2098) names the same file.
- **Bits 0x4** [data]: guardset base 151 rows, DLC 2: 5, DLC 3: 4, DLC 4: 5, DLC 7: 5; subweaponset base 12 (all of
  them), DLC 2: 1, DLC 4: 4. No glyph row and no weapon row other than 123 has 0x4 (soul and spell tables not read).

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1BCD0 (Julius's code): the byte table rva **0x2DB0** (`70705858606060606060000068`), 1-2 → 26, 3-4 →
27, 5-10 → 28, 11-12 → 30, 13 → **29 (no object)**. `hurt_react` stays refused for `host:jonathan`.

## 10. Owed game checks (the runner; template `checks`)

All need the user's OK for a game run; N6-N8 and N12 also need the proxy's `jonathan` line (§11).
- **N1** (stock Jonathan layout): ctrl+0 = 0x83122E18, ctrl+528 = 0x41, ctrl+340 = 4, ctrl+344 = 10, ctrl+596 = 1,
  body+316 = 90.0, jump +28 = −290.0, ctrl+708 = 580.0, ctrl+0x348 = 0, slot words 0 for 29 and 44-52.
- **N6** (the seat-13 host boots with `charhost-jonathan13`): the preload opens `chost13/p_ch13.opd`, entries
  143/144/287 → image base + 0x117D8 (`li r3,13`), 147 → + 0x16468; his body draws; X whips with `p_wp75.opd`.
- **N7** (script state in slot 44; a hit still knocks back; the native 38 still works).
- **N8** (each native_off group: subweapon, weapon_y, whip, mp_skill, action_53).
- **N9** (move scales), **N10** (air jumps), **N11** (air_mode, crouch, in_water).
- **N12** (at seat 13: the whip hold 43 in each direction, the throw 239/240, the command specials 37-40 and the MP
  skill 41/42, as for the real Jonathan).
- **N13** (stock: who sets ctrl+764, the MP skill's cost; 41/42 motions 234/235 and the MP drop).

## 11. Facts for the template and the proxy (summary)

`dllJonathan` base 0x83120000 (`.text` 0x10000-0x2E124). ctrl 844 bytes. Factory 0x10000, allocator words
0x31330/0x31334, init 0x10090, teardown 0x112C8, ctrl vtable 0x2E18 (id 0x117D8 `li r3,3` behind 143/144/287; entry
147 word 0x3064: 0x16A88 → 0x16468), base vtable 0x3548, base update 0x14248, setState 0x168B8, attack request
0x15108, martial query 0x16860, TryHurt 0x1BCD0, no-floor 0x1BE20, hurt table 0x2DB0, state ctor 0x1BC68, jump ctor
0x1DA30, start motion 0x1B468, TryMpSkill 0x1CB98, sprite 0x20EC (≤ 35), banks 0x20B8 (≤ 23) / 0x20D0 (≤ 27), voice
table 0x2B68 (70 × `VX_JON_`), motion table 0x2298 (free 29), capability `ori` 0x112A4 (0x41). Slots 44-52 on state
38's vtable (0x3484). `native_off`: `subweapon` 0x80, `weapon_y` 0x40, `whip` 0x20, `mp_skill` 0x100, `action_53`.
Def: record 2 (0x1F8, 188 bytes, cut 0xC0) of `player_default.def`.

**For the HoD proxy (owned by the proxy session, not edited here).** `tools/hodproxy/gen_charhost.py` needs
`"jonathan"` in `TEMPLATES` and the EXTRA line
`"jonathan": {"ctor": (0x1BC68, 26), "tryhurt": (0x1BCD0, 84), "nofloor": (0x1BE20, 30), "startmotion": (0x1B468, 29)}`
(no `slotaccept`: state 38's accept word is already 0). Tried offline 2026-12-02 by loading the generator with that
line into the scratchpad: it takes it (7 templates; jonathan: 23 fields, 5 native_off groups, 29 free motions, slot
vtable 0x3484, allocator 0x31330; ctor sig 0x5C3498725A29BC08, tryhurt 0x0053BC50E5F6C55F, nofloor
0x733FAF42A8F794C5, startmotion 0xA2DA5960CB041E06). The four functions are Julius's code by fingerprint, at other
addresses. Then `charhost_templates.h` must be regenerated and the proxy rebuilt and boot-checked.
