# Soma template RE (character host H8, research half: R1-R8), 2026-11-30

**Status:** R1-R8 answered from code for `dllSoma` (v0.6.0, Wrexxial). No game run. H2-for-Soma (template data) is a
later piece and is not built here. Owed runtime reads are in §10 (sent to the game-test runner). Worked example and
terms: `SIMON_TEMPLATE_RE.md` (H1, 2c5937b) and H2's corrections (`CHARACTER_HOST_DESIGN.md` §12a,
`tools/charhost/templates/simon.json` 1d7007a). This file only repeats Simon's text where Soma differs or where H2
needs the Soma value. The user was away, so the choices marked "decided here" were made in this session.

**Read first (three findings that change the H2/H3 code, not only the data):**
1. **The id function is shared (§2.3, CRITICAL for H3).** Soma's vtable entries 143/144 point at rva 0x1CC10
   `li r3,1; blr`. That is the module's shared "return 1" stub, with **34** data references: states' accept-attack
   slot, entries 150 and 283, and others. `playermodule.patch_id` (used by `charhost/build.py` and the character-slot
   path) writes `li r3,<seat>` over the stub in place. On a Soma clone that changes all 34 users. Soma is the only
   official module like this: Simon, Alucard, Jonathan, Shanoa, Charlotte and Axe Armor each have a private id
   function (2-3 references). Fix (decided here): the template puts a private `li r3,<seat>; blr` in a 2-word
   alignment gap at **rva 0x21468** and re-points the two vtable words (rva 0x308C / 0x3090) to it.
2. **The body sprite path holds only 31 characters (§3).** Simon's per-seat name `data/opd/player/chost13/p_body.opd`
   (34) doesn't fit. `data/opd/player/ch13/p_body.opd` is exactly 31.
3. **The free script-state slots are 40-52 (13), not Simon's 37-52 (16) (§4.4).** Soma uses states 37, 38 and 39.
   State 29 has no object, but `TryHurt` still sends hurt kind 13 there, so it is not a slot either.

Sources and method:
- **Two code versions.** `generated/dllsoma` is the **TU2-patched** module: the game applies `dllSoma.dllp` and the
  recompile was built from the result. Its functions are 8-0x50 bytes off from the plain module's. A host clone is
  made from the plain `data/player_dll/dllSoma.dll` (`xexclone.official_clone`; clonekit's codegen is "the plain
  game's"). So every rva here is read in the **plain image**: `dllSoma.dll` unpacked with `hodlib.xexclone.unpack_bytes`
  (`tools/bin/hodxex.exe`), 0x80000 bytes, base 0x83090000, rva = address − 0x83090000. It was disassembled with
  capstone, and functions were taken from the image's `.pdata` (398 entries). The TU2 recompile was used only to
  confirm that data rvas are the same (factory: ctrl 840 bytes, vtable 0x2E50, allocator words 0x313F8/0x313FC, in
  both versions). Runtime reads on a stock game see TU2 **code** addresses, but the data, ctrl offsets and state ids
  are the same.
- **Hashes.** Module sha256 `2c552ba776432dfb2d23a8a2e0add9792d9f62f4093257235153669d895d9af0`. Unpacked image sha256
  `af1d22aeff56ffd391ba1a658260bfe60d4920ab6d2f8870cbd2bc904cc16a86`. `player_default.def` sha256
  `ca8970c0031f63a5b5e06dfe67795e0f7c7f99f5480cbef320e4f37f4f22fb2a`.
- **Matching to Simon.** Simon's functions were matched to Soma's by a loose fingerprint: the instruction words up to
  the first `blr`, with branch displacements, `lis` and D-form immediates masked. 286 of the 288 base-vtable entries
  match, so **the base player class is the same code in both modules** (entries 38 and 41 differ). Every base rva in
  Simon's §2.2 maps to Soma's by the table in §2.2 here. A Soma-only function is tagged [code] where it was read
  directly.
- The exe facts are from `generated/default` (TU2, the same exe for both templates).
- Tags as in H1: [code], [data], [game], [inferred].

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2E50** (288 entries) over the same base vtable rva **0x3530** that Simon's uses (same code). It has 24 overrides (§2.2). Id = entries 143/144 → rva **0x1CC10** `li r3,1`, **shared** with 32 other users (fix in §2.3). Update entry 3 → `b` base update rva 0x141F8. Motion copy entry 153 (rva 0x112A0, 268 × 8 from rva 0x22E0). Sprite path 152 (rva 0x11248), banks 274, voices 276 (114-word table rva 0x2B48, 78 named cues). ctrl is 840 bytes, with the same field offsets as Simon's (§2.4). |
| R2 | The same split as Simon. **The def is record 0 of `data/player/player_default.def`** (6 records of different sizes; Soma's is 340 bytes with a 50-entry collection), not a file of its own. Module path `data/player_dll/dllSoma.dll`. String room: sprite **31**, en bank **19** (full), ja bank 23, cue names fixed per string (§3). |
| R3 | 54 slots, the same dispatch, setState and no-exit-on-change (shared base code). Objects for 1-28, 30-39, 53. **29 and 40-52 are null.** 37 = command special, 38/39 = guardian-soul poses (§4.3). Slots: **40-52 = 13** (§4.4). |
| R4 | Soul paths are the **exe's**, the same as Simon's subweapon/weapon paths: **bullet souls = pressed 0x80 (+ direction)** through `82450C88` → attack kinds 2-5 → states 23-25. **Guardian souls = held 0x100** through `824501D0`, which runs only when ctrl+528 has bit 0x80 (Soma's init sets 0x83, Simon's 1) → entry 139 → Soma's states 38/39. Enchant souls are passive equipment. Off: input suppress 0x80 / held 0x100, or clear ctrl+528 bit 0x80 after init (§6). |
| R5 | Identical to Simon in fields and stock values: walk body+316 = 90.0, jump object +28 = −290.0 (rva 0x21D0), ctrl+708 = 313.6, one air jump flag ctrl+598, ctrl+724 = in_water. Jump enter rva 0x1D788; walk in rva 0x1B250 (§7). |
| R6 | The same exe box path (`8244A450`, character-independent): body boxes come from the body art. Soma's weapon is the stock weapon table (ctrl+320 class → motion pair), and its hit clips come from the weapon's art. Bullet souls are shots with their own art (§8). |
| R7 | `TryHurt` rva **0x1B088** (exact match of Simon's 0x1C760); the same 13-byte table at rva **0x2D90** (identical bytes). Kind 13 → **state 29, which Soma lacks** (§9). |
| R8 | The same as Simon: the exe calls ctrl entry 3 for every player from `82447D40`, and the input-driven changes inside states are gated by ctrl+556. The guardian and bullet input paths are local only (`824470B8` tests entity+2352 == 1) (§5). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: stores the allocator and free functions at rva **0x313F8 / 0x313FC**, allocates
  **840** bytes (Simon 844), calls the base constructor rva **0x13B78**, then sets the vtable rva **0x2E50**.
- **Base constructor** rva 0x13B78 (the same code as Simon's 0x11948): sets the base vtable rva 0x3530 and clears
  fields. Stock values: +572 = +576 = 1, +604 = +608 = 6, +596 = 1, +708 = 313.6 (rva 0x226C), +712 (rva 0x2E10).
- **Init** (entry 1, rva 0x100F8, 1094 instructions, ends 0x1120C): base init rva 0x13E88. Then for each state id:
  free the slot (rva 0x11318, `li r4,<id>`), allocate through the allocator, run the state-object constructor
  rva **0x1B020** (Simon 0x1C6F8), and set the vtable (table in §4.3). At the end, with r26 = 0x83092214:
  body+316 = 90.0 (rva 0x22AC), entry 10 is called with f1 = 580.0 (rva 0x22B0), body+44 = 1.0 (rva 0x2294),
  ctrl+332 / +336 = rva 0x2B40 / 0x2B44, ctrl+340 = 1, **ctrl+528 |= 0x83** (Simon `|= 1`; `ori` at rva 0x11198),
  ctrl+344 = 9, ctrl+348 = 0.
- **Teardown** (entry 5, rva 0x111C0): base teardown rva 0x14378, then frees ids 0-53 (`cmpwi r31,0x36`).
- **Delete** (entry 0) rva 0x100D8.

### 2.2 Soma's vtable (rva 0x2E50) against the base (rva 0x3530)

Both are 288 entries; the state vtables follow from rva 0x3290. Unused base entries are the pure-virtual stub
rva 0x20910. The shared stubs are: **0x1CC10 = `li r3,1; blr`**, 0x1B468 = `li r3,0; blr`, 0x1B470 = the state
reset (Simon's 0x1CB18), 0x22508 = `blr`. All entries below are [code] (read in the image).

| # | +off | Soma (rva) | Simon (rva) | Role |
|---|---|---|---|---|
| 0 | 0x000 | 0x100D8 | 0x100D8 | delete |
| 1 | 0x004 | 0x100F8 | 0x100F8 | init (§2.1) |
| 3 | 0x00C | 0x111B8 `b` 0x141F8 | 0x110F8 → 0x11FC8 | update: base update |
| 5 | 0x014 | 0x111C0 | 0x11100 | teardown |
| 95 | 0x17C | 0x11408 | 0x11320 | Soma: r4 < 6 or r4 == 18 → 1 (the sub-kinds of state 37, §4.3); Simon: r4 == 25 |
| 143, 144 | 0x23C, 0x240 | **0x1CC10** (shared!) | 0x11150 (private) | character id `li r3,1` (§2.3) |
| 145, 146 | 0x244, 0x248 | 0x1B468 (0) | 0x19DA0 (0) | return 0 |
| 147 | 0x24C | 0x1B468 (**0**) | 0x18F98 (1) | read by entry 152 (*r4) |
| 151 | 0x25C | 0x11290 | 0x111A8 | *r4 = 1.0 |
| 152 | 0x260 | 0x11248 | 0x11160 | **sprite path**: *r4 = entry 147, returns rva **0x2180** |
| 153 | 0x264 | 0x112A0 | 0x111B8 | **motion table copy** 268 × 8 from rva **0x22E0** to r4 |
| 154 | 0x268 | 0x112F0 | 0x11208 | r4 0 → **379**, 1 → **360**, else 0 (Simon 15 / 7; role not traced) |
| 164 | 0x290 | 0x11390 | 0x112A8 | four floats out when body+308 == 1 (role not traced) |
| 234 | 0x3A8 | 0x11210 | base (0) | Soma only: 1 for r4 ∈ {0x33, 0x35, 0x36, 0x38, 0x3A}. Exe `8246FC70`, `8248EC38` (an item or shot kind query) |
| 263 | 0x41C | 0x11428 | base (1) | Soma only: 0 for r4 ∈ {0x11, 0x43, 0x45, 0x47, 0x48, 0x4C}, else 1. Exe `82450FA8` (the bullet path's end), `8246F328`, `82492FE0` |
| 274 | 0x448 | 0x11468 | 0x11358 | **bank path**: r4 ≠ 0 → rva 0x2168 `\data\sound\VXJ_SOMA`, else rva 0x2154 `\data\sound\VX_SOMA` |
| 275 | 0x44C | 0x11488 | 0x19DA0 | return **12** (Simon 0; role not traced) |
| 276 | 0x450 | 0x11490 | 0x11378 | **voice cue by index** 0-113 from rva **0x2B48** (78 non-null, §3) |
| 279 | 0x45C | 0x114C0 | base (0) | Soma only: (r4 == 3, r5 = soul kind) → voice index 30-42 (`VX_SOM_WAZA11..23`). Exe `824501D0` (guardian start) plays it through `82453960` |
| 280 | 0x460 | 0x11598 | base (0) | Soma only: r4 == 0x3B → 71, r4 == 0x3C → 0, else 70 (the `VX_SOM_ETC` cues). Exe `82253D50`, `8245B100`, `82493990`… |
| 284 | 0x470 | 0x112D8 | 0x111F0 | stock motion entry r4: rva 0x22E0 + 8·r4 |
| 287 | 0x47C | 0x115C0 | base (0) | Soma only: return 3. Exe `822510C8`, `82256500` |

Simon's entries 235 and 261 are not overridden by Soma (they are the base's there).

**Base entries the host uses (shared code, Soma rva ← Simon rva)** [code, fingerprint match]: 2 0x14078 ← 0x11E48
(exit current); 6 0x14498 ← 0x12268 (ctrl+556 = r4); **86 setState 0x16860** ← 0x14690; 98 0x14FB0 ← 0x12DE0;
**112 attack request 0x150B8** ← 0x12EE8; 133 0x152E0 ← 0x13110 (hurt kind); 135 0x16438 ← 0x14268; 139 0x15328
(ctrl+756/760/764 = r4/r5/r6, §6); 163 0x15F88 ← 0x13DB8; 240-244 0x16168-0x16188 ← 0x13F98-0x13FB8; 250 0x163D0 ←
0x14200; 260 0x16530 (command move, §4.3); 264/265 0x16838/0x16840 ← 0x14668/0x14670; **268 martial query 0x16808**
← 0x14638; 271 0x16858 ← 0x14688 (input object). Also 88 = ctrl+596 (byte, "subweapon allowed", base 1) and
113 = ctrl+597 = r4.

### 2.3 The id function (CRITICAL for H3, decided here)

- Entries 143/144 (vtable words at rva **0x308C / 0x3090**) → 0x830ACC10 = `38600001 4E800020`. That address is
  referenced by **34** data words in the image. The first two are 143/144; the others are mostly state vtables'
  vt[3] (accept attack: states 1-9, 11-19, 21, 23-25, 33, 38) and ctrl entries 150, 283 and more. [data]
- `playermodule.patch_id` (`playermodule.py:256`), called from `charhost/build.py:124` (`id_function` check) and the
  character-slot build, would write `li r3,<seat>` over that stub. Every bool reader that tests the low byte
  (`clrlwi.`) would still see "true" (12-15 ≠ 0), but any reader that compares to 1 or uses the value would change.
  Not every reader was checked, so this counts as a break. [code]
- **Template fix (decided here):** in the seat's clone, write `li r3,<seat>` (0x38600000 | seat) and `blr`
  (0x4E800020) into **rva 0x21468** (two zero words). The `.pdata` function rva 0x213A0 ends exactly there with
  `b 0x830B14F8` (it never falls through), and the next function starts at rva 0x21470. Nothing refers to the gap.
  Then set the vtable words rva 0x308C and 0x3090 to image base + 0x21468, and list 0x21468 for codegen
  (`seat_functions` already takes the id address). A spare gap with the same shape is rva **0x26FE8** (after `blr` at
  0x26FE4, next function 0x26FF0). Rejected: the zeros at rva 0x2DFD0. They follow the import thunks next to
  loader-looking words (`b .`, `0x00485645`), so their role is unknown.
- `id_function()` then passes as it is (143 == 144 → a `li r3,N; blr` inside .text). H2 must check that
  `find_id_vtable` gives 0x2E50 on Soma's plain XEX2 (`official_clone`'s output; a run start), and H3 must not call `patch_id` on 0x1CC10.
  Owed: a seat clone with the stub boots and answers its seat (check S6, §10).

### 2.4 ctrl fields

Every ctrl offset in Simon's §2.3 is the same in Soma (shared base code and the same uses in Soma's states:
+88, +92+4·id, +308, +528, +556, +560, +564/568, +572-588, +592, +597/+484, +598, +604/608/612, +504+4·k, +640,
+692/696/700, +708, +724). Additions for Soma [code]:

| ctrl+ | What |
|---|---|
| 312 (0x138) | the attack request's parameter (the subweapon/soul id in kinds 2-5; read by state 23's enter) |
| 320 (0x140) | the weapon class for kinds 0-1 (2-18 → motion pairs by the byte table rva 0x2DA0) |
| 336, 352-380 | the command-move block set by base entry 260 (+352 busy, +356 move, +364 sub-kind, +368/372/380) |
| 340 | 1 (set by init; role not traced) |
| 596 | "subweapon allowed" byte (base 1; entry 88; `82450C88` needs it) |
| 652 (0x28C) | a byte state 23 clears or sets for the soul throw (role not traced) |
| 756 / 760 / 764 | the guardian request (entry 139): slot (6 = guardian), soul kind, a value |

## 3. R2: def or module

| Item | Read from | Where (rva / def offset) | Room | Tag |
|---|---|---|---|---|
| Module file | — | `data/player_dll/dllSoma.dll` (+ TU2 `dllSoma.dllp`; the clone ignores it). **Not** `data/player/` as design §3.3 writes. **Note:** `template.default_module` builds a non-DLC path under `assets/game/…`, which does not exist; H2 must fix it | — | [data] |
| Stage body sprite | module | rva 0x2180 `data/opd/player/soma/p_soma.opd` (31) | **31 + NUL** (next data at rva 0x21A0). `data/opd/player/ch13/p_body.opd` = 31 fits exactly; `…/chost13/…` (34) doesn't | [data], [code] entry 152 |
| Voice bank (en) | module | rva 0x2154 `\data\sound\VX_SOMA` (19) | **19 + NUL, full**. `\data\sound\VX_CH13` = 19 fits | [data] |
| Voice bank (ja) | module | rva 0x2168 `\data\sound\VXJ_SOMA` (20) | 23 + NUL. `\data\sound\VXJ_CH13` = 20 fits | [data] |
| Voice cues | module | table rva 0x2B48 (114 words); 78 named: 1-6 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-42 WAZA01-23 + START/ANSWER_WAZA, 70-72 ETC, 80-81 WARP, 83-92 partner names, 93-113 revive/chat/title. Strings rva 0x2000-0x2153 and further, each `VX_SOM_<x>` | Each string's own slot. **A per-seat prefix must keep the length:** `VX_SOM_` (7) → `VX_C13_` (7) keeps every cue in place. Simon's `VX_CH13_DAM` style (+1 char) does not fit | [data] |
| Pointers to these strings | module data | words at rva ≈ 0x22A0: 0x83092180, 0x83092168, 0x83092154 (sprite and banks again; reader not traced) | renaming in place keeps them right | [data] |
| Motion table | module | rva 0x22E0, 268 × 8 (same count as Simon's) | — | [code] |
| Movement constants | module | jump object rva 0x21C4-0x21E0, init floats rva 0x2214-0x22B0 (§7) | — | [code] |
| Id | both | module 0x1CC10 (shared, §2.3); def record +0x04 = 1 | must agree | [data] |
| Def | **record 0 of `data/player/player_default.def`** | file: u32 count 6, then records of different sizes (each ends with a collection list); Soma's record is file 0x04-0x157 (340 bytes) | — | [data] |
| Def fields (record offsets = file offsets for record 0) | def | +0x04 id 1; +0x08/0C/10 text 0x00060000/07/08 (package 0); +0x14 1; +0x18 0x19; +0x1C 0x01A8; +0x20 HP 300, +0x22 MP 100; +0x26.. 05 05 05 05 05; +0x2C 0x7FFF; +0x30 **0x38** (the weapon, cf. Simon's whip 0xC2); +0x34 0x38; +0x3C 0x2F1; +0x50 0x68A; +0x6C `Soma`; +0x7C `soma/p_soma`; +0x8C mode **0**, +0x8D count **50**, +0x90.. 50 ids 0x674-0x6A7 | as Simon (16-byte text fields) | [data]; meanings follow H2's Simon map [inferred] |

Open (as Simon's C2): the reader of the def model folder +0x7C. H4's def-clone must write **one** 340-byte record (its
own file, count 1), not a copy of the 6-record file. The collection list's length is in +0x8D, so `def_rows` needs a
variable record size (Simon's is a fixed 160).

## 4. R3: states

### 4.1 Dispatch

The same as Simon §4.1, using the base update (rva 0x141F8) and the internal change (the base's, matched). 54 slots;
setState (entry 86, rva 0x16860) rejects ≤ 0 and ≥ 54; a normal change doesn't call exit. **[code, fingerprint]**

### 4.2 The state object

Constructor rva 0x1B020. +0 vtable, +4 ctrl, +8 body, +12 input, +16 float; sizes 20-56 (below). vtable: enter,
update, exit, acc, reset; attack states 23-25 have a sixth word (rva 0x1A910, Simon's swing start), and 53's sixth
is 0x20910. acc values: 0x1CC10 = 1, 0x1B468 = 0. Exit callers: Soma's `TryHurt` and entries 2/98. **[code]**

### 4.3 The states **[code]** (names [inferred])

`m` = the motion the enter writes to ctrl+584 (— = through a shared helper, not read). Sz = object bytes.

| Id | vtable | Enter / update / exit | acc | Sz | m | Reached from | Name |
|---|---|---|---|---|---|---|---|
| 1 | 0x3480 | 0x1F110 / 0x12F38 / 0x1F460 | 1 | 20 | 2 | many | stand |
| 2 | 0x34A8 | 0x1F8E0 / 0x13288* / 0x1FA78* | 1 | 24 | 9 | 0x1FD98 | walk |
| 3 | 0x34BC | 0x1FB50 / 0x131B0 / 0x22508* | 1 | 24 | 12 | 0x1F708, 0x1F968 | |
| 4 | 0x34D0 | 0x1FCF8 / 0x13228 / 0x12BC0* | 1 | 24 | 13 | 0x1F968, 0x1FBD8 | |
| 5 | 0x3494 | 0x1F518 / 0x13138 / 0x1F708 | 1 | 24 | 17 | 0x1B7D0 | turn |
| 6 | 0x3318 | 0x1C838 / 0x12378 / 0x1CBC0 | 1 | 36 | 42 | `TryBackdash` 0x1B990 | backdash |
| 7 | 0x3444 | 0x1EB38 / 0x12E18 / 0x1ED08 | 1 | 24 | 20 | 0x1B750 | crouch |
| 8 | 0x3458 | 0x1ED38 / 0x12E78 / 0x1EF90 | 1 | 24 | 21 | exe, 0x18A80, 0x1AFA8 … | |
| 9 | 0x346C | 0x1F048 / 0x12ED8 / 0x12BC0* | 1 | 24 | — | 0x1EBC0, 0x1EE68 | stand up |
| 10 | 0x332C | 0x123D8 / 0x12488 / 0x125F0 | 0 | 40 | — | 0x1E748, 0x1EA30 | |
| 11 | 0x337C | 0x12968 / 0x12980 / 0x12AA0* | 1 | 56 | 28/31 (jump enter 0x1D788) | `TryJump` 0x1B6E8 | jump |
| 12 | 0x33A4 | 0x12A38 / 0x12A50 / 0x12AA0* | 1 | 56 | — | `TryDoubleJump` 0x1B930 | double jump |
| 13 | 0x3390 | 0x129D0 / 0x129E8 / 0x12AA0* | 1 | 56 | | 0x1D5F8, 0x1DC68 | |
| 14 | 0x33B8 | 0x1DD90 / 0x12AC8 / 0x12AA0* | 1 | 56 | | 0x1D8D8 | |
| 15 | 0x3340 | 0x125F8 / 0x12610 / 0x1D460* | 1 | 32 | | 0x1B1D8, 0x1BED0, … | fall |
| 16 | 0x3354 | 0x1D380 / 0x12670 / 0x1D460* | 1 | 36 | | 0x1D6C0 | |
| 17, 18 | 0x33E0, 0x33F4 | 0x12B30, 0x12B48 / 0x12B60* / 0x12BC0* | 1 | 24 | | | landing |
| 19, 20 | 0x3408, 0x341C | 0x1E630, 0x1E918 / 0x12BF0, 0x12C08 / 0x1E860* | 1, 0 | 24 | 38, 39 | 0x18CC8, 0x1E0D8; 0x1D220 | |
| 21 | 0x34E4 | 0x1FAA8 / 0x13288* / 0x1FA78* | 1 | 24 | — | 0x1BA10 | |
| 22 | 0x33CC | 0x1DEC0 / 0x12B18 / 0x22508* | 0 | 24 | 45/46 | `TryJumpKick` 0x1B878 | jump kick |
| 23 | 0x32D0 | 0x115C8 / 0x11898 / 0x119B8 | 1 | 48 | weapon pairs / 223 / 239 | stand, walk … | attack (ground) |
| 24 | 0x32E8 | 0x11B88 / 0x11EA0 / 0x11F80 | 1 | 48 | | 0x1BD68 … | attack (crouch) |
| 25 | 0x3300 | 0x11F88 / 0x12250 / 0x12370 | 1 | 48 | | air | attack (air) |
| 26-28 | 0x3A10-0x3A38 | 0x188E8, 0x18A80, 0x18C08 / 0x18A18, 0x18BA0, 0x18CC8 / 0x22508* | 0 | 20 | 54, —, — | `TryHurt` | hurt |
| **29** | — | **no object** (init never makes one) | | | | `TryHurt` kind 13 | (Simon: hurt, m 253) |
| 30 | 0x3A4C | 0x18D80 / 0x18EF0 / 0x22508* | 0 | 40 | 65 | `TryHurt` | hurt (launch) |
| 31 | 0x3A60 | 0x19288 / 0x19540 / 0x195E0 | 0 | 24 | 70 | `TryHurt`, PAMA | death |
| 32 | 0x3A74 | 0x19628 / 0x19728 / 0x22508* | 0 | 24 | 252 | exe `82449328` | revive/petrify |
| 33 | 0x3A88 | 0x19910 / 0x199B8 / 0x22508* | 1 | 28 | 6 | 0x1BCD8 (held Up) | door / up |
| 34-36 | 0x3A9C, 0x3AB0, 0x3AC4 | 0x19A78, 0x19CC8, 0x19D90 / 0x19BB0, 0x19CF0, 0x19F50 / 0x22508*, 0x22508*, 0x1A2A0 | 0 | 24, 20, 56 | 236, —, — | 0x1C0E8 → 34 → 35 → 36 | three-part action |
| **37** | 0x34F8 | 0x13300 / 0x13740 / 0x13AB8 | 0 | 40 | 133-161 by sub-kind | the command-move block (ctrl+364 sub-kind 0-5 or 18, written by base entry 260; entry 95 lists the same sub-kinds) | **command special** (Soma's weapon/command moves) |
| **38** | 0x3430 | 0x12C20 / 0x12C50 / 0x12AA0* | 1 | 20 | — | 0x12F98: ctrl+756 == 6, +760 == 47, in the air | guardian pose (air) |
| **39** | 0x3368 | 0x126D0 / 0x127A8 / 0x128B0 | 0 | 20 | 233 | 0x12F98: ctrl+756 == 6, +760 == 36, on the ground | guardian pose (ground) |
| 40-52 | — | **empty** | | | | | |
| 53 | 0x3AD8 | 0x1A488 / 0x1A568 / 0x1A6F0 | 0 | 24 | 73 | 0x1BE50 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

`*` = shared. **Shared [code]:** update 0x13288 (2, 21), 0x12B60 (17, 18); exit 0x1FA78 (2, 21), 0x22508 `blr`
(3, 22, 26-28, 30, 32-35), 0x12BC0 (4, 9, 17, 18), 0x12AA0 (11-14, **38**), 0x1D460 (15, 16), 0x1E860 (19, 20).
Every enter is unique. The setState sites were found by scanning `.pdata` functions for entry-86 calls with `li r4,N`
and for `li` + `stw …,0x244`. Five calls take r4 from a register (rva 0x12F98, 0x1A568, 0x1BA10, 0x1D220, 0x1F258);
0x12F98 is the 38/39 site above. State 37 has no `li r4,37` anywhere in Soma's code: its entry is computed (the
command path) [inferred].

### 4.4 Script-state slots (recommendation, decided here)

- **K = 13: ids 40-52.** They are null in Soma, nothing in Soma's code enters them, setState accepts them, and the
  exe's id scan (Simon §5.3) never tests 38-52.
- **Not 37:** Soma's command specials use it. **Not 38/39:** guardian souls enter them (and 38 shares exit 0x12AA0
  with the jumps). **Not 29:** null, but `TryHurt` sends kind 13 there (§9).
- **How (as H2 did for Simon):** the engine makes the 13 objects after init returns, in null slots only, through the
  clone's allocator word (rva 0x313F8; teardown frees through 0x313FC), ≥ 40 bytes. **Simon's `state_replace` of
  state 37 cannot be reused:** Soma's 37 is live. The slot objects need a vtable whose enter/update/exit reach the
  engine's script dispatch, and the dispatch is engine code, so (as for Simon) a native state's three functions must
  be `state_replace`d. **Decided here: state 39.** Its enter 0x126D0, update 0x127A8 and exit 0x128B0 are referenced
  only by its vtable rva 0x3368 (and `.pdata`) [data]. The template must then keep guardian poses off
  (`native_off: guardian`, §6), so 39 is never entered natively. The replacement picks the script state from
  ctrl+572, as Simon's 37 replacement does. The slot objects get vtable rva 0x3368 (acc 0, reset 0x1B470). H2 must
  confirm the three functions have no direct `bl` callers in the recompiled clone (Simon's check). If a template
  keeps guardians on, it needs another donor state: none is free in Soma, so in that case the guardian off is
  required.
- Exit is the engine's job, as for Simon.

### 4.5 Motion ids: who writes ctrl+584, and the free ids **[code]** (2026-11-30, gap 1; design §12h)

Scanned every `stw …,0x248(rX)` in .text (61 stores) and traced each value:
- **Constants** (`li`): 0, 2, 6, 9, 11-13, 17, 20-24, 28, 32, 34, 35, 37-39, 42, 45, 46, 50, 54-56, 65, 70, 73, 74, 133,
  139, 145, 147, 157, 233, 234, 236-239, 252 (0 in the ctrl ctor rva 0x13C98).
- **The weapon swing** vt[5] rva 0x1A910 (state 23-25 vtables only) stores r4 and keeps r5 at obj+0x1C. Its callers,
  the enters of 23/24/25, pick a pair per weapon class (byte table rva 0x2DA0 → jump table): ground 97/101, 109/113,
  121/125, 133, 139, 145, 151, 157/161, 163/167, 169/173, 175, 181, 187/191; crouch +1, air +2 (240 for the bullet
  throw in the air), bullet souls 223/239. So weapon groups are six ids from 97 to 192 (base, +1, +2, recovery +4/+5;
  +3 has no art).
- **State arguments as motions:** stand (1) and crouch (8) enters play ctrl+588 (setState's arg, entry 86 rva 0x16860
  stores r5 there) as the motion when nonzero (rva 0x1F180, 0x1EDBC, via entry 219 = `lwz r3,0x24C`). Module callers
  with a nonzero arg: rva 0x12888 (1, 204), 0x13B54 (1, state 37's obj+0x24 = 161), 0x1ACEC (1) and 0x1AFFC (8) with
  obj+0x1C (the recovery motions above). The exe's PAMA (`82463874`) passes stage data's (state, arg).
- **Entry 285** (rva 0x16070, byte table rva 0x2D10): motion 75-196 → its group base (75/76 → 73, … 195/196 → 193),
  else 0. Used at rva 0x1BB84 (entry 218 = ctrl+584 → 285 → write) only when entry 284's **stock** entry of the result
  has art (word 0 ≠ 0xFF): the air swing landing into the ground one.
- The exe: no `stw …,0x248` on a ctrl loaded from entity+0x924; its per-motion overrides (`8244A250`) stop at 0x49.

Stock word 0 = 0xFF (no art): 1, 3-5, 7, 8, 10, 14, 16, 18, 25-27, 29, 30, 36, 47-49, 51-53, 58-63, 66-69, 71, 72, 76,
79-96, 100, 106, 112, 118, 124, 127-132, 136-138, 142-144, 148-150, 154-156, 160, 166, 172, 178-180, 184-186, 190,
193-198, 205-213, 216-221, 226-231, 235, 241-243, 250, 251, 253-267. **Free** (0xFF, none of the above, above the
weapon groups' reach, not entry 285's 193 nor its inputs 195/196): **194, 197, 198, 205-213, 216-221, 226-231, 235,
241-243, 250, 251, 253-267** (45; soma.json motions `free`).

## 5. R8 and the exe paths

- `824470B8` (per-player update) **[code]**: local only (entity+2352 == 1), when entity+2476 == 6 and `8244D340`
  says no: entry 113(0), then `82450860` (weapon buttons), and if that made no request `82450C88` (subweapon/bullet).
  Then `82447D40` for every player (the module update, as Simon §5.1).
- `82446AD8` → `8244FFF8` (guardian path) **[code]**: runs only when ctrl entry 265(**128**) (ctrl+528 & 0x80) is
  set and entries 42/39/237 say no. It cleans up the guardian object (entity+2688/2692/2696/2700), then
  `824501D0` when entity+2352 == 1.
- PAMA and setState from the exe: the same as Simon (`824626F0`, `82449328` 32, `82453680` 8, `82463EF8`).

## 6. R4: soul paths and how to turn them off

| Soul | Path [code] | Off by (recommendation) | Side effects |
|---|---|---|---|
| **Bullet** | pressed **0x80** (+ direction: none → equip slot 8 / kind 2; dir 0x4 → slot 9 / kind 3; dirs 0x1\|0x2 → slot 10 / kind 4; dir 0x8 → slot 11 / kind 5) in `82450C88`, gated by ctrl+596 (entry 88) → entry 112 → states 23-25 with +608 = 2..5, +312 = the soul id. State 23's enter: ids 0x1C/0x22 → motion 223 through rva 0x1B5F8, else motion 239 | input suppress of pressed 0x80 (as Simon's `subweapon`) | none in the module [code] |
| **Guardian** | held **0x100** in `824501D0` (equip slot 12 via entity+2504+48; item category 5, 9 or 14) → MP check (entry 36) → spawns the guardian object (`82487EF8` → entity+2688), entry 139(6, kind, …), voice through entry 279. Kinds 36/47 also put Soma into state 39/38 (rva 0x12F98, called by stand/walk updates). Runs only with ctrl+528 & 0x80 | **clear ctrl+528 bit 0x80 once after init** (the engine's after-init step, the same moment it makes the slot objects): `8244FFF8` then skips the whole path. Or input suppress of held + pressed 0x100 | with the bit cleared, a guardian never starts, so the clean-up branch never has anything to clean [code]; check S3 |
| **Enchant** | passive equipment stats (no button path found) | — (data: what the def/equipment gives) | — |
| Weapon (X/Y) | pressed 0x20 → kind 0 / slot 0, 0x40 → kind 1 / slot 1 (`82450860`); 0x100 → kind 0 only with ctrl+528 & 512 (Soma: off) | as Simon's `whip` / `weapon_y` | none |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1BE50) | as Simon's `action_53` (send 53 on to 1) | |
| Command special (37) | the base command block (entry 260) | not turned off in v1 (a script may want it); a `native_off: command` would `state_replace` 37's enter to send it on to 1 | |

Capability bit 0x2 (Soma only) gates an effect in exe `82452F48` (entity+108 fade, `82464870` on entity+2528; role not
traced). It is harmless to keep and needs no catalogue entry.

## 7. R5: movement fields **[code]**

| Field | Soma | Stock | Reader |
|---|---|---|---|
| walk base | body+316 | 90.0 (init, rva 0x22AC) | walk formula `((body+392 + body+388) × k + c) × body+316` in rva 0x1B250 and 0x1D220 (Simon's 0x1C9A0 shape) |
| jump vy | jump object (ctrl+0x88, state 11) +28 | −290.0 (ctor rva 0x1D490 from rva 0x21D0) | jump enter rva 0x1D788: body+340 = obj+28, body+348 = ctrl+708 |
| other jump consts | obj +20 0.45, +24 0.05, +32 −8.0, +36 −203.0, +40 −50.0, +44 630.0, +48 byte 1 | | as Simon |
| gravity [inferred] | ctrl+708 | 313.6 (base ctor, rva 0x226C) | jump enter |
| air jump | ctrl+598 flag | one | `TryDoubleJump` 0x1B930 (exact match) |
| in_water | ctrl+724 | | read-only (H2's Simon finding holds: shared base) |

All are per-player objects, so H2's `move.*` scales apply unchanged with Soma's rvas.

## 8. R6: boxes

The same exe path as Simon (`8244A450`; box 0 hurt, box 1 attack from the current frame of the art entry 152 names).
New body art brings its own boxes. Soma's weapon attacks (kinds 0-1) use the weapon table's clips, the same weapon
art path as Simon's whip (`823D31C8`/`823D4098`). Bullet souls are shots with their own art and boxes.
**[code for the shared path; inferred for the weapon art]**

## 9. R7: hurt reaction **[code], [data]**

- `TryHurt` rva **0x1B088**: body+308 set → exit, setState 31; else kind (ctrl+692) ≠ 0 and entry 135 > 0 → only
  kinds 11-12 → 30; else exit and the byte table rva **0x2D90** (`70705858606060606060000068`, the same bytes as
  Simon's 0x2898) with jump base 0x830AB148: kinds 1-2 → 26, 3-4 → 27, 5-10 → 28, 11-12 → 30, **13 → 29**.
- **Soma has no state-29 object.** A kind-13 hit would leave Soma in an empty state 29 until PAMA or another
  setState. Kind 13 comes from exe `8244B018` (Simon §9). Either it never fires for Soma, or Soma's TU2 code differs
  here: check S4.
- H2's Simon decision carries over: the recompiler turns the table into a `switch` (the TU2 `dllsoma` recompile has 7
  `switch` blocks), so `hurt_react` stays refused for `host:soma` too [inferred from the same recompiler].

## 10. Owed runtime reads (sent to the game-test runner; stock Soma, memory reads only)

Pointers: ctrl = [entity+0x924], body = [ctrl+0x58], jump object = [ctrl+0x88]. Big-endian; f32 = float. The stock
game runs TU2 code, but every value below is data or a ctrl field (the same in both versions).

- **S1 (layout):** at stage start read ctrl+0 (expect 0x83092E50), ctrl+528 (expect bits 0x83 set), ctrl+344 = 9,
  ctrl+348 = 0, ctrl+340 = 1, ctrl+596 = 1, body+316 = 90.0, [jump obj]+28 = −290.0, ctrl+708 = 313.6. Read the slot
  words ctrl+92+4·id: expect **0 for 29 and 40-52**, non-zero for 1-28, 30-39, 53.
- **S2 (bullet soul):** with a bullet soul equipped, press the subweapon button (game bit 0x80) with no direction, Up
  and Down. Log ctrl+572, +608, +312 per frame: expect 23 (or 24/25), +608 in 2-5, +312 = the soul id.
- **S3 (guardian):** with a guardian soul equipped, hold the guardian button (game bit 0x100). Log ctrl+572,
  ctrl+756/760/764, entity+2688. Expect +756 = 6 and +760 = the soul kind; note which souls give 38 or 39. Then write
  ctrl+528 &= ~0x80 and hold again: expect no guardian (entity+2688 stays 0) and no errors.
- **S4 (hurt 13):** log ctrl+692 and ctrl+572 on every hit Soma takes for one stage (different enemies, traps,
  petrify/curse if any). Expect no kind 13. If a 13 appears, note what happened (state 29 with a null object).
- **S5 (state 37):** log ctrl+572 and ctrl+364 while trying Soma's weapon command moves (direction + attack inputs
  with several weapon types). Record which inputs give state 37 and which sub-kinds.
- **S6 (after H3-for-Soma, not now):** a seat-13 Soma clone with the private id stub at rva 0x21468 boots, the lobby
  shows seat 13, entry 143 answers 13, and every state still accepts attacks (the 0x1CC10 users unchanged).

## 11. Facts for H2-for-Soma (summary)

`dllSoma` plain image base 0x83090000, code 0x830A0000 (`.text` 0x10000-0x2DFF4), image 0x80000. ctrl 840 bytes.
Rvas: factory 0x10000, allocator words 0x313F8/0x313FC, base ctor 0x13B78, init 0x100F8, teardown 0x111C0, ctrl
vtable 0x2E50 (id words 0x308C/0x3090 → shared 0x1CC10: **re-point to a private stub at 0x21468**), base vtable
0x3530, base update 0x141F8, setState 0x16860, attack request 0x150B8, TryHurt 0x1B088, hurt table 0x2D90, sprite
path 0x2180 (≤ 31), banks 0x2154 (≤ 19) / 0x2168 (≤ 23), voice table 0x2B48 (114 words, `VX_SOM_` prefix → same-length
seat prefix), motion table 0x22E0 (268 × 8), jump ctor 0x1D490 (vy at rva 0x21D0), state-object ctor 0x1B020,
capability `ori` at 0x11198 (0x83). Slots 40-52 through a replaced state 39 (vtable 0x3368; enter 0x126D0, update
0x127A8, exit 0x128B0). `native_off`: `bullet` = pressed 0x80, `guardian` = ctrl+528 &= ~0x80 after init (or held
0x100), `weapon_x`/`weapon_y` = 0x20/0x40, `action_53` as Simon's. Def: record 0 (340 bytes) of
`data/player/player_default.def`. Module path `data/player_dll/dllSoma.dll` (no DLC needed).
