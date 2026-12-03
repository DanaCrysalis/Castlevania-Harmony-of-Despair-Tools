# Axe Armor template RE (character host, R1-R8), 2026-12-02

**Status:** R1-R8 answered from code for `dllAxeArmor` (the base game's hidden character, id 16; v0.6.0, Wrexxial). No
game run. The template is `tools/charhost/templates/axearmor.json` (`host:axearmor`), checked by
`tools/charhost/test_axearmor.py`; the test character is `make_test_character.py --template axearmor`
(`charhost-axearmor13`). The HoD proxy still needs its `axearmor` line in `gen_charhost.py` (§11, the proxy owner's
file) before a game can run the host. Owed game checks: §10. Method, terms and tags as in `SIMON_TEMPLATE_RE.md` and
`CHARLOTTE_TEMPLATE_RE.md`; this file repeats them only where Axe Armor differs.

**Read first (what differs from Simon):**
1. **Slots 37-52 are not empty.** Axe Armor's init ends with sixteen calls of rva 0x11330 (`li r4,37..52`, rva
   0x11028-0x110E4). Each frees the slot, allocates 20 bytes and stores a **filler object** with vtable **rva 0x2B88**
   (enter 0x11630, update 0x116C8 = `b TryHurt`, exit the shared `blr` 0x20358, accept `li r3,0` 0x19BF0, reset
   0x1CA58). Nothing in the module enters 37-52 (no setState with those ids). So the template takes the path of
   Simon's native 37 for all sixteen: slot 37 is listed as a native state (the filler), 38-52 as `slot_object`
   states, all on vtable 0x2B88. The engine's `make_slots` (charhost.h) finds an object with the template's slot
   vtable in every slot and points it at the seat's copy; it makes none. 38-52 are listed as made so the set-up's
   "rebuilt player object" test (made[0] = 38: its object is the stock filler again on a new stage) still fires. No
   function is replaced and no engine change is needed. **AX7 checks it in game.**
2. **No voice.** Entries 274 (bank path), 275 and 276 (cue) are the shared `li r3,0; blr`: the module names no bank and
   no cue. The template has no voice patches; its `voice_cue` hook's stock answer already is the silent one. A host
   character on `host:axearmor` has no voice.
3. **No equipment.** His def record starts him with nothing (weapon 0, no items, no collection), permission bits 0 and
   no text ids (0xFFFFFFFF). No weaponset, subweaponset or guardset row (base or DLC) has his bit 0x8000 (guardset row
   164's 0xFFCE is a sentinel). The template has no `equipment` block; `make_test_character` builds a test character
   without a weapon table, text banks or overlays (generic: any template without equipment).
4. **His attacks are the generic ones.** States 23/25: attack kinds 0/1 → motion 73 (animation 4), kinds 2-5 (the
   sub-weapon, pressed 0x80) → motion **239 / 240** (animation 15: the axe throw); 24: kinds 0/1 → 73, kinds 2-5
   stand up into 23's enter. No whip, no command table (ctrl+344/348 unset), ctrl+528 stays 0 (no capability bits).
   His axe throw is the exe's sub-weapon path: it needs a sub-weapon the mod equips through its own rows.
5. **Body: one page, Simon's movement.** `axe_pl/P_AXE_PL.OPD` names one page `F_AXE_PL.CSR` and `c_axe_pl.col`; 19
   animations (48 motions use them). Walk 90.0, jump −290.0, gravity 580.0, the double jump and TryHurt's table are
   Simon's values: **no unusual body size, movement or state layout for the host to handle** apart from 1-3. His own
   differences: ctrl is **840** bytes (Simon 844), entry 164's four floats (−4, −8, 4, 24; Simon −4, −30, 4, −1; the
   Magnes anchor offsets by Shanoa's reading [inferred]), and his own hurt-state code (26-30, not traced; AX12).

Sources and method:
- **Two code versions.** `generated/dllaxearmor` is the TU2-patched module (functions about 0x28 later: the state
  constructor is `sub_8352C660` there). A host clone is made from the plain `data/player_dll/dllAxeArmor.dll`, so every
  rva here is read in the **plain image**: unpacked with `hodlib.xexclone.unpack_bytes`, 0x80000 bytes, base
  **0x83510000**, `.text` 0x10000-0x2BE44, 370 `.pdata` entries (function lengths from them), disassembled with capstone.
- **Hashes.** Module sha256 `081ad3e9bb31b09c3093cdc7ce4ae95150167d4092b0850108e75b8f8641bf7d` (196608 bytes). Image
  sha256 `21a4331c661d019032e8c51a34a3ddf84923517954231332927a68edc764408e`. `player_default.def` (1216 bytes, six
  records; his is the last, id word at file 0x434) sha256 `ca8970c0031f63a5b5e06dfe67795e0f7c7f99f5480cbef320e4f37f4f22fb2a`.
- **Matching.** The loose fingerprint against Simon's image: 277 of 288 ctrl vtable entries match; the base vtable
  (rva 0x2BC0) is Simon's. Simon's constructor, TryHurt, no-floor and attack-state start each have one Axe match (§11).

## 1. Answers in short

| R | Answer |
|---|---|
| R1 | ctrl vtable rva **0x26C0** (288 entries) over base vtable rva **0x2BC0**. Id = entries 143/144 → rva **0x11180** `li r3,16` (private). Update entry 3 → base update rva 0x11D50. Motion copy entry 153 (rva 0x111F0, 268 × 8 from rva **0x1D88**). Sprite path 152 (rva 0x11190 → rva 0x1C68; *r4 = entry 147). Banks 274 / voices 276: `li r3,0` (none). ctrl is **840** bytes. |
| R2 | Body sprite path a module string (35 characters in a **40-byte** room); no bank or cue strings. Text ids (none), items (none), id, module and model names in the def's last record (0x90 bytes from the id word to the file's end). |
| R3 | 54 slots, shared dispatch/setState (entry 86 rva 0x143C8). Objects for **1-36 and 53** (29 too), and the init's **filler objects in 37-52**. Slots **37-52 = 16** (§4.4). |
| R4 | X (0x20, kind 0) and Y (0x40, kind 1) → 23/24/25 → motion 73; sub-weapon (0x80, kinds 2-5) → motion 239/240 (the axe throw). No 0x100 path (ctrl+528 = 0). Off: suppress per button (§6). |
| R5 | Simon's values: walk body+316 = 90.0 (rva 0x1D64), jump object +28 = −290.0 (jump ctor rva 0x18C68 from rva 0x1D08), entry 10 with 580.0 (rva 0x1D68), one air jump ctrl+598 (TryDoubleJump rva 0x1CF10). |
| R6 | The exe's box path from the body art (one page). No weapon art. |
| R7 | `TryHurt` rva **0x1C6A0** (Simon's code); the same 13-byte table at rva **0x2668**. Kind 13 → state 29, which **has** an object (as Simon). |
| R8 | As Simon (shared base and exe paths). |

## 2. R1: the template map

### 2.1 Objects and construction **[code]**

- **Factory** rva 0x10000: allocator/free words rva **0x31330 / 0x31334**, allocates **840** bytes (`li r3,0x348`), base
  constructor rva 0x116D0 (base vtable rva 0x2BC0), then the vtable rva 0x26C0.
- **Init** (entry 1, rva 0x100F8): base init rva 0x119E0, then per state 1-36 and 53: free (rva 0x11240), allocate
  (20-56 bytes), state-object constructor rva **0x1C638** (jump states 11-14: rva 0x18C68), vtable. Then 37-52 through
  rva 0x11330 (the filler, §4.4). At the end: body+316 = [0x1D64] 90.0, entry 10 with f1 = [0x1D68] 580.0, body+44 =
  [0x1D80] 1.0. **No** ctrl+332/336/340/344/348 and **no** ctrl+528 write.
- **Teardown** entry 5 rva 0x11130; delete entry 0 rva 0x100D8.

### 2.2 His vtable (rva 0x26C0) against the base (rva 0x2BC0)

Shared stubs: **0x18DD0 = `li r3,1; blr`** (entry 283, the accept word of most states), **0x19BF0 = `li r3,0; blr`**
(entries 146, 147, 154, 263, 274-276, 286, 287; the accept word of 10, 20, 22, 26-32, 34-36, 53 and the filler),
state reset 0x1CA58, attack-state reset 0x1BE50, pure virtual 0x1E760.

| # | Axe Armor (rva) | Role |
|---|---|---|
| 0, 1, 3, 5 | 0x100D8, 0x100F8, 0x11128 (`b` 0x11D50), 0x11130 | delete, init, update, teardown |
| 143, 144 | **0x11180** `li r3,16` | character id (private: these two words only) |
| 145 | 0x11188 `li r3,-1` | a constant (Julius 6, Maria 8; role not traced) |
| 146 / 147 | 0x19BF0 (0) / 0x19BF0 (**0**) | 147 = files from the package: **0, a base-game character** (the template's `package_files` patch) |
| 151 | 0x111D8 | *r4 = float rva 0x26A0 |
| 152 | 0x11190 | **sprite path**: *r4 = entry 147, returns rva **0x1C68** (data word rva 0x1D60 also points at it) |
| 153 | 0x111F0 | motion table copy 268 × 8 from rva **0x1D88** |
| 164 | 0x112B8 | four floats when ctrl+308 == 1 (Simon's code, his own constants rva 0x1D6C-0x1D7C) |
| 263 | 0x19BF0 | 0 (base 1; Maria 0 too) |
| 274 / 275 / 276 | 0x19BF0 | **no voice**: bank path, (275), cue all answer 0 |
| 284 | 0x11228 | stock motion entry r4: rva 0x1D88 + 8·r4 |
| 285 | 0x13BD0 | group base (the base's rule; differs from Simon's by fingerprint, role as Simon's) |

**Base entries the host uses:** 86 setState 0x143C8, 112 attack request 0x12C18, 268 martial query 0x14370 (11 words),
TryJump 0x1CCC8, TryDoubleJump 0x1CF10, TryBackdash 0x1CF70, TryJumpKick 0x1CE58, TryHurt 0x1C6A0, no-floor 0x1C7F0,
action-53 check 0x1D440.

## 3. R2: def or module

| Item | Where | Room |
|---|---|---|
| Stage body sprite | rva 0x1C68 `data/opd/player/axe_pl/p_axe_pl.opd` (35) | **39 + NUL** (the float 0.7 at rva 0x1C90, read by rva 0x1C8E4). `chost13/p_ch13.opd` (34) fits |
| Its pages | `P_AXE_PL.OPD` (on disk in capitals) names `F_AXE_PL.CSR` and `c_axe_pl.col`: one page | — |
| Voice banks, cues | none (entries 274-276 answer 0) | — |
| Def | `player_default.def`, his record = the file's last 0x8C bytes behind the id word (template `record` 0x434, `cut` 0x90) | — |
| Def fields | +0x04 id 16; +0x08/0C/10 text **0xFFFFFFFF** (none); +0x14 0xFFFFFFE8 (as Alucard's and Richter's; role not traced); +0x1C 0x00310000; +0x20 HP 300, +0x22 MP 100; stats +0x26-0x2A all 0; +0x2C permission 0; +0x30 weapon **0**; +0x50 item 0; +0x6C `AxeArmor`; +0x7C `axe_pl/p_axe_pl`; +0x8C mode 0, +0x8D count 0 (the record ends at +0x90) | — |

## 4. R3: states

### 4.3 The states **[code]** (names [inferred])

| Id | vtable | Enter / update / exit | acc | Name |
|---|---|---|---|---|
| 1 | 0x30A0 | 0x16350 / 0x164B0 / 0x166B8 | 1 | stand |
| 7 | 0x3118 | 0x17170 / 0x17200 / 0x17348 | 1 | crouch |
| 11, 12 | 0x3208, 0x3230 | 0x18F78, 0x193C8 (enters) | 1 | jump, double jump |
| 15 | 0x3154 | 0x179F0 / 0x17A48 / 0x17BA8 | 1 | fall |
| 17, 18 | 0x317C, 0x3190 | 0x17E10, 0x17F78 (enters) | 1 | land |
| **23** | 0x2B40 (6 words) | 0x113C0 / 0x11440 / 0x11458 | 1 | attack (ground): kind 0/1 → 73, 2-5 → 239 |
| **24** | 0x2B58 | 0x11460 / 0x11578 / 0x11590 | 1 | attack (crouch) |
| **25** | 0x2B70 | 0x11598 / 0x11610 / 0x11628 | 1 | attack (air): 2-5 → 240 |
| 26-30 | 0x326C … 0x32BC | 0x19BF8, 0x19DC0, 0x19F30, 0x1A0B0, 0x1A220 (enters) | 0 | hurt (TryHurt) |
| 31 | 0x32D0 | 0x1A730 / 0x1A9E8 / 0x1AA88 | 0 | death |
| 2-6, 8-10, 13, 14, 16, 19-22, 32-36 | | | | walk, turn, backdash, jump kick, revive, door … (as Simon's ids) |
| **37-52** | **0x2B88** | 0x11630 / 0x116C8 / 0x20358 | 0 | **filler** (never entered) |
| 53 | 0x3348 | 0x1B948 / 0x1BA30 / 0x1BBB0 | 0 | as Simon's 53 |

The setState sites were found by scanning every entry-86 call (`lwz r11,0x158(r11)`) for its `li r4,N`: no N in 37-52.

### 4.4 Script-state slots (decided here)

- **K = 16: 37-52**, the most any template has (the engine's maximum).
- The filler objects stay where the init puts them; the engine points each one's vtable at the seat's copy (words 0-2
  its thunks, words 3-4 the filler's accept `li r3,0` and reset 0x1CA58). Their enter/update/exit are never called
  again, and no module function changes. Template: `states.native["37"]` the filler, `slot_object.states` 38-52
  (size 20, vtable 0x2B88, allocator words 0x31330/0x31334; the constructor 0x1C638 would only run for a slot found
  empty), `script_states` hook state 37 serving 37-52.
- Alternatives not taken: patching rva 0x11330 to store null (a code patch kind the schema lacks), or a proxy change to
  the rebuilt test (`nmade` 0).

### 4.5 Motion ids and the free ids **[code]**

- Attacks: 73 (animation 4), 239/240 (animation 15, the axe throw). His body's 19 animations are used by 48 motions
  (0-78, 236-240, 252-255).
- **Free** (stock word 0 = 0xFF, never a `li` or compare immediate anywhere in the module, ≥ 197): **197-201, 203,
  205-219, 221-235, 241-243, 245-250, 254, 257, 258, 260-267** (56; axearmor.json motions `free`).

## 5. R8 and the exe paths

As Simon: `82450860` runs the weapon buttons (0x20 kind 0, 0x40 kind 1; the 0x100 entry is off, ctrl+528 = 0) and needs
an equipped item; `82450C88` the sub-weapon (0x80 + direction, heart cost). `8244FFF8` (guardian, bit 0x80) stays off.

## 6. R4: attacks and how to turn them off

| Path | How [code] | native_off group |
|---|---|---|
| X (kind 0) | pressed 0x20 → `82450860` (an equipped weapon) → entry 112 → 23/24/25 → motion 73 | `weapon_x` suppress 0x20 (also 53) |
| Y (kind 1) | pressed 0x40 → the same, motion 73 | `weapon_y` suppress 0x40 (also 53) |
| **Sub-weapon (kinds 2-5)** | pressed 0x80 → `82450C88` → 23/25: motion 239/240 (the throw) | `subweapon` suppress 0x80 |
| State 53 | pressed 0x20/0x40 with entry 42 (rva 0x1D440) | `action_53` redirect 53 → 1 |

## 8. R6: boxes and the equipment

- Body boxes from `P_AXE_PL.OPD`'s frames (the exe's path). No weapon row, art or sprite id: a mod that gives an
  Axe-Armor-hosted character a weapon or sub-weapon brings its own rows (no `equipment` block to copy from).

## 9. R7: hurt reaction **[code]**

`TryHurt` rva 0x1C6A0 (Simon's code): the byte table rva **0x2668** (`70705858606060606060000068`), 1-2 → 26, 3-4 → 27,
5-10 → 28, 11-12 → 30, 13 → 29. `hurt_react` stays refused for `host:axearmor`.

## 10. Owed game checks (the runner; template `checks`)

AX1 (stock Axe Armor layout: ctrl+0 = 0x835126C0, ctrl+528 = 0, body+316, jump +28, ctrl+708 = 580.0, the 37-52
objects with vtable 0x83512B88; he is never listed, so it needs a seat clone or a def edit), AX6 (the seat-13 host boots
with `charhost-axearmor13`: the preload opens `chost13/p_ch13.opd`, his body draws, no voice, no fail-closed line), **AX7**
(slot 40 runs a script state; 37-52 point at the seat's vtable copy; a hit still knocks back; on a new stage the set-up
runs again), AX8 (each native_off group; with a sub-weapon from the mod's rows, 0x80 throws: motion 239), AX9 (move
scales), AX10 (air jumps), AX11 (air_mode, crouch, in_water), AX12 (his own differences: X without a weapon, the knock-back
of his hurt states, entry 164's offsets). All need the proxy's `axearmor` line (§11) and the user's OK for a game run.

## 11. Facts for the template and the proxy (summary)

`dllAxeArmor` base 0x83510000 (`.text` 0x10000-0x2BE44). ctrl 840 bytes. Factory 0x10000, allocator words
0x31330/0x31334, init 0x100F8, teardown 0x11130, ctrl vtable 0x26C0 (id 0x11180 `li r3,16` behind 143/144), base
vtable 0x2BC0, base update 0x11D50, setState 0x143C8, attack request 0x12C18, martial query 0x14370, TryHurt 0x1C6A0,
no-floor 0x1C7F0, hurt table 0x2668, state ctor 0x1C638, jump ctor 0x18C68, sprite 0x1C68 (≤ 39), no banks or cues,
motion table 0x1D88, entry 147 0x19BF0 → 0x18DD0. Slots 37-52: the init's filler objects on vtable 0x2B88.
`native_off`: `subweapon` 0x80, `weapon_y` 0x40, `weapon_x` 0x20, `action_53`. The HoD proxy's `gen_charhost.py` needs
`"axearmor"` in `TEMPLATES` and the EXTRA line
`"axearmor": {"ctor": (0x1C638, 26), "tryhurt": (0x1C6A0, 84), "nofloor": (0x1C7F0, 30), "startmotion": (0x1BDD0, 31)}`
(no `slotaccept`: the filler's accept word is already 0). Word counts from `.pdata`; each function is Simon's code with
other constant addresses (ctor 0x1C6F8, TryHurt 0x1C760, no-floor 0x1C8B0 word for word but `lis`/offsets; startmotion
= vt[5] of 23-25 at 0x2B40/0x2B58/0x2B70, Simon's 0x1BEF8 rescheduled: 31 words as Charlotte's and Shanoa's). Tried
offline 2026-12-02 by monkeypatching the generator in the scratchpad: 7 templates, axearmor with 19 fields, 4 native_off
groups, 56 free motions, 16 slots (15 listed as made), slot vtable 0x2B88 size 20.

## 12. A host does no damage: the exe's id-16 branches (2026-12-04, Opus) [code + game]

**Seen in game (batch 2, ece2df3, then this session):** batch 2's own-rows `charhost-axeown13` plays motion 73 (and 239
with its sub-weapon), but a penned enemy loses 1-2 HP a hit at the player's height and none 25 px up (batch 2's runs).
The plain `charhost-axearmor13` has no equipped weapon, never starts an attack, and so deals none either.

**Cause [code]:** the exe asks the ctrl's character id (vt+576, entry 144) and branches on **16** at six call sites. A
host answers its seat (12-15), so it takes the other path at each:
| return address | function | id 16 does |
|---|---|---|
| 0x8244A8B4 | `8244A450` (the player's attack boxes) | `8244EE18(motion)`: the attack comes from the body's motion (motion 73: power 50 …), no weapon needed. Any other id: the equipped weapon's (`82451758`): with none, **no attack box, no hit** |
| 0x8244A024 | `82449F80` | the motion table copy's word-1 bit 0 (entity+0x74) read inverted |
| 0x8246295C, 0x82463748 | `824626F0` | entity+2264 moved by +2848 − +2800 (his body offset) |
| 0x82462F98 | `824626F0` | the ctrl's vt+460 (r5 = −1) |
| 0x8246FBB0 | `8246FB18` | the weapon shot's start point moved (the axe throw [inferred]) |
Two other id reads are left alone: `8245A400` (0x8245A468) skips the item-kind handlers (kinds 3-13) for 16, so a host
keeps items and a mod's equipment; `82459E30` (0x82459EE8) indexes the save's 16 × 15 per-character table (the seat's).
The player spawn (`82479998` at 0x8247A300, `8247B9D0` at 0x8247BB1C) sets entity+88 to 0 for 16, else the game-state
byte 4034 (copied into attack records +96, `824476B8`; scaled in `8246FC70`); left alone too: a host keeps that byte
as every host does (round-2 review; not traced further).
His def (weapon 0, stats 0) and the weapon ATK getter (`824519C8`: −1 → a constant) are not the cause.

**Fix:** template key `base_id_sites` (the six return addresses; `template.py` validates them, `test_axearmor.py` checks
them against the generated exe code). The HoD proxy's `char_id` thunk (charhost.h) takes the seat clone's entry 144 at
set-up and answers `module.character_id` (16) when `ctx.lr` (set by the recompiled `bctrl` before the call) is a listed
site, the seat everywhere else; `character_id()` and scripts' `p.character` map the thunk back to the seat.

**Game run 2026-12-04 (copy game_fw, proxy from e63b9e2 + this fix, md5 0ee18fca…; the zombie run and one Axe Armor
repeat on a logging-only debug build of it, md5 a78e39d4…):** the proxy logs "seat 13: the id
word answers 16 at 6 exe sites". With batch 2's `charhost-axeown13` (an equipped weapon row), X plays motion 73 and
its frames now give two boxes (entity+2448 = 2; before: 1); a penned Axe Armor goes 5000 → 4991 → 4981 → 4972 (the
game shows 9-10 a hit; batch 2 saw 1-2 before) and a penned zombie loses 10 on each swing that lands (two of four). Penned 40 px ahead and 25 px up it
isn't reached (the axe is short). The plain `charhost-axearmor13` never swings: X needs an equipped weapon (`82450860`,
§5), and that test character has none, so its "no damage" was no attack at all. A debug build logged the thunk's
return addresses: 8244A024 and 8244A8B4 answered 16; 82447E48, 823AA64C, 823A9D14 and 82248F08 the seat. Getsu's host
(no sites) hits as before (4-5 a swing).

**The sub-weapon limit (type 1, id > 11):** the exe's sub-weapon button (`82450C88`) maps the item to its index
(`823C8BE8`) and hands it to the module's attack request (vt+448), which queues the shot record; the launch
(`82487EF8(1, index)`) knows built-in sub-weapon shots for index ≤ 11 only and else asks the DLC shot registry (type 1,
index). A template patch can rewrite the index the module queues (as Getsu's `wave_request`), but only to one fixed
value: every sub-weapon of the character would fire that one shot. So it is not a template fix. It is liftable
without exe changes by a loader table (a mod's sub-weapon row → an existing shot id) applied by a proxy hook on
`82487EF8`'s type-1 lookup; nothing built yet.
