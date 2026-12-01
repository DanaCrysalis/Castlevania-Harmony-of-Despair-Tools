# Custom Survival stages (PvP arenas)

**Date:** 2026-11-29. **Build:** Wrexxial's HarmonyRecomp v0.6.0 (TU2 guest code). Research only, no game run yet.

**Status (2026-11-29):** route C is built, but not yet tried in the game. It is the built-in game mod **Survival
arena** (`tools/modloader/mods/survival-arena.hodmod`, made by `tools/make_hodmods.py --only survival-arena`), with
the watcher in `tools/hodlib/survivalarena.py` and the format in `docs/HODMOD_REFERENCE_FOR_AI.md` §10.2. Offline
tests: `tools/hodlib/test_survivalarena.py` (42). Still to do: the Level Editor's Survival layer (step 1), a loader
button to pick between several arenas (for now `loader_data/survival_arena.json`), and the game check (step 4).

Tags: **[code]** read from the guest instructions (`work/re/default_image.bin`, `tools/ppc.py`); **[data]** read
from the game's files; **[inferred]** reasoned, not proven.

## 0. Short answer

**Yes, with limits.** You can't add rows to a Survival stage list, because there isn't one. Survival always plays
the first stage in the game's stage list, and that is always the base game's `stage00_00` (Chapter 1's map). It reads
`data/stage/survival_set.dat` (and `_hard`) in place of that stage's own set file. That gives three routes, cheapest
first:

| Route | What players get | Needs |
|---|---|---|
| **A. Survival layout on Chapter 1's map** | own starts, items, gimmicks, even enemies, but Chapter 1's map and art | one `.hodmod` file overlay of `data/stage/survival_set.dat` (+ `_hard`); nothing new in the game |
| **B. Replace Chapter 1's map too** | a fully custom arena | overlays of `stage00_00`'s arc/hit/far/minimap files as well; Chapter 1 co-op then plays the arena too |
| **C. Point Survival at a Level Editor chapter** | a fully custom arena, Chapter 1 left alone | a Mod Loader watcher that swaps two pointers in the stage list while Survival is on (guest **data** write, like the time-limit mod); the arena package ships its own `survival_set.dat` |

None of them patches the exe or the runtime, and none needs the proxy. C is the one worth building. A is a small
first step that can ship on its own.

## 1. How Survival picks its stage **[code]**

- **Mode.** The game state (`0x82933588`) `+0xFB8` is the mode: 1 = co-op, 2 = Survival. Lobby code sets it from the
  session settings (`[game state +0x4B1C]`): byte `+4` = co-op, `+0x930` = Survival (`= !+4`). The writes are at
  `sub_8240F870` 0x8240F8CC/DC and `sub_82410AF8` 0x82410D2C/3C.
- **No stage choice is sent.** The session's chapter byte `+0x934` is `sub_82592710(list index)` (the chapter number)
  in co-op. In Survival it is written as **0** (`sub_82403560` 0x82403640-0x82403674, `sub_824047A0` 0x824048B4).
  The lobby also caps players at **6** (`sub_8240F870` 0x8240F91C-0x8240F944).
- **Index 0 is forced.** `sub_82593438(index)` starts a stage. Its code:

  ```
  82593464  lwz   r11, 0xfb8(r3)      ; mode
  82593470  addi  r11, r11, -2
  82593478  subfic r11, r11, 0        ; CA = (mode == 2)
  8259347C  subfe r11, r11, r11       ; r11 = Survival ? 0 : -1
  82593480  and   r3, r11, r30        ; index = Survival ? 0 : the chosen index (game state +0xFC3)
  82593484  stw   r3, 0xc(r31)        ; stage manager +0x0C = current stage index
  82593488  bl    sub_82592710         ; chapter of that entry -> +0x10 (BGM lookup etc.)
  ```

  The caller at `sub_82479998` 0x8247A158 passes `+0xFC3`. In Survival, that byte doesn't matter.
- **The stage list order.** `sub_82594168` builds the stage manager's list (`[0x8291D9C8] +0xCC/+0xD0`) from a map
  keyed by **package number**. The six built-in defs (`0x821040F8`) go in under key 0 with drive -1. Each mounted DLC
  package's `stageNN_def.dat` rows go in under key NN, through the drive list at `0x8291D9D4`. The list is then
  flattened in key order (0x825946A0-0x825947A4). So index 0 is always `stage00_00`. Packages are numbered 01-99,
  and a second key 0 can't be inserted into a `std::map`. (The "sorted by chapter" lists in `DLC_99_AND_HODPATCH.md`
  S3 are the chapter-select screen's own lists, not this one.)

## 2. What Survival loads **[code]**

The stage-load state of `sub_82592B18` (0x82592FAC-0x8259330C) takes `def = list[+0x0C]`. The prefix is the def's
package drive plus `:`, or nothing for the base game, followed by `data/`. It then loads the stage's own
`arc/<stage>_bg.arc`, `_fg.arc`, `stage/<stage>_far.dds` and `_hit.hit2`. Then it branches:

- co-op: `stage/<stage>_set_hard.dat` (slot 2,2) and `stage/<stage>_set.dat` (slot 2,1);
- Survival (`+0xFB8 == 2`, 0x82593210): `stage/survival_set_hard.dat` (0x821F3C90) and `stage/survival_set.dat`
  (0x821F3CAC), **with the same drive prefix**.

So Survival is "the list-index-0 stage's map, with a different set file". The set comes from **the same package as
the stage**. A DLC stage that sat at index 0 would get `DLCnn:data/stage/survival_set.dat` from its own package.
Route C relies on this. The time limit is 180 s and the time-out picks a winner (`TIME_LIMIT.md` §2).

No official DLC package carries a `survival_set.dat` **[data]**. Official Survival only ever had Chapter 1's map.

## 3. `survival_set.dat` **[data]**

It is an ordinary `SSD*` set file (`tools/hodlib/stage.py` `SetFile` parses both byte-exact):

| | `survival_set.dat` | `survival_set_hard.dat` |
|---|---|---|
| player starts | **6**, around (1816-2208, 1919-2159) px in mid-map, flags 0, mixed facing | 6 in a row at y 362, x 3104-3520 |
| 6 player floats | 1.0 each | 10.0 each |
| spawners / enemies | 0 / 0 | 0 / **1** (`fafni` at 3344, 350) |
| gimmicks | 128: 72 are byte-identical to `stage00_00_set.dat` (doors, shutters, moving floors, sluice/elevator/drawbridge switches, bells, gears, pendulums, fafniFloor), 23 more map gimmicks, and **33 `survivalItem`** | 101: the same map gimmicks + 6 `survivalItem` on the normal file's start points |

- `survivalItem` params (editor fields already exist, `editor.js` `survivalItem`): w0 = item, w1 = first appears
  after N s (float), w2 = comes back after N s (float, 0 or less = once). In the shipped file the items are mostly id
  0x37 at 30 s / 30 s. Five items sit in a row at (2000-2064, 2031) and come back after 500 s. There is one item on
  each start point (10 s / 30 s).
- So a Survival set holds the stage's interactive gimmicks again (the map file has none of them), the starts and the
  pickups. Enemies are allowed: the Hard file places one.
- The Hard file is picked by difficulty, the same way as a co-op stage's `_set_hard.dat` [inferred from the shared
  slot numbers].

## 4. What a Survival arena needs

- **Map:** any stage the Level Editor can build: hit2, rooms, art, minimap. There are no extra size limits beyond a
  normal stage [inferred]. Chapter 1's is 270x152 cells (4320x2432 px), 50 rooms.
- **Starts:** 6 (the lobby takes up to 6 players). Use flags 0, so none is gated by single/multiplayer bits. What
  happens with fewer than 6 starts isn't known: always write 6 (duplicates are fine; `stage00_02` repeats its own).
- **Items:** `survivalItem` gimmicks. They are the point of the mode, but nothing requires them.
- **No boss, no goal:** Survival ends on the timer or when one player is left. A boss or warp isn't needed [inferred:
  the normal file has neither].
- **Both files:** ship `survival_set.dat` and `survival_set_hard.dat`. Both are always loaded.

## 5. Limits

- **One arena at a time.** The game has a single Survival slot. Picking between arenas is a Mod Loader setting, not
  an in-game menu.
- **Online, everyone needs the same arena.** The host sends no stage (chapter byte 0), and each machine loads its
  own index 0. Players with different arenas, or one without the mod, load different maps [inferred]. Online play
  itself doesn't need matching mods (memory: no online mod restriction), but a shared arena must match. The Mod
  Loader's mod-list sharing covers this.
- **Route B costs Chapter 1.** Overlaying `stage00_00`'s files changes co-op Chapter 1 as well.
- **Route C changes the list while it is on.** While swapped, list index 0 is the arena. A co-op lobby opened then
  shows the arena where Chapter 1 was, and Chapter 1 sits in the arena's slot. The watcher swaps only while
  `+0xFB8 == 2` and swaps back after. The list is rebuilt by `sub_82594168` (DLC changes), which undoes the swap, so
  the watcher re-checks [inferred].
- **Chapter-keyed things** (BGM, score panel) follow the arena's chapter number, because `+0x10` is read from list
  entry 0. Whether Survival writes any per-chapter record isn't traced. It needs the game check.

## 6. Build plan (route C, with A as step 1)

1. **Editor: Survival layout mode** (Level Editor session). A level gets an optional "Survival" layer: 6 starts,
   `survivalItem`s and its own gimmick/enemy copy. `build_package.py` writes it as `data/stage/survival_set.dat` and
   `_hard` in the package, alongside the normal set files. A level check warns when there are not 6 starts or there
   is a boss or goal. The editor can already parse `stage00_00` and the shipped survival files for a "start from
   official" button.
   **Done:** the level's `survival` / `survival_hard` placements (top-level keys: no new level format), edited as two
   more modes next to Normal/Hard; Level settings > Survival layer (from the level's layout, from the game's own
   files, remove). `survivalarena.layer_blocks` / `layer_problems` / `official_layer`; the build refuses a layer
   without a start and leaves it out of Play's copy (never an arena). The "goal" check is a boss chest (treasureBox
   style 4), since opening it clears the stage. The Mod Loader's row picker writes `survival_arena.json`
   (`loader_state`, `save_choice`; POST `/api/survival_arena`). Tests: `tools/hodlib/test_survivallayer.py`.
2. **Route A, shippable alone:** an editor export makes a `.hodmod` with a file overlay of the two Survival files
   (on Chapter 1's map, `expect_sha256` of the shipped files). This uses the existing overlay system and needs no new
   loader code.
3. **Route C, Mod Loader watcher** (`hodmod.Session` thread, as in `TIME_LIMIT.md` §4). A setting "Survival arena:
   <installed chapter | official>". While the game runs, it reads `[0x8291D9C8]`, finds the arena's def pointer in
   `+0xCC..+0xD0` (the entry whose `+0x10` name is the arena's stage) and keeps entry 0 and that entry swapped while
   `[0x82933588]+0xFB8 == 2`. It restores the order when the mode leaves 2. It needs no code writes.
   **Done** as above. It writes only while `+0x0C == -1` (no stage running: the value `sub_82593438` checks before it
   starts one, and the stage end writes back). If the loader closes mid-Survival, the list stays swapped until the game
   is restarted, because it never writes under a running stage.
4. **Game check (needs the user's OK, on a copy):** with A, a solo Survival on the custom set (starts, items, timer,
   winner). With C, the arena map loads with its own set, the swap-back after Survival, then a co-op Chapter 1 still
   being Chapter 1. Then a two-player online Survival with both on the same arena.
5. **Last resort only:** if the swap proves racy (the list read before the watcher sees mode 2), the HoD proxy
   session could make the swap at `sub_82593438` instead. That is their call.

## 7. Open questions

- Which start each player slot takes, and what happens with fewer than 6 starts (not traced).
- How the winner and the "last one standing" end are decided (only the timer branch is read, `TIME_LIMIT.md`).
- Whether Survival writes per-chapter save records.
