# Charlotte template RE (character host, research for `host:charlotte`), 2026-12-01

**Status:** answered from code for the plain `dllCharlotte.dll` (v0.6.0, Wrexxial). No game run. The template is
`tools/charhost/templates/charlotte.json`, and its test character is `make_test_character.py --template charlotte`
(`charhost-charlotte13`). The owed game reads are in §10. Terms and method follow `SOMA_TEMPLATE_RE.md`, which is the
other base-game template. This file only spells out what differs from Soma or what the template needs. The user was
away, so the choices marked "decided here" were made in this session (Opus).

**Read first (what differs from Soma):**
1. **Her id function is private, so no stub is needed (§2.3).** Entries 143/144 point at rva 0x11218 `li r3,7; blr`,
   and nothing else refers to it. The template uses Simon's `id_function` kind: the seat's id is written in place.
2. **Entry 147 answers 0, as Soma's does (§2.5, CRITICAL).** Stock Charlotte is a base-game character. The template's
   `package_files` `vtable_word` patch points the entry at the module's shared `li r3,1; blr` (rva 0x15090). Without
   that patch a host's body sprite would be opened from `D:` (the seat-14 Soma failure, 2026-12-01).
3. **Her def is record 4 of 6 in `data/player/player_default.def` (§3).** It sits at file 0x350, is 228 bytes and
   holds a 22-entry collection. A new generic def key, `"record"`, moves the kept record up behind the count word, so
   the field offsets work like Soma's record 0 (`template.py`, and `recipes.py`'s def-clone).
4. **She has a spell-charge path in her own module (§6).** On pressed 0x100 with MP ≥ ctrl+764 her updates enter
   states 37 (standing, walking, landing), 38 (crouch) or 39 (air). Holding the button keeps the state and drains ctrl+764 MP per second (0 after init: its writer is owed, C3); releasing it
   returns her to 1, 8 or 15. Soma's 0x100 path is the exe's guardian code instead. The new `spell_charge` native_off
   group suppresses pressed 0x100.
5. **Her spells are `learningset` rows (§8).** Her bit 0x40 is set in all 23 base rows and in the 3 rows of DLC 04's
   table. The equipment table pattern (`template.EQUIP_TABLE_RE`) now accepts `learningset` and `glyphset`, which
   Shanoa needs. The table-bits recipe already took any `<set>` table.

Sources and method:
- **The plain image.** `data/player_dll/dllCharlotte.dll`, unpacked with `hodlib.xexclone.unpack_bytes`: 0x80000
  bytes at base 0x831B0000, `.text` 0x10000-0x2D034, 396 `.pdata` entries. The code was disassembled word by word
  with capstone, because a straight run stops at the first data word. `generated/dllcharlotte` is the TU2 recompile
  and was not used for rvas.
- **Hashes.** Module sha256 `821b3c53764e64c3da6d6d16ee3c68cb94703e32c0b079b6db2c0a2209ba0605`. Image sha256
  `4bfc3cca906dc0c0dc278d09c1a48efa55e4742499f482448a9496efc56eae32`. `player_default.def` sha256 `ca8970c0…22fb2a`
  (the same file as Soma's).
- **Matching to Soma.** The ctrl vtables were compared entry by entry with loose fingerprints: the words up to the
  first `blr`, with branch displacements and D-form immediates masked. **274 of the 288 entries are the same code**,
  so the base player class is shared again. The 14 that differ: 1 (init), 36-38, 95, 151, 234, 248, 249, 263, 266,
  280, 281 and 283. Her state functions are her own code: no state enter, update or exit matches Soma's. They were
  read from her init (§4).
- **Function sizes** use Soma's rule, which the script checked reproduces every count in soma.json: the `.pdata`
  length when there is one; otherwise up to the next function start (a `.pdata` start, a code address in the data,
  or a `bl` target) or the first zero word.
- The scratch scripts that made `charlotte.json` (`gen_charlotte.py` and friends) are kept in the session's
  scratchpad and are not in the repo. The JSON is the record; `template.py --module` re-checks it against the image.
- Tags as in H1: [code], [data], [game], [inferred].

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x2EA0** (288 entries). Factory rva 0x10000: allocator words **0x31330/0x31334**, ctrl **840** bytes (`li r3,0x348`), base ctor rva 0x127D8, vtable stored at rva 0x10050. Id: entries 143/144 → rva **0x11218** `li r3,7` (private). Entry 147 → 0x154D8 `li r3,0` (patched to 0x15090). Motion copy: entry 153 (rva 0x11290, 268 × 8 from rva **0x2390**). Sprite path: entry 152 (rva 0x11230) returns rva **0x226C**. Banks: entry 274. Voice cues: entry 276 (114-word table rva **0x2BF0**, 97 named) |
| R2 | Def record 4 of `player_default.def` (file 0x350-0x433). Module path `data/player_dll/dllCharlotte.dll`. Room: body sprite **36** bytes (zeros up to the float table at 0x2290), en bank 28, ja bank 28, cue prefix `VX_CHA_` (7) |
| R3 | 54 slots, the base dispatch and setState (entry 86, rva 0x154E8). Objects for **1-39 and 53**. **40-52 are null**, so slots **40-52 = 13** |
| R4 | X (pressed 0x20) → kind 0, state 23-25, the book (motion 73, recovery 77). Spells: pressed **0x80** (+ direction) in the exe's `82450C88` → kinds 2-5 → states 23-25, motion 239 (240 in the air). Spell charge: pressed **0x100** in the module's TryCharge rva 0x1B8A8 → 37/38/39 |
| R5 | The same as Soma's: walk body+316 = 90.0 (init, rva 0x2370), jump object +28 = −290.0 (rva 0x22A8, ctor rva 0x1C740), init's entry-10 call with 580.0 (rva 0x2374), one air jump ctrl+598 (TryDoubleJump rva 0x1B240), in_water ctrl+724 |
| R6 | The same exe box path as Soma's: body boxes come from the body art, and her book's from its weapon art (`p_wp79/76/a0`) |
| R7 | TryHurt rva **0x1A9E0** (the same fingerprint as Soma's 0x1B088). Table rva **0x2E50**, the same 13 bytes. Kind 13 → state 29, **which Charlotte has** (enter rva 0x18550) |
| R8 | The same as Soma's: the exe calls entry 3 for every player, and TryCharge needs ctrl+556 = 1 (local) |

## 2. R1: the template map

### 2.1 Construction **[code]**
- **Factory** rva 0x10000. It stores the allocator and free functions at rva 0x31330/0x31334, allocates 0x348
  bytes, calls the base ctor rva 0x127D8 and sets the vtable rva 0x2EA0.
- **Init** (entry 1, rva 0x100F8, ends 0x111BC). For each state id it frees the slot (`li r4,<id>; bl` rva 0x11308),
  allocates through the allocator word, runs the state-object ctor rva **0x1A978** (Soma's 0x1B020 by fingerprint,
  26 words) and stores the vtable (§4). At the end:
  - body+316 = 90.0;
  - entry 10 is called with f1 = 580.0;
  - body+44 = 2.0 (Soma 1.0);
  - entry 139(15, 1, 0) is called, which sets ctrl+756/760/764 = 15/1/0;
  - **ctrl+528 |= 0x10** (Soma 0x83, Simon 1). Neither 0x80 (the exe's guardian path) nor 0x200 (the exe's held-0x100
    weapon) is set.
- **Teardown** (entry 5, rva 0x111C8) frees ids 0-53.

### 2.2 The vtable against Soma's
The entries that matter for the template or that differ in code or value. The loose fingerprint masks immediates, so
entries such as 143/144 (`li r3,7` against Soma's `li r3,1`) and 153 (another table address) count as "the same
code" there, yet hold other values. Of the 14 fingerprint differences, 248 and 249 (base-class entries one or two words
longer than Soma's) were not traced; the rest are below.

| # | Charlotte (rva) | Role |
|---|---|---|
| 1 | 0x100F8 | init (§2.1) |
| 36-38 | 0x13578, 0x13608, 0x136F8 | base-class entries with small differences (36 is the MP check that TryCharge calls) [inferred] |
| 95 | 0x154D8 (0) | Soma: the state-37 sub-kinds |
| 143, 144 | **0x11218** `li r3,7` | the id (private, §2.3) |
| 145 | 0x11228 `li r3,3` | not traced |
| 146 | 0x15090 `li r3,1` | not traced |
| **147** | **0x154D8 `li r3,0`** | read by entry 152 (§2.5) |
| 151 | 0x11278 | *r4 = the float at rva 0x2E74 (1.0) |
| 152 | 0x11230 | **sprite path**: *r4 = entry 147, returns rva 0x226C |
| 153 | 0x11290 | **motion table copy** 268 × 8 from rva 0x2390 |
| 234 | 0x11220 `li r3,2` | (Soma: an item-kind query) |
| 263 | 0x15090 `li r3,1` | (Soma: a bullet-path query) |
| 266 | 0x11650 | r4 & 0x10: entry 0x3C0/4's result in 37-39 → 1 (the "in a spell charge" query) [code] |
| 274 | 0x11498 | **bank path**: r4 ≠ 0 → rva 0x2250 `\data\sound\VXJ_CHARLOTTE`, else rva 0x2234 `\data\sound\VX_CHARLOTTE` |
| 275 | 0x114B8 `li r3,0x10` | (Soma 12; not traced) |
| 276 | 0x114C0 | **voice cue by index** 0-113 from rva 0x2BF0 |
| 280, 287 | 0x154D8 (0) | Soma's own voice and kind queries |
| 281 | 0x115F8 | (ctrl+824)(ctrl+828) / 8 % 100 < 50 → 73, else 74 [code; role not traced] |
| 283 | 0x113F8 | 0 for r5 ∈ {1, 3, 0x11} in kinds 2-5 when entry 163 says so, else 1 [code; role not traced] |
| 286 | 0x115F0 `li r3,0x48` | not traced |

The shared stubs are 0x154D8 `li r3,0; blr` and 0x15090 `li r3,1; blr` (both base code), and 0x1EDE0 `blr`.
**Base entries the host uses** match Soma's by fingerprint: 86 setState 0x154E8, 268 martial query **0x15488**
(Soma's 0x16808), 271 input object 0x154E0, 153/284 the motion table.

### 2.3 The id function **[code]**
Entries 143/144 (words at rva 0x30DC/0x30E0) point at 0x831C1218 = `38600007 4E800020`. `check_image` runs
`playermodule.shared_id_refs`, and nothing outside the two vtable words refers to it. So the template uses
`id_function` (rva 0x11218, stock `386000074e800020`), and `playermodule.id_function` finds it. Every official module
other than Soma's has a private id (as `SOMA_TEMPLATE_RE` §1 found by scanning); this confirms it for Charlotte.

### 2.4 ctrl fields
Every offset in Simon's and Soma's maps is the same here, because the base code is shared. Additions [code]:

| ctrl+ | What |
|---|---|
| 312 | the attack request's parameter: the spell id in kinds 2-5 (state 23's enter treats id 9 differently) |
| 528 | capability bits: init ors in 0x10 |
| 596 | "subweapon allowed" byte (TryCharge's r5 = 1 callers need it non-zero) |
| 756 / 760 / 764 | set by entry 139 (rva 0x13F98 stores r4/r5/r6 there; init calls it with 15, 1, 0). **764 is read as the spell charge's MP per second** [inferred]: TryCharge needs MP ≥ it, and the update drains it × the frame's seconds [code], but init leaves it **0**, so with nothing else writing it the threshold and the drain would be 0. Its real writer (likely the equipped spell) is not traced: check C3. The template lists it as `charge_mp` (read only, tag inferred) |
| 824 / 828 | a function and argument entry 281 calls (role not traced) |

### 2.5 Entry 147 and the package drive (CRITICAL, decided here)
- Entry 152 stores entry 147's byte at *r4. The exe (`824481B0`, `82448330` for the body sprite; `824537B8` for the
  voice banks) puts the player's package drive in front of the path only when that byte is non-zero (see the seat-14
  diagnosis in the coordinator notes, `seat14_fail_diagnosis_2.md`).
- Charlotte's 147 → 0x154D8 (0). Her files are on the game disc, so 0 is right for her and wrong for a host.
- **Template:** `package_files` (`vtable_word`): the word at rva 0x2EA0 + 4·147 = **0x30EC** changes from image base
  + 0x154D8 to image base + **0x15090** (`li r3,1; blr`, which entries 146 and 263 also use). `check_image` checks
  both targets' two words. `test_template.package_drive` checks entry 147 for every template at seat 14.

## 3. R2: def or module

| Item | Where | Room | Tag |
|---|---|---|---|
| Body sprite | module rva **0x226C** `data/opd/player/tpf/p_tpf.opd` (29). The data word at rva 0x2364 also points at it | **36** (zeros from 0x2289 to the float table at **0x2290**; every reader of that region starts at 0x2290 or above: rva 0x1C54C/0x1DA74 `addi …,0x2290`, then positive offsets). `data/opd/player/chost13/p_ch13.opd` (34) fits, so Simon's `chost<seat>` folder is used | [code], [data] |
| Voice bank (en) | rva 0x2234 `\data\sound\VX_CHARLOTTE` (24), data word 0x236C | 28 → `\data\sound\VX_CH13` (19) | [data] |
| Voice bank (ja) | rva 0x2250 `\data\sound\VXJ_CHARLOTTE` (25), data word 0x2368 | 28 → `\data\sound\VXJ_CH13` (20) | [data] |
| Voice cues | table rva 0x2BF0, 114 words, 97 named, each string `VX_CHA_<x>` (ATK1-4, DAM1-4, OUT1-2, RECOVER, PROVOC, CONDITION, FINISH1-2, WAZA01-41, START/ANSWER_WAZA, ETC1-6, WARP1-2, partner names, REVIVE, CHAT, TITLE, SUBTITLE1-5) | prefix `VX_CHA_` (7) → `VX_C13_` (7): every string stays in place | [data] |
| Motion table | rva 0x2390, 268 × 8 | — | [code] entry 153 |
| Def | **record 4** of `data/player/player_default.def`: file 0x350-0x433 (228 bytes). The file holds 6 records (Soma 0x004, Alucard 0x158, Jonathan 0x1F8, Shanoa 0x2B4, Charlotte 0x350, Axe Armor 0x434) | — | [data] |
| Def fields (offsets in the moved bytes, record start = +0x04, as Soma's) | +0x04 id 7; +0x08/0C/10 text 0x00060003/07…/08… (package 0, index 3); +0x14 1; +0x18 0x11; +0x1C 0x00ED0001; +0x20 HP 300, +0x22 MP 100; +0x26.. 04 07 03 06 05; +0x2C 0x4FFC; **+0x30 weapon 0xAD** (her book); +0x3C 0x2EB; +0x50 item 0x74D; +0x60 0x2082; +0x6C `Charlotte`; +0x7C `tpf/p_tpf`; +0x8C mode **1**, +0x8D count **22**, +0x90.. ids 0x745-0x75B (0x756 is skipped) | as Simon's | [data] |

**The def `record` key (generic, decided here).** `def.record` is the kept record's file offset. The def-clone (in
`recipes.py`, and `template.check_def`) first makes the bytes `file[0:4] + file[record:]`. Every offset (check, set,
cut, seat) is then one of those moved bytes, so `cut` = 4 + the record's size (0xE8 here) and the clone writes count
1 at +0x00, exactly as for Soma's record 0. Shanoa's record (0x2B4, 156 bytes) uses the same key.

**The def's +0x7C** is read by the character-select preload (`DLCnn:\data\opd\player\<+0x7C>.opd`, seen in the
seat-14 runtime log). The template clones it as `chost{seat}/p_ch{seat}`, which is the body sprite's per-seat path
without `.opd`. Note: the exe also preloads the stock bodies by a fixed list (pool 0x82103758: soma, aru, tpm and
`tpf/p_tpf.opd`). Her effects sprite `data/opd/player/tpf/p_tpfb.opd` is a fixed exe string (0x821E94A8; the word
0x828F56BC points at it). **Its reader (2026-12-01) [code]:** exe `sub_82464070`, which makes a player's effect objects
at spawn, asks ctrl entry 265 (vt+0x424, `ctrl+528 & r4`) with r4 = 0x10. Only then does it make the object of class
vtable 0x821E94C8, whose loaders `sub_824669D0` / `sub_824672E0` open the path from `D:`. The key is the capability bit
her init ors in, not character id 7. So a host (her init) gets the effects too, and the package needs no copy. Runner
10's seat-13/14 logs show the `D:\data\opd\player\tpf\p_tpfb` lookups. A host with its own art still shows her
effects: changing that would need a proxy path redirect.

## 4. R3: states **[code]** (names [inferred] where marked)

Read from init: for each segment that starts with `li r4,<id>; bl 0x11308`, the first `lis`+`addi` pair that lands in
`.rdata` 0x3000-0x3C00 is the state's vtable. Sz is the allocation size. The vtable words are: enter, update, exit,
acc, reset, and a sixth word.

| Id | vtable | Enter / update / exit | acc | Sz | Name |
|---|---|---|---|---|---|
| 1 | 0x34E4 | 0x1E1D0 / 0x12620 / 0x1E520 | 1 | 20 | stand (motion 2) |
| 2-5 | 0x350C, 0x3520, 0x3534, 0x34F8 | own | 1 | 20 | walk, turn… |
| 6 | 0x337C | 0x17868 / 0x11A78 / 0x17BF0 | 1 | 32 | backdash |
| 7 | 0x34A8 | 0x1DBB8 / 0x12570 / 0x1DD90 | 1 | 20 | crouch (motion 20) |
| 8, 9 | 0x34BC, 0x34D0 | | 1 | 20 | |
| 10 | 0x3368 | 0x17C40 / 0x17D98 / 0x17EF0 | 0 | 32 | |
| 11 | 0x33B8 | 0x11BC8 / 0x11BE0 / 0x1C8A8 | 1 | 56 | jump (TryJump → setState 11 at rva 0x1B034) |
| 12 | 0x33E0 | 0x11C98 / 0x11CB0 / 0x1C8A8 | 1 | 52 | double jump (TryDoubleJump rva 0x1B240) |
| 13, 14 | 0x33CC, 0x33F4 | | 1 | 52 | |
| 15 | 0x3390 | 0x11AD0 / 0x11AE8 / 0x11B40 | 1 | 28 | fall |
| 16 | 0x33A4 | | 1 | 32 | |
| 17, 18 | 0x3408, 0x341C | 0x11D50, 0x11D68 / 0x11D80 / 0x1EFA8 | 1 | 20 | landing (rva 0x1B320 with 0x11/0x12) |
| 19-22 | 0x3430, 0x3444, 0x3548, 0x3A60 | | | 20 | 22 = the jump kick (`CHARLOTTE_DIVE_KICK.md`) |
| 23-25 | 0x3320, 0x3338, 0x3350 | 0x116A0, 0x117C8, 0x11920 / 0x117A8, 0x11900, 0x11A58 / 0x117C0, 0x11918, 0x11A70 | 1 | 44 | attack (ground, crouch, air). Sixth word **0x1A120** (the start-motion function: ctrl+584 = r4, ctrl+7 = ctrl+8 = 1, timers reset, obj+28 = r5; Simon's shape) |
| 26-28, 30 | 0x3A74, 0x3A88, 0x3A9C, 0x3AC4 | 0x18090, 0x18260, 0x183D0, 0x186C0 / … / 0x1EDE0 | 0 | 20, 40 | hurt |
| **29** | 0x3AB0 | 0x18550 / 0x18620 / 0x1EDE0 | 0 | 20 | hurt kind 13 (motion 253) |
| 31 | 0x3AD8 | 0x18BD8 / 0x18E90 / 0x18F30 | 0 | 24 | death (motion 70) |
| 32-36 | 0x3AEC, 0x3494, 0x3B00, 0x3B14, 0x3B28 | | | | 34 → 35 → 36, a three-part action |
| **37** | 0x3458 | 0x11E08 / 0x11EF0 / 0x1EDE0 | 0 | 20 | **spell charge (ground)**, motion 258 |
| **38** | 0x346C | 0x120A0 / 0x12180 / 0x1EDE0 | 0 | 20 | spell charge (crouch), motion 259 |
| **39** | 0x3480 | 0x12250 / 0x12328 / 0x1EDE0 | 0 | 24 | spell charge (air), motion 260 |
| 40-52 | — | **null** | | | |
| 53 | 0x3B3C | 0x19C98 / 0x19D80 / 0x19F00 | 0 | 24 | as Soma's 53 |

**Script-state slots (decided here): 40-52.** The slot objects get a copy of **state 39's vtable** (acc 0x154D8 = 0,
reset 0x1ADA0) through the engine's vtable copy (`charhost.h`: no native state's functions or vtable change). So the
native 39 stays live, and no native_off group is required with it (Soma's guardian note predates the vtable copy).
39's exit is the shared `blr` (0x1EDE0), which doesn't matter for a vtable copy.

### 4.5 Motion ids and the free ids **[code]**
- **Constant writes to ctrl+584** (`stw …,0x248` scanned over the whole `.text`): 0, 2, 6, 9, 11-13, 17, 20-22, 24,
  28, 32, 34, 35, 37-39, 42, 45, 46, 50, 54-56, 65, 70, 73-75, 81, 236-239, 252, 253, 258-260.
- **Swing:** the 23-25 start-motion rva 0x1A120 stores its r4. State 23 kind 0 → 73 (recovery 77), kinds 2-5 → 239.
  State 25 → 0x4B (75) / 240. The recovery goes to stand/crouch as setState's arg (rva 0x1A50C, 0x1A834), as Soma's
  does.
- **Entry 285** (rva 0x14CE0, base code, byte table rva 0x2DB8) maps 75-196 to group bases 73, 79, 85 … 193. Of
  those bases only 73 has art.
- Word 0 = 0xFF (no art): 188 ids, including **82-204** in one run.
- **Free: 141-204 (64, the maximum).** All have no art, none is written by the module, the exe's overrides stop at
  0x49, and entry 285 maps them only to bases 139-193, which have no art, so it never writes for them.

## 5. R8 and the exe paths
The same as Soma's §5 (shared exe code). The exe's guardian path `8244FFF8` needs ctrl+528 & 0x80, and its held-0x100
weapon path in `82450860` needs ctrl+528 & 0x200. Charlotte has neither bit, so **only her module reads 0x100**.

## 6. R4: attacks and how to turn them off

| What | Path [code] | native_off |
|---|---|---|
| Book (X) | pressed 0x20 → kind 0 (`82450860`) → state 23-25, motion 73/77 (75 in the air) | `weapon_x` (also stops 53) |
| Y | pressed 0x40 → kind 1: state 23 plays no motion for it (r30 = 0) | `weapon_y` (also stops 53) |
| **Spell** | pressed **0x80** (+ direction) in `82450C88`, gated by ctrl+596 → kinds 2-5 → states 23-25, motion 239/240. ctrl+312 = the spell id (id 9 is cast through rva 0x1AF28 with r7 = 1) | `spell` = suppress pressed 0x80 |
| **Spell charge** | TryCharge rva **0x1B8A8**, called from the updates of 1-6, 9, 17, 18 and 21 (r4 = 37), 7 and 8 (38, r5 = 0), and 11-16 (39). It needs: local (ctrl+556 = 1); entries 42 and 39 say no; hurt kind 0; ctrl+596 when r5 = 1; MP (entry 36) ≥ ctrl+764; **pressed 0x100** (input+4). Then setState(r4). The update keeps the state while held 0x100 (input+0) is still set and MP lasts (rva 0x11FC0: MP − ctrl+764 × dt); otherwise it calls setState 1/8/15. No other setState names 37-39 | `spell_charge` = suppress pressed 0x100 (the proxy clears input+4, the word TryCharge tests) |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1B7C0) | `action_53` (redirect 53 → 1) |

## 7. R5: movement **[code]**
The same fields as Soma's, with Charlotte's rvas: walk body+316 = 90.0 (rva 0x2370); jump object (state 11's,
ctrl+0x88) +28 = −290.0 from rva 0x22A8 (ctor rva 0x1C740; +20..+44 = 0.45, 0.05, −290, −8, −203, −50, 630; +48 = 1);
gravity ctrl+708 (init's entry-10 call with 580.0, rva 0x2374). Air jump: one, through ctrl+598. The Charlotte mods
(`CHARLOTTE_TRIPLE_JUMP_WATER.md`) document the in-water rule: TryDoubleJump allows a jump while the byte is 0 **or**
she is in water.

## 8. Equipment (design §12g)
- **Weapon:** `weaponset.dat` row **122** (index 122, item 0xAD = the def's +0x30), mask **0x40** (her bit,
  1 << (7−1)), sprite slot 7 = `0xFFA07679` → art `p/f/c_wp79`, `_wp76`, `_wpa0` in `data/opd/weapon/wp/` (all
  base files). Text index 128 (0x80) in groups 0 and 1. It is her only weapon row: no DLC weapon table has her bit.
- **Bits:** `guardset.dat` (149 of 231 rows); `guardset_dlc02/03/04/07` (4, 4, 1, 2 rows); `weaponset.dat` (1, with
  `sprites`); `learningset.dat` (all 23, mask u32 at +0x2E); `learningset_dlc04.dat` (3). No subweapon or soul table
  has her bit.

## 9. R7: hurt
TryHurt rva 0x1A9E0: the same code as Soma's (fingerprint). It is called from every state update (the first call),
and the kind table at rva 0x2E50 holds `70705858606060606060000068`. Kind 13 → 29 is a real state here. `hurt_react`
stays refused for `host:charlotte`, as for the others (the recompiler's switch).

## 10. Owed game reads (stock Charlotte; memory reads only, no host needed except C5/C6)

Pointers: ctrl = [entity+0x924], body = [ctrl+0x58], jump object = [ctrl+0x88].
- **C1 (layout):** ctrl+0 = 0x831B2EA0; ctrl+528 has 0x10; ctrl+596 = 1; ctrl+756/760/764 = 15/1/0; body+316 = 90.0;
  jump +28 = −290.0; ctrl+708 = 580.0. Slot words ctrl+92+4·id: 0 for 40-52, non-zero for 1-39 and 53.
- **C2 (spell):** with a spell equipped, press 0x80 with no direction, Up and Down. Expect 23/24/25 with +608 in
  2-5, +312 = the spell id, motion 239 (240 in the air).
- **C3 (charge):** press and hold 0x100 standing, crouching and in the air. Expect 37/38/39 with motion
  258/259/260, MP falling while held, and 1/8/15 on release. Note ctrl+764: if it stays 0, the MP drain is 0, and
  the real cost is elsewhere.
- **C4 (effects sprite):** answered in code (§3): the effects object depends on ctrl+528 bit 0x10, which the host's
  init sets, and `p_tpfb.opd` opens from `D:` in runner 10's host logs. Runner 10 saw a yellow shot drawn beside the
  seat-14 host. A close-zoom capture beside stock Charlotte is optional.
- **C5 (host boot, seat 13):** the lobby shows seat 13. Entries 143/144 → image base + 0x11218 (`li r3,13`), 147 →
  + 0x15090. The runtime log opens `DLCnn:\data\opd\player\chost13\p_ch13.opd` and its pages and palette from the
  package, with no `D:\data\opd\player\chost13` line. The voice bank is looked for at `DLCnn:\data\sound\VX_CH13.*`
  (a harmless failure without a bank), not at `game:`. The book swings (state 23 held about one swing, stand loop at
  her stock period).
- **C6 (seat 14):** the same with another host at 13 (the seat-14 Soma case).

## 11. Facts for the template (summary)
`dllCharlotte` plain image base 0x831B0000, `.text` 0x10000-0x2D034, image 0x80000, ctrl 840 bytes. Factory 0x10000,
allocator words 0x31330/0x31334, init 0x100F8, ctrl vtable 0x2EA0 (id words 0x30DC/0x30E0 → private 0x11218: patch in
place; entry 147 word 0x30EC: 0x154D8 → 0x15090), setState 0x154E8, state ctor 0x1A978, TryHurt 0x1A9E0, no-floor
0x1AB30, start motion 0x1A120 (23-25's sixth word), martial query 0x15488, voice cue 0x114C0 (silent 0x154D8),
motion table 0x2390 (268 × 8, free 141-204), hurt table 0x2E50, sprite 0x226C (36), banks 0x2234/0x2250 (28 each),
cues 0x2BF0 (`VX_CHA_`), walk 0x2370, gravity 0x2374, jump vy 0x22A8. Slots 40-52 with state 39's vtable 0x3480.
native_off: `spell` 0x80, `spell_charge` 0x100, `weapon_x`/`weapon_y` 0x20/0x40, `action_53`. Def: record 4 (0x350,
228 bytes) of `player_default.def`.

**For the HoD proxy (owned by the proxy session, not edited here).** `tools/hodproxy/gen_charhost.py` lists its
templates (`TEMPLATES`) and the facts H2 doesn't record (`EXTRA`). `host:charlotte` needs:
`"charlotte": {"ctor": (0x1A978, 26), "tryhurt": (0x1A9E0, 84), "nofloor": (0x1AB30, 30), "startmotion": (0x1A120, 31)}`.
(ctor: the state-object constructor; tryhurt: TryHurt; nofloor: the no-floor check every state update makes second,
which sends her to state 15; startmotion: the 23-25 start-motion function: see `gen_charhost.py`'s docstring.)
The first three are the same code as Soma's by fingerprint; startmotion has Simon's shape and ends with `blr` at
0x1A198. Then `charhost_templates.h` must be regenerated and the proxy rebuilt.
