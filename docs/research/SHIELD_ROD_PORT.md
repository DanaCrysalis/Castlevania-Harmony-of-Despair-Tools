# Shield Rod port: design review

> **Update 2026-11-23 (user decision): no packages for this mod.** Packages are only for standalone content that works
> on a normal game (chapters, music packs, some DLC characters). This mod needs patches and proxy features, so it gets
> **no DLC package**. Every "package file" below instead becomes a runtime file edit (M1):
> - item, soul and glyph rows are appended to the game's own base tables (weaponset.dat, soulset.dat, glyphset...);
> - text is appended to the base text banks (textres_*.txrc);
> - new sprite pages and sound banks are served as new files;
> - official DLC chest edits use `dlc:NN/...` targets.
>
> The global indexes of appended rows must not clash with the official DLC's. Read "package N" below as "its
> runtime-appended data".


The design review that CVHDMODS_PLAN.md §3 (M4) asks for before any Shield Rod code is written. It sorts every change
DanaCrysalis's Shield Rod makes into the user's four bins, in this order of preference:

1. **game data** the game already reads: a recipe that makes a file, or a package file;
2. a **.hodmod memory patch**: a value, branch or short instruction run in game code;
3. **calling the game's own function** instead of reimplementing it;
4. a **proxy feature**: native code in our HoD proxy, entered through a 14-byte jump at a game function's entry. This is
   the last resort.

Written 2026-11-23 from a static reading only: no game run, and nothing from Dana's repo executed. Source snapshot:
`work/cvhdmods_dl/x/CVHDmods-main/` (the `main` zip; pin its commit in the manifest notes when known, plan §9.8).
Citations are `file:line` in that snapshot. `sr.cpp` means `mods/shield-rod/src/shield_rod.cpp`, and `tools/` means
`mods/shield-rod/tools/`.

Tags: **[src]** stated or done in Dana's source. **[plan]** our CVHDmods plan. **[RE]** must be found in the recompiled
code (our own reverse engineering) before it can be relied on.

---

## 1. What Shield Rod does in game

- **The weapon.** SotN's cut Shield Rod becomes an Alucard-only weapon in its own DLC package (Dana's number 19):
  - WEPN global index 0xA0, item 0xD3, cloned from the base Mace row: ATK 16, DEF 2, icon 66, rarity 4
    (`config/shield_rod.json`; `tools/shield_rod.py:207-221`).
  - The rod's sprite is converted from the player's SotN disc (`tools/shield_rod.py:138-176, 237-267`).
  - It drops from the Chapter 8 Hard (Legion) boss chest at weight 50, about 0.5 % per chest before luck
    (`tools/shield_rod.py:274-336`).
- **The combo.** Hold a shield's button to guard (HoD's own guard). A *new* press of the other hand's button, while
  that hand holds the rod, casts that shield's SotN spell. MP is paid once (`sr.cpp:888-913, 555-576`). All 13 shields
  have a spell (`README.md` table):
  - **Buffs:** Leather (+20 DEF), Knight (+20 ATK), Shaman (+20 INT and eight stars), Herald (fire, then thunder
    resistance), Goddess (light rain, dark resistance). Each lasts 4096 frames and is shared with players within
    320x240 px (`sr.cpp:640-663`; `tools/shield_rod.py:426-427`).
  - **Attacks:** Iron (two sword tracks), Axe Knight (a floor-walking knight that swings at the first enemy or wall),
    Dark (a screen blast and rising rocks), Medusa (petrifying beams that home on the nearest enemy), Skull (a skull
    and a beam), Fire (three fire dragons).
  - **Alucard Shield:** an orbiting shield. While it is guarded with, contact with an enemy heals 8 HP and 1 MP, gives
    96 ticks of invulnerability and drains 1 MP every 8 ticks (`sr.cpp:869-885, 963-984`).
  - **Alucart:** an intro only, as in SotN.
- **The rod's own bonus.** +5 ATK while the other hand holds a shield (SotN's CalcAttack rule), in battle and on the
  status screens (`sr.cpp:1230-1241, 1171-1200`).
- **Spell art** is drawn from frames that SotN's spell code produced. Dana traced that code on the player's disc and
  appended the frames to HoD's own shield sprites (`tools/build_shield_sotn.py`). The art is drawn after Alucard's body,
  and some primitives have their queued vertices rewritten to SotN's quads (`sr.cpp:988-1062`).
- **Hits** are HoD's own short-lived attack colliders, tagged `SRKN` at +0x190 and resolved by Dana's handlers. Damage
  follows HoD's magic rule P + (P/64 + 0.25) x INT (`sr.cpp:309-313, 332-383`).
- **Sounds** are SotN's effects, rendered from the disc into a new XACT bank, `SE_SHIELDROD`
  (`tools/build_shield_audio.py`).
- **Online:** the caster's machine decides. A cast is announced through HoD's own player spawn-event carrier (kind 11,
  sub 1, tags "SR" "OD"). Peers replay it without spending MP, and only the caster's machine applies damage
  (`sr.cpp:515-553`).

---

## 2. Every change Dana makes, sorted into bins

Columns:
- **Bin:** 1-4 as above. "drop" means not ported. "data" means feature data: a file our proxy feature reads. It is not
  game data, but it is made by a recipe, not compiled in.
- **Disc / Dana:** which inputs come from the player's SotN disc (or their HoD install) and which are Dana's own
  numbers.

### 2.1 Package contents (Dana's package 19, content id `...535200001358`)

Installed the way the loader installs chapters (plan §10.1; `tools/hodlib/modpackage.py`). The number is picked by the
loader, and only file names carry it.

| # | File | What it does | Bin | Our version | Disc / HoD install vs Dana's data |
| --- | --- | --- | --- | --- | --- |
| P1 | `000info/package19.dat` | Package marker, `PackageInfo\r\n` (`tools/shield_rod.py:248`) | 1 | Written by the loader (modpackage.py docstring) | none |
| P2 | `data/item/weaponset_dlc19.dat` | One WEPN row: header `WEPN, 3, 1, 0xA0`; the Mace row 65 with pool flag 0, ATK/ATK/DEF, icon, price, Alucard-only mask, text 0, sprite id 0x1B for Alucard, rarity (`tools/shield_rod.py:207-221`) | 1 | `table-rows` recipe: clone the row of the player's `data/player/weaponset.dat`, then set the fields | **HoD:** weaponset.dat (row 65 checked as the Mace: category 11, text 69). **Dana:** index 0xA0, ATK 16, DEF 2, icon 66, price 25000, rarity 4, sprite 0x1B (`config/shield_rod.json`) |
| P3 | `data/opd/weapon/ar/P_ARSW1B.OPD` | The rod's sprite: 60 frames and 6 animations from SotN WEAPON0 slot 7. Frames are shifted by (32, 31), parts reversed, the palette offset added, hitboxes converted, and pose lists mapped onto the Mace template's animations (`tools/shield_rod.py:138-176`) | 1 | New recipe `ps1-weapon-to-opd` (§3) | **Disc:** `BIN/WEAPON0.BIN` slot 7 (animations at 0x8017AC28). **HoD:** `P_ARSW04.OPD` (template; palette `C_ARSW03.COL` checked). **Dana:** the conversion rules (`tools/shield_rod.py:11-20`) |
| P4 | `data/opd/weapon/ar/T_ARSW1B.CSR` (and `T_ARSW1BB.CSR` if the right half is used) | 128x128 4-bit page(s) from the slot's graphics (`tools/shield_rod.py:129-135, 242-251`) | 1 | Same recipe, second output | **Disc:** WEAPON0 slot 7 gfx. **HoD:** the CSR header of `T_ARSW03.CSR` |
| P5 | `data/text/textres19_{de,en,es,fr,it,ja}.txrc` | Group 0 holds the name and group 1 the description, copied from base text index 68 ("Shield Rod", cut content still in every language). 17 groups (`tools/shield_rod.py:223-235`) | 1 | `txrc-add` recipe: copy from the player's base `textres_<lang>.txrc` | **HoD:** textres_*.txrc. **Dana:** index 68 and the group count. Dana's key is a sha256 of `shield-rod-19-<lang>`, so any key works |

The rod's icon is HoD's own unused weapon icon 66, so the package ships no icon sheets (`docs/SHIELD_ROD_PLAN.md:103-110`).
That is already pure data.

### 2.2 Edits outside the package

| # | File | What it does | Bin | Our version | Disc / HoD install vs Dana's data |
| --- | --- | --- | --- | --- | --- |
| E1 | `data/stage/stage00_03_set_hard.dat` (official DLC 02, Chapter 8) | The boss chest (treasureBox type 4, ranks [0, 208]) gains the entry (category 3, index 0xA0, weight 50). It goes before Nathan's cards, so the bytes come out the same whichever tool runs last (`tools/shield_rod.py:286-297`). Dana writes three copies: setup source, installed DLC and assets (`:277-282`) | 1 | **M1 redirect** of that package's installed file, built by `table-rows` (a chest-entry operation) in the ordered build stack. One built file, no copies, nothing on disk changed | **HoD:** the player's installed DLC 02 file (`expect_sha256`). **Dana:** stage name, ranks, weight 50, the "before Nathan's cards" order. Without DLC 02 the redirect is skipped (`enabled_if`), and the rod then has no source (§6) |
| E2 | `data/opd/weapon/ar/P_ARSH00`-`0B.OPD` (12 files; Alucard and Alucart share `P_ARSH00`) | Spell frames appended after frame 60: patch frames (one 128x128 part per page and palette), six buff-notice frames, and new texture names (`tools/build_shield_sotn.py:81-102, 151-160, 163-164`; handoff `:1108-1110`) | 1 | **M1 redirect**, built by the new recipe `sotn-shield-spells` (§3). It is an `opd-append-art`-style append of whole new frames and texture names | **Disc:** trace output (below), WEAPON0 gfx of the 13 shield slots and slot 7. **HoD:** the original `P_ARSH*.OPD`. **Dana:** slot list `[8,9,10,11,23..29,52,58]` (`:13`) and the clut remaps (`:86-90`) |
| E3 | `data/opd/weapon/ar/C_ARSH00.COL`, `C_ARSH01.COL` | Palettes 230-233 replaced: two from F_GAME palettes 0x19F/0x190, a white ramp, and the green notice ink (`tools/build_shield_sotn.py:56-62`). Only rows the game does not use (handoff `:1110`) | 1 | **M1 redirect**, same recipe | **Disc:** `BIN/F_GAME.BIN` +0x40000 palettes. **HoD:** the original COLs. **Dana:** row numbers 230-233, ink colours |
| E4 | `data/opd/weapon/ar/T_SF<slot><cell>.CSR` (27 new pages) | 128x128 quadrants of a 256x256 sheet: shield slot gfx + rod gfx + an 8x8 VRAM patch (`tools/build_shield_sotn.py:63-80`; handoff `:1036-1041`) | 1 | **M1 new files** (`"new": true`) from the same recipe. They must sit next to the base OPDs that name them, so they are redirects, not package files | **Disc:** WEAPON0 gfx, the F_GAME VRAM layout (DRA.BIN +0xC958 x table, `:20-28`). **HoD:** a CSR header from the shield's first page |
| E5 | `data/opd/weapon/ar/T_SFNOTICE.CSR` | One page holding the six buff notices ("ATK UP", resistances...), cut from SotN's font page (`tools/build_shield_sotn.py:35-49, 151-152`) | 1 | **M1 new file**, same recipe | **Disc:** F_GAME page 8 (font). **Dana:** the glyph pixel ranges of the six phrases (`:43-45`) |
| E6 | `data/opd/weapon/ar/T_SRFX00`-`0A.CSR` | Pages from the first spell build, now unreferenced: "Old T_SRFX pages remain unreferenced" (handoff `:1040`) | **drop** | Not made | n/a |
| E7 | `data/sound/SE_SHIELDROD.xsb`, `.xwb` | **Decided 2026-11-23 (user): Dana's own bank, loaded by the feature (not the boot-bank append).** XACT bank with one cue per SotN sound id, `SE_SR_<id>`. Rendered dry at 44.1 kHz stereo; volume byte 68; the game's distance RPC block (`tools/build_shield_audio.py:17-22, 110-133`) | 1 | Preferred: **append** the cues and waves to the effect banks the game loads at boot (`SE_Presets.xsb` + one SE `.xwb`; SOUND_HEAP.md §7), built by `xact-bank-append` and served by M1. Then no load call and no bank logs are needed. Fallback: Dana's own bank as **M1 new files** (`xact-bank-from-pcm`), loaded by the feature through the game's queue (bin 3, see O4) | **Disc:** DRA.BIN VAB (header +0x1107C, body +0x9B6A0), sound table +0x1F554, scripts +0x2097C..+0x21ECC; SLUS_000.67 for pitch (`:41-73`). **Dana:** volume 68, the RPC bytes, the extra ids 0x634/0x64B (`:24`) |
| E8 | `harmonyrecomp.exe` / `.map` | Dana's install copies a rebuilt exe (`tools/install_shield_sotn.py:25-27`), and the player installer bsdiff-patches it (`installer/executable_patch.py`; `installer_core.py:172-173`) | **drop** | Never: the proxy features replace it (no exe rebuilds, plan §10.1) | n/a |

The player installer (`installer/*.py`: app, installer_core, package_installer, local_build, shield_stfs, dlc_discovery,
extras, portable_*) is **not ported**. The Mod Loader does its jobs: resources, packages, redirects and the set code
(plan §6).

### 2.3 Dana's own overrides in `shield_rod.cpp`

| # | Guest function | What it does | Bin | Our version |
| --- | --- | --- | --- | --- |
| O1 | `82450658` guard start (owner update, every frame) | Runs the native guard, then `Frame()` (`sr.cpp:1220-1225`). Every frame it counts buffs down, updates the effects, knight and leech, and loads the bank. For the local Alucard it detects the combo from raw held buttons (`*(player+0x2C0)`, X 0x20, Y 0x40) and casts (`sr.cpp:888-913`) | 4 | A proxy hook, because nothing in the game runs SotN's spells. **Preferred hook site:** the shared player update `8244FFF8` (`kPlayerUpdate`, already in the hub for familiars and glyphs; `core/runtime/hod_hooks.h:56`). It runs in the same owner update just before the guard (`docs/SHIELD_ROD_PLAN.md:76-77`), which saves one fingerprinted function. **[RE]** Check that r3 is the same owner there, and that running before the native guard changes nothing (the combo reads raw buttons, not `player+0x2F0`) |
| O2 | `824519C8` physical attack of one weapon -> f1 | After the game's value, adds +5 when the rod is held with a shield and +20 while the Knight buff runs (`sr.cpp:1230-1241`) | 4 | A proxy hook (after `next`). It is not a constant patch: the +5 depends on the *other* hand's item, and the +20 on a timer. **[RE]** If HoD has a native timed stat buff that this getter already adds (some spell or item status), the +20 becomes a bin 3 call that sets that status, and only the +5 stays here |
| O3 | `824526D0` INT total -> f1 | +20 while the Shaman buff runs (`sr.cpp:1244-1249`) | 4 | A proxy hook. Same **[RE]** note as O2: a native INT buff would make this bin 3 and remove the hook |
| O4 | `825CEFA0` XSB bank creation | Logs the result for `SE_SHIELDROD.` paths only, otherwise passes through (`sr.cpp:1206-1211`) | **drop** | Diagnostic only. With the boot-bank append (E7) there is no bank of our own. With the fallback, the feature logs the queue result of `82590680` itself (`sr.cpp:242-262`), and the M1 redirect log shows the file open |
| O5 | `825CED10` XWB bank creation | The same for the wave bank (`sr.cpp:1212-1217`) | **drop** | As O4 |

### 2.4 Shared hub hooks Shield Rod joins

Orders and addresses are from `docs/HOOKS.md:13-129` and `core/hooks.json`. Our hub keeps the same orders (plan §3 M4).

| # | Hook (order) | What Shield Rod does there | Bin | Our version |
| --- | --- | --- | --- | --- |
| S1 | `8244CA98` spawn event (30) | On a remote owner's kind 11 / sub 1 / "SR" "OD" event, replays the cast without MP, then continues natively (`sr.cpp:1256-1263`). The *sending* side calls the game's own `8244CA98`, a bin 3 call (`sr.cpp:524-534`) | 4 | A proxy hook (receive only); sending stays a game call. The game has no "remote cast" of its own |
| S2 | `824823A0` collider prepare (20) | For colliders tagged `SRKN`: checks that the owner and spell generation are still live, refreshes the Alucard Shield's area from the guard rectangle, ages the collider (0.12 s), and submits it if creation could not (`sr.cpp:1267-1271, 1089-1119`) | 4 | A proxy hook, **or none**: Dana's collider already gets its own copy of the vtable (`sr.cpp:348-353`). If the proxy can give a guest address to a host function (**[RE]**, a question for the proxy session), the copied slots +0x1C/+0x24 could point at the feature directly, and the shared `824823A0`/`824827F0` would not be hooked at all |
| S3 | `824827F0` collider attack (10) | Resolves a tagged area with the game's `823C4E00` (the hit, then an enemy-touch probe for the Axe Knight) (`sr.cpp:1274-1278, 1121-1163`) | 4 | As S2 |
| S4 | `823C4C40` shape register (10), `GuardShape` | Only to learn the held shield's guard rectangle for the Alucard Shield's contact area. It matches the caller `lr == 0x8244B5B4`, flags 0x80000010 and vtable 0x821E10C0 (`sr.cpp:1283-1291, 401-412`) | 3 | **Call the game's own guard-rectangle getter instead of watching every shape registration.** Dana's comment names it: `82469D18` gets the held shield's current OPD guard rectangle, and `8244B558` registers it (`sr.cpp:384-386`). Calling `82469D18` when the leech needs the rectangle drops a hook on a hot function that runs under the collision lock. **[RE]** Its arguments and output layout |
| S5 | `823C4C40` shape observer (10), `TargetShape` | Records the centres of registered enemy shapes (flags 0x1D, not 2), so Medusa's beams can find the nearest enemy within 250 ms (`sr.cpp:1295-1300, 719-750, 728-738`) | 3 (provisional) | **[RE]** The nearest-enemy query used by the game's own homing attacks, or a walk of the game's live enemy list. Either one is called from the Medusa update. If neither exists, it falls back to bin 4 (the observer). With S4 and S5 both gone, `823C4C40` is not hooked by Shield Rod |
| S6 | `82246DF0` enemy HP (10) | Around the game's HP transaction: if the attacker is a tagged collider and HP really dropped, the Alucard Shield heals (`sr.cpp:1305-1320, 963-984`) | 4 | A proxy hook. **[RE]** If HoD has a native life-drain on hit (an equipment or soul effect), it would be a bin 3 alternative |
| S7 | `824476B8` owner draw (50) | After every native body draw: the knight, trails, the spell's tick, child actors and the notices (`sr.cpp:1324-1328, 1063-1085`). Draws with the game's `823D2648` and sprite lookup `823D2520` (bin 3 inside). Distorted SotN quads overwrite the queued packet's four vertices (`sr.cpp:1036-1052`) | 4 | A proxy hook. Draw calls stay game calls; the vertex rewrite is the only way to show SotN's free quads (§6 risk) |
| S8 | `82451AA8` physical DEF (20) | +20 while the Leather buff runs (`sr.cpp:1331-1335`) | 4 | A proxy hook, or bin 3 if a native DEF buff exists (O2 note) |
| S9 | `8245D9A0` status summary (30) | Menu numbers: per-hand ATK (+5 for the rod with a shield, Alucard; +20 ATK buff), INT, DEF, and the fire/thunder/dark percentages at +0x3C/+0x44/+0x4C. Also reads a saved character's equipment from the save model (`sr.cpp:1338-1342, 1171-1200`) | 4 | A proxy hook. It disappears together with O2/O3/S8 only if native buffs carry the values |
| S10 | `8244BF10` incoming damage (10) | Cancels the hit during Alucard Shield invulnerability (returns -1), and halves f1 for fire 0x100, thunder 0x400 and dark 0x1000 under the buffs (`sr.cpp:1346-1349, 951-959`) | 4 | A proxy hook. **[RE]** If the player has a native invincibility timer, the invulnerability becomes a field write from the feature, and only the resistance part stays here |

### 2.5 Generated headers

| # | Header | What it holds | Bin | Our version | Disc vs Dana |
| --- | --- | --- | --- | --- | --- |
| G1 | `shield_rod_balance.h` | `kRodItem`/`kRodWeapon`; `kRodAttackWithShield` 5; buff 4096 frames / +20; for each shield its item id, sprite id, MP, power and element; the Axe Knight frames and hitboxes; art pivots (`tools/shield_rod.py:395-448`) | data | Feature data file `shield_rod/balance.json`, made by the recipe `shield-balance` (§3) | **Disc:** DRA.BIN equipment table +0x4B04, combo rows 0xAA-0xD9 matched by combo bits (`core/tools/sotn_disc.py:87-125`). **HoD:** weaponset.dat + textres_en (the shields by English name, `:366-377`) and `P_ARSH04.OPD` (frames 61-67, boxes, `:382-393`). **Dana:** +5, 4096, +20, the MP scale and the frame numbers |
| G2 | `shield_rod_audio.h` | The list of (sound id, `"SE_SR_%04X"`) (`tools/build_shield_audio.py:161-163`) | data (folded) | Not a file of its own: the cue name is computed from the id, and the ids are already in the trace data | **Disc:** the ids come from the traces |
| G3 | `shield_rod_sotn_trace.h` (~22 MB) | Quads, ticks, clips, factory events, child clips, sound tracks, notice frames, the Goddess and Skull constants (`tools/build_shield_sotn.py:174-187`) | data | Binary feature data `shield_rod/trace.bin` (versioned header and counts, little-endian records), made by `sotn-shield-spells` together with E2-E5, so the frame numbers agree. The proxy reads it at start from `HOD_FEATURE_DATA\shield-rod\` (`tools/hodproxy/hub.h:6-7`) | **Disc only.** It is SotN-derived, so it is never shipped |

### 2.6 Game functions Dana already calls (bin 3, kept), and where Dana reimplements one

Kept as calls from the feature: sound by cue at a position `82239218` (`sr.cpp:210-225`); the bank queue
`82590680` + kick `82590878` (fallback only, `:242-262`); the collider heap/alloc `825FC4B0`, init `82481D60` and submit
`82484180` (`:337-347, 327-331`); the item row `823C8BE8` and its category `8246C700` (`:201-205`); floor and wall
push-outs `823C2D80`, `823C2468`, `823C2720` (`:279-302`); collision resolve `823C4E00` (`:1149, 1154`); sprite
lookup `823D2520` and draw `823D2648` (`:1003, 1031`); the heart/MP gain `8244E3C8` and the number popup `82454000`
(`:977, 981`); the game object `82223348` and the local player `8245CCE8` (`:1143, 1173`); the spawn-event carrier
`8244CA98` (`:533`).

Fix while porting: Dana copies these instead of calling the game.

| Where | Dana | Ours |
| --- | --- | --- |
| `MagicPower` (`sr.cpp:309-313`) | Copies "HoD's magic rule (82533878)" | Call `82533878` itself. **[RE]** Its arguments |
| `Recover` (`sr.cpp:972-978`) | Writes HP directly (`stats+4`), then calls the popup | Use the game's heal path; `8244BF10` is "incoming damage or heal" (`hod_hooks.h:62`). **[RE]** Its heal argument form |
| `Cast` (`sr.cpp:556-570`) | Subtracts MP at `stats+8` itself | **[RE]** The game's MP spend used by spell casters, if there is one; otherwise keep the write |
| `EntityOf` (`sr.cpp:90-100`) | Walks the entity manager table at `0x8291D9F0` itself | **[RE]** The game's handle-to-object lookup; otherwise keep (it is read-only) |

---

## 3. Recipe kinds Phase 4 must provide for Shield Rod

Each runs on the player's machine in the Mod Loader, on the resources folder (`tools/hodlib/resources.py`; "make" is
not implemented yet, `resources.py:191-193`). Each is reviewed like `opd-append` and checked byte-exact against
Dana's outputs where Dana can share hashes (plan §8 Phase 4).

| Recipe | Inputs | Outputs | Notes |
| --- | --- | --- | --- |
| `table-rows` (weapon row) | HoD `data/player/weaponset.dat`; params: the source row 65 + its checks, and the field values of P2 | package `data/item/weaponset_dlcNN.dat` | Already planned (§4.3) |
| `table-rows` (chest entry) | The installed DLC 02 `data/stage/stage00_03_set_hard.dat`; params: chest type 4, ranks [0, 208], (3, 0xA0, 50), "before category-6 Nathan card entries" | M1 built file | The stage-record walk is `nathan_card_drops.stage_records/rebuild_stage` (not in this snapshot's shield-rod folder; port from core/tools). Shared file: the fixed entry order matters (plan §9.5) |
| `txrc-add` | HoD `data/text/textres_<lang>.txrc` x6; params: base index 68, groups 0/1, 17 groups | package `data/text/textresNN_<lang>.txrc` x6 | Already planned |
| `ps1-weapon-to-opd` (new) | `raw/sotn/BIN/WEAPON0.BIN`; HoD `P_ARSW04.OPD`, `T_ARSW03.CSR` (header); params: slot 7, animation table 0x8017AC28, count 1, sprite id 0x1B | package `P_ARSW1B.OPD`, `T_ARSW1B.CSR` (+`T_ARSW1BB.CSR`) | Port of `tools/shield_rod.py:92-176`. Dana's `--validate` (rebuilding HoD's Mace, Holy Rod and Moon Rod, `:178-204`) becomes an author-side test. Familiars reuse the SotN reader |
| `ps1-mips-trace` (new) | `raw/sotn/SLUS_000.67`, `DRA.BIN`, `BIN/WEAPON0.BIN`; params: the 13 slots, 2 facings, the entity/player set-up addresses, the stubbed SDK entry points (primitive allocator 0x801D07B8, factory 0x801D07F4, sound 0x801D07DC, rand 0x800160E4, GTE helpers), the child-routine list | trace records per (slot, facing) and per child: entity bytes, 52-byte primitives, factory/sound events per tick (`tools/trace_sotn_shields.py:10-95`, `trace_sotn_children.py`) | Dana runs Unicorn (a native wheel). Ours is our own R3000 integer interpreter in Python, with the same stubs and a deterministic seed. It is an intermediate kept in the resources folder. Biggest new piece (§6) |
| `sotn-shield-spells` (new; a front end of `opd-append-art`) | The trace records; `WEAPON0.BIN` (13 shield slots + slot 7 gfx); `BIN/F_GAME.BIN` (VRAM pages, palettes at +0x40000, font page 8); `DRA.BIN` (+0xC958 VRAM x table); HoD `P_ARSH*.OPD`, `C_ARSH00/01.COL` and a CSR header | M1 built `P_ARSH00`-`0B.OPD`, `C_ARSH00/01.COL`; M1 new `T_SF*.CSR` x27 and `T_SFNOTICE.CSR`; feature data `trace.bin` | Port of `tools/build_shield_sotn.py:30-189`. One recipe with several outputs, because the frame and page numbers it hands out appear both in the OPDs and in `trace.bin` |
| `shield-balance` (new, small) | `DRA.BIN` equipment table; HoD weaponset.dat + textres_en; `P_ARSH04.OPD` as made by `sotn-shield-spells` | feature data `balance.json` | Port of `tools/shield_rod.py:355-448` + `core/tools/sotn_disc.py:87-125` |
| `ps1-spu-render` (planned) | `DRA.BIN` (VAB, sound table, scripts), `SLUS_000.67` (`_spu_note2pitch` at 0x8002B13C, which Dana runs in Unicorn: run it in `ps1-mips-trace`'s interpreter or reimplement it); the sound ids from the traces + 0x634, 0x64B | PCM16 44.1 kHz stereo per id | Python, from the SPU documentation, matched to Dana's sha256 (plan §10.1) |
| `xact-bank-from-pcm` / `xact-bank-append` | The PCM clips; params: volume 68, the RPC block, the `SE_SR_%04X` names. For append: the player's boot SE banks | M1 new `SE_SHIELDROD.xsb/.xwb`, or M1 built boot banks | Reuses `tools/hodlib/xact.py`. The append variant is new (E7) |

---

## 4. Proxy hooks Phase 5 must provide (only bin 4)

All are exe functions. Phase 0c found all 43 of Dana's hooked functions trampoline-able (plan §8 Phase 0 result).
Fingerprints are per Wrexxial build in `tools/hodproxy/features.h`.

| Guest | Role | Chain order | Shared with |
| --- | --- | --- | --- |
| `8244FFF8` (preferred) or `82450658` | per-frame driver + combo (O1) | after `next`; order to be chosen after familiars (10), arma-custos (20), refectio (30) | familiars, glyphs (if 8244FFF8) |
| `824519C8` | physical attack +5 / +20 (O2) | own | — |
| `824526D0` | INT +20 (O3) | own | — |
| `82451AA8` | physical DEF +20 (S8) | 20 | nathan |
| `8245D9A0` | status summary (S9) | 30 | nathan, arma-custos |
| `8244BF10` | incoming damage (S10) | 10 | nathan |
| `824476B8` | owner draw (S7) | 50 | nathan, refectio, arma-custos, familiars |
| `8244CA98` | spawn event, remote replay (S1) | 30 | nathan, familiars |
| `82246DF0` | enemy HP, Alucard Shield heal (S6) | 10 | familiars |
| `824823A0` | collider prepare (S2): unless vtable slots can host the feature | 20 | nathan, familiars |
| `824827F0` | collider attack (S3): same condition | 10 | familiars, nathan |
| `823C4C40` | shape register: **only** if S4/S5's game calls are not found | 10 + observer 10 | (core hurt-shape feed) |

So **11 hooks for sure** (9 if the collider vtable route works), at most 12, against Dana's 14 functions. The two
bank-log overrides are gone. Not Shield Rod's own, but its spells depended on them in Dana's build: the core hub's
collision lock around `823C4C40`/`823C5098` and the invalid-request guard at `823C4EC8` (`core/runtime/hod_overrides.cpp:33-41, 76-95`;
see §6).

---

## 5. Memory patches (bin 2)

**None of Dana's Shield Rod hooks mainly changes a number or a branch.** Each one adds conditional logic: the other
hand's item, a buff timer, or SotN state the game does not have. The constants Dana uses (+5, +20, 4096 frames, the
MP scale, hit timings 6/12/3 frames) belong in `balance.json`, not in game code.

Candidates, all **to be found in the recompiled code**:
- **A rod press while guarding may also start a swing.** Dana left this open: "does a rod press during guard also
  start a swing" (`docs/SHIELD_ROD_PLAN.md:186-187`). If it does, the fix is a branch in Alucard's attack-input check:
  a `host-module-func` write in `dllAlucard.dll` (allowed for players, like Charlotte's patches; never for base-game
  enemies).
- **Native buffs.** If the game's ATK/DEF/INT getters already add a timed buff, its size or duration may be a
  constant. Then O2/O3/S8/S9 become a bin 3 call that starts that buff, plus perhaps a bin 2 write that makes it +20.

---

## 6. Risks

1. **`ps1-mips-trace` is the largest new piece.** It needs an R3000 interpreter in Python (delay slots, unaligned
   loads, mult/div) with Dana's SDK stubs. Its 22 MB output must match Dana's byte for byte, or every frame number
   downstream changes. A native emulator wheel would break the "no helper binaries" rule (plan §10.1). Expect slow
   first runs (13 slots x 2 facings up to 1200 ticks, plus children); cache the result in the resources folder.
2. **Drawing by rewriting queued vertices** (`sr.cpp:1036-1052`) depends on the packet layout (+424, 40-byte
   vertices) and on render timing. It is fragile across builds and goes with the fingerprint.
3. **The collision lock and crash guard.** Dana added a lock around shape registration and list traversal, and a guard
   that rejects invalid collision requests after "a Medusa Shield cast faulted on candidate 0x21"
   (`hod_overrides.cpp:82-84`). Our port registers areas from the owner update too. Either we prove that the stock
   threading is safe for game-thread registration, or the proxy needs the same lock (two more hooked functions,
   shared with every feature).
4. **Saves keep item 0xD3.** If the mod is turned off or its package removed, saves still hold the rod (CHEST_POOLS.md
   §3, inferred risk). What the game does with an unknown item id must be checked before release. Turning the mod off
   may need a warning or a save backup ("backup": ["saves"]).
5. **The chest lives in official DLC 02.** Players without DLC 02 get no rod source. The file is also edited by Nathan
   and Familiars (plan §9.5); the ordered build stack needs Dana's fixed order. Alternative to discuss: put the row in
   a chest pool (pool fields at weaponset +0x00/+0x02, CHEST_POOLS.md §1-2). That needs no edit of a DLC file, but
   pools have no weights, so the drop rate changes.
6. **Proxy size and threading.** State is 8 owners x 96 actors plus 512 targets (`sr.cpp:136-155`) and recursive
   mutexes: heap only, no `thread_local`, every proxy build boot-checked (memory rule; plan §9.4).
7. **Sound heap.** The bank's size is not known until it is rendered, and it counts against the 16 MiB heap. The loader's
   sound estimate must count it, especially with the boot-bank append, which is resident in every stage.
8. **Online.** Everyone needs the same set: the set code includes the feature build (plan §10.1). Unpatched peers see
   the kind 11 event as the game's own no-op, so a mixed lobby desyncs silently instead of crashing.
9. **Dana's tests are in flux.** 154 of 588,678 checks fail on expectations from before November 18-19 (`README.md`
   Tests). Those tests are reference material only: we never compile or run them. Port from the source behaviour, and
   pin the snapshot.
10. **Hard-coded guest addresses** (globals `0x8291D9F0`, `0x8291D918`, `0x8291D968`, `0x828F57A4`, `0x82930B10`, vtables
    `0x821EA0F0`, `0x821E10C0`, `0x83002DA0`). They are valid for the v0.6.0 image the fingerprints pin. A new
    Wrexxial build switches the feature off until it is re-checked.

## 7. Open questions

1. **Native timed stat buffs** (ATK, DEF, INT, elemental resistance) and **a player invincibility timer**: do they
   exist? (O2, O3, S8, S9, S10 → bin 3)
2. The guard-rectangle getter `82469D18` (S4) and a native **nearest-enemy** query or enemy list (S5): their
   signatures.
3. Can the proxy give a guest address to a host function, so a copied collider vtable reaches the feature without
   hooking `824823A0`/`824827F0`? (question for the HoD Proxy session)
4. **Boot SE bank append** vs Dana's own bank. Does `SE_Presets.xsb` hold every effect cue, and which `.xwb` should
   take the waves? (E7)
5. Does `8244FFF8` serve as the driver instead of `82450658`? (O1)
6. Does a rod press during guard start a swing? (§5)
7. Can Dana share sha256s of their outputs (P3, P4, E2-E5, E7, the traces) for byte-exact Phase 4 tests?
8. Optional extra from Dana's plan: the Mablung Sword also casts shield spells (`docs/SHIELD_ROD_PLAN.md:202`). Out of
   scope unless the user asks.

## 8. Counts

| Bin | Items |
| --- | --- |
| 1 game data | 11: P1-P5, E1-E5, E7 |
| 2 memory patch | 0 confirmed (2 candidates, §5) |
| 3 game function instead of a hook | 2: S4 (guard rectangle `82469D18`), S5 (nearest enemy, provisional) |
| 4 proxy hook | 11: O1-O3, S1-S3, S6-S10 (S2/S3 avoidable via vtable slots) |
| feature data | 2 files: G1 `balance.json`, G3 `trace.bin` (G2 folded in) |
| dropped | 4: O4, O5 (bank logs), E6 (unreferenced T_SRFX pages), E8 (exe replacement) |
