# Shanoa template RE (character host, research half: R1-R8), 2026-12-01

**Status:** R1-R8 answered from code for `dllShanoa` (v0.6.0, Wrexxial). No game run, nothing built or committed.
Template data (`tools/charhost/templates/shanoa.json`) is a later piece. Owed runtime reads are in §11. Worked
examples and terms: `SIMON_TEMPLATE_RE.md`, `SOMA_TEMPLATE_RE.md` and `CHARACTER_HOST_DESIGN.md` §12a-§12j. This file
repeats their text only where Shanoa differs or where the template needs Shanoa's own value.

**Verdict: Shanoa is usable as a template**, with less work than Soma on the id and more on the def, the weapon art
and the weapon motions. Read these first, because they change code (template.py / recipes / proxy), not only data:
1. **The id function is private (§2.3).** Entries 143/144 → rva **0x11138** `li r3,6; blr`. Only 2 data words point
   at it (the two vtable words). That is Simon's case, not Soma's: `patch_id` works in place. This was tested on a
   seat-13 plain clone (`official_clone` → `find_id_vtable` = 0x2D50 → `shared_id_refs` = [] → `patch_id` 6 → 13).
2. **14 free script-state slots: 39-52 (§4.4).** Shanoa uses 37 (Magnes, hold to a magnet) and 38 (Magnes launch),
   and she *has* a state-29 object (unlike Soma). **Donor: state 38.** That makes `native_off magnes` (clear ctrl+528
   bit 0x4 after init) **required**, as Soma's `guardian` is. An owed check (S2) decides whether bit 0x4 alone is
   enough.
3. **Her def is record 3 of `player_default.def`, at file 0x2B4-0x34F (156 bytes) (§3.3).** Soma's `def.cut` keeps
   only the bytes *before* an offset (record 0), so it can't cut Shanoa's record out of the middle. template.py and
   `recipes._host_def` need a record-start form.
4. **The exe names her weapon art by character id (§10.2).** `8246CA28` builds `wp/p_rap%02x.opd` only when the id is
   6, `wp/p_wp%02x.opd` for every other id except Alucard's. At a host seat, Confodere (sprite 0x0B) is opened as
   `p_wp0b.opd`, and the base game has no such file. The package must carry `p_rap0b.opd`'s bytes under that name,
   with `f_rap0b.csr` / `c_rap0b.col` next to it (the .opd names them inside). `template.ART_NAME_RE` (`[pfc]_wp..`)
   and `host-weapon-art` need a rename map.
5. **Her attack states pick motions by global weapon index (§6.2).** 15 (Confodere) and 121 (Bare Knuckles) get the
   rapier motions 109/115, 134 (Pneuma) gets 85/91, and anything else gets the generic 73/79. A host package's own
   weapon row (design §12g, index ≥ 145) therefore swings with the generic pair. The fix (decided here, as a
   proposal): a new per-start `imm16` patch of the six `cmplwi r11,0xF` sites, or equip base row 15 and serve
   `wp/p_wp0b.opd` as a new base-data file.
6. **Glyph casts are the exe's bullet-soul path (§6).** Hunter Skills (pressed 0x80) plus the held direction, equip
   slots 8-11, attack kinds 2-5, then states 23-25. Her state enters queue the cast (cast kind 6) at once. `glyphs`
   off = suppress pressed 0x80, as Soma's `bullet`.

Sources and method:
- **Two code versions** (as Soma): `generated/dllshanoa` is the TU2-patched recompile. The host clone is made from the
  plain `data/player_dll/dllShanoa.dll`, so every rva here is read in the **plain image**. It was unpacked with
  `hodlib.xexclone.unpack_bytes` (0x80000 bytes, **image base 0x83240000**, `.text` 0x10000-0x2E0E4, 411 `.pdata`
  entries) and disassembled with capstone. The TU2 recompile was used only to confirm the data rvas: factory
  `li r3,840`, vtable `addi …,11600` (0x2D50), allocator word `stw r3,5112` (0x13F8), init's `ori …,4`.
- **Install path:** `paths.json` → `recomps/wrexxial/game/assets` (`template.default_module`'s `assets/data/...`
  form, design §12f). DLC tables were read from `game/user/0000000000000000/58410A7A/00000002/*/data/item/`.
- **Hashes.** Module sha256 `6029a37496d6f1f8d7718477a3c1f59f0b983791997cafb7b3549057c58975d7` (200704 bytes).
  Unpacked image sha256 `c1e3d17bf012da8bbbbef083a83f20f7505984b27bbf1acce8b54fcda89847e5`. `dllShanoa.dllp` (TU2,
  ignored by the clone) `1173b52a556ccc6f7b7955a9353d1ff5fc403580869809e901994aabceccf0d7`. `player_default.def`
  `ca8970c0031f63a5b5e06dfe67795e0f7c7f99f5480cbef320e4f37f4f22fb2a` (1216 bytes, the same file as Soma's).
- **Matching to Soma:** each base-vtable entry was compared with Soma's under a loose fingerprint (branches, lis/addi
  and most D-form immediates masked). 283 of 288 match. Entries 36, 37, 38, 248 and 249 differ only in how constants
  are addressed (diffed: `lis`/`addi` pool bases and branch targets) [inferred: same logic]. So **the base player
  class is the same code**, and Soma's/Simon's base rvas map by a near-constant shift (Shanoa ≈ Soma − 0x468).
- The exe facts come from the TU2 recompile `generated/default` (its asm comments), the same exe as for both other
  templates.
- Tags: [code], [data], [game], [inferred].

**Superseded in the template (2026-12-01, after the first review):** (1) `shanoa.json` makes `native_off magnes` *optional*, not required: the engine gives each slot object its own copy of state 38's vtable, so the native states 37/38 stay live and the slots are not reached from them (Charlotte's template shows the same). Where this file says "required" about Magnes, read "optional; S2 still worth recording". (2) The def record form built by Charlotte's session (03938f6) is `"record": "0x2B4"` with `"cut": "0xA0"` (the clone's end, 4 + 156), offsets in the moved bytes, not the `{start, size}` proposed in §3.3. (3) The template's `checks` numbering (S2, S8, S9, S12, S13) differs from this file's S1-S6; S12 = art rename + `imm16`, S13 = martial query never runs (bit 0x1 off). (4) Both owed generic pieces are built: patch `own_weapon` (kind `imm16`, value `package_weapon_index`: the host build reads the package's weapon table header and writes its first index into the six compares; `build.host_key` holds it) and `equipment.weapon.art.publish` `{"p_wp0b.opd": "p_rap0b.opd"}` (host-weapon-art carries the renamed copy; the test character has no art stand-ins). The other four templates have no compare on their own starting weapon's index (scan of ctrl+312 compares: Soma 0x10/0x42-0x4C/…, Charlotte 1/3/9 and Maria 4 sit in other paths or name other items; Simon none) and no compare with their own character id.

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2D50** (288 entries) over the base vtable rva **0x3480**, with 23 overrides (§2.2). Id = entries 143/144 → **0x11138 `li r3,6` (private, 2 refs)**. Update entry 3 → `b` base update rva 0x13D80. Motion copy entry 153 (rva 0x111A8, 268 × 8 from rva **0x2230**). Sprite path entry 152 (rva 0x11148 → rva **0x20E4**), banks entry 274 (rva 0x11340), voices entry 276 (rva 0x11368, 114-word table at rva **0x2A90**, 67 named cues). ctrl **840** bytes, with the same field offsets as Soma's (§2.4). Entry 147 answers **0** (base-game character): it needs Soma's `vtable_word` patch (§2.5). |
| R2 | Module `data/player_dll/dllShanoa.dll` (package 0). **Def = record 3 of `data/player/player_default.def`** (file 0x2B4-0x34F, 156 bytes, 4 collection ids). String room: sprite **44** (34 used; Simon's `chost{seat}/p_ch{seat}` form fits), en bank **24**, ja bank **24**, cues fixed per string, `VX_SHA_` → `VX_C13_` (§3). |
| R3 | 54 slots, the same dispatch and setState (base code). Objects for 1-38 and 53. **39-52 are null (14 slots).** 37 = Magnes hold, 38 = Magnes launch, 34-36 = Dual Crush [inferred], 33 = Up pose (glyph absorb) [inferred], 53 = skeleton attack [inferred] (§4). |
| R4 | **Glyphs** (glyphset rows) = the exe's `82450C88` (pressed 0x80 + the held direction → equip slots 8-11 → attack kinds 2-5 → states 23-25), cast at the state's enter through the module's queue (rva 0x1ABE8, cast kind 6). **Arm glyphs** are weapons (weaponset rows, X/Y = kinds 0/1 through `82450860`). **Magnes** = module code (`TryMagnes` rva 0x114D0, held 0x100 near a magnet that exe `8244FEE8` finds only with ctrl+528 bit 0x4). Off: `glyphs` pressed 0x80, `weapon_x`/`weapon_y`, `magnes` = clear bit 0x4 (§6). |
| R5 | The same fields as Soma's: walk body+316 = 90.0 (rva 0x220C), jump object +28 = −290.0 (rva 0x2144, object ctor rva 0x1D188), ctrl+708 written to **580.0** by init's entry-10 call (entry 10 = `stfs f1,0x2C4(r3)`: proven writer), one air jump (ctrl+598) (§7). |
| R6 | The same exe box path (`8244A450`). Weapon hit clips come from the weapon art (Confodere `rap0b`). Lapiste, Pneuma and the Custos weapons have no sprite ids: they are shots (§8). |
| R7 | `TryHurt` rva **0x1A748** (word for word Soma's 0x1B088 apart from the addresses), table rva **0x2CD8** (the same 13 bytes). Kind 13 → **29, which Shanoa has** (motion 253) (§9). |
| R8 | As Simon/Soma: the exe calls ctrl entry 3 for every player. The glyph, weapon and Magnes input paths are local only (`824470B8` entity+2352 == 1, `8244FEE8` entity+2352 == 1, TryMagnes ctrl+556 == 1). The cast queue (rva 0x1ABE8) runs only on the owner (ctrl+556 == 1) (§5). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: stores the allocator and free functions at rva **0x313F8 / 0x313FC** (the same as Soma's),
  allocates **0x348 = 840** bytes, calls the base constructor rva **0x13698**, then sets the vtable rva **0x2D50**.
- **Base constructor** rva 0x13698 (Soma's 0x13B78): sets the base vtable rva 0x3480 and clears fields. Values:
  ctrl+532 = −1, +528 = 0, +596 (byte) = 1, +708 = 313.6 (rva 0x21DC), +712 = 128.0 (rva 0x2198), +608 = 6.
- **Init** (entry 1, rva 0x10090, 1043 words, ends at rva 0x110DC): base init rva 0x13A10, then per state: free the
  slot (rva 0x11220, `li r4,<id>`), allocate through the allocator word, construct (state-object ctor rva **0x1A6E0**;
  jump states 11-14 use rva **0x1D188**, which calls 0x1A6E0 and fills the jump constants), then set the vtable (§4.3).
  The tail uses r27 = 0x83242188: body+316 = 90.0 (rva 0x220C); entry 10 (`stfs f1,0x2C4`) with f1 = 580.0
  (rva 0x2210), so **ctrl+708 = 580.0**; body+44 = **2.0** (rva 0x21FC; Soma 1.0, role not traced); **ctrl+528 |= 4**
  (`ori` at rva **0x110C8**; Soma `|= 0x83`, Simon `|= 1`). Unlike Soma, init does **not** write ctrl+332..348: the
  martial-query fields stay 0 (§6.4).
- **Teardown** (entry 5, rva 0x110E8): base teardown rva 0x13F00, then frees ids 0-53 (`cmpwi r31,0x36`).
- **Delete** (entry 0) rva 0x10070.

### 2.2 Shanoa's vtable (rva 0x2D50) against the base (rva 0x3480)

The pure-virtual stub is rva 0x20968. Shared stubs: **0x1C8F0 = `li r3,1; blr`** (34 data refs: states' acc slot
and more), **0x1CC48 = `li r3,0; blr`** (40 refs), 0x1AB08 = the common state reset, 0x22558 = `blr`. All [code].

| # | +off | Shanoa (rva) | Soma (rva) | Role |
|---|---|---|---|---|
| 0 | 0x000 | 0x10070 | 0x100D8 | delete |
| 1 | 0x004 | 0x10090 | 0x100F8 | init (§2.1) |
| 3 | 0x00C | 0x110E0 `b` 0x13D80 | 0x111B8 → 0x141F8 | update: the base update |
| 5 | 0x014 | 0x110E8 | 0x111C0 | teardown |
| 143, 144 | 0x23C, 0x240 | **0x11138 `li r3,6`** (private) | 0x1CC10 (shared) | character id (§2.3) |
| 145 | 0x244 | 0x11140 `li r3,4` (private, 1 ref) | 0x1B468 (0) | 4 (role not traced; exe user `82254F80`) |
| 146 | 0x248 | 0x1C8F0 (1) | 0x1B468 (0) | 1 (role not traced) |
| 147 | 0x24C | **0x1CC48 (0)** | 0x1B468 (0) | package drive for the body/voice paths (§2.5) |
| 149 | 0x254 | 0x11498 | base (0) | **state == 33** (entry 240 == 0x21). Exe users `822555B8`, `822EA730`, `822EC240`, `82331BE8`, `82334A50` [inferred: "is absorbing"] |
| 151 | 0x25C | 0x11190 | 0x11290 | *r4 = 1.0 (rva 0x2D04) |
| 152 | 0x260 | 0x11148 | 0x11248 | **sprite path**: *r4 (byte) = entry 147, returns rva **0x20E4** |
| 153 | 0x264 | 0x111A8 | 0x112A0 | **motion table copy**, 268 × 8 from rva **0x2230** to r4 |
| 154 | 0x268 | 0x111F8 | 0x112F0 | r4 0 → **49**, 1 → **265**, else 0 (Soma 379/360; role not traced) |
| 164 | 0x290 | 0x11298 | 0x11390 | four floats out when ctrl+308 == 1 (TryMagnes reads them: the magnet anchor offsets [inferred]) |
| 262 | 0x418 | 0x11338 `li r3,2` | base (0) | Shanoa only. Exe `8244D340` (the weapon-buttons gate in `824470B8`) calls `82450860(1)` when it is 2: the arms re-trigger while a hand's weapon object lives [inferred] |
| 263 | 0x41C | 0x11310 | 0x11428 | 0 for weapon index 0x79 (Bare Knuckles), 0x85 (Lapiste), 0x86 (Pneuma), else 1. Exe `82450FA8`, `8246F328`, `82492FE0` |
| 266 | 0x428 | 0x11410 | base (0) | r4 & 4 → state == 37; r4 & 8 → state == 38 ("in Magnes"). Exe `82467A48` (4), `82467D30` (8) and others |
| 274 | 0x448 | 0x11340 | 0x11468 | **bank path**: r4 ≠ 0 → rva 0x20CC `\data\sound\VXJ_SHANOA`, else rva 0x20B4 `\data\sound\VX_SHANOA` |
| 275 | 0x44C | 0x11360 `li r3,18` | 0x11488 (12) | 18 (role not traced) |
| 276 | 0x450 | 0x11368 | 0x11490 | **voice cue by index** 0-113 from rva **0x2A90** |
| 279 | 0x45C | 0x11398 | 0x114C0 | (r4 == 6, r5 = glyph index 0-3) → voice 32-35 (`WAZA13-16`); (r4 == 1, r5 = 0x85 / 0x86) → 30 / 31 (`WAZA11/12`); else 0. Called by Shanoa's own states 23-25 (§6.2) |
| 284 | 0x470 | 0x111E0 | 0x112D8 | stock motion entry r4: rva 0x2230 + 8·r4 |

Not overridden (base answers): 95, 234, 280 and 287 (all 0x1CC48 = 0). Soma overrides those four.

**Base entries the host uses** (Shanoa rva ← Soma rva) [code]: 2 0x13C00 ← 0x14078; 6 0x14020 ← 0x14498; 10 0x14008
(ctrl+708 = f1); 15 0x14130; 36 0x144A0 (MP); 39 0x14710; 42 0x14760 (body+0x138 byte); **86 setState 0x16400** ←
0x16860; 88 0x14B28 (ctrl+596); 98 0x14B48; **112 attack request 0x14C50** ← 0x150B8; 113 0x14DA8; 133 0x14E78;
135 0x15FD8; **137 0x14EA0** (ctrl+532/536/540 = r4/f1/f2: the nearest magnet); **138 0x14EB0** (ctrl+544/548/552:
the magnet held); 139 0x14EC0; 163 0x15B20; 218/219 0x15B28/0x15B30; 240 0x15D00; 241 0x15D08 (ctrl+580);
250 0x15F70; 260 0x16068; 264/265 0x163D8/0x163E0; **268 martial query 0x163A8** (sig equal to Soma's); 271 0x163F8
(input object); 285 0x15C08 (byte table rva 0x2C58).

### 2.3 The id function **[code], tested offline**

- Entries 143/144 (vtable words rva **0x2F8C / 0x2F90**) → 0x83251138 = `38600006 4E800020`. `image_refs` finds only
  those two words; it isn't in `.pdata` and has no `bl`/`b` callers. Simon's `id_function` patch kind applies as is:
  `{kind: id_function, rva: 0x11138, entries: [143, 144], stock: 386000064e800020}`.
- Run here (read-only, in memory): `xexclone.official_clone(dllShanoa.dll, base 0x85700000)` →
  `playermodule.find_id_vtable` = **0x2D50** → `id_function` = (0x85711138, 6) → `shared_id_refs` = **[]** →
  `patch_id(…, 13)` gives 13. The rebase moved 580 `lis` and 1676 words. Owed: a seat clone boots (S8).

### 2.4 ctrl fields

Every ctrl offset in Soma's §2.4 / Simon's §2.3 is the same (shared base code). Additions for Shanoa [code]:

| ctrl+ | What |
|---|---|
| 312 (0x138) | the attack request's parameter: **global weapon index** for kinds 0-1 (compared with 15/121/133/134 in 23-25), **glyph index** for kinds 2-5 |
| 528 (0x210) | capability bits: **0x4 = Magnes** (exe `8244FEE8` looks for the nearest magnet only then). Bit 0x1 (commands/martial arts, exe `82446AD8` → `82449A40`, entries 267/268) is **not** set; 0x80 (guardian) not set |
| 532 / 536 / 540 | nearest magnet: id, x, y (entry 137). The exe resets them every frame to (−1, f31, f31) with f31 from exe 0x821030C8 (value not read: check S2), then sets the nearest when bit 0x4 is set |
| 544 / 548 / 552 | the magnet Shanoa holds (entry 138, written by TryMagnes) |
| 596 (byte) | "subweapon allowed" = 1 (base ctor). `82450C88` needs it for glyph casts |
| 608 (0x260) | attack kind (0/1 arms, 2-5 glyph slots, 6 = skipped by 23-25's enters) |
| 420 (0x1A4) | the 44-byte cast-record vector (written by rva 0x1ABE8, popped by exe `8244CE88`) |

### 2.5 Entry 147 and the package drive (design §12j)

Stock 147 = 0x1CC48 (`li r3,0`). The exe's body path builders (`824481B0`, `82448330`) and voice bank path
(`824537B8`) then open the paths without the package drive, so a host's body would be opened from `D:` (Soma's
seat-14 failure). The template needs Soma's **`vtable_word`** patch: `{entry: 147, stock_rva: 0x1CC48, stock_code:
386000004e800020, new_rva: 0x1C8F0, new_code: 386000014e800020}`. The vtable word is at rva **0x2F9C**. 0x1C8F0 is
the shared `li r3,1; blr` (34 users), and it stays unchanged. [code]

## 3. R2: def or module

### 3.1 Strings and room **[data], [code]**

| Item | Where | Stock | Room | Per-seat value |
|---|---|---|---|---|
| Module | `data/player_dll/dllShanoa.dll` (package 0; + TU2 `.dllp`, which the clone ignores) | | | `dllTest{seat}.dll` (H3) |
| Stage body sprite | rva **0x20E4** (entry 152) | `data/opd/player/syanoa/p_rplay.opd` (34) | **44** (to rva 0x2110, the first referenced data: no immediate or base-relative load touches 0x2106-0x210F) | `data/opd/player/chost{seat}/p_ch{seat}.opd` (34) fits (Simon's form; no 31-character limit as for Soma) |
| Voice bank en | rva **0x20B4** | `\data\sound\VX_SHANOA` (21) | **24** | `\data\sound\VX_CH{seat}` (19) |
| Voice bank ja | rva **0x20CC** | `\data\sound\VXJ_SHANOA` (22) | **24** | `\data\sound\VXJ_CH{seat}` (20) |
| Voice cues | table rva 0x2A90 (114 words); 67 named: 1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-27 WAZA01-10, 28 START_WAZA, 29 ANSWER_WAZA, 30-35 WAZA11-16, 70-71 ETC, 80-81 WARP, 82-92 partner names (no 87: herself), 93-97 REVIV/TEMP/SELECT, 98-106 CHAT, 108-113 TITLE/SUBTITLE | `VX_SHA_<x>` | each string's own slot | **`VX_SHA_` (7) → `VX_C{seat}_` (7)**, the same length: Soma's `string_prefix` kind. Strings at rva 0x1CB8-0x20A8 (the list is in §12) |
| Pointers to these strings | words at rva 0x2200 / 0x2204 / 0x2208 = 0x832420E4, 0x832420CC, 0x832420B4 (reader not traced) | | renaming in place keeps them | |
| Motion table | rva 0x2230, 268 × 8 (the same count) | | | |
| Def model folder | def +0x7C (16 bytes) | `syanoa/p_rplay` | 16 | `chost{seat}/p_ch{seat}` (14) |

### 3.2 Body art **[data]**

`data/opd/player/syanoa/`: `p_rplay.opd` (sha256 `8e9f0347a749e36c5fcd21455b228fc84d662bbbb1c5d4b3c08857a32dfc9c75`),
palette `c_rplay.col` (`5c9b8cd0…`) and 34 pages `f_rplay00.csr`-`f_rplay21.csr` (36 files). The .opd names
`c_rplay.col` and the pages without a folder. Shanoa's names don't collide with Simon's (`simon`), Soma's (`p_soma`)
or Nathan's pages. A host's own art must not reuse these names with other bytes (design §12j: pages are cached by
name).

### 3.3 The def record **[data]** (meanings follow H2's Simon map [inferred])

`player_default.def`: u32 count 6, then records of different sizes. Each record is 0x8C bytes plus 4 × count
collection ids, and the count is at record +0x89. Soma 0x004-0x157 (340), Alucard 0x158-0x1F7, Jonathan 0x1F8-0x2B3,
**Shanoa 0x2B4-0x34F (156 bytes, id 6)**, Charlotte 0x350-0x433, AxeArmor 0x434-0x4BF.

Offsets below are **in the clone's layout**: u32 count 1, then the record, so clone offset = record offset + 4 =
source file offset − 0x2B0. That matches the Simon/Soma field names and offsets.

| Clone +off | Source file | Value | Field (template name) |
|---|---|---|---|
| 0x00 | (new) | 1 | record_count (stock 6 in the source) |
| 0x04 | 0x2B4 | 6 | id → seat |
| 0x08 / 0x0C / 0x10 | 0x2B8.. | 0x00060004 / 0x00070004 / 0x00080004 | name / title / bio text (package 0, index 4) |
| 0x14, 0x18, 0x1C | | 1, 0x11, 0x0151 0x0001 | not traced (Soma 1, 0x19, 0x01A8 0x0001) |
| 0x20 / 0x22 | | 300 / 100 | hp / mp |
| 0x26-0x2A | | 05 06 05 06 03 | stat_0..stat_4 |
| 0x2C | | 0x4FFF (u16) | permission_bits (Soma 0x7FFF, Simon 0x4FFC) |
| 0x30 / 0x34 | | **0x42 / 0x42** | weapon / equip_1: Confodere (weapon 15) in both hands |
| 0x3C | | 0x2EB | not traced (Soma 0x2F1) |
| 0x50 | | **0x80D** | item_0 = Ignis (glyph 0): equip slot 8 [inferred, Simon's +0x50..+0x5C = slots 8-11] |
| 0x60 | | **0x811** | equip_60 = Magnes (glyph 4): equip slot 12 [inferred, Nathan's card place] |
| 0x6C | | `Shanoa` | module_name → `Test{seat}` |
| 0x7C | | `syanoa/p_rplay` | model_folder → `chost{seat}/p_ch{seat}` |
| 0x8C / 0x8D | | mode **2** / count **4** | collection_mode / collection_count (Jonathan mode 2, Soma 0) |
| 0x90-0x9C | 0x340-0x34F | 0x80D, 0x80E, 0x80F, 0x810 | collection_0..3 (Ignis, Grando, Fulgur, Nitesco) |

**Template change needed (decided here, as a proposal):** a def key `"record": {"start": "0x2B4", "size": 156}`.
The clone writes u32 1 followed by source[start:start+size], and stock checks read the source at
`start − 4 + offset`. Today's `cut` stays for record 0 (Soma). `recipes._host_def` and `template.validate` /
`check_def` must take it. The clone file is 160 bytes.

## 4. R3: states

### 4.1 Dispatch

The same as Simon §4.1, using the base update rva 0x13D80. 54 slots. setState (entry 86, rva 0x16400:
`r4 ≤ 0 || r4 ≥ 54 → return`, else ctrl+580 = r4, ctrl+588 = r5). A normal change doesn't call exit. [code]

### 4.2 The state object

Constructor rva 0x1A6E0 (26 words, sig `0xE42BA7A95C10A186`). Layout +0 vtable, +4 ctrl, +8 body, +12 input, +16
float. Normal vtables are 5 words: enter, update, exit, acc, reset (0x1AB08). The attack states 23-25 have 6 words:
reset **0x19F08** (ctrl+608 = 6, +612 = 3, +604 = 6) and vt[5] **0x19E88**, the start-motion function (ctrl+584 = r4,
ctrl+7 = ctrl+8 = 1, timers reset, obj+0x1C = r5; 31 words, sig `0x908C24228FB37681`). That is the equivalent of
Simon's `startmotion` 0x1BEF8, so `held` rules have a call target (gen_charhost `EXTRA`). acc: 0x1C8F0 = 1,
0x1CC48 = 0. **Every state update is a thin wrapper:** it calls the state's real update, then (local player only,
ctrl+556 == 1) `TryMagnes` rva 0x114D0, and on true setState(37) (29 call sites). [code]

### 4.3 The states **[code]** (names [inferred])

`m` = motion constants the enter writes to ctrl+584. Sz = object bytes. `*` = shared function.

| Id | vtable | Enter / update / exit | acc | Sz | m | Reached from | Name |
|---|---|---|---|---|---|---|---|
| 1 | 0x33E4 | 0x1F028 / 0x13468* / 0x1F378 | 1 | 20 | 2 (or ctrl+588) | many (34, 36, 29, 17/18, 33 updates, …) | stand |
| 2 | 0x340C | 0x1F808 / 0x13628* / 0x1F9A8* | 1 | 20 | 9 | 0x1FCE0 (4) | walk |
| 3 | 0x3420 | 0x1FA88 / 0x13548 / 0x22558* | 1 | 20 | 12 | | |
| 4 | 0x3434 | 0x1FC38 / 0x135B8 / 0x1FDF8* | 1 | 20 | 13 | 0x1F898, 0x1FB18 | |
| 5 | 0x33F8 | 0x1F438 / 0x134D8 / 0x1F630 | 1 | 20 | 17 | 0x1ADB8 | turn |
| 6 | 0x3268 | 0x11FC0 / 0x11FD8 / 0x1C8A0 | 1 | 32 | — | `TryBackdash` 0x1AF78 | backdash |
| 7 | 0x33A8 | 0x1EA10 / 0x13388 / 0x1EBE8 | 1 | 20 | 20 | 0x1AD38 | crouch |
| 8 | 0x33BC | 0x1EC18 / 0x133F8 / 0x1EE98 | 1 | 20 | 21 (or arg) | 0x1A548, 0x1CBA8 | |
| 9 | 0x33D0 | 0x1EF58 / 0x13468* / 0x1FDF8* | 1 | 20 | 22 | 7, 8 updates | stand up |
| 10 | 0x327C | 0x12058 / 0x12070 / 0x1CBA8 | 0 | 32 | — | 19, 20 updates | |
| 11 | 0x32B8 | 0x1D490 / 0x121D0 / 0x1D740* | 1 | 52 | 28 | `TryJump` 0x1ACD0 | jump |
| 12 | 0x32E0 | 0x1D8E0 / 0x122B0 / 0x1D740* | 1 | 52 | 32 | `TryDoubleJump` 0x1AF18 | double jump |
| 13 | 0x32CC | 0x1D768 / 0x12240 / 0x1D740* | 1 | 52 | | 0x1D2F0, 0x1D9C0 | |
| 14 | 0x32F4 | 0x1DAE8 / 0x12320 / 0x1D740* | 1 | 52 | | 0x1D5E8 | |
| 15 | 0x3290 | 0x1CEB8 / 0x120F0 / 0x1D078* | 1 | 28 | | no-floor 0x1A898, 0x1B4C8, 37/38 updates, … | fall |
| 16 | 0x32A4 | 0x1D0A8 / 0x12160 / 0x1D078* | 1 | 32 | | 0x1D3C0 | |
| 17, 18 | 0x331C, 0x3330 | 0x1E168, 0x1E230 / 0x12410* / 0x1FDF8* | 1 | 20 | 35, 37 | landing helpers | landing |
| 19, 20 | 0x3344, 0x3358 | 0x1E398, 0x1E680 / 0x12480, 0x124F0 / 0x1E5C8* | 1, 0 | 20 | 38, 39 | 0x1DE28 (22) | |
| 21 | 0x3448 | 0x1F9D8 / 0x13628* / 0x1F9A8* | 1 | 20 | 11 | 0x1AFF8 (after an air swing) | |
| 22 | 0x3308 | 0x1DC18 / 0x12390 / 0x22558* | 0 | 20 | 45/46 | `TryJumpKick` 0x1AE60 | jump kick |
| 23 | 0x31D0 | 0x11668 / 0x11838 / 0x118A8 | 1 | 44 | arms and glyphs, §6.2 | stand, walk, 5, 6, 17-20 | attack (ground) |
| 24 | 0x31E8 | 0x118B0 / 0x11AF0 / 0x11B60 | 1 | 44 | | 7, 8, 19, 20 | attack (crouch) |
| 25 | 0x3200 | 0x11B68 / 0x11D38 / 0x11DB8 | 1 | 44 | | air | attack (air) |
| 26-28 | 0x3218-0x3240 | 0x1BEE8, 0x1C0B8, 0x1C228 / 0x11DC0, 0x11E40, 0x11EC0 / 0x22558* | 0 | 20 | 50/54, 55, 56 | `TryHurt` | hurt |
| **29** | 0x3254 | 0x1C3A8 / 0x11F40 / 0x22558* | 0 | 20 | **253** | `TryHurt` kind 13 | hurt (Soma has none) |
| 30 | 0x3960 | 0x18430 / 0x185A8 / 0x22558* | 0 | 40 | 65 | `TryHurt` | hurt (launch) |
| 31 | 0x3974 | 0x18948 / 0x18C00 / 0x18CA0 | 0 | 24 | 70 | `TryHurt`, 30, 32 | death |
| 32 | 0x3988 | 0x18CE8 / 0x18DF0 / 0x22558* | 0 | 24 | 252 | exe `82449328` | revive/petrify |
| 33 | 0x3394 | 0x13250 / 0x13280 / 0x13300 | 1 | 32 | 6 (exit 7) | 0x1B2D0 (held Up) | Up pose = glyph absorb ("hold Up" in the glyph help text; entry 149 answers it) |
| 34-36 | 0x399C, 0x39B0, 0x39C4 | 0x18FE0, 0x19238, 0x19300 / 0x19120, 0x19260, 0x194C8 / 0x22558*, 0x22558*, 0x19800 | 0 | 24, 20, 56 | 236, —, 237 (238/239) | 0x1B698 → 34 → 35 → 36. 36 queues casts of kind 11 | Dual Crush |
| **37** | 0x336C | 0x12560 / 0x12688 / 0x1D740* | 1 | 28 | 250 | `TryMagnes` from every state update (§4.2) | **Magnes: hold** |
| **38** | 0x3380 | 0x12A70 / 0x12AE0 / 0x12F48 | 1 | 32 | 250, 32 | 37's update (setState 38 at rva 0x1290C, after writing the launch velocity body+0x150..0x15C) | **Magnes: launch** |
| 39-52 | — | **empty** | | | | | |
| 53 | 0x39D8 | 0x19A00 / 0x19AE8 / 0x19C68 | 0 | 24 | 73 | 0x1B448 (entry 42 and pressed 0x20/0x40) | skeleton attack (queues cast kind 3, index 23) [inferred] |

**Shared [code]:** update 0x13468 (1, 9), 0x13628 (2, 21), 0x12410 (17, 18); exit 0x1D740 (11-14, **37**), 0x1D078
(15, 16), 0x1FDF8 (4, 9, 17, 18), 0x1F9A8 (2, 21), 0x1E5C8 (19, 20), 0x22558 `blr` (3, 22, 26-30, 32, 34, 35).
setState sites were found by scanning `.text` (word by word) for vt+0x158 calls with `li r4,N` and direct
`stw …,0x244`. The register sites are 0x1290C (37 → 38), 0x1AFF8 (r4 from its callers, else 21), 0x1A274 /
0x1A59C (1 / 8 with the recovery motion as arg), and the base update/ctor. None reaches 39-52.

### 4.4 Script-state slots (recommendation, decided here)

- **K = 14: ids 39-52.** They are null, nothing in the module enters them, setState accepts them, and the exe's id scan
  (Simon §5.3) never tests 38-52.
- **Not 29** (a live hurt state here), **not 37/38** (Magnes), **not 34-36** (Dual Crush), **not 53**.
- **Donor: state 38** (vtable rva **0x3380**). Its enter 0x12A70 (28 words, sig `0x05E33FABD6CC16F2`), update
  0x12AE0 (281, `0xBCEBB071511A6E25`) and exit 0x12F48 (59, `0x0FF56893FF7AFF8E`) are each referenced only by that
  vtable, with no `bl`/`b` callers. Lengths follow the H2 rule (span to the next known start, trailing zeros
  dropped). 38 is entered only from 37's update, and 37 only from `TryMagnes`. So **`native_off magnes` is required**
  (`clear_bits` ctrl+528 0x4 `after_init`, the slot objects' moment). 37 (exit shared with the jumps) is a worse
  donor.
- Slot objects: 14 engine-made objects ≥ 32 bytes (Soma used 40; 40 recommended) with vtable 0x3380 (acc 1, reset
  0x1AB08), allocated through rva 0x313F8 and freed by teardown through 0x313FC. Words {4: ctrl, 8: body, 12: input
  (entry 271), 16: zero}, as Soma.
- **Caution, acc = 1:** 38's acc slot is the shared `li r3,1` (Simon's 37 and Soma's 39 had acc 0). Slot states
  would accept native attack requests (X/Y, glyph) while running. If the engine wants "refuse" as on the other
  templates, it can point the copied vtable's acc word at 0x1CC48 (per-seat vtable copy, H5-1). Otherwise
  `native_off` of the buttons covers it. Decided here: point acc at 0x1CC48 (proposal for the proxy writer).
- If a template wants Magnes kept natively, no clean donor is left (34-36 would cost Dual Crush): then the
  `magnes` off is required, as Soma's guardian.

### 4.5 Motion ids and the free ids **[code]**

All 59 `stw …,0x248` sites were traced:
- **Constants:** 2, 6, 7, 9, 11-13, 17, 20-22, 24, 28, 32, 34, 35, 37-39, 42, 45, 46, 50, 54-56, 65, 70, 73-75, 81,
  236-239, 250, 252, 253.
- **The swing** (vt[5] 0x19E88 from 23-25's enters, §6.2): ground 73, 79, 85, 91, 109 (rec 113), 115 (rec 119);
  crouch +1 (74, 80, 86, 92, 110/114, 116/120); air +2 (75, 81, 87, 93, 111, 117). Recovery motions reach stand (1) /
  crouch (8) as setState args (rva 0x1A274, 0x1A59C).
- **Entry 285** (byte table rva 0x2C58): 75-196 → group base 73 + 6k (up to 193), used at rva 0x1B224 only when the
  stock entry has art (as Soma's 0x1BB84).
- Stock word 0 = 0xFF (no art): 164 ids. Note 239 (Dual Crush) is written but has no art in Shanoa's table.
- **Free (proposal, Soma's rule: no art, never written, above entry 285's reach of 196):** **197-221, 223-235,
  240-247, 249, 255, 257, 267** = **50 ids** (template max 64). Lower no-art ids (1, 3-5, 8, …, 194) are left out
  because they are within weapon-group or 285 reach or below the exe override limit 0x49. Residual: PAMA's
  setState(1, arg) from stage data (as Simon/Soma).

## 5. R8 and the exe paths

- `824470B8` (per-player update) [code, Soma §5]: local only. Then `8244D340` (both hands' weapon objects; with
  entry 262 == 2 it may call `82450860(1)`), `82450860` (weapon buttons), and if no request, `82450C88` (glyphs).
- `82446AD8` (per frame) [code]: bit 0x1 → `82449A40` (commands via entries 267/268): **never for Shanoa**. Then
  `8244FEE8`: entry 137(−1, f31, f31), and when ctrl+528 & 4 and local, the nearest magnet (`823C3440` on the stage's
  magnet list, at the entity's x/y) → entry 137(id, x, y). Then `8244FFF8` (guardian path, bit 0x80: never for
  Shanoa) and `82450658` (bit 0x100).
- Cast pipeline: module rva **0x1ABE8** (owner only) pushes a 44-byte record {r4 index, r5 cast kind, 0, r6, r7,
  ctrl+572, …, ctrl+608} onto the vector at ctrl+420. The exe pops it each frame (`8244CE88` → `8244CA98` spawn
  event → the skill factory `82487EF8`) (ATTACK_SPEED_RE, GLYPHS_PORT §2.4) [code for the module side, doc for the
  exe side].
- PAMA / exe setState: as Simon (`824626F0`, `82449328` → 32, `82453680` → 8, `82463EF8`).

## 6. R4: glyphs, arms, Magnes, and how to turn them off

### 6.1 What Shanoa's items are **[data]**

- **Arm glyphs are weapons** (weaponset, bit 0x20): row 15 **Confodere** (her start: def +0x30/+0x34 = item 0x42),
  121 Bare Knuckles (mask 0x23), 133 Lapiste, 134 Pneuma; DLC 4 rows 137/138 Dextro/Sinestro Custos. Only Confodere
  has a sprite id (0x0B at Shanoa's slot, +0x54 + 4·5). The others draw no weapon object: Lapiste/Pneuma are shots
  (cast kind 1, §6.2), the Custos have their own shot modules (`dllshotglyph{dextro,sinestro}custos`) and Bare
  Knuckles is fists.
- **Back glyphs are glyphset rows** (GLYP, 62-byte rows, mask at +0x2E = 0x20): base 0 Ignis, 1 Grando, 2 Fulgur,
  3 Nitesco, 4 **Magnes**; DLC 2 Globus (5), DLC 3 Acerbatus (6), DLC 7 Luminatio (7). Items 0x80D + index.

### 6.2 Casts and swings: states 23-25 **[code]**

The exe's attack request (entry 112) fills ctrl+608 (kind) and ctrl+312 (index). Each enter (23 0x11668, 24 0x118B0,
25 0x11B68) first runs the shared attack enter (23: 0x19F38, 24: 0x1A298, 25: 0x1A5C0), then:

| Kind | Index (ctrl+312) | Motion (ground / crouch / air; recovery) | Extra |
|---|---|---|---|
| 0 (X) | 15 or 121 | 109 / 110 / 111; rec 113 / 114 / — | |
| 0 | 134 (Pneuma) | 85 / 86 / 87 | |
| 0 | any other | 73 / 74 / 75 | |
| 1 (Y) | 15 or 121 | 115 / 116 / 117; rec 119 / 120 / — | (23) obj +0x28 = 2.0, +0x24 = −11.0 (rva 0x21FC / 0x21F8) |
| 1 | 134 | 91 / 92 / 93 | |
| 1 | any other | 79 / 80 / 81 | |
| 0-1 | 133 or 134 | (as above) | `0x1ABE8(index, cast kind 1, r6 = hand flag, 0)` + voice entry 279(1, index) |
| 0-1 | 121 | | `0x1B938(0x1D)` only (role not traced) |
| **2-5 (glyph slots 8-11)** | glyph index | **73 / (as 23) / 75** | **`0x1ABE8(index, cast kind 6, 0, 0)` at the enter**, + voice entry 279(6, index) → 0x1B888. 24 doesn't cast itself: it writes ctrl+572 = 23 directly (rva 0x11938, not through setState) and runs state 23's enter, so a crouching cast is a standing one |
| 6 | | none (the enter returns) | |

Compares are `cmplwi r11,0xF` at rva **0x11700, 0x11750, 0x119B4, 0x11A04, 0x11BFC, 0x11C48** (stock word
0x2B0B000F). The 0x79/0x84/0x86 compares sit next to them. **A host's own weapon row** (index ≥ 145) falls to the
generic 73/79 pair, which has art: it is the cast pose, not the rapier thrust. Options:
(a) a new `imm16` patch kind writing the package row's index into those six immediates per start (≤ 499 fits),
recommended; (b) equip base row 15 via the bits + sprite overlay and serve `data/opd/weapon/wp/p_wp0b.opd` (§10.2)
as a new base-data file. The latter needs a Mod Loader file kind that host packages don't have.

**Glyph timing** [code]: the cast is queued at the enter, the frame the request is accepted. The exe has already
paid MP. No later frame is involved (unlike Soma's soul throw).

### 6.3 Exe glyph input **[code]** (`82450C88`)

Gates: entries 39 and 42 false, entry 88 (ctrl+596) true. **Pressed 0x80** (word +4; or entity+2368/2372 when
entity+2364 is set). The **held** direction (word +0, low 4 bits) picks a slot: none → slot 8 (kind 2), 0x4 → 9 (3),
0x1|0x2 → 10 (4), 0x8 → 11 (5). An empty chosen slot falls back to slot 8 when exactly one slot is filled. Then
item → type/index (`823C8BE8`), MP cost (`823CA298`) ≥ MP (entry 36), entry 112(kind, index, type, …, 13); on
accept, entity+2736 = kind, +2728 = 1, MP −= cost (entry 37). This is the same function as Soma's bullet souls: the
help text's "hold Hunter Skills, press a direction" is the other way round in code.

### 6.4 Magnes **[code]**

`TryMagnes` rva 0x114D0 (102 words, 29 callers): entries 42, 39, 241 must be 0. Then **held 0x100** (input word
+0 bit 8; the Personal Skill button) → base 0x164D8(14, 0/1). Then entry 164's anchor floats, and the magnet
ctrl+536/540 must be ≥ 0.0 and within distance² ≤ **4096.0** (rva 0x2D14: 64 px) → entry 138(ctrl+532) → true.
Otherwise ctrl+544 = −1. Nothing checks that Magnes (item 0x811) is equipped, neither here nor in `8244FEE8`
[code]. Whether the magnet stage objects check equipment wasn't traced.

### 6.5 `native_off` groups (recommendation)

| Group | How | Notes |
|---|---|---|
| **`magnes`** (required) | `clear_bits` ctrl+528 0x4 `after_init` | The exe stops finding magnets. **Owed S2:** with the bit cleared, ctrl+536/540 hold the exe's reset value f31 (exe 0x821030C8, unread). If f31 ≥ 0.0, a player within 64 px of stage point (f31, f31) holding 0x100 could still enter 37 → 38 → the script slots. In that case add a `suppress_held` 0x100 group (a new native_off kind) or a `redirect_state` 37 → 15 hook |
| `glyphs` | `suppress_pressed` 0x80, buttons `subweapon` | No glyph cast (kinds 2-5). As Soma's `bullet` |
| `weapon_x` / `weapon_y` | `suppress_pressed` 0x20 / 0x40, `also_stops` [53] | As Soma |
| `action_53` | `redirect_state` 53 → 1, hook `state_53` (sigs: enter 0x19A00 58 words `0xD0B2A32313DDFF8B`, update 0x19AE8 95 `0xE4E72FCFA8BD4ADC`, exit 0x19C68 19 `0xE30B573FA072AD28`) | As Simon/Soma |
| (commands) | — | ctrl+528 bit 0x1 is off, so the exe never asks the martial query (entry 268, sig = Soma's). A `martial_query` hook would be inert unless the engine also *sets* bit 0x1 after init (a `set_bits` kind) |

## 7. R5: movement **[code]**

| Field | Shanoa | Stock | Reader |
|---|---|---|---|
| walk base | body+316 | 90.0 (rva 0x220C) | 0x1A988, 0x1C518, 0x1C650, 0x1C8F8, 0x1CF10; Magnes 0x12688/0x12AE0/0x13118 |
| jump vy | jump object (ctrl+0x88, state 11) +28 | −290.0 (rva 0x2144, ctor 0x1D188) | jump enter 0x1D490 |
| other jump consts | +20 0.45, +24 0.05, +32 −8.0, +36 −203.0, +40 −50.0, +44 630.0, +48 byte 1 (object 52 bytes; Soma 56) | | |
| gravity | ctrl+708 | **580.0** (init → entry 10; ctor 313.6 first) | jump enter |
| air jump | ctrl+598 | one | `TryDoubleJump` 0x1AF18 |
| in_water | ctrl+724 | | read-only |

`move.*` scales apply with these rvas. `jump_g` default 580.0, now [code] (Simon's was [game]).

## 8. R6: boxes

The same exe path (`8244A450`). Body boxes come from `p_rplay.opd`. Confodere's hit clips come from its weapon art
(`rap0b`, §10.2). Glyph and Lapiste/Pneuma/Custos hits are their shots' own art. [code for the path; inferred for
the clips]

## 9. R7: hurt **[code], [data]**

`TryHurt` rva **0x1A748** (84 words, sig `0x1DFF3B1B849EA26F`, 21 direct callers): equal to Soma's 0x1B088 except for
addresses. Table rva **0x2CD8** `70705858606060606060000068`, jump base rva 0x1A808: 1-2 → 26, 3-4 → 27, 5-10 → 28,
11-12 → 30, **13 → 29 (present)**. The no-floor check is rva **0x1A898** (30 words, `0x733FAF42A8F794C5`, setState 15).
`hurt_react` stays refused (direct callers, table compiled to a `switch` in the TU2 recompile, which has 4
`switch` blocks) [inferred from the same recompiler]. Hurt states for the template: **[26, 27, 28, 29, 30]**.

## 10. Equipment

### 10.1 Tables with Shanoa's bit 0x20 **[data]** (rows = rows with the bit)

| Table | Magic, size, mask off | Rows | sha256 |
|---|---|---|---|
| data/player/glyphset.dat | GLYP 1, 62, 0x2E | 5 / 5 | `5c90522de54eeeaa62e61cf23521cabe84e7a7759d8423cf091dd44f9b1d4a62` |
| dlc:02/…/glyphset_dlc02.dat | | 1 / 1 | `d84f1ea7620bd98061d9fc4ba59dce9bfa30de152090b418218850a3bc550936` |
| dlc:03/…/glyphset_dlc03.dat | | 1 / 1 | `dce574fc7d72fc6dcedad9f94b000f7a0c5f136ac9ba0adab5ee1b6c701e594e` |
| dlc:07/…/glyphset_dlc07.dat | | 1 / 1 | `87b2afc710b7d977493ed16b2fbe682ac1391fbfe22c87441f622d910eb7a1e9` |
| data/player/weaponset.dat | WEPN 3, 150, 0x38 (sprites) | 4 / 135 (15, 121, 133, 134) | `5e16c45739fee354e9c3e11eae4508a58faf8769da0a84ff1814c8b01a0a2c1b` |
| dlc:04/…/weaponset_dlc04.dat | (sprites) | 2 / 4 | `5ca2539174e59afd94f5a171d3ffb7fec0416c38486c051858d003120ab3f91b` |
| data/player/guardset.dat | GURD 1, 78, 0x14 | 181 / 231 | `e00ba6c3ec5caa1380858296be9e2baa33a43014d3d1d1a98611df8d6c6a9050` |
| dlc:02 / 03 / 04 / 07 guardset | | 4, 4, 1, 2 | `ac17aea3…`, `8d2b336d…`, `d5892061…`, `f76b6f71…` (full values in the files) |

None of the soul, subweapon, spell or martial tables have the bit. **Template change:** `template.EQUIP_TABLE_RE` and
the bits overlay allow only guardset/subweaponset/soulset/weaponset. Glyphset (and its DLC tables) must be added, or a
host character can't keep or equip glyphs (`sub_82459E30` drops saved items without the seat's bit, design §12g).
11 bits tables fit under `MAX_EQUIP_BITS` 16.

### 10.2 Starting weapon and its art

Row 15 / index 15 / item **0x42**, mask 0x20, sprites **0xFFFFFF0B**, def_fields `weapon` + `equip_1`, text
[[0, 16], [1, 16]] (`Confodere`, "Rapier glyph."). The art is in the base folder `data/opd/weapon/wp/`:
`p_rap0b.opd` (`57a26de492de8caea6440d6e3451f2cb87c52492065d40d42fbb6154e973b9a1`), `f_rap0b.csr` (`1e7297a2…`),
`c_rap0b.col` (`146a79ac…`).

**The exe picks the name by character id** [code, `8246CA28`]: the formats are `wp/p_rap%.2x.opd` when the id == 6,
the `ar/` forms when id == 2 (by weapon class), else `wp/p_wp%.2x.opd`. At a host seat the game asks for
**`p_wp0b.opd`**, which neither the base game nor any official package has (Alucard's rows 75/99 also use sprite 0x0B
but take the `ar/` form). So the package carries p_wp0b.opd = p_rap0b.opd's bytes. The .opd names `f_rap0b.csr` and
`c_rap0b.col` beside it, so those two keep their names. `_check_art` / `ART_NAME_RE` / `host-weapon-art` need a
`{"p_wp0b.opd": "p_rap0b.opd"}` rename form. [code for the path; the load result is check S5]

Other exe checks on the id: `8230F358` plays voice 70 only for id 6 (cosmetic) [code]. A full scan of exe calls to
entries 143/144 found no other compare with 6, but many uses pass the id along (menus, art, PAMA), and those were not
all followed.

## 11. Owed runtime reads (for the game-test runner; stock Shanoa, memory reads only unless said)

Pointers: ctrl = [entity+0x924], body = [ctrl+0x58], jump object = [ctrl+0x88]. Data and ctrl offsets are the same
in TU2.
- **S1 (layout):** at stage start read ctrl+0 (expect 0x83242D50), ctrl+528 (expect exactly 0x4), ctrl+596 = 1,
  body+316 = 90.0, body+44 = 2.0, [jump]+28 = −290.0, ctrl+708 = 580.0. Slot words ctrl+92+4·id: 0 for 39-52,
  non-zero for 1-38 and 53.
- **S2 (Magnes off, decides §6.5):** away from any magnet read ctrl+532/536/540 (the per-frame reset: expect −1 and
  f31). Then write ctrl+528 &= ~4, stand near a magnet, hold 0x100: expect 536/540 stay at f31 and no state 37.
  Record f31. If f31 ≥ 0.0, walk to stage (f31, f31) and hold 0x100.
- **S3 (glyph):** with Ignis in slot 8, press 0x80 with no direction, then Up/Down. Log ctrl+572, +608, +312: expect
  23-25, 2-5, the glyph index, motion 73-75, and the shot on the same frame.
- **S4 (Magnes on):** at a magnet hold 0x100: ctrl+572 37 then 38 on release, motion 250. Note what entry 266 answers
  if read.
- **S5 (after a Shanoa host, not now):** a seat-13 Shanoa host boots, the lobby shows seat 13, 143/144 answer 13, the
  body loads from the package (147 → 1), Confodere draws from the package's `p_wp0b.opd`, the glyph equip page
  appears for seat 13 and glyphs cast, and `Up` absorbs a glyph (exe `82230300` path not traced).
- **S6:** one stage of hits: confirm kind 13 → state 29 (motion 253) is reachable (it exists here, unlike Soma).

## 12. Facts for the template (summary)

Plain image base **0x83240000**, image 0x80000, `.text` 0x10000-0x2E0E4 (code_size 0x1E0E4). ctrl 840 bytes.
Factory 0x10000, allocator words 0x313F8/0x313FC, base ctor 0x13698, init 0x10090, teardown 0x110E8, ctrl vtable
0x2D50, base vtable 0x3480, base update 0x13D80, setState 0x16400, attack request 0x14C50, state ctor 0x1A6E0,
TryHurt 0x1A748, no-floor 0x1A898, start-motion 0x19E88, cast queue 0x1ABE8, TryMagnes 0x114D0, capability `ori`
0x110C8 (4).

Voice cue rvas (67, all `VX_SHA_` + suffix): 0x20A8, 0x209C, 0x2090, 0x2084, 0x2078, 0x206C, 0x2060, 0x2054,
0x2048, 0x203C, 0x202C, 0x201C, 0x2008, 0x1FF8, 0x1FE8, 0x1FD8, 0x1FC8, 0x1FB8, 0x1FA8, 0x1F98, 0x1F88, 0x1F78,
0x1F68, 0x1F58, 0x1F48, 0x1F34, 0x1F20, 0x1F10, 0x1F00, 0x1EF0, 0x1EE0, 0x1ED0, 0x1EC0, 0x1EB4, 0x1EA8, 0x1E98,
0x1E88, 0x1E7C, 0x1E70, 0x1E64, 0x1E58, 0x1E4C, 0x1E40, 0x1E34, 0x1E28, 0x1E1C, 0x1E10, 0x1DFC, 0x1DEC, 0x1DDC,
0x1DCC, 0x1DBC, 0x1DAC, 0x1D9C, 0x1D8C, 0x1D7C, 0x1D6C, 0x1D5C, 0x1D4C, 0x1D3C, 0x1D2C, 0x1D1C, 0x1D08, 0x1CF4,
0x1CE0, 0x1CCC, 0x1CB8.

Sigs (template.code_sig, H2 lengths): 1 enter 0x1F028 81 `0x8591A16D58D03756`; 1 update 0x13468 28
`0x13A52ECBE63223DC`; 1 exit 0x1F378 47 `0x6ECDAB962E776F0F`; 7 enter 0x1EA10 36 `0xED73BBF0572C0773`; 7 update
0x13388 28 `0xFBA24CEDF4E69C7F`; 7 exit 0x1EBE8 12 `0xA920A64D76E469E0`; 11 enter 0x1D490 85 `0x3D99D98268B8DC85`;
12 enter 0x1D8E0 55 `0x235969CD7E17B4C0`; 15 enter 0x1CEB8 21 `0xC85BC2A24639A6E7`; 17 enter 0x1E168 49
`0xFBE5A3621F856009`; 18 enter 0x1E230 49 `0x11EA94A3F5BA49B1`; 26 enter 0x1BEE8 90 `0x2155B8FF7B951206`; 27 enter
0x1C0B8 66 `0xA8FADE16581C11EE`; 28 enter 0x1C228 49 `0xF2CE251671408A9D`; 29 enter 0x1C3A8 52 `0xA988F6BE60C2FAC4`;
30 enter 0x18430 94 `0x62FF7476FE9A758A`; 31 enter 0x18948 174 `0x3663ECA3920BB5B6`; martial query 0x163A8 11
`0xE3590A04209382A5`; silent 0x1CC48 2 `0x70C5385F517C34D3`; voice 276 0x11368 11 `0xA1316BE15B69BCAD`.

### What the template JSON needs

| JSON key | Shanoa value | New code needed? |
|---|---|---|
| `module` | file `dllShanoa.dll`, package 0, path `data/player_dll/dllShanoa.dll`, sha256 `6029a374…75d7`, image_sha256 `c1e3d17b…47e5`, image_base 0x83240000, image_size 0x80000, code_rva 0x10000, code_size 0x1E0E4, character_id 6, vtable_rva 0x2D50, 288 entries | no |
| `def` | path `data/player/player_default.def`, sha `ca8970c0…2fb2a`, size 1216, **record start 0x2B4, size 156** (clone 160 bytes), fields per §3.3 | **yes: record-start form** (template.py + recipes._host_def) |
| `objects` | entity, ctrl @0x924, body @ctrl+0x58, jump_state @ctrl+0x88 | no |
| `fields` / `move` | as Soma (§2.4, §7); jump_g 580.0 [code] | no |
| `states` | count 54, idle 1, fall 15, death 31, hurt [26-30], landing [17, 18], native_attack [23-25], **slots 39-52 (14)**, slot_object vtable **0x3380**, size 40, alloc 0x313F8 / free 0x313FC | no (acc 1 → engine may re-point, §4.4) |
| `patches` | `id_function` rva 0x11138 stock `386000064e800020`; `vtable_word` 147 0x1CC48 → 0x1C8F0; `string` body 0x20E4 room 44 → `data/opd/player/chost{seat}/p_ch{seat}.opd` (placeholder `chost/p_body.opd`); banks 0x20B4 / 0x20CC room 24 → `VX_CH{seat}` / `VXJ_CH{seat}`; `string_prefix` `VX_SHA_` → `VX_C{seat}_`, table 0x2A90 × 114, 67 rvas (§12) | **proposed: `imm16`** for the six weapon-index compares (§6.2) |
| `hooks` | `script_states` state_replace 38 serves 39-52 (sigs §4.4); `state_53`; `voice_cue` slot 276 stock 0x11368, silent 0x1CC48; `motions` table 0x2230 × 268, copy entry 153, player_copy 0x74, free = 50 ids (§4.5); `hurt_reactions` 0x2CD8 × 13 read-only; state hooks enter_1/11/12/15/17/18/26-31; `martial_query` only with a bit-0x1 `set_bits` | `set_bits` only if commands are wanted |
| `native_off` | `magnes` clear_bits ctrl+528 0x4 after_init **required**; `glyphs` pressed 0x80; `weapon_x` 0x20 / `weapon_y` 0x40 (also_stops 53); `action_53` redirect 53 → 1 | maybe `suppress_held` (after S2) |
| `events` | hurt_react refused (TryHurt 0x1A748, 21 callers); land via 17/18 | no |
| `equipment.weapon` | weaponset row 15, index 15, item 0x42, mask 0x20, sprites 0xFFFFFF0B, def_fields [weapon, equip_1], text [[0,16],[1,16]], art `data/opd/weapon/wp/` p/f/c_rap0b **published as p_wp0b.opd + f_rap0b.csr + c_rap0b.col** | **yes: art rename** (ART_NAME_RE, host-weapon-art) |
| `equipment.bits` | test 0x20: glyphset base + DLC 02/03/07 (offset 0x2E), weaponset base + DLC 04 (sprites), guardset base + DLC 02/03/04/07 | **yes: glyphset in EQUIP_TABLE_RE** |
| gen_charhost `EXTRA` | ctor 0x1A6E0 26, tryhurt 0x1A748 84, nofloor 0x1A898 30, startmotion 0x19E88 31 | proxy writer's |
| `checks` | S1-S6 (§11) | no |

**Unknown, stated plainly:** f31 (the magnet reset value, S2); whether magnets or glyph absorption (exe `82230300`)
care about the character id or equipment; whether the lobby's glyph equip page appears for an id-12-15 character;
the roles of entries 145, 146, 154, 275 and def +0x14..+0x1C / +0x3C; whether the Custos weapons need anything from
the module (they reach 23-25 as "any other" index).
