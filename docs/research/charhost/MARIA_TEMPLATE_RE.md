# Maria template RE (character host, a third template: R1-R8), 2026-12-01

**Status:** R1-R8 answered from code for `dllMaria` (DLC 12, Maria Renard; v0.6.0, Wrexxial). No game run. The template
is `tools/charhost/templates/maria.json` (`host:maria`), checked by `tools/charhost/test_maria.py`; the test character
is `make_test_character.py --template maria` (`charhost-maria13`). Owed game checks are in §10 and in the side-session
note `maria_host_checks_2026-12-01.md`. Method, terms and tags as in `SIMON_TEMPLATE_RE.md` (H1) and
`SOMA_TEMPLATE_RE.md` (H8); this file repeats them only where Maria differs. The user was away, so the choices marked
"decided here" were made in this session (Opus).

**Read first (what differs from Simon and Soma):**
1. **Maria is a good template, close to Simon's shape.** Her id function is private (`li r3,9`, two references), her
   entry 147 already answers 1 (a DLC character: files from the package), and her body sprite room is 44 bytes, so
   Simon's per-seat names `chost<seat>/p_ch<seat>.opd` fit. No `id_stub`, no `vtable_word` patch.
2. **Her attacks are shots, not swings (§6).** State 23's enter queues a 44-byte shot request (rva 0x1A7D8, a vector at
   ctrl+420) and plays motion 73; there is no weapon-class motion table as in Simon's and Soma's state 23. Her weapon
   row (base weapon 77, item 0x80) still has to be equipped, or the exe's weapon path bails (design 12g).
3. **Script slots: 37 + 40-52 = 14 (§4.4, decided here).** She has objects for every state 1-39 and 53 (29 too). 38/39
   are her beast summon (button 0x100, her own code). 37 is her command special, entered only through the command
   block, so it is replaced as Simon's 37 is.
4. **Her beasts are a new equipment table kind (§8):** base `beast4set.dat` (5 rows, mask +0x2E, bit 0x100). The
   template schema's equipment tables now take `beast4set` (one regex in `template.py`, generic).

Sources and method:
- **One code version.** DLC modules have no TU patch here; the clone is made from the plain module (`xexclone
  .official_clone`). Every rva is read in the **plain image**: `dlc:12/data/player/dllMaria.dll` unpacked with
  `hodlib.xexclone.unpack_bytes` (`tools/bin/hodxex.exe`), 0x80000 bytes, base **0x83480000**, rva = address −
  0x83480000. Disassembled with capstone; functions from `.pdata` (399 entries) plus every `bl` target and data word
  into `.text` (the template's span rule, design 12f).
- **Hashes.** Module sha256 `a72f4ffd193f39ebd1f5527f260022b51423ff90c1ddca433b22ab76cf7cbdba`. Image sha256
  `2ba91f1f2f18c8ee406b27e391ca28f382f1857ff5ac00c73a7d423306ee20cb`. `player_maria.def` (160 bytes) sha256
  `7640d169bfc44b675b9612f1e97517d2efdf525b177a675537dfcc21881110c8`. Package folder `7BCC4D…58` (package12.dat).
- **Matching.** The loose fingerprint of Soma's doc (words to the first `blr`, branch displacements and immediates
  masked). Base vtable (rva 0x3388): 285 of 288 entries match Simon's base, 284 Soma's (38, 248, 249 and Soma's 41
  differ; none is used by the host). Maria-only functions are tagged [code] where read directly.
- Tags: [code], [data], [game], [inferred].

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2CA8** (288 entries) over base vtable rva **0x3388**; 21 overrides (§2.2). Id = entries 143/144 → rva **0x11218** `li r3,9` (private). Update entry 3 → base update rva 0x12E28. Motion copy entry 153 (rva 0x11288, 268 × 8 from rva **0x2180**). Sprite path 152 (rva 0x11228 → rva 0x2044), banks 274, voices 276 (114-word table rva **0x2A08**, 62 named cues). ctrl is **840** bytes. |
| R2 | The same split as Simon: strings in the module (sprite **43** + NUL in a 44-byte room, en bank 20 in 24, ja bank 21 in 24, cues `VX_MAR_<x>`); text ids, items, id, module name in `dlc:12/data/player/player_maria.def` (one 160-byte record, 4 collection ids). |
| R3 | 54 slots, the shared dispatch, setState and no-exit-on-change. Objects for **1-39 and 53**; **40-52 null**. 37 = command special (the command block), 38/39 = beast summon ground/air (button 0x100). Slots: **37 + 40-52 = 14** (§4.4). |
| R4 | X (pressed 0x20, kind 0) → state 23/24/25 → a shot request + motion 73/74/75. Sub-weapon (pressed 0x80, kinds 2-5, the exe's 82450C88) → motion 222 (param 4) or 239 (ground) / 240 (air). Beast summon: pressed 0x100 in her own code (rva 0x1B148) → states 38/39. The exe's 0x100 paths stay off (ctrl+528 = 1). Off: input suppress per button (§6). |
| R5 | Identical fields and stock values to Simon/Soma: walk body+316 = 90.0 (rva 0x2160), jump object +28 = −290.0 (rva 0x2088, ctor rva 0x1C738), entry 10 with 580.0 (rva 0x2164), one air jump ctrl+598 (TryDoubleJump rva 0x1AAE0) (§7). |
| R6 | The same exe box path: body boxes from the body art; her shots carry their own (§8). |
| R7 | `TryHurt` rva **0x1A298** (exact match of Soma's 0x1B088, 22 direct callers); the same 13-byte table at rva **0x2C50**. Kind 13 → state 29, **which Maria has** (vtable 0x38B8) (§9). |
| R8 | The same as Simon (shared base and exe paths) (§5). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31330 / 0x31334**, allocates **840** bytes (`li r3,0x348`),
  base constructor rva **0x127A8** (sets base vtable 0x3388; +604 = +608 = 6), then the vtable rva **0x2CA8**.
- **Init** (entry 1, rva 0x100F8, ends 0x11214): base init rva 0x12AB8, then per state: free (rva 0x11300), allocate,
  state-object constructor rva **0x1A230**, vtable (table §4.3). At the end, with r26 = 0x834820CC: body+316 = 90.0
  (rva 0x2160), entry 10 with f1 = 580.0 (rva 0x2164), body+44 = 1.0 (rva 0x217C), ctrl+332/336/348 = r26 + 0x92C /
  0x930 / 0x934, ctrl+340 = r29, **ctrl+528 |= 1** (`ori` at rva 0x111A4; Simon 1, Soma 0x83), **ctrl+344 = 10**
  (Simon and Soma 9).
- **Teardown** (entry 5, rva 0x111C8): base teardown rva 0x12FA8, then frees ids 0-53.
- **Delete** (entry 0) rva 0x100D8.

### 2.2 Maria's vtable (rva 0x2CA8) against the base (rva 0x3388)

Unused base entries are the pure-virtual stub rva 0x1F8E8. Shared stubs: **0x150B8 = `li r3,1; blr`** (32 data
references: entries 146/147, states' accept-attack slot), **0x15500 = `li r3,0; blr`** (47), state reset 0x1A650,
`blr` 0x214D8.

| # | +off | Maria (rva) | Role (matches) |
|---|---|---|---|
| 0, 1, 3, 5 | | 0x100D8, 0x100F8, 0x111C0 (`b` 0x12E28), 0x111C8 | delete, init, update, teardown (= Simon's shapes) |
| 143, 144 | 0x23C, 0x240 | **0x11218** `li r3,9` | character id (private: refs rva 0x2EE4/0x2EE8 only) |
| 145 | 0x244 | 0x11220 `li r3,8` | a constant 8 (Simon 0; role not traced) |
| 146, 147 | 0x248, 0x24C | 0x150B8 (**1**) | 147 = files from the package (exe 824481B0/82448330/824537B8, design 12j): **already 1** |
| 151 | 0x25C | 0x11270 | *r4 = float rva 0x2C80 |
| 152 | 0x260 | 0x11228 | **sprite path**: *r4 = entry 147, returns rva **0x2044** |
| 153 | 0x264 | 0x11288 | **motion table copy** 268 × 8 from rva **0x2180** |
| 154 | 0x268 | 0x112D8 | r4 0/1 → constants, else 0 (role not traced) |
| 164 | 0x290 | 0x11378 | four floats when body+308 == 1 (as Simon/Soma) |
| 263 | 0x41C | 0x15500 (0) | base 1 (Soma overrides it too; role not traced) |
| 274 | 0x448 | 0x11480 | **bank path**: r4 ≠ 0 → rva 0x202C `\data\sound\VXJ_MARIA`, else rva 0x2014 `\data\sound\VX_MARIA` |
| 275 | 0x44C | 0x15500 (0) | as Simon (Soma 12) |
| 276 | 0x450 | 0x114A0 | **voice cue by index** 0-113 from rva **0x2A08** |
| 283 | 0x46C | 0x113F0 | Maria only: kinds 2-5 checks through entry 163 (role not traced) |
| 284 | 0x470 | 0x112C0 | stock motion entry r4: rva 0x2180 + 8·r4 |
| 286 | 0x478 | 0x114D0 | Maria only: return 70 (role not traced) |

**Base entries the host uses** (Maria rva, by fingerprint): **86 setState 0x15510**, **112 attack request 0x13D50**,
**268 martial query 0x154B0**, 285 group base 0x14D08; TryJump 0x1A8C0, TryDoubleJump 0x1AAE0, TryBackdash 0x1AB40,
TryJumpKick 0x1AA28, TryHurt 0x1A298, no-floor check 0x1A3E8.

### 2.3 The id function

Entries 143/144 (vtable words rva 0x2EE4 / 0x2EE8) → 0x83491218 = `38600009 4E800020`, referenced by those two words
only [data]. `id_function` patching (as Simon's) is safe; the image check's shared-id guard passes. [code]

### 2.4 ctrl fields

Every ctrl offset of Simon §2.3 / Soma §2.4 is the same (shared base code). Maria's own uses [code]: +312 the attack
parameter (queued with the shot), +356 the command block's state (entered by rva 0x1B280), +420 (0x1A4) the shot
request vector (44-byte records: param, kind 1 or 8, state +572, attack kind +608, …), +596 (0x254) the "sub-weapon
allowed" byte (also gates the beast summon), +764 (0x2FC) the beast summon's MP cost (compared with entry 36's MP).

## 3. R2: def or module

| Item | Where | Room | Tag |
|---|---|---|---|
| Module | `dlc:12/data/player/dllMaria.dll` | — | [data] |
| Stage body sprite | rva 0x2044 `data/opd/player/maria/p_2p_0.opd` (32) | **43 + NUL** (zeros to rva 0x2070, then floats; nothing refers inside). `data/opd/player/chost13/p_ch13.opd` (34) fits | [data], [code] 152 |
| Its pages | `P_2P_0.OPD` names `C_2PLAY.COL` and `F_2P_0`-`F_2P_7` (CSR) without a folder | — | [data] |
| Voice banks | rva 0x2014 `\data\sound\VX_MARIA` (20), 0x202C `\data\sound\VXJ_MARIA` (21) | 23 + NUL each; `VX_CH13` (19) / `VXJ_CH13` (20) fit | [data] |
| Voice cues | table rva 0x2A08 (114 words), 62 named: 1-4 ATK, 7-10 DAM, 11-12 OUT, 13 RECOVER, 14 PROVOC, 15 CONDITION, 16-17 FINISH, 18-30 WAZA01-11 + START/ANSWER_WAZA, 70-71 ETC, 80-81 WARP, 82-92 partner names, 93-113 revive/temp/select/chat/title | each `VX_MAR_<x>`: `VX_MAR_` (7) → `VX_C13_` (7) keeps every string in place | [data] |
| String pointers | words rva 0x2154-0x215C: 0x83482044 / 0x2C / 0x14 (as Soma's; reader not traced) | renaming in place keeps them | [data] |
| Motion table | rva 0x2180, 268 × 8 | — | [code] |
| Def | `player_maria.def`, **one** record of 160 bytes (Simon's layout, 4 collection ids) | — | [data] |
| Def fields | +0x04 id 9; +0x08/0C/10 text 0x30000000/0x30010000/0x30020000 (package 12 × 4); +0x20 HP 300, +0x22 MP 100; +0x26.. 05 06 02 06 08; +0x2C 0x4FFC; +0x30 weapon **0x80**; +0x50..+0x60 five start items **0x8A7, 0x8A4, 0x8A3, 0x8A5, 0x8A6** (her beasts); +0x6C `Maria`; +0x7C `maria/p_2p_0`; +0x8C mode 2, +0x8D count 4, +0x90.. 0x8A3, 0x8A4, 0x8A5, 0x8A7 | Simon's (16-byte text fields) | [data]; meanings by Simon's map [inferred] |

## 4. R3: states

### 4.1 Dispatch and the state object

The shared base (setState entry 86 rva 0x15510 rejects ≤ 0 and ≥ 54; no exit on a normal change). State objects:
constructor rva 0x1A230; +0 vtable, +4 ctrl, +8 body, +12 input; vtable enter, update, exit, acc, reset (0x1A650);
attack states 23-25 have a sixth word (rva 0x199C8, the swing start: writes the motion to ctrl+584, keeps r5 at
obj+0x1C). acc: 0x150B8 = 1, 0x15500 = 0. **[code]**

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | m | Reached from | Name |
|---|---|---|---|---|---|---|
| 1 | 0x32EC | 0x1E198 / 0x125E8 / 0x1E4B8 | 1 | 2 | many | stand |
| 2-5, 21 | 0x3314, 0x3328, 0x333C, 0x3300, 0x3350 | | 1 | | | walk, turn |
| 6 | 0x3170 | 0x1BAE8 / 0x11900 / 0x1BE68 | 1 | | TryBackdash | backdash |
| 7-9 | 0x32B0, 0x32C4, 0x32D8 | 0x1DB98 / 0x124E0 / 0x1DD70 (7) | 1 | | | crouch |
| 10 | 0x3184 | | 0 | | | |
| 11-14 | 0x31FC, 0x3224, 0x3210, 0x3238 | 0x121E8 / 0x12200 / 0x1D1A0 (11) | 1 | | TryJump, TryDoubleJump | jump, double jump |
| 15, 16 | 0x3198, 0x31AC | 0x11B78 / 0x11B90 / 0x1C708 (15) | 1 | | | fall |
| 17, 18 | 0x324C, 0x3260 | 0x12358, 0x12370 / 0x12388 / 0x1EF38 | 1 | | | landing |
| 19, 20, 22 | 0x3274, 0x3288, 0x3868 | | 1, 0, 0 | | TryJumpKick (22) | jump kick |
| **23** | 0x3128 | 0x114D8 / 0x115D0 / 0x11678 | 1 | **73** (kind 0), 222/239 (kinds 2-5) | stand, walk … (attack request) | attack (ground) |
| **24** | 0x3140 | 0x11690 / 0x117D8 / 0x117F0 | 1 | 74 | crouch | attack (crouch) |
| **25** | 0x3158 | 0x117F8 / 0x118E0 / 0x118F8 | 1 | 75, 240 | air | attack (air) |
| 26-30 | 0x387C, 0x3890, 0x38A4, **0x38B8**, 0x38CC | 0x17988, 0x17B50, 0x17CC0, **0x17E18**, 0x17F88 (enters) | 0 | | `TryHurt` | hurt (29 = kind 13, present) |
| 31 | 0x38E0 | 0x18498 / 0x18750 / 0x187F0 | 0 | | `TryHurt` | death |
| 32-36 | 0x38F4, 0x329C, 0x3908, 0x391C, 0x3930 | | | | | revive, door, three-part action |
| **37** | 0x31E8 | **0x12060 / 0x12110 / 0x12188** | 0 | **217** | the command block only (rva 0x1B280: setState(ctrl+356)) | **command special** (ends by time, exit → 1) |
| **38** | 0x31C0 | 0x11C40 / 0x11D28 / 0x214D8 | 0 | 234 | rva 0x1B148 (`li r4,38` from every ground state's update), 39's update | beast summon (ground) |
| **39** | 0x31D4 | 0x11E78 / 0x11F50 / 0x214D8 | 0 | 235 | rva 0x1B148 (`li r4,39` from the air states' updates), 38's update | beast summon (air) |
| 40-52 | — | **empty** | | | | |
| 53 | 0x3944 | 0x19540 / 0x19628 / 0x197A8 | 0 | | rva 0x1B010 (pressed 0x20/0x40 with entry 42) | as Simon's 53 |

The setState sites were found by scanning every entry-86 call for `li r4,N`. Register sites: rva 0x1AC9C and 0x1B230
(their caller's r4: 17/18 and 38/39), 0x1B34C (ctrl+356, the command), 0x197D8, 0x1E38C (attack request → 23),
0x153D4/0x154D0 (base). No setState site passes `li r4,37` (only init's slot set-up does): 37 is reached only through the command block, whose one command (ctrl+336's table) is state 37 with art 3.

### 4.4 Script-state slots (decided here)

- **K = 14: 37 and 40-52.** 40-52 are null, nothing enters them, setState accepts them and the exe's id scan never
  tests 38-52 (Simon §5.3).
- **37 replaced (as Simon's 37):** its three functions (enter 0x12060, update 0x12110, exit 0x12188) have no `bl`/`b`
  callers and are referred to only by its vtable rva 0x31E8 [code]. Maria's 37 is her command special (a timed pose,
  motion 217); with the replacement a command starts script state 37, as Simon's always asks for 37 (Nathan's
  Tackle). The slot objects for 40-52 are engine-made, 40 bytes, with 37's vtable (acc 0, reset 0x1A650), through the
  allocator word rva 0x31330 (teardown frees through 0x31334).
- **Not 38/39:** her beast summon enters them from her own code in almost every state update (rva 0x1B148); replacing
  one would need the summon off for good. **Not 29:** `TryHurt`'s kind 13.
- Her martial art (martialartsset row 3, bit 0x100) is the command's source; the template doesn't open it to the seat
  (§8), so a host character gets a command only from a script's `commands` data.

### 4.5 Motion ids and the free ids **[code]**

- **Constant ctrl+584 stores** (`li` before `stw …,0x248`): 2, 6, 9, 11-13, 17, 20-22, 24, 27, 28, 32, 34, 35, 37-39,
  42, 45, 46, 50, 54-56, 65, 70, 73-75, 79, 81, 217, 234-239, 252, 253. Through the swing start (vt[5], state 23-25):
  73, 74, 75, 222, 239, 240; the recovery r5 is 0 in every call.
- **State arguments:** setState(1, obj+0x1C) at rva 0x19DD4 and setState(8, obj+0x1C) at rva 0x1A0EC (0 for Maria's
  swings). The exe's PAMA may pass stage data's arguments (residual, as Simon/Soma).
- **Entry 285** (base, rva 0x14D08): 75-196 → the group base when its stock entry has art (the air landing, rva 0x1ACC0).
- Stock word 0 = 0xFF: 195 ids. **Free** (0xFF, never stored, ≥ 197 so out of entry 285's reach and the exe's
  overrides ≤ 0x49): **197-204, 214-216, 228-233, 242, 244-251, 254, 257-267** (38; maria.json motions `free`).

## 5. R8 and the exe paths

The same as Simon/Soma (shared exe): `824470B8` runs the weapon (`82450860`) and sub-weapon (`82450C88`) buttons for
the local player only, `82447D40` the module update for every player. `8244FFF8` (guardian) needs ctrl+528 & 0x80 and
`82450860`'s 0x100 needs 512: both clear for Maria, so the exe never acts on 0x100 for her. **[code, shared]**

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group (decided here) |
|---|---|---|
| **X (kind 0)** | pressed 0x20 → `82450860` → entry 112 → state 23 (24 crouch, 25 air): queues a shot request (rva 0x1A7D8: param ctrl+312, 1) and plays motion 73/74/75. Needs an equipped weapon row (§8) | `weapon_x` suppress pressed 0x20 (also stops 53) |
| Y (kind 1) | the exe's kind 1 reaches state 23 with no motion: Maria has no second hand | `weapon_y` suppress 0x40 (also stops 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 (+ direction) → `82450C88` (ctrl+596) → state 23-25: shot request (param, 8); motion 222 when param = 4 (with a sound helper), else 239 (air 240) | `subweapon` suppress 0x80 |
| **Beast summon** | pressed 0x100 on the input object's +4, read by her own rva 0x1B148 in almost every state update: ctrl+556 == 1, entries 42/39 no, hurt 0, ctrl+596 set, MP ≥ ctrl+764 → state 38 (ground) / 39 (air) | `beast` suppress 0x100 (the engine clears input+4 bits before the update) |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1B010) | `action_53` redirect 53 → 1 (as Simon's) |
| Command special (37) | the command block (base entry 260 → ctrl+356) | replaced by the script states (§4.4) |

## 7. R5: movement **[code]**

Walk body+316 = 90.0 (init, rva 0x2160); jump object (ctrl+0x88, state 11) +28 = −290.0 (ctor rva 0x1C738 from rva
0x2088; +20 0.45, +24 0.05, +32 −8.0, +36 −203.0, +40 −50.0, +44 630.0, +48 byte 1: Soma's constants); ctrl+708:
entry 10 is called with 580.0 (rva 0x2164; Simon's 580.0 was measured, design 12a C5); one air jump flag ctrl+598;
ctrl+724 in_water. All per-player: the template's `move.*` scales apply as for Simon/Soma.

## 8. R6: boxes, and the equipment (design 12g)

- Boxes: the exe's path (body art box 0 hurt / box 1 attack); shots bring their own.
- **Weapon:** base `weaponset.dat` row 77 (index 77, item 0x80 = the def's +0x30), mask **0x100** (her only row with
  it), sprite ids **0xFFFFFFA5** at her slot 9 (+0x74), text indexes 119. Art: base `data/opd/weapon/wp/p_wpa5.opd`
  (names `f_wpa5.csr`, `c_wpa5.col` only). A host package copies the row (seat bit, sprite slot) and the art
  (`host-weapon-art`), as Soma's.
- **Bits 0x100** [data]: guardset base 147 rows, DLC 2: 4, DLC 3: 4, DLC 4: 1, DLC 7: 2; **beast4set base 5 rows**
  (mask +0x2E; ids 0x8A3-0x8A7, the def's start items); martialartsset row 3 (left closed, §4.4); weaponset row 77
  (the package's own copy instead). No sub-weapon or soul row has 0x100.

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1A298: body+308 set → exit, setState 31; kinds 11-12 with a running hurt → 30; else the byte table
rva **0x2C50** (`70705858606060606060000068`, Simon's and Soma's bytes), jump base 0x8349A358: 1-2 → 26, 3-4 → 27,
5-10 → 28, 11-12 → 30, 13 → **29 (present)**. 22 direct callers and a recompiled `switch`: `hurt_react` stays refused
for `host:maria`, as for Simon/Soma.

## 10. Owed game checks (the runner; template `checks`)

M1 (stock Maria layout: ctrl+0 = 0x83482CA8, ctrl+528 = 1 set and no 0x80/512, ctrl+344 = 10, body+316, jump +28,
ctrl+708 = 580.0, slot words 0 for 40-52), M6 (the seat-13 host boots with `charhost-maria13`: the preload opens
`chost13/p_ch13.opd`, her body draws), M7 (script states in 37 and 40-52; a command enters 37; a hit still knocks
back), M8 (each native_off group), M9 (move scales), M10 (air jumps), M11 (air_mode, crouch, in_water). Plus, owed
with the test character: X makes her shot (state 23, motion 73) at seats 13 and 14, the sub-weapon throw and the
beast summon (38/39) work with her beasts opened, and the weapon art loads from the package.

## 11. Facts for the template (summary)

`dllMaria` base 0x83480000 (`.text` 0x10000-0x2CFC4). ctrl 840 bytes. Factory 0x10000, allocator words 0x31330/0x31334,
base ctor 0x127A8, init 0x100F8, teardown 0x111C8, ctrl vtable 0x2CA8 (id 0x11218 `li r3,9`, private), base vtable
0x3388, base update 0x12E28, setState 0x15510, attack request 0x13D50, TryHurt 0x1A298, no-floor 0x1A3E8, hurt table
0x2C50, state ctor 0x1A230, jump ctor 0x1C738, sprite 0x2044 (≤ 43), banks 0x2014 / 0x202C (≤ 23), voice table
0x2A08 (62 × `VX_MAR_`), motion table 0x2180, capability `ori` 0x111A4 (1). Slots 37 + 40-52 through a replaced 37
(vtable 0x31E8). `native_off`: `subweapon` 0x80, `beast` 0x100, `weapon_x` 0x20, `weapon_y` 0x40, `action_53`. Def:
`dlc:12/data/player/player_maria.def` (160 bytes). The HoD proxy's `gen_charhost.py` needs a `maria` line: EXTRA
`{"ctor": (0x1A230, 26), "tryhurt": (0x1A298, 84), "nofloor": (0x1A3E8, 30)}` (the proxy writer's file).
