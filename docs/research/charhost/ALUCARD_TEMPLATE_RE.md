# Alucard template RE (character host, host:alucard: R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllAlucard` (the base game's Alucard, v0.6.0, Wrexxial). No game run. The
template is `tools/charhost/templates/alucard.json` (`host:alucard`), checked by `tools/charhost/test_alucard.py`. The
test character is `make_test_character.py --template alucard` (`charhost-alucard13`, 70 zip entries: §8.3).
The HoD proxy needs its `alucard` line in `gen_charhost.py` (§11, the proxy owner's file) before a game
can run the host. Owed game checks: §10. Method, terms and tags as in `SOMA_TEMPLATE_RE.md` and
`JULIUS_TEMPLATE_RE.md`. This file repeats them only where Alucard differs.

**Read first (what differs from Soma and Julius):**
1. **Alucard is Soma's shape**: a base-game character. Entry 147 answers 0, so the `package_files` vtable_word patch
   points it at the shared `li r3,1` (rva 0x11228). His id function is **private**: `li r3,2` at rva 0x11220, used by
   entries 143/144 only. It is an `id_function` patch, as Julius's.
2. **The def is record 1 of `data/player/player_default.def`** (at 0x158, 0xA0 bytes, five dark magic collection ids).
   That is Shanoa's form: `"record": "0x158", "cut": "0xA4"`. Template offsets are record offset + 4.
3. **Slots 40-52 (13)** on a copy of **state 10's vtable**, as Julius's. State 10's functions are referenced only by its
   vtable and .pdata, its accept word is the shared `li r3,0`, and its object is 36 bytes. Init makes objects for 1-28,
   30-39 and 53; **29 and 40-52 are null**.
4. **No bat or wolf state exists in the module.** His only transformation is the **mist** (states 37/38, RB = pressed
   0x100, costs MP). The wolf and bat art in the game files are not used by the body or the module (§6).
5. **His weapon art is a separate path** (exe `8246CA28`, Shanoa RE §10.2). For id 2 the exe asks `ar/P_ARSW%02X.OPD`
   (`ar/P_ARSH%02X.OPD` for a shield). At any other id, including a host seat, it asks `wp/p_wp%02x.opd`. So the host
   package publishes `ar/P_ARSW00.OPD` as `wp/p_wp00.opd`, beside `T_ARSW01.CSR` and `C_ARSW01.COL`, the names the .opd
   holds. Three generic schema changes were needed for this (§8.2). His base weapon rows are **not** opened for a seat.
6. **Spells**: his dark magic goes through the exe's bullet-soul path (pressed 0x80 plus a direction, then states
   23-25), as Soma's souls and Shanoa's glyphs. **Command inputs** go to the one command state, 39.

## 1. Answers in short

| R | Answer |
|---|---|
| R1 objects | ctrl 840 bytes (factory rva 0x10000, base ctor 0x15B88), ctrl vtable rva **0x2DA0** (288 entries), body = ctrl+88, jump object = ctrl+92+4*11 (jump ctor 0x1EFE8) |
| R2 def | `data/player/player_default.def` record 1 (0x158, cut 0xA4): id 2, `Alucard`, `aru/p_aru_00`, weapon 0x62 |
| R3 states | native 1-28, 30-39, 53; slots 40-52 on state 10's vtable 0x32B8; hurt 26-28, 30 (no 29) |
| R4 attacks | weapon swings from X/Y (kind 0/1, states 23-25), dark magic from 0x80 (kinds 2-5), mist from 0x100, the shield guard from held X/Y (ctrl+528 0x100), command moves (39) |
| R5 id | private `li r3,2` at rva 0x11220 (entries 143/144); entry 147 -> shared `li r3,1` 0x11228 (package_files) |
| R6 equipment | weapon row 47 (item 0x62, class 4, mask 0x2, sprite 0x00, art ar/P_ARSW00.OPD); bits 0x2: guard rows + darkmagicset |
| R7 hurt | TryHurt rva 0x1C4D0 (84 words), table rva 0x2D10 (the same 13 bytes as Soma's) |
| R8 names | body rva 0x20C0 (52-byte room), banks 0x2090 / 0x20A8 (24 each), 71 `VX_ALC_` cues (table 0x2AC8, 114 slots) |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

The module is `data/player_dll/dllAlucard.dll` (sha256 `0e4c0ed7…4da07`, 200704 bytes). The plain image has sha256
`0ecd2cd1…7af81`, size 0x90000 and base 0x83000000. `.text` is at 0x10000, size 0x20194, with 420 .pdata functions. The
TU patch `dllAlucard.dllp` is ignored, as for Soma.

- **Factory** rva 0x10000. It allocates 0x348 (840) bytes through the allocator word rva 0x41350 (free word 0x41354).
  It calls the base ctor 0x15B88 (base vtable 0x34E8), then stores the ctrl vtable 0x2DA0.
- **Init** (entry 1) rva 0x100F8. For each state it frees the old slot (bl 0x11308), allocates the object and runs the
  state ctor 0x1C468. The jump states 11-14 use the jump ctor 0x1EFE8. Then it stores the state's vtable. The tail:
  - body+316 = 90.0 (rva 0x222C), the walk speed;
  - entry 10 with f1 = 580.0 (rva 0x2230), the gravity (ctrl+708);
  - body+44 = 1.0;
  - **ctrl+528 |= 0x123** (the `ori` at rva 0x11174);
  - entry 139 (r4 = 0xF);
  - ctrl+332 = rva 0x2AC0, a list of one pointer to the command data 0x224C;
  - ctrl+336 = rva 0x2AC4, a list of one state, **39**;
  - ctrl+340 = 1, ctrl+344 = 9, ctrl+348 = 0.
- **Jump object**: the ctor 0x1EFE8 writes +28 = −290.0 (rva 0x212C) and +0x2C = 630.0 (rva 0x213C).

### 2.2 The ctrl vtable (rva 0x2DA0) against Soma's (0x2E50)

Fingerprints (words to the first `blr`, immediates masked) match Soma's at every entry except 1, 38, 95, 151, 232, 234,
248, 249, 261, 263, 266, 280 and 283, his own code. Entries the template uses:

| Entry | rva | What |
|---|---|---|
| 0 / 3 / 5 | 0x100D8 / 0x111C8 (b 0x16208) / 0x111D0 | delete / update / teardown (frees ids 0-53) |
| 86 | 0x18880 | setState (the base class's) |
| 89 | 0x18550 | command move start: ctrl+352 = 1, ctrl+356 = table336[r4], ctrl+376 = cost f1, ctrl+364 = sub-kind r5 |
| 112 | 0x170D0 | attack request |
| 134 | (ctrl+696) | the hurt lock byte (mist) |
| 143 / 144 | **0x11220** | `li r3,2; blr`: **private** (2 references, both in the vtable) |
| 145 / 150 | 0x11228 | `li r3,1; blr`, shared (35 references) |
| 146 / **147** / 280 / 286 | 0x18A50 | `li r3,0; blr`, shared (38 references) |
| 152 | 0x11248 | the body sprite path: rva **0x20C0** `data/opd/player/aru/p_aru_00.opd` |
| 153 | 0x11290 | copies the motion table rva 0x2260 (268 × 8) to entity+116 |
| 268 | 0x18828 | martial query (11 words, Soma's) |
| 271 | 0x18878 | input |
| 274 | 0x114C0 | voice bank: r4 ≠ 0 → rva 0x20A8 `\data\sound\VXJ_ALUCARD`, else 0x2090 `\data\sound\VX_ALUCARD` |
| 276 | 0x114E8 | voice cue by index: table rva 0x2AC8, 114 slots, 71 named |
| 287 | 0x11568 | `li r3,3` (another constant) |

**Shared functions** (Soma's fingerprint), the gen_charhost EXTRA row (§11):
- the state ctor 0x1C468 (26 words);
- TryHurt 0x1C4D0 (84);
- nofloor 0x1C620 (30);
- startmotion 0x1BD18 (31; the attack states' vt[5], Julius's 0x1DDE8: ctrl+584 = r4, ctrl+7 = ctrl+8 = 1, the timers,
  obj+28 = r5).

The reset word 0x1C908 is 9 words, Soma's 0x1B470. TryJump 0x1CB78, TryDoubleJump 0x1CDC0, TryBackdash 0x1CE20,
TryJumpKick 0x1CD08 and the action-53 check 0x1D2F0 match Julius's.

## 3. R2: def or module

The def is **record 1** of `data/player/player_default.def` (sha256 `ca8970c0…2fb2a`, 1216 bytes, 6 records). It is at
file offset 0x158, 0xA0 bytes. As Shanoa's: `record` 0x158 moves it up behind the count word, `cut` 0xA4 ends the clone
after its last collection id. Template offsets are the record's + 4.

| Offset | Field | Stock |
|---|---|---|
| 0x04 | id | 2 |
| 0x08 / 0x0C / 0x10 | name / title / bio text | 0x00060001 / 0x00070001 / 0x00080001 |
| 0x20 / 0x22 | HP / MP | 300 / 100 |
| 0x26-0x2A | stats | 6, 5, 5, 5, 4 |
| 0x2C | permission | 0x4FFF |
| 0x30 | weapon | 0x62 (weapon 47) |
| 0x34 | equip_1 | 0xAC (weapon 121, the bare fist row, mask 0x23) |
| 0x3C | armour | 0x2EB |
| 0x50 | item_0 | 0x73C (dark magic 1, equip slot 8) |
| 0x60 | equip_60 | 0x2081 (not traced) |
| 0x6C | module_name | `Alucard` |
| 0x7C | model_folder | `aru/p_aru_00` |
| 0x8C / 0x8D | collection mode / count | 0 / 5 |
| 0x90-0xA0 | collection | 0x73B-0x73F (the five dark magic spells) |

`equip_1` (the second hand) is the fist row. A seat doesn't get that row's bit, so a mod names its own item there, or 0.

## 4. R3: states

### 4.3 The states **[code]** (names [inferred] where marked)

Vtables, object sizes and enter / update / exit (words to the first `blr`):

| State | vtable | size | enter / update / exit | What |
|---|---|---|---|---|
| 1 | 0x3420 | 0x20 | 144E8 (29) / 14560 (146) / 147A8 (151) | stand |
| 7 | 0x33E4 | 0x14 | 20840 (36) / 14080 (64) / 20A18 (12) | crouch |
| 10 | **0x32B8** | 0x24 | 12DF8 (47) / 12EB8 (23) / 12F18 (35) | his own (from 19/20's update; motion 23) [inferred]: the slots' donor |
| 11 / 12 | 0x331C / 0x3344 | 0x38 / 0x34 | 13708 / 13AB8 | jump / double jump |
| 15 | 0x32CC | 0x1C | 12FA8 | fall |
| 17 / 18 | 0x3380 / 0x3394 | 0x14 | 13BC0 / 13DE8 | landing |
| 23-25 | 0x3220 / 0x3238 / 0x3250 | 0x34 / 0x30 / 0x34 | 11B08 (248) / 122D8 / 12728 | attack: ground, crouch, air (vt[5] = startmotion 0x1BD18) |
| 26-28 | 0x3268 / 0x327C / 0x3290 | 0x14 | 5-word thunks (26 → 0x1DED8) | hurt kinds 1-2, 3-4, 5-10 |
| 30 | 0x3434 | 0x28 | 14A08 / 213E0 | hurt (launch, kinds 11-12) |
| 31 | 0x39C8 | 0x18 | 1A810 (203) | death |
| 34-36 | 0x39F0 / 0x3A04 / 0x3A18 | | motions 236-238 | entered when ctrl+654 is set (0x1D6D0) |
| **37** | 0x32F4 | 0x20 | 13080 (82) / 131C8 (163) / 13458 | **mist** (§6) |
| **38** | 0x3308 | 0x20 | 13460 (57) / 13548 (112) / 13458 | **mist end** (§6) |
| **39** | 0x34AC | 0x28 | 14FE8 (744) / 15730 (278) / 15A60 (74) | **command move** (§6.3) |
| 53 | 0x3A2C | 0x18 | 1B8B0 (58) / 1B998 (97) / 1BB20 (108) | the unnamed action (pressed X/Y with ctrl entry 42) |

The ground dispatcher 0x20FA0 tries, in this order: TryHurt, nofloor, 0x1D6D0 (→ 34), the command block 0x1D630 (→ the
command state ctrl+356, MP −= ctrl+376), the attack request (→ 23), entry 250, crouch, backdash, 0x1D370, 53, jump,
walk 2/5, and 0x1D178 (→ 33).

### 4.4 Script-state slots (decided here)

**Slots 40-52 (13)**, on a copy of state 10's vtable 0x32B8. State 10's functions are referenced only by that vtable and
.pdata. Its accept word is the shared `li r3,0` (refuses native attacks) and its reset word 0x1C908. So **no
`slotaccept` entry is needed** (Shanoa needed one). The engine copies the vtable (charhost.h), so the native 10 is
untouched. The slot object is 40 bytes (≥ state 10's 36), allocated through the allocator word 0x41350, so teardown
frees it.

### 4.5 Motion ids and the free ids **[code]**

The motion table is at rva 0x2260 (268 × 8). Entry 153 copies it to entity+116. **Free** ids are those whose stock
word 0 is 0xFF, that no `li`, compare or `addi`-to-register immediate anywhere in the module names, and that are
≥ 197:

197-201, 203, 205-214, 217-219, 221, 225-235, 250, 253, 254, 257, 260-267 (**43 ids**).

Used ids ≥ 150: 151, 157, 162-169, 175, 181, 183-188, 193, 196, 202, 204, 215, 216, 220, 223, 236-239, 244, 251, 252,
255, 256, 258 (mist), 259.

## 5. R8 and the exe paths

- **Body**: rva 0x20C0, 32 characters + NUL, zeros up to a float at 0x20F4: a **52-byte room**. Nothing in the image
  refers inside it. `chost<seat>/p_ch<seat>.opd` (34 characters) fits, so Alucard takes Simon's long per-seat form.
  The body `P_ARU_00.OPD` names `C_X2BASE.COL` and 61 pages `T_ARU_00-3C.CSR` (capitals, no folder). The exe also has a
  hard-coded `data/opd/player/aru/p_aru_00.opd` (a preload), which a host never uses.
- **Banks**: `\data\sound\VX_ALUCARD` (rva 0x2090) and `\data\sound\VXJ_ALUCARD` (0x20A8), 24 bytes each.
  `VX_CH<seat>` / `VXJ_CH<seat>` fit.
- **Cues**: 71 named `VX_ALC_…` strings (rva 0x1C68-0x2084) in a 114-slot table at 0x2AC8. `VX_C<seat>_` has the same
  length.
- **package_files**: the exe's 824481B0/82448330 (body path) and 824537B8 (bank path) prefix the player's package drive
  only when entry 147 answers non-zero. Stock Alucard answers 0, so the patch is needed (Soma's case).

## 6. R4: attacks, transformations and how to turn them off

### 6.1 Buttons **[code]**

| Input | What | Path | native_off |
|---|---|---|---|
| pressed 0x20 (X) / 0x40 (Y) | weapon swing, right / left hand (kind 0/1 → 23-25). Motions are picked by weapon type and some weapon indexes (75, 106, 107…): vt[5] 0x79/0x7D, 0xA3/0xA7, 0xD7, 0xDF | exe attack request | `weapon_x` / `weapon_y` (also stop 53) |
| held 0x20 / 0x40 with a **shield** (class 14) in that hand | **shield guard**: component kind 11 + ctrl entry 136(hand); entity+2660 holds the hand | exe 82450658 / 82450708, only while ctrl+528 & **0x100** | `shield_guard` (clear_bits ctrl+528 0x100 after init) |
| pressed 0x80 (+ direction) | **dark magic**: equip slots 8-11 → attack kinds 2-5 → states 23-25. Enter: param 2 → vt[5](239) without a shot, else vt[5](8) plus the shot queue 0x1CA90 (r5 = 4) and voice entry 279 | exe 82450C88 (Soma's bullet path), gated by ctrl+596 | `spells` |
| pressed 0x100 (RB) | **mist** (state 37) | the mist trigger 0x1D428 | `mist` |
| a command input | **command move** (state 39) | the command block 0x1D630 (ctrl+332/336: one entry, state 39) | `command_moves` (redirect 39 → 1, hook `state_39`) |
| X/Y with ctrl entry 42 | state 53 | 0x1D2F0 | `action_53` (redirect 53 → 1) |

ctrl+528 = 0x123: 0x1 the martial query; 0x2 an exe effect (82452F48, as Soma's; not traced); 0x20 an 84-byte
component made by exe 82464070 (not traced); 0x100 the shield guard.

### 6.2 Transformations: what a host keeps **[code]**

The module has **one** transformation: the **mist**. No state, motion immediate or file name in the module or the body
is a bat or a wolf. `ar/P_ARUBAT.OPD` + `T_ARBAT0.CSR` and `aru/F_WOLF00/01.CSR` exist in the game files, but nothing
the body or the module names uses them (left-overs).

**The mist trigger** 0x1D428 is called by most states' update. It needs all of these:
- the local player;
- entries 42 and 39 false;
- ctrl+692 == 0;
- ctrl+596 set;
- entry 142 true;
- MP (entry 36) ≥ ctrl+764;
- pressed 0x100.

It then calls vt[4], setState 37, and takes ctrl+764 MP.

- **37 (mist)**:
  - Enter: ctrl+308 = 0, requests (3,1) and (1,0), entry 134(1) sets the **hurt lock ctrl+696 = 1**, voice 7, motion 258.
  - Update: ctrl+76 |= 2 every frame and free 8-way flight (stick or d-pad → body+0x158/+0x15C). It ends on its timer or
    on pressed 0x100 → 38.
- **38 (mist end)**:
  - Update: keeps ctrl+76 |= 2.
  - At its end: requests (3,0) and (1,1), clears ctrl+76 bit 2, ctrl+598 = (ctrl+724 == 0) (an air jump counts as used
    unless in water), entry 134(0) (hurt lock off), entry 141(0.2), setState 15.

**Host rule (owed check A12):**
- The mist works at a seat as it is (nothing in it reads the id).
- **A script must never leave 37 or 38 by `set_state`**: the clean-up runs only at 38's natural end. Leaving early keeps
  the hurt lock (no damage taken), ctrl+76 bit 2 and the mist's visual requests on.
- A mod whose scripts take states over at any moment should turn on `native_off mist`. A mod that wants the mist keeps
  it and only acts in its own slots.
- States 37/38 aren't slots and never become one.

### 6.3 Command moves (state 39) **[code]**

The command block 0x1D630 starts 39 with the sub-kind at ctrl+364 (6-24) and takes ctrl+376 MP. 39's enter switches on
the sub-kind through a halfword table at rva 0x2D38 (targets 0x150C0 + h). Its motions are weapon swings 121/125,
163/167, 13, 8 and 223, so the command moves are his sword specials. The template keeps 39 native (`command_move` field
for reading). `native_off command_moves` sends 39 to 1. The MP is already spent by then, so a mod that doesn't want the
moves should also not give MP.

## 7. (R5) The id

`li r3,2; blr` at rva 0x11220 is used only by entries 143/144. It is the `id_function` patch: per seat `li r3,<seat>`
(Julius's form). Entry 287's `li r3,3` and the shared `li r3,1` (145/150) are left alone.

## 8. R6: equipment (design 12g)

### 8.1 Rows

- **Starting weapon**: weaponset row 47 (base, 150-byte rows): item 0x62, class 4, mask 0x2. Its Alucard sprite word
  (+0x58) is 0xFFFFFF00, sprite id 0x00. The host package's own row copies it with the seat's bit and sprite slot.
- **Bits 0x2**:
  - `guardset` base (141 rows) and DLC 2/3/4/7 (4, 4, 1, 2);
  - **`darkmagicset`** base (DKMG v1, 62-byte rows, mask +0x2E, 5 rows): the template's spells.
- **Not opened**: his 76 base weapon rows and 5 DLC rows (03, 04, 07). Their Alucard sprite ids name his `ar/` files
  (another numbering), but at a seat the exe draws `wp/p_wp<id>.opd`, which is other weapons' art. A base row also
  loads from the base folder without the package prefix, so the package can't serve the right art for it either. A mod
  gives a host its weapons through its own package rows.

### 8.2 The weapon art path (exe 8246CA28) and host-weapon-art **[code]**

For each weapon sprite the exe builds a file name from the character id and the row:
- id 2, class 14 (a shield, checked by `8246C700`): `ar/P_ARSH%02X.OPD`;
- id 2, any other class: `ar/P_ARSW%02X.OPD`;
- id 6: `wp/p_rap%02x.opd`;
- any other id: `wp/p_wp%02x.opd`.

The format strings are in the exe's TU0 data at 0x821E8DD4+ (TU2 0x821E96D4+). Base rows (index < 135) load from the
base folder; a DLC or package row gets its package's prefix.

At a host seat (id 12-15) the exe asks for `wp/p_wp00.opd` in the package. So the template's art is:

```
"art": {"folder": "data/opd/weapon/ar/",
        "files": {"P_ARSW00.OPD": …, "T_ARSW01.CSR": …, "C_ARSW01.COL": …},
        "publish": {"p_wp00.opd": "P_ARSW00.OPD"}}
```

`P_ARSW00.OPD` names `T_ARSW01.CSR` and `C_ARSW01.COL` (no folder, a numbering of their own). They go beside it under
those names.

**Generic changes** in `template.py`, kept minimal:
- `ART_FOLDER_RE` allows `ar/`.
- `ART_GAME_RE` allows the upper-case `P_AR(SW|SH)xx.OPD`, `T_AR(SW|SH)xx.CSR` and `C_AR(SW|SH)xx.COL`.
- The publish check compares the kind prefix and the extension case-blind.
- For a `P_AR…` source, the stem check asks for one `T_AR*.CSR` page and one `C_AR*.COL` palette (not f_/c_<stem>).
- `EQUIP_TABLE_RE` allows `darkmagicset`. `test_charlotte.py` / `test_shanoa.py` now use `spiritset` as their
  outside-the-pattern example.

`resrecipes._host_weapon_art` needed no change: it copies `folder + game name` to `wp/<published name>`.

**A shield** at a host seat would be asked as `wp/p_wp<id>.opd` too (the `ar/P_ARSH` form is id 2 only). A mod that
gives a host a shield row publishes its `P_ARSHxx.OPD` the same way.

### 8.3 The test character and the entry cap

The body needs 63 files: body, palette and 61 pages. With the four voice banks and the manifest, script and portrait,
`charhost-alucard13` is **70 zip entries**. The .hodmod cap was 64 entries; it is now 256 (`hodmod.MAX_ENTRIES`,
2026-12-02, coordinator's decision), so the test character builds and `test_alucard.py` reads it back. The size caps
(64 MB zip, 128 MB unpacked) are unchanged.

## 9. R7: hurt reaction **[code]**

TryHurt rva 0x1C4D0 (84 words) reads the 13-byte table at rva 0x2D10 (`70705858606060606060000068`, Soma's bytes: kinds
1-2 → 26, 3-4 → 27, 5-10 → 28, 11-12 → 30, 13 → 29, which has no object). It is called directly, so `hurt_react` is
unsupported (as for every host).

## 10. Owed game checks (the runner; template `checks`)

| Check | Needs | What |
|---|---|---|
| A1 | stock Alucard | ctrl+0 = load base + 0x2DA0, ctrl+528 has 0x123, ctrl+332/336/340/344/348, 90.0 / −290.0 / 580.0, slot words 0 for 29 and 40-52 |
| A2 | stock Alucard | mist: 37 → 38 → 15, MP −= ctrl+764, ctrl+696 1 then 0, ctrl+76 bit 2 set then clear |
| A3 | a shield | guard on held X/Y; after ctrl+528 &= ~0x100 no guard |
| A4 | a stage of hits | no hurt kind 13 (state 29 null) |
| A6 | seat-13 host | boot; entries 143/144 → +0x11220 (li r3,13), 147 → +0x11228; body from chost13/p_ch13.opd; the sword draws from the package's wp/p_wp00.opd |
| A7 | seat-13 host + H5 | a slot-40 script state; a hit exits it through the replaced exit |
| A8 | H5 | each native_off group: spells, weapon_x/y, mist, action_53 |
| A9 | stock Alucard | walk, jump and gravity writes hold after a room change |
| A10 | seat-13 host | air_jumps_max 0/1/3; a mist in the air uses the air jump (unless in water) |
| A11 | stock Alucard | air_mode, crouch states, in_water |
| A12 | seat-13 host + H5 | the mist at seat 13; set_state out of 37 keeps the hurt lock and the mist flag (the §6.2 rule) |
| A13 | stock, then seat 13 | command moves: ctrl+364 6-24 and the MP cost; with command_moves 39 → 1 |

## 11. Facts for the template and the proxy (summary)

The **gen_charhost.py EXTRA row** (the proxy owner's file, not edited here):

```
"alucard": {"ctor": (0x1C468, 26), "tryhurt": (0x1C4D0, 84), "nofloor": (0x1C620, 30), "startmotion": (0x1BD18, 31)},
```

No `slotaccept`: the donor state 10's accept word is already the shared `li r3,0`.

Other facts:
- module base 0x83000000;
- ctrl vtable 0x2DA0;
- slot vtable 0x32B8;
- allocator / free words 0x41350 / 0x41354;
- setState entry 86 (0x18880);
- states 1-53 valid;
- slots 40-52.
