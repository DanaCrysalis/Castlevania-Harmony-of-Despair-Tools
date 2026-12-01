# Glyphs port (Refectio + Arma Custos): design review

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


Status: research only (2026-11-23). No code written, no game run, nothing from Dana's repo executed: every fact
below is from reading the files cited. Dana's repo is `work/cvhdmods_dl/x/CVHDmods-main/` (shortened to `dana/`
below). Plan references are to `docs/research/CVHDMODS_PLAN.md` (§3 rule and bins, §4.3 recipes, §5.1 Glyphs, §8
phases). The parallel reviews `SHIELD_ROD_PORT.md` and `FAMILIARS_PORT.md` did not exist yet when this was written,
so the terms here are the plan's own: **M1** redirect, **M2** package (installed like a chapter by
`tools/hodlib/modpackage.py`, since Phase 0b was dropped: plan line 568), **M3** `.hodmod` memory patch, **M4** proxy
feature in the hub (`tools/hodproxy/hub.h`). Bins are the user's order: **1** game data, **2** memory patch, **3** the
game's own functions, **4** proxy (last resort).

---

## 1. Summary

- **Most of Glyphs is data already.** Both glyphs are DLC glyph rows cloned from Luminatio's row (official package
  07). Menu, MP cost, cast motion, Shanoa-only permission and chest drops are the game's own handling
  (`dana/mods/glyphs/README.md:3`, `tools/refectio.py:3-6`). That is bin 1: a package from `modpackage.py` plus
  two recipes (the glyph row and the chest rows).
- **Refectio's heal over time can't be done with data or a memory patch.** It needs a per-frame timer, and the game
  has no regen status to drive one (§4). Each part of a tick can call the game's own functions, though:
  - the amount comes from the spell formula `82533878` (Dana already calls it);
  - the HP is applied by the player heal `8244E268(owner, amount)`, which Dana found but didn't use
    (`dana/docs/reference/HISTORY.md:913`);
  - mastery comes from `8245D008`.

  So the proxy part is small: a cast trigger and a tick loop.
- **Arma Custos** has two possible routes:
  - **(A) as Dana has it:** a live STR bonus, using 4 hooks;
  - **(B) the game's own food-buff record:** use-item rows carry a duration and STR..LCK bonuses
    (`HISTORY.md:1176-1182`). Route B removes the STR and status-screen hooks, but the bonus is fixed at cast time
    and it shares the one food slot. **This is the user's decision** (§8, Q1).
- **Fewer hooks than Dana.** Dana uses 6 hooked guest functions (10 handler registrations). Our minimum:
  - Refectio: 2 hooks (`82487EF8`, `8244FFF8`);
  - Arma Custos: 4 hooks with route A, or 2 with route B;
  - with OoE art present: +1 shared draw hook (`824476B8`), registered only then.

  The skill preload hook `8248A690` is not needed at all (§5.2). Dana's own history shows Refectio cast and healed
  before that hook existed (`HISTORY.md:1146-1149` vs `1160`).
- **Arma Custos can be ported without the Catacombs package.** Its row, text, art, buff and mastery don't touch the
  Catacombs. Only its *drop source* (Cerberus's boss chest) is Catacombs data. Recommended: its own glyph package in
  the Glyphs mod. The Cerberus chest entry is added only when the Catacombs mod is on; otherwise a fallback chest
  (user's pick) is used (§7).
- **Fixes to Dana while porting** (§6):
  - one shared helper file instead of the duplicated helpers;
  - Refectio's "alive" test still uses the `stats+308` check that Dana already found cut Arma Custos short;
  - the code-drawn Refectio art is still generated when no ROM is given, although Dana's docs say it was removed;
  - the sprite load scans the `DLC00:`…`DLC63:` devices; a fixed path served by M1 replaces that scan;
  - the generated headers become feature data files.

---

## 2. Every change, sorted into bins

Columns:
- **Input** says where the bytes come from: *HoD* = the player's own Harmony of Despair files (base or official
  DLC); *OoE* = the player's own USA Order of Ecclesia ROM (optional resource); *Dana* = Dana's own numbers/text
  (carried in the mod, with permission).
- **Bin** is 1–4 as above.

### 2.1 Package 20 (Refectio)

Dana builds it in `dana/mods/glyphs/tools/refectio.py:125-144`, with contents listed in `mod.json:19-24`.

| Item | What it does | Bin, why | Our version | Input |
| --- | --- | --- | --- | --- |
| `000info/package20.dat` | package marker `PackageInfo\r\n` (`refectio.py:133`) | 1 | written by the loader (`modpackage.py` docstring: "000info/package<NN>.dat is written by the loader") | — |
| `data/item/glyphset_dlc20.dat` | GLYP table, 1 row, first global index 8 (item 0x815). Cloned from Luminatio. Changes: text 0/0 (+0x04/+0x08), element 0 (+0x10), power −60/−150 (+0x20/+0x22, negative heals), MP 40 (+0x28), rarity 4 (+0x3C); mask 0x20 and icon 26 checked (`refectio.py:97-111`) | 1: the game reads it as a table | new recipe **`glyph-row`** (a `table-rows` family member, §3). Input: official package 07's `data/item/glyphset_dlc07.dat`, pinned by sha256 (Dana searches every DLC table for the English name "Luminatio": `refectio.py:88-95`). Field values from the manifest. The file name carries the package number, so `modpackage.renumber` already renames it (`NUMBERED`, `modpackage.py:37`); the contents carry only the global index | HoD (row) + Dana (values) |
| `data/text/textres20_{de,en,es,fr,it,ja}.txrc` | name and description in groups 13/14 of a fresh 17-group txrc; key = sha256 of `refectio-20-<lang>` (`refectio.py:113-123`) | 1 | **carried files** (Dana's own text, no game bytes), built at author time by `make_hodmods.py` with our `hodlib/txrc.py`. Renumbered by `modpackage.renumber`. No recipe needed | Dana |
| `data/opd/skill/rfx/p_rfx00.opd`, `f_rfx00*.csr`, `c_rfx00.col` | cast rings (frames 0–11), attached plume (12–19), flecks (20–25), plume strips (26–105) (`refectio_fx.py:16-21`) | 1 (a sprite the game draws) | recipe **`nds-sprite-to-opd`**, mode `parts` (§3), from resources. Served by **M1 as a new file under the game data root** rather than inside the package, so the proxy loads a fixed `data/opd/skill/rfx/p_rfx00.opd` and never scans DLC devices (`refectio.cpp:213-239`). Present only when the OoE source is | OoE (texels, parts, palette) + HoD (`skill/rbc/p_rbc08.opd`, `f_rbc08.csr`, `c_rbc08.col` as the container template: `refectio_fx.py:226-235`) |

**Generated art without a ROM.** `refectio_fx.build_art(None)` returns `generated_art()` (`refectio_fx.py:215-217`),
and `build()` always writes it (`refectio.py:128,136`). So a no-ROM package *does* get a procedural sprite. Three
places disagree with that:
- `mod.json:23` and `README.md:12` say no art without the ROM;
- `HISTORY.md:1165-1169` says the stand-in was removed;
- the docstring (`refectio.py:37-41`) says the generated art *is* used.

The art is Dana's own (procedural, legal to ship), but the user rejected it in Dana's history. Q4.

### 2.2 Arma Custos rows (Dana: package 10, the Catacombs)

Dana adds these through `arma_custos.add_to_package()` (`dana/mods/glyphs/tools/arma_custos.py:220-244`), which
`dana/mods/catacombs/tools/catacombs_dlc.py:300-301` calls.

| Item | What it does | Bin, why | Our version | Input |
| --- | --- | --- | --- | --- |
| `glyphset_dlc10.dat` | GLYP table, 1 row, global index 9 (item 0x816), cloned from Luminatio. Text index 1/1 (index 0 is the Poison Worm soul), element 0, **power 0/0**, MP 80, rarity 4 (`arma_custos.py:70-82`) | 1 | `glyph-row` recipe as for Refectio, into **the Glyphs mod's own second package** (§7). Text index 0 there. Optional: put STR L1/Lmax (10/25) in the power fields so the numbers live in the row (Q5) | HoD + Dana |
| text, groups 13/14, index 1 | appended to the Catacombs chapter's `textres10_*` (`arma_custos.py:84-98`) | 1 | in its own package: **carried** txrc files, index 0. In the Catacombs package (if ever wanted): recipe `txrc-add` | Dana |
| boss chest `(9, 9, 2500)` | added to treasureBox type 4 in both of the chapter's set files (`arma_custos.py:101-109`, `229-231`) | 1 | recipe **`chest-rows`** (`table-rows` family) applied to the Catacombs package's set files, `enabled_if` the Catacombs mod is on. Fallback chest otherwise (§7, Q2) | Dana (entry) on Catacombs' (our) files |
| `data/opd/skill/acx/p_acx00.opd`, `f_acx00*.csr`, `c_acx00.col` | ring A 0–5, ring B 6–11 (tilted ±75°, squashed ×0.5), head poses 12–14 (`arma_custos.py:55-60`, `140-181`) | 1 | `nds-sprite-to-opd`, mode `compose` (§3); M1 new file under the game data root, as for Refectio | OoE (`so/p_rbc09.dat`, `sc2/f_rbc09.dat`, palettes at effect entry `0xF7EFC`) + HoD (`p_rbc08` template) |

### 2.3 Chest rows in Chapter 7 (official DLC package 01)

| Item | What it does | Bin, why | Our version | Input |
| --- | --- | --- | --- | --- |
| `data/stage/stage00_04_set.dat`, `stage00_04_set_hard.dat` | Refectio `(9, 8)` in the 5 purple chests (type 5, weight 300) and the boss chest (type 4, weight 1000), Normal and Hard (`config/refectio.json:23-28`). Inserted before Nathan's cards so the bytes don't depend on tool order (`refectio.py:191-216`, `HOD_MODS_INTEGRATION_REFERENCE.md:104`). Dana writes the installed files in place, with backups (`refectio.py:232-263`) | 1 | **M1 redirect** of package 01's two files, built by the **`chest-rows`** recipe from the player's own files (`expect_sha256` = official). Shared with Familiars' and Nathan's card rows (plan §9 risk 5): the recipe must put entries in a **canonical order** (familiar cards, then glyphs, then Nathan's cards: the reference line above), so the result is the same in any mod order. The chest counts are checked (5+1 per file, `refectio.py:243`) | HoD (files) + Dana (entries, weights) |

### 2.4 Hooks: refectio.cpp and arma_custos.cpp

Dana's registrations are at `refectio.cpp:599-602` and `arma_custos.cpp:440-445`. Addresses come from
`dana/core/runtime/hod_hooks.h:56-63`. Fingerprints are in §5.

| Hook (guest) | Dana's handler | What it does | Bin, why | Our version |
| --- | --- | --- | --- | --- |
| skill preload `8248A690` | Refectio order 10, Arma Custos order 20: consume (kind 3, index 8/9), request the effect sprite, return 1 (`refectio.cpp:559-569`, `arma_custos.cpp:400-403`) | load the art when the glyph is equipped | **dropped** | The only job is the art load. Refectio worked without this hook (`HISTORY.md:1146-1149`; the hook came with the art, `:1160`). Arma Custos already loads from the player update while equipped (`KeepLoaded`, `arma_custos.cpp:205-213`, `338`). Our version does the same for both, from a fixed M1 path |
| skill factory `82487EF8` | consume (3, 8/9): start the regen or buff, set launcher +0x9C "fired", return 0 (`refectio.cpp:573-581`, `450-482`; `arma_custos.cpp:404-412`, `267-289`) | the cast trigger: natively an unregistered DLC glyph index makes nothing and returns 0 (`refectio.cpp:16-20`) | **4**: there is no data hook for "this glyph was cast". A memory patch can't add a branch to new logic. The game's alternative (a DLC shot module registered for (3, 8)) would mean a new game module with our own code, which is worse (§4) | proxy: one handler per feature. It may run **after** `next()` (native returns 0 anyway), so neither feature has to consume. It keeps the launcher fired-flag write (Dana: one launcher fires once, `refectio.cpp:38-41`) |
| player update `8244FFF8` | after `next()`: Refectio tick / fx (order 30), Arma Custos timer / mastery / sprite load (order 20) (`refectio.cpp:584-589`, `484-516`; `arma_custos.cpp:414-419`, `332-360`) | the per-frame timer | **4** for the timer. Each action inside it is **3**: heal `8244E268` (proposed, see §4) or the HP write plus green number `82454000` (Dana), mastery `8245D008`, power `82533878`, sprite load `82486F58` | proxy, one handler per feature. Shared with Familiars (`dana/docs/HOOKS.md:66-72`) and already the hub's test hook (`tools/hodproxy/features.h:37`) |
| owner draw `824476B8` | after `next()`: Refectio rings, plume and flecks (order 20); Arma Custos head and ring (order 30) (`refectio.cpp:519-550`, `592-596`; `arma_custos.cpp:362-392`, `421-425`) | draws the art on a scratch copy of the body sprite through `823D2648` | **3 inside 4**: drawing is the game's own `823D2648`, but no game object owns the effect, so it has to be called from a hook | proxy, registered **only when the OoE art is present** (the feature's data says so); no art means no hook. Shared with Nathan, Familiars and Shield Rod (`HOOKS.md:98-102`) |
| status summary `8245D9A0` | Arma Custos order 20, after `next()`: STR +bonus at out+0x1C, each hand's ATK +(W/64+0.25)×bonus, with W *recovered* from the shown ATK (`arma_custos.cpp:311-330`, `427-431`) | shows the buff on the status screen | route A: **4**. Route B: **not needed** (food buffs are already in the stats object the screen reads) | route A: proxy, shared with Nathan and Shield Rod. Route B: none |
| attack value `82452658` | Arma Custos order 10: f1 += bonus (`arma_custos.cpp:433-437`, `291-303`) | adds the STR to the game's STR total, which physical attacks use (`824519C8`) | route A: **4**. Route B: **1+3** (a food-style record through player vtable +0x13C, as `8245B100` builds it) | route A: proxy (fingerprint known, §5). Route B: none |

### 2.5 The optional OoE art

| Piece | Dana | Our version |
| --- | --- | --- |
| Source | `--ooe <rom>` at build time (Refectio). Arma Custos *records the ROM path* in `modding/build/ooe/manifest.json` (`arma_custos.py:112-117`, `296-300`) | a `resources` source `{"id": "ooe", "kind": "nds-rom", "required": false, "accept": [{"game_code": "YR9E", ...}]}` (plan §4.3). Nothing records a path; the files are taken into the mod's resources folder (`tools/hodlib/resources.py:1-35`) |
| Files | `so/p_rbc05.dat` + `sc2/f_rbc05.dat`, SHA-1 pinned (`refectio_fx.py:23-31`); `so/p_rbc09.dat` + `sc2/f_rbc09.dat` (`arma_custos.py:61-65`) | `get: {"path": ...}` with sha256 (NDS reads by path: `tools/hodlib/dumps.py` `NdsRom.read_file`) |
| Palettes | follows the effect-table pointer at ROM `0xF7EBC` / `0xF7EFC` into ARM9 at run time (`refectio_fx.py:155-163`, `arma_custos.py:146-149`) | the USA ROM is fixed, so the author resolves the pointer **once** and the manifest takes `get: {"offset": <palette block>, "size": 68}` with sha256 (offset reads are allowed for ROMs: `resources.py:162-166`). No pointer-following code in the loader |
| Conversion | `refectio_fx.read_ooe_art` (parts kept, ring parts split by flip, mirrored page, 10 plume strips: `refectio_fx.py:167-212`, `94-104`); `arma_custos.ooe_art` (frames composed, rings tilted and squashed: `arma_custos.py:162-181`) | `make` step `nds-sprite-to-opd` with mode `parts` or `compose` (§3), written with our `hodlib/opd.py`, byte-checked against Dana's outputs (plan Phase 4) |
| Set code | — | the plan puts an optional source into the set code as `resources.ooe` (§4.3). The art is cosmetic only, so it should **not** split online lobbies (Q6) |

### 2.6 The generated headers

| Header | Dana's contents | Our version |
| --- | --- | --- |
| `refectio_balance.h` (`refectio.py:147-175`) | glyph index 8, ticks 20, tick seconds 1.0, sprite path and name, frame layout (ring A0/B0, wisp, fleck, smoke band starts and counts), 11 fx timing floats from `config/refectio.json:11-21` | **feature data** `refectio.json` in `HOD_FEATURE_DATA\refectio\` (`hub.h:6-8`, `data_path` at `hub.h:86`), written by the loader from the manifest's `features[].data`. The frame layout comes from the recipe's output, as a small side file it writes, so the two can't drift apart. Glyph index: the manifest's claim (§8 risk 3) |
| `arma_custos_balance.h` (`arma_custos.py:246-271`) | index 9, 60 s, STR 10..25, missing-HP ×1.5, Custos pair ×1.5 for items 0xBC/0xBD, mastery every 1.5 s, sprite, ring and head layout, head loop, offsets, opacity | `arma-custos.json` feature data, the same way. Route B needs only index, seconds and mastery. STR L1/Lmax can sit in the row's power fields (Q5) |

### 2.7 M3 (memory patches)

Checked; nothing in Glyphs fits bin 2:
- every number Dana changes is in a table (bin 1) or in Dana's own code (the generated headers);
- no game constant or branch is altered. The factory's "unregistered index returns 0" path is what makes Glyphs
  need code, and a 4- or 64-byte patch can't send it to new behaviour (`hodmod.py:56-61`).

---

## 3. Recipe kinds needed

Today `RECIPES = {"opd-append": "sprite-edit"}` (`tools/hodlib/hodmod.py:154`). Packages accept only carried files
and `res:` references (`modpackage.py` docstring, `parse` keys at line 59). Glyphs needs:

| Kind | Family (plan §4.3) | Used for | Input → output | Notes |
| --- | --- | --- | --- | --- |
| `glyph-row` | `table-rows` | both glyph tables | an official DLC table (`glyphset_dlc07.dat`, sha256-pinned) → a one-row GLYP table with `first_index` and named fields set (text, element, power L1/Lmax, MP, rarity) and checked (mask 0x20, icon 26) | the layout is in `refectio.py:11-22`: rows of 62 bytes at file +16, the game's row pointer at +20. Needs a **new package-file source**: a recipe output (from a game file) as a package file, i.e. `"add": {"data/item/glyphset_dlc20.dat": {"build": {...}}}`. Also a way to name an *official DLC package's* file as input (the overlay `expect_sha256` model, pointed at `<content>/<official id>/data/...`) |
| `chest-rows` | `table-rows` | Ch 7 chests (M1 overlay/redirect); Cerberus chest (Catacombs package file) | a stage set file → the same file with `(category, index, weight)` in every treasureBox of the listed types, existing own entries removed first, canonical order across mods, counts checked | the record walk is in `refectio.py:183-216` (it uses Dana's `nathan_card_drops.stage_records`); our `hodlib/stage.py` should own it. Must be idempotent and keep the other entries unchanged (Dana checks this at `refectio.py:244`) |
| `txrc-add` | as named | only if Arma Custos's text has to go into the Catacombs text | a txrc → plus strings appended at a set index in groups 13/14 | not needed with the recommended own package (carried text) |
| `nds-sprite-to-opd` | sprite converters | both arts | OoE sprite + page + palette block + HoD `p_rbc08` container → `p_*.opd`, `f_*.csr` (one or more pages), `c_*.col` + a layout side file | two modes: `parts` (Refectio: parts kept, ring A/B split by flip bit, mirrored second page, N strips per plume frame) and `compose` (Arma Custos: frames composed, cropped, rings tilted ±75° and squashed ×0.5, head frames kept). Built files go to M1 *new files* (`"new": true`, plan §4.3) |

All four are checked byte-exact against Dana's outputs from the same inputs (plan Phase 4, §8).

---

## 4. Can Refectio's heal over time be data or the game's own functions?

Each candidate checked:

1. **A DLC shot module registered for (3, 8)** (the way Globus, Acerbatus and Luminatio work: `HISTORY.md:1133-1138`;
   the factory falls back to the registry `82486AB0` → `8248E1C8`).
   - A clone of Luminatio's shot module (our clone kit) would make the cast native, but Luminatio is an attack: the
     clone would still need new code for a 20 s self-heal.
   - **Rejected**: a new game module with our own code is more than the proxy part it would replace.
2. **A negative-damage attack record on the caster** (how HoD heals allies: `HISTORY.md:913`).
   - **Rejected**: a player's own query skips records it owns (same line), so it can't heal the caster.
3. **A native status with duration** (`8244DCA0(owner, status, 1, f1 = duration)`: poison, curse, stone only,
   `dana/mods/catacombs/docs/CATACOMBS_NOTES.md:140`). No regen status is known. **Not available.**
4. **Food / use-item record** (duration + STR..LCK: `HISTORY.md:1176-1180`). This has stat bonuses, not HP over time.
   **Not available for Refectio** (it is for Arma Custos, route B).
5. **What does work: the game's functions for every action.**
   - Amount: `82533878(kind 3, index, handle, level)`, the same formula as Charlotte's Heal (`refectio.cpp:22-26`,
     `464-470`).
   - Healing: `8244E268(owner, amount)`, the game's own local-player heal (`HISTORY.md:913`), instead of Dana's
     direct HP write + `82454000` popup (`refectio.cpp:435-448`). Open: whether it shows the green number and caps
     at max HP (Q3). If it doesn't show the number, keep `82454000` for that alone.
   - Mastery: `8245D008(handle, 3, index)`, which includes the game's rate and the Master Ring
     (`refectio.cpp:503-513`).

**Verdict:** the timer is the only thing the game lacks. Refectio becomes:
- one factory handler (start: total = −power, ticks = N);
- one player-update handler (every `tick_seconds`, heal floor-difference amounts and award one mastery point).

That is about 60 lines of proxy code plus the optional draw. Dana's plume renderer is another ~200 lines
(`refectio.cpp:292-433`). It warps the game's render packet vertices (`packet+424`), which is the riskiest part of
the port. Option: draw the plume frames without vertex warping (Q7).

---

## 5. Proxy hooks needed (bin 4 only)

Guest addresses are from `dana/core/runtime/hod_hooks.h:56-63`. Host size and FNV-1a 64 for Wrexxial v0.6.0 are from
`work/proxy_spike/static/phase0c_out.txt` lines 22, 26, 30, 34, 43, 44: all "relocs:0 … OK", trampoline-safe (plan
Phase 0c).

| Guest | Role | Size, FNV-1a 64 | Refectio | Arma Custos A | Arma Custos B | Shared with |
| --- | --- | --- | --- | --- | --- | --- |
| `82487EF8` | skill factory (kind, index, owner handle, …, level−1 in r9; lr = `0x8246FC40` from the launcher) | `0x950`, `0x50C81F3FEC986804` | yes | yes | yes | — |
| `8244FFF8` | player update, f1 = frame seconds | `0xB60`, `0x9C97FCE4040584BC` | yes | yes | yes (mastery timer, art load) | familiars, hubtest |
| `824476B8` | owner draw | `0x2F80`, `0xB36FFF222A9B2629` | art only | art only | art only | nathan, familiars, shield-rod |
| `82452658` | STR total → f1 | `0x420`, `0xAC47593A9EAD8AB1` | — | yes | — | nathan |
| `8245D9A0` | status summary (character, out) | `0x2B00`, `0x51BAB8A207D70602` | — | yes | — | nathan, shield-rod |
| ~~`8248A690`~~ | skill preload | `0x580`, `0xBDEE17F457FC9FB9` | dropped | dropped | dropped | — |

Chain orders: keep Dana's relative order where both glyphs share a function (`HOOKS.md:66-102`, `119-121`,
`138-139`). The two glyphs never act on the same call, because each checks its own index, so their order doesn't
matter between them.

**Game functions the features call (bin 3), not hooked:**
- power `82533878`;
- heal `8244E268` (proposed) or green number `82454000`;
- mastery `8245D008`;
- sprite lookup `823D2520`;
- resource load `82486F58`;
- sprite draw `823D2648`;
- local player handle `8245CCE8`;
- for route B: the use-item path `8245B100` or player vtable +0x13C.

**Game data read:**
- entity manager `[0x8291D9F0]` (+0xAC/+0xB0);
- resource manager `[0x8291D920]`;
- owner +0x8 / +0x2C / +0x8EC / +0x8F0 / +0x924 / +0x930 / +0x9C8;
- player +0x58 (stats) / +0x250;
- stats +4 / +16 / +28 (`refectio.cpp:82-104`, `arma_custos.cpp:80-110`, `239-253`).

**The hub can't do two things yet** (`hub.h` has neither, and Shield Rod and Familiars need them too):
- **(a) calling a guest function** from a handler: find the host function by guest address (the hub already uses
  the dispatcher's `GetFunction` at boot: `hub.h:12`) and call it with a copy of the context;
- **(b) a small block of guest memory** for the scratch sprite and path string (Dana: `SystemHeapAlloc`,
  `refectio.cpp:171-181`).

**Feature ids:** `refectio` and `arma-custos` (plan §3 M4), in one proxy source `glyphs.h` with shared helpers.

---

## 6. Where we do better than Dana

1. **One helper set.** These are copied verbatim between the two files:
   - `EntityOf`, `PlayerOf`, `Local`, `Stats`, `Hash`, `Scratch`;
   - `Resource` and `RequestLoad` (sprite lookup);
   - `DrawSprite`.

   Compare `refectio.cpp:76-104`, `166-275` with `arma_custos.cpp:76-110`, `138-238`. We share them.
2. **Death test.** Refectio's `Alive` also requires `stats+308 == 0` (`refectio.cpp:101-104`). Dana found that this
   field is *not* death and that it cut Arma Custos short (`arma_custos.cpp:99-104`). Use HP > 0 for both.
3. **No DLC device scan.** `RequestLoad` probes `DLC00:`…`DLC63:` through the VFS (`refectio.cpp:221-228`,
   `arma_custos.cpp:183-190`). The proxy has no VFS, and a scan is fragile anyway. Serving the sprite by M1 as a new
   file at `data/opd/skill/<rfx|acx>/` (game data root) makes it a fixed `data/...` path.
4. **No preload hook** (§2.4). The load happens from the player update while the glyph is equipped, with a bounded
   retry (Arma Custos's `KeepLoaded` logic, `arma_custos.cpp:203-213`).
5. **The heal through the game's function** `8244E268` (§4), if Q3 confirms it.
6. **Numbers in data:**
   - the headers become feature data, and the frame layout comes from the recipe;
   - optionally Arma Custos's STR range goes in its row (Q5).
7. **The status screen without reverse arithmetic.** Dana *recovers* the weapon value from the shown ATK and STR
   (`arma_custos.cpp:305-329`), which is approximate. Route B makes it native. With route A, the hook can at least
   read the weapon's own attack, as `824519C8` does, instead of solving for it.
8. **No in-place edits or backups.** Dana writes the Ch 7 files in three folders, with backups
   (`mod.json:40`, `refectio.py:232-263`). We use M1, so nothing is written.
9. **Stale comment.** `arma_custos.cpp:28` says Refectio's override hands the call over. That has been obsolete
   since the hub (`README.md:23`). It doesn't matter for us; noted for the hand-back.

---

## 7. Arma Custos without the Catacombs package

**Yes.** What depends on the Catacombs:

| Piece | Depends on the Catacombs? |
| --- | --- |
| glyph row (index 9, item 0x816) | no: global index; a GLYP table in any package (`modpackage.py` docstring: glyphs use global indexes) |
| text | no: index 1 only because the Catacombs text already holds the worm soul at 0 (`arma_custos.py:10-11`) |
| art | no (OoE resource) |
| buff, mastery, Custos pair | no (items 0xBC/0xBD are official package 04 weapons: `HISTORY.md:1175-1176`) |
| drop source | **yes**: Cerberus's boss chest is in the Catacombs set files (`arma_custos.py:229-231`) |

**Options:**
- **(a) Recommended: a second package in the Glyphs mod** (`modpackage` allows up to 4 per mod,
  `modpackage.py:32`). It holds `glyphset_dlcNN.dat` (index 9) and its text. A package can't hold two
  `glyphset_dlcNN` files, and every known DLC table has exactly one row (`refectio.py:92` asserts that). So a
  separate package is the proven layout.
- **(b) Both rows in one GLYP table** (row count 2, first index 8). The header supports it (`refectio.py:11-12`), but
  it was never tried with a DLC table. A spike would settle it. It also ties Arma Custos to Refectio.

**Gaps in the index range are fine.** Index 9 without 8 (Refectio off) is like owning official package 07 (index 7)
without package 03 (index 6), which the game already handles.

**Drop source:**
- with the Catacombs mod on: `chest-rows` on its set files (a recipe on another mod's package file, ordered after
  it);
- otherwise: a fallback chest the user picks, for example an official boss chest via M1 (Q2).

**Two .hodmods or one?** `modpackage.parse` has no `enabled_if` per package (`modpackage.py:59`). Two .hodmods
(`glyph-refectio`, `glyph-arma-custos`) map one-to-one onto Dana's two runtime switches (`mod.json:7-10`) with no new
format. Alternatively, add `enabled_if` to packages.

---

## 8. Risks and open questions

**Risks:**
1. **Per-build fingerprints.** 5 hooks, all shared with other features: a new Wrexxial build switches the features
   off until they are re-fingerprinted (plan §9 risk 1).
2. **Prerequisite DLC.** The glyph rows need official package 07 (Luminatio's row), and Refectio's chests need
   package 01 (Ch 7). Without 07, nothing builds; without 01, Refectio has no drop. The loader has to say so in the
   "needs files" status. (Dana's installer requires Chapters 7, 8 and 11: `HOD_MODS_INTEGRATION_REFERENCE.md:197`.)
3. **Global indexes.** Glyph indexes 8/9 and items 0x815/0x816 are global and stored in saves. They must stay fixed
   (never assigned on the fly like package numbers), and the loader needs a claims check so that two mods can't take
   the same glyph index (Dana's `claims`, `mod.json:51-54`).
4. **Shared stage files.** The Ch 7 set files are also edited by Nathan's and the Familiars' card rows. Without a
   canonical order in `chest-rows`, the result depends on mod order and the sha256 checks fail (plan §9 risk 5).
5. **Draw code inside the render packet.** Refectio's plume edits vertices of the packet `823D2648` returns
   (`refectio.cpp:404-429`). That layout is unverified, and the proxy must not crash the game if it differs. Guard
   it or simplify (Q7).
6. **Proxy limits.**
   - No `thread_local` (memory note).
   - Dana uses `std::mutex` / `std::recursive_mutex`. The recursion exists only because `REXLOG` inside `Cast`
     calls `StrengthBonus` (`arma_custos.cpp:285`); restructure and use one critical section.
   - Heap state only.
7. **OoE content.** The built art is OoE art. It stays in the loader's data folder and is never packed or shared
   (plan §9 risk 7). The packer exclusion covers M1 new files from resources.
8. **Online.**
   - The rows must match on both machines (`online: "same-set"`).
   - Only the caster heals or buffs, and HP syncs from there (`refectio.cpp:31-33`).
   - Route A's STR exists only on the caster's machine. Damage is computed there, so that is fine (as in Dana).

**Open questions (for the user, or a spike):**
- **Q1 (decided 2026-11-23: route A, Dana's live STR).** Arma Custos route A (Dana's live STR, 2 extra hooks) or B (the game's food record: fixed at cast, shares
  the food slot, native status screen and stat-up popup)?
- **Q2.** Arma Custos's drop when the Catacombs mod is off: which chest, and at what weight?
- **Q3 (spike).** Does `8244E268(owner, amount)` show the green number and cap at max HP? And does a heal through it
  sync online as Charlotte's Heal does?
- **Q4 (decided 2026-11-23: Dana's procedural art).** Refectio without the OoE ROM: no effect (user's earlier choice in Dana's history), or Dana's procedural art,
  which the current code still builds?
- **Q5.** Put Arma Custos's STR range in its glyph row's power fields (read with `8246E440` / `82533608`,
  `HISTORY.md:1141-1142`)? Spike: does the glyph menu show power for glyphs, and does a non-zero power change
  anything when no object is made?
- **Q6.** Keep `resources.ooe` (art-only) out of the online set code?
- **Q7.** Refectio's plume: keep Dana's vertex warping, or draw the strips straight?
- **Q8 (spike).** Does a two-row DLC GLYP table load? Only matters for option (b) in §7.
- The plan (§5.1) says the rows clone "HoD's own Ch 11 glyph table". Dana's tools find Luminatio in package 07
  (`HISTORY.md:1133-1134`). Confirm that package 07 is Chapter 11 in our package table before writing the recipe's
  input.
