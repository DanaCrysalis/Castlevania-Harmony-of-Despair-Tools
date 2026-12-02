# Weapon index caps in the player modules (2026-12-02, Opus)

**Question (user, 2026-12-02):** dllShanoa skipped glyph-shot handling for any weapon index above 138 (fixed by glyphs
v9's five writes, `tools/make_hodmods.py` `SHANOA_GATE_WRITES`). Do the other 11 player modules, or the exe, have a
hard-coded cap like that, which would silently break a mod-added weapon (index ≥ 145, `ITEM_SLOTS_SPEC.md`)?

**Answer: no. Shanoa's gate is the only weapon-index cap.** The other modules compare the weapon index only with
single base weapons (or a pair) to pick a special motion or effect. A mod weapon gets the default path, which is the
character's normal swing for its weapon **type** (ctrl+320). The exe's weapon lookups use the tables' own row counts,
with no constant bound. No new code writes are proposed.

Everything here is [code]: read in the generated v0.6.0 sources (`recomps/wrexxial/HarmonyRecomp/generated/<module>/`,
the PPC listing in the comments). Nothing was tested in the game.

## 1. Method

- **Where the index lives.** The exe's attack request (entry 112) writes ctrl+608 (kind) and ctrl+312 (parameter).
  For kinds 0-1 (X/Y attacks) ctrl+312 is the **global weapon index** and ctrl+320 the weapon's **type**. For kinds 2-5
  it is the subweapon, soul, spell or glyph id instead. These offsets are the same in all 12 modules (shared base code;
  `charhost/SOMA_TEMPLATE_RE.md` §2.4, `MARIA_TEMPLATE_RE.md`).
- **Scan 1 (tainted).** In every function, a register loaded by `lwz rX,312(rY)` (and copies by `mr`) was followed
  until it was overwritten or a call cleared it. The scan listed each `cmplwi`/`cmpwi` on such a register with the
  branch after it, and any indexing use (`rlwinm`/`slwi`/`mulli`/`lwzx`/`add`) as a check for tables indexed by the weapon.
- **Scan 2 (untainted).** Every `cmplwi`/`cmpwi` with an immediate of 100-400, or 20-99 followed by an ordered branch
  (`bgt/bge/blt/ble`), in any register. This catches an index that arrives as an argument, as in Shanoa's leaf
  83251310. Compares found in 5 or more modules are shared base code and CRT; they were checked once (voice table
  bound 114, ctrl+600 vs 100, the CRT's errno, char-class and printf tables).
- **Control check.** On dllShanoa the scan finds all five `SHANOA_GATE_WRITES` sites (83251310, 832513A8 and the
  three attack states), so the method sees this kind of cap.
- Scan 1 found **no indexing use** of ctrl+312 in any module: no module has a table indexed by weapon index.
- Each hit was then read by hand: the branch targets, and what the fall-through (the "any other weapon" path) does.

A **cap** sends every index above N down a different path (Shanoa: above 138 → not a glyph-shot weapon). A
**specific-weapon compare** (`== 75`, `106..107`) picks a special motion for that base weapon. Every other index,
a mod's included, gets the normal path. A specific-weapon compare is harmless; the only loss is that a mod weapon
can't borrow that base weapon's special behaviour by being a copy of its row.

## 2. Per module

Guest addresses are the v0.6.0 module addresses (`hodmod.MODULES`). No writes are proposed, so no host rvas or
patterns were taken. If a write is wanted later, take them as `shanoa_gate_group()` does
(`module_library` + `func_bounds` + `find`).

### dllAlucard: no cap (specific weapons, type-driven)

ctrl+312 is read 24 times, ctrl+320 6 times. The attack states 83011AB8, 830122C8, 83012740 (one per state, same
code) and the helpers 83012070, 830118D0, 83011EC0, 83012C50, 83011858, 830115A0:
- `== 75` forces type 20. Indexes **106-107** (`> 105 && <= 107`) skip the type switch. Then each state switches on
  the **type** (ctrl+320): `< 3`, `3..8 / 11 / 15`, `10`, else. Inside each branch, the compares are equality
  with base weapons 6, 7, 10, 14, 16, 17, 25, 29, 32, 34, 57, 63, 64, 75, 109, 110, 111, 115, 120, 121, 135, 139,
  141, 142. The `cmplwi …,29 / bgt` and `cmplwi …,110 / bgt` are the compiler's binary-tree split of that switch,
  not bounds.
- The default of each branch is the type's generic motion (163/167, or 121/125 for types 3-8/11/15). 83012070 (the
  held-attack helper) returns at once for any index it doesn't list. 83011858 (vtable entry) returns 1 for every
  index except {7, 17, 34, 57, 110, 120, 121, 139, 141}.
- **Effect on index ≥ 145:** the generic swing for its type. A mod weapon needs a type Alucard's switch knows
  (its own base types); an unknown type takes the `else` path (generic 163/167).
- Not weapon compares: 83011390 / 83011418 / 830118B0 (state numbers 23-24, 64-69, 72-78, 162-166, 6-24, 258),
  83011510 (motion number).

### dllSoma: no cap (specific weapons, type-driven)

ctrl+312 is read 34 times. Attack states 830A15D8, 830A1BC8, 830A1FF0 and helpers 830A18D0, 830A19F8, 830A1F08,
830A22E0, 830A1210, 830A1430:
- Kinds 0-1 jump on the **type**: `type − 2 > 16` → default (byte table at 0x83092DA0, 17 entries). Each case then
  compares with base weapons 16, 135 (speed), 17, 25, 139 (special shot), 6-7, 10, 141-142 (`> 140 && <= 142`: a
  pair, not a bound), 66-72, 76.
- Defaults: the case's own motion (97/101, 109/113, 121/125, 133, 139, 145, 151, 157/161, 169-181, 187/191 by type)
  or, for an unknown type, 163/167.
- 830A1210 and 830A1430 are vtable predicates on fixed sets ({51, 52-54, 56, 58, 136} and {17, 67, 69, 70-72, 76,
  139}); any other index gets the default answer.
- Kinds 2-5 (souls) compare ctrl+312 with souls 28, 34: not weapons.
- **Effect on index ≥ 145:** the generic swing for its type.
- Not weapon compares: 830A2970 (`== 233`, current motion).

### dllJonathan, dllRichter, dllSimon, dllJulius, dllAxeArmor: no compares at all

ctrl+312 is only passed on: to the shared shot request (`bl` with r4 = index, r5 = 2), to exe vtable entry 1116, and
stored. Jonathan's ctrl+320 is compared only with type 1. Julius's 832E1650 / 832E21F0 compares (187-196) are motion
numbers (the return value of vtable +872).

### dllCharlotte, dllMaria, dllYoko, dllFuma: no cap

- Charlotte (831C16A0, 831C1920), Maria (834914D8 … 834917F8) and Yoko (834012C8, 83401518) compare ctrl+312 only
  under `kind 2..5`, so it is the spell / subweapon id (Charlotte 1, 3, 9, 17; Maria 4; Yoko 1-2), not a weapon.
  Their kind 0 path plays motion 73 with no index check.
- Fuma compares the weapon index with **144** only (`== 144`: 836412F0, 83641438, 83641668, 83641810, the charge
  behaviour of that base weapon); 83641358 / 83641738 compare 17 under kinds 2-5. A mod weapon gets the normal
  swing.

### dllShanoa (for reference): the one cap

The 121 / ≤132 / ≤134 / ≤136 / **≤138** chain in 83251310, 832513A8, 83251680, 832518D8, 83251BA0. Fixed by glyphs v9
(`SHANOA_GATE_WRITES`, 138 → 163). Her six `cmplwi r11,0xF` compares (Confodere 15, `charhost/SHANOA_TEMPLATE_RE.md`
§6.2) are specific-weapon compares, and that doc covers them.

## 3. Exe side

- **`8246D800`** (which package holds a row) and **`8246D8E8`** (row address): index < the base table's own count
  (table header +8) → base; else a search over the DLC tables' inclusive ranges `first..first+count−1`. The bounds
  are data, not constants.
- **`8246CA28`** (weapon art path): indexes **135-136 and 139-142** take no package prefix (official DLC rows whose
  art is in the base folder). These are exceptions, not a cap; every other DLC row, mod rows included, gets its
  package's prefix. The format is picked by character id (6 → `p_rap`, 2 → `ar/` by class from `8246C700`, else
  `p_wp`), not by index.
- An exe-wide scan for ordered compares against 143-146 found only loop counters (byte offsets stepping by 4) and
  one stack-local compare. None of them is a weapon index.
- In the game, weapon rows above the base table already work: Shield Rod at 0xA0 and Nathan's whips at 0x91-0x92
  (`ITEM_SLOTS_SPEC.md`).

## 4. Related, not weapons (for whoever adds spells or souls)

- Charlotte's voice picker 831C14F0 (vtable entry; kind 5 = spell): a jump table over spell ids **0..22**. Any spell
  above 22 gets voice 60 (default), so a mod spell is silent or generic, but it still works.
- Soma's 830A14D0 (kind 3 = soul): explicit soul ids up to 21, then 29/31. Other souls get the default.
  Both are cosmetic (voice) and outside this question.

## 5. Verdict

| Module | Weapon index cap | Proposed write |
|---|---|---|
| dllShanoa | **yes**: ≤ 138 chain, 5 sites | done: glyphs v9 `SHANOA_GATE_WRITES` (138 → 163) |
| dllAlucard | no (specific weapons; type switch) | none |
| dllSoma | no (specific weapons; type jump table) | none |
| dllFuma | no (`== 144` only) | none |
| dllJonathan, dllRichter, dllSimon, dllJulius, dllAxeArmor | no (no compares) | none |
| dllCharlotte, dllMaria, dllYoko | no (compares are spell / subweapon ids, kinds 2-5) | none |
| exe (`8246D800`, `8246D8E8`, `8246CA28`) | no (table counts; 135-136/139-142 art exceptions) | none |

**For mod authors:** a mod weapon behaves like a plain weapon of its **type** for that character. To get a base
weapon's special motion (Alucard's 75, 106-107, Soma's 141-142, Fuma's 144, Shanoa's Confodere 15), the module's
`== N` immediate would have to name the mod's index. The way to do that is the per-start `imm16` write proposed in
`SHANOA_TEMPLATE_RE.md` §6.2 (a). That is a feature, not a fix.
