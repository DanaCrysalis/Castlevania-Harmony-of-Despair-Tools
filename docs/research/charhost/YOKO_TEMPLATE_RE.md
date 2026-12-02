# Yoko template RE (character host, `host:yoko`: R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllYoko` (DLC 14, Yoko Belnades; v0.6.0, Wrexxial). No game run. The template
is `tools/charhost/templates/yoko.json` (`host:yoko`), checked by `tools/charhost/test_yoko.py`; the test character is
`make_test_character.py --template yoko` (`charhost-yoko13`, weapon index 0x9D). The HoD proxy still needs its `yoko`
line in `gen_charhost.py` (§11, the proxy owner's file) before a game can run the host. Owed game checks: §10. Method,
terms and tags as in `MARIA_TEMPLATE_RE.md` and `JULIUS_TEMPLATE_RE.md`; this file repeats them only where Yoko
differs.

**Read first (what differs from Maria, Charlotte and Julius):**
1. **Yoko is Maria's shape, almost word for word.** Of the 288 ctrl vtable entries only 1 (init), 36-38, 248, 249,
   279 and 283 differ from Maria's by the loose fingerprint. Her id function is private (`li r3,8`, entries 143/144
   only), entry 147 already answers 1 (a DLC character), ctrl is 840 bytes. No `id_stub`, no `vtable_word` patch.
2. **She has the fewest states of any template: objects for 1-36 and 53 only.** No command special, no summon, no
   charge state. **Slots: 37-52 = 16**, the engine's maximum (`charhost_tmpl.h`'s `slots[16]`), on a copy of **state
   10's vtable** (acc 0 already), as Julius's: the native 10 stays live.
3. **Her spells are the exe's sub-weapon path, like Charlotte's (§6).** Pressed 0x80 (+ direction) → `82450C88` →
   attack kinds 2-5 → state 23 (25 in the air; 24's enter re-runs the cast as 23) → motion **239 / 222 / 223** for
   spell row 0 / 1 / 2 (ctrl+312), a 44-byte shot request of kind 7 (rva 0x1CDB8, Maria's shot code) and a voice cue
   picked by her entry 279 (WAZA11-13). There is no charge path and nothing reads 0x100. The spells are
   **`spiritset.dat`** rows 0-2 (items 0x871-0x873, her def's start items); the template schema's equipment tables
   now take `spiritset` (one name in `template.EQUIP_TABLE_RE`, generic).
4. **Her staff has no weapon art.** Weapon row 113 (item 0xA4, mask 0x80, class 15) has no sprite id (0xFFFFFFFF for ids 1-11, 0 for 12-16),
   and her entry 152 has no weapon-art branch: the staff swing (motions 73/74/75) is drawn in her body art. The
   template's `equipment.weapon` therefore has no `art`, and the package carries no `wp/` files.
5. **Her body path has a 32-byte room**, too short for Simon's `chost<seat>/p_ch<seat>.opd` (34): she takes Soma's
   `ch<seat>/p_ch<seat>.opd` (31), and the def's +0x7C clones as `ch{seat}/p_ch{seat}`. Her English bank room is 20
   bytes (`VX_CH<seat>` fits exactly, as Soma's).
6. **ctrl+528 is 0**: her init ors in no capability bit (the base ctor clears it). So the exe never runs a guardian
   (0x80) or a 0x100 weapon (512), and, as for Shanoa, never asks the martial query (bit 1, `82446AD8` →
   `82449A40`): the `martial_query` hook is inert, so a host character's `commands` do nothing on this template.

Sources and method:
- **One code version.** Every rva is read in the **plain image**: `dlc:14/data/player/dllYoko.dll` unpacked with
  `hodlib.xexclone.unpack_bytes`, 0x80000 bytes, base **0x833F0000**, `.text` 0x10000-0x2BFF4, 372 `.pdata` entries.
  Disassembled with capstone. Function sizes by Maria's rule (`.pdata` length, else up to the next function start or
  the first zero word); the rule reproduces every size in maria.json.
- **Hashes.** Module sha256 `f1c82ad987431a271e0595d8d1c4495f0b18d73241553034eafdd4fa832ae578` (192512 bytes). Image
  sha256 `e3852ecafee024fa6194bc22b13fedd8bdfef4f8bfcbf2a7495887b5525ef76e`. `player_yoko.def` (156 bytes) sha256
  `2d82e5f18c0505e1c3994bc7a8ff22587a966673dba9ee8d05a42c09b3affe6e`. Package folder `8DCC2D…58` (package14.dat).
- **Matching.** Maria's constructor, TryHurt, no-floor, TryJump/DoubleJump/Backdash/JumpKick, setState, attack request,
  martial query, state reset, action-53 check, command block and shot request each have exactly one Yoko match. Her
  attack states' sixth word (rva 0x1BFA8, 31 words) is Charlotte's start-motion 0x1A120 word for word but the addresses.
- The EXTRA facts (§11) were counted again in the recompiled `generated/dllyoko` (asm lines per function).

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2CB0** (288 entries; the words after it are state 23's vtable). Id = entries 143/144 → rva **0x11058** `li r3,8` (private). Update entry 3 → base update rva 0x11F30. Motion copy entry 153 (rva 0x110C8, 268 × 8 from rva **0x21B0**). Sprite path 152 (rva 0x11068 → rva 0x2090, *r4 = entry 147). Banks 274 (rva 0x11230), voices 276 (rva 0x11250, 114-word table rva **0x2A10**, 68 named cues). ctrl is **840** bytes. |
| R2 | Strings in the module (sprite 31 chars in a **32-byte** room, en bank 19 in **20**, ja bank 20 in 24, cues `VX_YOK_<x>`); text ids, items, id, module name in `player_yoko.def` (one 156-byte record, **3** collection ids). |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x14610). Objects for **1-36 and 53**; **37-52 null**. Slots **37-52 = 16** on state 10's vtable copy (§4.4). |
| R4 | X (pressed 0x20, kind 0) → state 23/24/25 → the staff, motion 73/74/75 (recovery 77/78, air none). Spell (pressed 0x80, kinds 2-5) → 23/25, motion 239/222/223 by the spell, a kind-7 shot request. Off: suppress per button (§6). |
| R5 | Maria's fields and stock values: walk body+316 = 90.0 (rva 0x218C), jump object +28 = −290.0 (ctor rva 0x18E48 from rva 0x2128), entry 10 with 580.0 (rva 0x2190), one air jump ctrl+598 (TryDoubleJump rva 0x1D0C0). body+44 = **2.0** (rva 0x21A8; Maria 1.0, Charlotte 2.0). |
| R6 | The exe's box path: body boxes from the body art (the staff too); spells carry their own. |
| R7 | `TryHurt` rva **0x1C868** (Maria's code); the same 13-byte table at rva **0x2C58**. Kind 13 → state 29, **which Yoko has**. |
| R8 | As Maria (shared base and exe paths); ctrl+528 = 0 (§5). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31330 / 0x31334**, allocates **840** bytes (`li r3,0x348`),
  base constructor rva 0x11848 (clears ctrl+528 among others), then the vtable rva 0x2CB0.
- **Init** (entry 1, rva 0x10090, 988 words): base init rva 0x11BC0, then per state: free (rva 0x11140), allocate,
  state-object constructor rva **0x1C800** (jump states 11-14: rva 0x18E48), vtable. At the end (r27 = rva 0x20B4):
  body+316 = [0x218C] 90.0, entry 10 with f1 = [0x2190] 580.0, body+44 = [0x21A8] 2.0. **No** ctrl+332/336/340/344/348
  writes (no command table) and **no** ctrl+528 `ori`.
- **Teardown** entry 5 rva 0x11008; delete entry 0 rva 0x10070.

### 2.2 Yoko's vtable (rva 0x2CB0)

Shared stubs: **0x1B0F8 = `li r3,1; blr`** (entries 146/147/283, most states' accept word), **0x1CC28 = `li r3,0; blr`**
(entry 287, the accept word of 10, 20, 22, 26-32, 34-36, 53), state reset 0x1CC30.

| # | Yoko (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x10070, 0x10090, 0x11000 (`b` 0x11F30), 0x11008 | delete, init, update, teardown |
| 143, 144 | **0x11058** `li r3,8` | character id (private: vtable words rva 0x2EEC/0x2EF0 only) |
| 145 | 0x11060 `li r3,7` | a constant (Maria 8; role not traced) |
| 146 / 147 | 0x1B0F8 (**1**) | 147 = files from the package: **already 1** |
| 151 | 0x110B0 | *r4 = float rva 0x2C84 (1.0) |
| 152 | 0x11068 | **sprite path**: *r4 = entry 147, returns rva **0x2090** (no weapon-art branch) |
| 153 | 0x110C8 | motion table copy 268 × 8 from rva **0x21B0** |
| 261, 266 | 0x1CC28 (0) | (Julius's stick direction and hold query: absent) |
| 274 / 276 | 0x11230 / 0x11250 | bank path (r4 ≠ 0 → rva 0x2078 ja, else 0x2064 en) / voice cue by index 0-113 from rva 0x2A10 |
| **279** | 0x11280 | Yoko only: r4 == 7 → by r5 (the spell) 0 → 0x1E, 1 → 0x1F, 2 → 0x20, else 0 (the cue index of WAZA11-13; the cast stores it at ctrl+0x320 through rva 0x1D9D8 unless entry 42 says so) |
| 283 | 0x1B0F8 (1) | (Maria: a kinds 2-5 check) |
| 284 | 0x11100 | stock motion entry r4: rva 0x21B0 + 8·r4 |
| 285 | 0x13E18 | group base (the base's 75-196 rule, byte table rva 0x2BD8) |
| 286 | 0x112C0 `li r3,0x4A` | a constant (Maria 70; role not traced) |
| 287 | 0x1CC28 (0) | (Julius's third id word; here the shared 0) |

**Base entries the host uses:** 86 setState 0x14610, 112 attack request 0x12E60, 268 martial query 0x145B8 (11
words), TryJump 0x1CEA0, TryDoubleJump 0x1D0C0, TryBackdash 0x1D120, TryJumpKick 0x1D008, TryHurt 0x1C868, no-floor
0x1C9B8, shot request 0x1CDB8, command block 0x1D728 (nothing enters it usefully: no table), action-53 check 0x1D5F0.

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x2090 `data/opd/player/yoko/p_yoko.opd` (31); also the data word rva 0x2180 | **31 + NUL** (the float 0.7 at rva 0x20B0 follows; rva 0x1CAAC reads it). `ch13/p_ch13.opd` (31) fits; `chost13/…` (34) doesn't |
| Its pages | `p_yoko.opd` names `c_yoko.col` and `f_yoko00`-`f_yoko0B.csr` without a folder (12 pages) | — |
| Voice banks | rva 0x2064 `\data\sound\VX_YOKO` (19), 0x2078 `\data\sound\VXJ_YOKO` (20); data words rva 0x2188 / 0x2184 | **20** / 24: `VX_CH13` (19) and `VXJ_CH13` (20) fit |
| Voice cues | table rva 0x2A10 (114 words), 68 named `VX_YOK_<x>` (1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-32 WAZA01-13 + START/ANSWER_WAZA, 70-75 ETC1-6, 80-81 WARP, 82-92 partners, 93-113 revive/temp/select/chat/title) | `VX_YOK_` (7) → `VX_C13_` (7) |
| Motion table | rva 0x21B0, 268 × 8 | — |
| Def | `player_yoko.def`, one record of **156** bytes: Simon's layout with 3 collection ids | — |
| Def fields | +0x04 id 8; +0x08/0C/10 text 0x38000000/0x38010000/0x38020000 (package 14 × 4); +0x14 1, +0x18 0x16, +0x1C 0x009C0001; +0x20 HP 300, +0x22 MP 100; +0x26.. 04 08 04 06 05; +0x2C 0x4FFC; +0x30 weapon **0xA4**; +0x3C 0x2EB; +0x50.. 0x871, 0x873, 0x871, 0x872 (her spells; +0x60 0); +0x6C `Yoko`; +0x7C `yoko/p_yoko`; +0x8C mode 2, +0x8D count **3**, +0x90.. 0x871-0x873 | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

Read from init (each `li r4,<id>; bl 0x11140` segment and the vtable it stores). Sz = the allocation size.

| Id | vtable | Enter / update / exit | acc | Sz | Name |
|---|---|---|---|---|---|
| 1 | 0x3690 | 0x16598 / 0x166E0 / 0x168A0 | 1 | 20 | stand |
| 2-9, 21 | 0x36B8 … 0x3730, 0x36CC | (6: 0x18720 / 0x18858 / 0x18AA8; 7: 0x17328 / 0x173B8 / 0x17500) | 1 | 20, 32 | walk, turn, backdash (6), crouch (7-9) |
| **10** | **0x3178** | 0x11628 / 0x116E0 / 0x11840 | **0** | 40 | her own (19/20's updates, `li r4,10`; motion 24); **the slots' vtable donor** |
| 11-14 | 0x37E4, 0x380C, 0x37F8, 0x3820 | 0x19168 / 0x192C0 / 0x198B0 (11) | 1 | 52 | jump, double jump |
| 15, 16 | 0x3744, 0x3758 | 0x17BC0 / 0x17C18 / 0x17E60 (15) | 1 | 28, 32 | fall |
| 17, 18 | 0x376C, 0x3780 | 0x17FE8, 0x18180 / 0x180B0 / 0x18150 | 1 | 20 | landing |
| 19, 20, 22 | 0x3794, 0x37A8, 0x3834 | | 1, 0, 0 | 20 | 22 = jump kick |
| **23** | 0x3130 | 0x112C8 / 0x113B0 / 0x113C8 | 1 | 44 | attack (ground): kind 0 → motion 73 (recovery 77); kinds 2-5 → 239/222/223 |
| **24** | 0x3148 | 0x113D0 / 0x114F8 / 0x11510 | 1 | 44 | attack (crouch): kind 0 → 74 (78); kinds 2-5 → writes state 23 and runs 23's enter |
| **25** | 0x3160 | 0x11518 / 0x11608 / 0x11620 | 1 | 44 | attack (air): kind 0 → 75; kinds 2-5 → 239/222/223 |
| 26-30 | 0x3848, 0x385C, 0x3870, **0x3884**, 0x3898 | 0x19DD0, 0x19FA0, 0x1A110, **0x1A268**, 0x1A3D8 (enters) | 0 | 20, 40 | hurt (29 = kind 13, present) |
| 31 | 0x38AC | 0x1A8F0 / 0x1ABA8 / 0x1AC48 | 0 | 24 | death |
| 32-36 | 0x38C0 … 0x3910 | | | | revive, door, three-part action |
| 37-52 | — | **empty** | | | |
| 53 | 0x3924 | 0x1BB20 / 0x1BC08 / 0x1BD88 | 0 | 24 | as Simon's 53 (rva 0x1D5F0: pressed 0x20/0x40 with entry 42) |

Attack states 23-25 have a sixth word, rva **0x1BFA8** (the start motion: ctrl+584 = r4, ctrl+7 = ctrl+8 = 1, timers
reset, obj+28 = r5; Charlotte's code).

### 4.4 Script-state slots (decided here)

- **K = 16: 37-52.** Null, nothing enters them, setState accepts them; 16 is the proxy's array size, so no room is
  lost and nothing native is given up.
- **Donor: state 10's vtable** (rva 0x3178: acc `li r3,0` 0x1CC28, reset 0x1CC30; enter 0x11628, update 0x116E0, exit
  0x11840, each referenced only by the vtable: no `bl`/`b`). The engine gives every slot a copy with its thunks
  (charhost.h), so the native 10 stays live. Slot objects: 40 bytes (state 10's own size), through the allocator
  word rva 0x31330 (teardown frees through 0x31334). No `slotaccept` is needed.
- **Not 29** (TryHurt's kind 13, present), **not 23-25** (her staff and spells stay native).

### 4.5 Motion ids and the free ids **[code]**

- Staff: 73 / 74 / 75 (recovery 77 / 78 / 0). Spells: 239 (row 0), 222 (row 1), 223 (row 2), ground and air alike.
- **Free** (stock word 0 = 0xFF, never a `li` or compare immediate anywhere in the module, ≥ 197): **197-201, 203,
  214-216, 228-231, 233, 248, 250, 258, 260-267** (25; yoko.json motions `free`). 202 is a compare immediate; 204, 220,
  222, 223, 236-239, 244, 251-253, 255, 256, 259 are `li` immediates.

## 5. R8 and the exe paths

As Maria: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1; 0x100 only with ctrl+528 & 512, **off**),
`82450C88` the sub-weapon button (0x80) that casts her spells. ctrl+528 = 0, so `8244FFF8` (guardian, 0x80), the
0x100 weapon (512), Magnes (4), and the command path (1: `82446AD8` → `82449A40`, entries 267/268) never run for her.

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → 23/24/25: vt[5](73/74/75, 77/78/0). Needs the equipped staff row (§8) | `weapon_x` suppress 0x20 (also 53) |
| Y (kind 1) | state 23 with kind 1: no motion | `weapon_y` suppress 0x40 (also 53) |
| **Spell (kinds 2-5)** | pressed 0x80 (+ direction) → `82450C88` (ctrl+596) → 23/25 (24 → 23): motion by ctrl+312 (0 → 239, 1 → 222, 2 → 223), shot request rva 0x1CDB8 (r5 = 7), entry 279's cue → ctrl+0x320 | `spell` suppress 0x80 |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1D5F0) | `action_53` redirect 53 → 1 |

## 8. R6: boxes and the equipment (design 12g)

- **Weapon:** base `weaponset.dat` row 113 (index 113, item 0xA4 = the def's +0x30), mask **0x80** (her only row with
  it), class 15 at +0x08, **no sprite ids** (slots 1-11 0xFFFFFFFF, 12-16 0), text 116. No art: a host package copies the row
  (seat bit; the seat's sprite slot stays 0xFFFFFFFF) and no `wp/` files.
- **Bits 0x80** [data]: guardset base 148 rows, DLC 2: 4, DLC 3: 4, DLC 4: 1, DLC 7: 2; **spiritset base 3 rows**
  (`SPRT`, 62-byte rows, mask +0x2E; items 0x871-0x873, itemslots' `spirit` kind; no DLC table). No soul, glyph,
  learning, beast, dark-magic, sub-weapon, martial-art or DLC weapon row has 0x80.

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1C868 (Maria's code): the byte table rva **0x2C58** (`70705858606060606060000068`), 1-2 → 26, 3-4 →
27, 5-10 → 28, 11-12 → 30, 13 → **29 (present)**. `hurt_react` stays refused for `host:yoko`.

## 10. Owed game checks (the runner; template `checks`)

Y1 (stock Yoko layout: ctrl+0 = 0x833F2CB0, ctrl+528 = 0, body+316, body+44 = 2.0, jump +28, ctrl+708 = 580.0, slot
words 0 for 37-52), Y6 (the seat-13 host boots with `charhost-yoko13`: the preload opens `ch13/p_ch13.opd`, her body
draws, X swings the staff drawn from the body art), Y7 (script states in 37 and 52; a hit still knocks back; the native
10 still works), Y8 (each native_off group), Y9 (move scales), Y10 (air jumps), Y11 (air_mode, crouch, in_water),
**Y12** (at seat 13 with her spells opened: each spell cast standing, crouching and in the air, motion 239/222/223,
its shot and cue; 0x100 and a command input do nothing). All need the proxy's `yoko` line (§11) and the user's OK for
a game run.

## 11. Facts for the template and the proxy (summary)

`dllYoko` base 0x833F0000 (`.text` 0x10000-0x2BFF4). ctrl 840 bytes. Factory 0x10000, allocator words 0x31330/0x31334,
init 0x10090, teardown 0x11008, ctrl vtable 0x2CB0 (id 0x11058 `li r3,8` behind 143/144), base update 0x11F30,
setState 0x14610, attack request 0x12E60, martial query 0x145B8, TryHurt 0x1C868, no-floor 0x1C9B8, hurt table 0x2C58,
state ctor 0x1C800, jump ctor 0x18E48, start motion 0x1BFA8, sprite 0x2090 (≤ 31), banks 0x2064 (≤ 19) / 0x2078
(≤ 23), voice table 0x2A10 (68 × `VX_YOK_`), motion table 0x21B0 (25 free), no capability `ori` (ctrl+528 = 0). Slots
37-52 on state 10's vtable (0x3178). `native_off`: `spell` 0x80, `weapon_y` 0x40, `weapon_x` 0x20, `action_53`. The
HoD proxy's `gen_charhost.py` needs `"yoko"` in `TEMPLATES` and the EXTRA line
`"yoko": {"ctor": (0x1C800, 26), "tryhurt": (0x1C868, 84), "nofloor": (0x1C9B8, 30), "startmotion": (0x1BFA8, 31)}`
(no `slotaccept`: state 10's accept word is already 0). Tried offline 2026-12-02 by monkeypatching the generator: 7
templates, yoko with 21 fields, 4 native_off groups, 25 free motions, 16 slots (the arrays' 16 fit).
