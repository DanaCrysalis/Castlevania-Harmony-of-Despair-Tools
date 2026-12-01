# Handing the CVHDmods ports back to Dana

Dana (Discord: danacrysalis) gave permission to port the CVHDmods mods (Nathan, Familiars, Shield Rod, the two Glyphs
and the Catacombs CotM enemies) to the HoD Map Editor's Mod Loader and HoD proxy. This file lists what we found in his
code while porting and testing, so he can use any of it in CVHDmods. Everything here was found on **Wrexxial's
HarmonyRecomp v0.6.0**. An item marked *v0.6.0* may be correct on the build Dana worked on.

File references are to his repository (`CVHDmods-main/`), as downloaded for the port. Line numbers are from that
snapshot. "Ours" points at the port, in this repository.

Thank you, Dana. Almost all of this is small, and the ports run his designs as he made them.

---

## 1. Differences and bugs, with fixes

### 1.1 Nathan (`mods/nathan/src`)

| # | Where | What we saw | Fix (ours) |
| --- | --- | --- | --- |
| N1 | `nathan_uranus_guest.h:184`, `:224` (`SummonContact`, `UpdateSummon`) | *v0.6.0:* enemies (entities with type flag 4) keep their position at **+0x58/+0x5C**. +0x50/+0x54 is their spawn point and +0x60/+0x64 their target, while **+0x40/+0x44 holds 0** for them; it is the position only for players. Every enemy read (0, 0) in game, so Black Dog's aura and any target point were taken at the map's corner. | Read +0x58/+0x5C, with +0x40/+0x44 as the fallback when +0x58 is empty (`tools/nathanmodule/src/nathan_dss_guest.h` `EnemyPosition`; the proxy's `enemy_position` in `tools/hodproxy/nathan.h`). |
| N2 | `nathan_dss_guest.h:162`, `nathan_dss_damage.cpp:480` (`RefreshWhip`, the 8246F5C0 hook) | *v0.6.0:* the whip hit's damage is the **float at hit+0x110**, the same field `NativeHit` uses for the summons' colliders (`nathan_uranus_guest.h` `Float(base,hit+0x110,damage)`). The int at **hit+364 is 0** at every swing, so the held-spin scale (Griffin 63 %, Thunderbird 1 %) never applied. | Scale the float at +0x110. In game: 68.31 → 43 while spinning with Griffin, back to 68.31 after. |
| N3 | `nathan_dss_damage.cpp:744-760` (8246D8E8, Pluto + Manticore's half-cost sub-weapons) | Copying a 70-byte row on every table lookup, with a walk of the entity table each time, is a hot path. Measured in game: the sub-weapon's MP is taken **after** the native player update, not inside it. | Refund half of the MP spent, from the module's own player update: inside the native update, and again between updates (MP marked at the end of each update). Seen in game only on an artificial MP drop, not yet with a real throw. The difference: a throw that costs more than the MP left isn't allowed at half cost. |
| N4 | `nathan_dss_guest.h:126-129` (`Alive`) | `stats+308 == 0` is not death. Dana found this himself in Arma Custos (`glyphs/src/arma_custos.cpp:78`). | `Alive` = HP > 0. |
| N5 | `nathan_dss_guest.h:71`; `nathan_dss_damage.cpp:118, 164, 424` | `thread_local` variables. In our proxy a `thread_local` with a large DllMain crashed the game at boot, so the port keeps none. | `replaying` became a word in Nathan's own player block (+8176, outside `ResetProjectiles`' clear: it can run inside a replay). The heart, draw and weapon scopes became plain globals owned by the game thread (checked by thread id). |
| N6 | `nathan_uranus_guest.h:154-169` (`SummonHeal`) | It writes HP and calls the popup `82454000` itself. | The game's recovery `8244E268` (owner, f1 amount) gives the green number and the online sync record. |
| N7 | `nathan_dss_damage.cpp:45-78, 536-604` (hub handlers on 824823A0 / 824827F0) | Nathan's colliders pointed their prepare/attack methods at the shared exe functions, and an exe hook caught them by tag. | The methods point at two small guest stubs (`blr`) written into the free tail of the module's `.nathan` section (0x836EC160 / 0x836EC170). Their host bodies are Dana's two handlers in the module, so no exe hook is needed. In game: the Uranus summon's particles resolve through the stubs about 2400 times per summon. |
| N8 | `nathan_dss_damage.cpp:84-95` (82451AA8) and `:647-651` (82452658) | Not a bug, a confirmation. We tried to fold the DEF and attack multipliers into the module's vtable getters, but the exe adds terms **after** them: 82451AA8 = buff × (armour + c × (getter +0x314 + getter +0x2CC)), 82452658 = getter +0x30C + getter +0x2C4. Dana's exe-side placement is the right one. | Kept as hooks on the exe functions, as Dana's. |
| N9 | `nathan_dss_combinations.h:1-40` (`FindDssTarget` reading the Familiars mod's hurt-record table) | It depends on a table that another mod's exe code fills. | Walk the game's entity table (enemies: type flag 4, +23 clear) from the player update, with N1's position. In game: Saturn + Serpent's ghost spends MP only when an enemy is within 400 px. |

### 1.2 Familiars (`mods/familiars/src/alucard_familiar.cpp`)

| # | Where | What we saw | Fix (ours) |
| --- | --- | --- | --- |
| F1 | `:1450-1458` (the Faerie's fallback heal) | It writes HP (`stats+4`) and calls the popup itself. | The game's recovery `8244E268`. |
| F2 | The `SubmitContactHit` path | Dead code (nothing calls it). | Dropped. |
| F3 | A remote Sword Brothers event | It could wait on the familiars' lock from another thread. | `try_lock`: never a deadlock. Only the look on the other machine can be lost; the caster's machine applies the damage. |

### 1.3 Shield Rod (`mods/shield-rod/src/shield_rod.cpp`)

| # | Where | What we saw | Fix (ours) |
| --- | --- | --- | --- |
| S1 | `:972-978` (`Recover`) | It writes HP directly, then calls the popup. | The game's recovery `8244E268`. |
| S2 | `:309-313` (`MagicPower`) | It copies the game's magic rule (82533878). | Kept as a copy: SotN's spells have no skill row for 82533878 to read, so the rule itself is right (the same holds for Nathan's cards). |
| S3 | The Shield Rod's weapon sprite (`P_ARSW1B`) | *v0.6.0:* a DLC weapon's sprite is looked up in the package that owns its WEPN row, not in the package that adds the item. With the sprite elsewhere the rod drew Alucard's punch. | Serve `P_ARSW1B` inside the package that owns the row (package 02 here). |

### 1.4 Glyphs (`mods/glyphs/src`)

| # | Where | What we saw | Fix (ours) |
| --- | --- | --- | --- |
| G1 | `refectio.cpp:92` (`Alive`) | `stats+308 == 0` again (see N4), while `arma_custos.cpp:78` already says it isn't death. | HP > 0 for both glyphs. |
| G2 | `refectio.cpp:199-228`, `arma_custos.cpp:152-190` (`RequestLoad`) | Probing `DLC00:`…`DLC63:` for the cast sprite is fragile. | The sprite is served at a fixed `data/opd/skill/<rfx\|acx>/` path in the game's data root. |
| G3 | The two files | `EntityOf`, `PlayerOf`, `Local`, `Stats`, `Hash`, `Scratch`, `Resource`, `RequestLoad` and `DrawSprite` are copied between them. | One shared helper set. |
| G4 | `arma_custos.cpp:28` | Stale comment: Refectio's override "hands the call over", which the hub made obsolete. | Note only. |
| G5 | `arma_custos.cpp:305-329` | The status screen recovers the weapon value from the shown ATK and STR, which is approximate. | Kept as Dana's in the port for now; a suggestion: read the weapon's own attack, as `824519C8` does. |
| G6 | `refectio.cpp:427-430` (the heal over time) | It writes HP (`stats+4`) directly. | The game's recovery `8244E268` (whole HP, at most the room left). |

### 1.5 Catacombs (`mods/catacombs/src`)

| # | Where | What we saw | Fix (ours) |
| --- | --- | --- | --- |
| C1 | `poison_worm_module.cpp:120` | `thread_local g_spawning_child` (see N5). It belongs to the spawn route the port drops. | Removed with that route. |
| C2 | `poison_worm_module.cpp:133`, `cerberus_module.cpp:240` | Tuning files read next to the exe (`std::ifstream`). | Compiled-in constants holding Dana's final values (`beam_rotation_sign = -1`, `anim_bias = 0`, calibration off). |
| C3 | The `[pworm]` / `[cerb]` dumps | Diagnostic logging every frame or 600 frames. | Off by default, at most one line per event. |
| C4 | The shot modules (`dllshotCm068`, …) | Not a bug: confirmed in game that a cloned `dllshotRegionHuman` with its id word changed (`li r7,0x65` → `li r7,0x4068` in the info function, info +4) is registered by the boot scan as (11, 0x4068) and fires from a request. It draws only once its renamed sprite (`p_Cerbss.opd`) is in the package; without the file nothing appears. | None needed. |

---

## 2. What we changed by design (not bugs)

- **One package per mod, not in-place edits.** The Mod Loader installs each mod as its own package (or as overlays its
  proxy serves at run time), so no game or DLC file is rewritten and nothing needs a backup. Dana's tools write some
  Chapter 7 files in three folders with backups (`glyphs/mod.json:40`); the port serves its versions instead.
- **Made on the player's PC from their own copies.** The CotM, SotN and OoE art and sounds are built by the Mod Loader
  from the player's ROM, disc and game files; the mods carry Dana's builders (ported to Python), not the results.
  Nathan's and the Catacombs' modules are compiled on the player's PC (clone kit) from our ports of his C++.
- **Nathan's menu art.** His four menu textures are built from the player's own Simon pack with Dana's portrait and
  his mask (`hodlib/nathan_menu_art.py`), so no game image is shipped.
- **The card icon is shared.** The Enchanted row's card drawing (Dana's own, `core/art/equip_slot`) is one proxy feature
  (`card-icon`) used by both Nathan and Familiars; whichever mod is on turns it on (seen in game for Nathan and
  Alucard).
- **The Catacombs as a level, not a fixed DLC slot.** The chapter is a `.hodchapter` installed by the Mod Loader, with
  the CotM enemies as a game mod whose kit the chapter uses. Cerberus is a Legion clone in a clone slot (0x87900000), not
  at the bosses' shared base: seen in game as a stage boss (death, chest, clear).
- **Settings and tables as data files.** Values Dana compiled in (frame tables, item ids, costs) are read by the proxy
  features from data files the Mod Loader writes, so the numbers follow where the player's packages put things.
- **No exe or runtime changes.** The proxy (`dxgi.dll`) is the only native code next to the game. Dana's exe overrides
  became hub hooks on the same exe functions, or moved into the module (N7).

---

## 3. What we fixed or changed in your mods (2026-11-22 to 11-25)

What was wrong in the original or what we added, how it was fixed, where (in this repository) and whether it was seen
working in a game run: **yes** (seen working), **seen broken** (the original bug was seen in game; the fix is made and
tested offline, not yet seen), **no** (found in a review or by tests only). Commits are this repository's. The rows of
section 1 (N1-N9, F1-F3, S1-S3, G1-G6, C1-C4) are not repeated.

### 3.1 Nathan

| # | Your original | Our fix | Where | Commit | In game |
| --- | --- | --- | --- | --- | --- |
| R1 | **Terrain asked the water question.** `SolidTerrain` called 823C2340, which only answers bit 0x08 (water; your own Shield Rod notes say "never a floor"). Apollo + Salamander's bomb, the Serpent orb and the Golem ground wave never met a dry floor: the bomb fell about 390 px (about 350 px under the floor) and exploded underground at the end of its life (the "bomb card" bug). | The stage's own probes, as your Shield Rod uses them: the floor push 823C2D80 and the wall probes 823C2468/823C2720 (flag 1). Follow-ups: floors and one-way platforms stop only falling things; the ground wave climbs slopes; Apollo's rain passes ceilings for 0.5 s; projectiles spawned inside terrain move out without crossing walls; rocks don't freeze or sink. | `tools/nathanmodule/src/nathan_projectiles_guest.h` (`SolidTerrain`, `WallTerrain`, `SweepTerrain`), `nathan_dss_combinations.h` | 9cb2e3c, 5cb932d, 2df60b4, 8d7d500, 18e3ce1, 6bb1569, 28f673f, 8d18c09, 40e3035, 02337d0 | seen broken |
| R2 | (our port, not yours) **A crash with only Nathan on.** Your core puts the collision lock (823C4C40, 823C5098) and the stale-request guard (823C4EC8) on for every mod; our port had them only for Familiars and Shield Rod, so a Nathan-only game read a stale collision request in 823C4EC8. | The Nathan feature chains the same lock and guard; the guard also probes the 24 bytes it reads of each request, where yours checked only the address range. | `tools/hodproxy/features.h`, `hubcore.h` | dfe1695, 2df60b4 | seen broken; the fix loaded, a short run without a crash |
| R3 | **Nine of CotM's DSS effect sounds were missing** (of the attack pairs' effects, only the Apollo + Salamander blast, 322, was played; your bank's other DSS sounds were the cast, 300, and the summons, 349-354). | Found in CotM's code (each sound call inside its effect's state code, next to the effect's art); the Apollo timings come from running CotM's effect actors: 109 Diana + Golem; 207/208/224 Mars + Cockatrice/Griffin/Golem; 324 Apollo + Serpent and Black Dog; 326 Unicorn; 329 Manticore; 331 Griffin; 332 Thunderbird. The sound banks have 31 cues (your 22 + 9) and the module plays them from 12 new call sites at CotM's moments (Mars + Griffin's charge sound repeats at each charge level). | `tools/hodlib/cotm_nathan_audio.py` (`DSS_EFFECT_IDS`); `nathan_dss_combinations.h`, `nathan_projectiles_guest.h` | 2a45c16 (bank), dfe1695 (calls), 2df60b4 (timing) | partly: the 31-cue bank is built and the existing cast and blast cues reached the game's sound helper; the new cues not heard yet |
| R4 | **The Uranus summons were drawn cut off**: the creatures of summons 2-10 were clipped too (the Thunderbird lost its lower half). Your builder clips every frame from the first summon timeline to the last to the view (`visual_clip`, y ≤ 12), and the core frames of summons 2-10 lie between the timelines. | Only each summon's own timeline frames are clipped; the cores keep all their parts. | `tools/hodlib/cotm_dss_art.py` | 68eb579 | seen broken |
| R5 | The Pluto + Manticore half cost (N3) and (our port) the Tackle: with the refund, the Tackle's Martial Art cost was halved too, and with Pluto + Serpent it fired an extra sub-weapon (you discounted only the sub-weapon rows). | `BeginTackle` records what it paid, and both MP windows leave it out. The charge stays yours ((cost+1)/2): half of what was spent comes back, rounded so; on v0.6.0 a sub-weapon's MP is spent after the native update, so the refund is taken between updates (2dbef11, refined in db41842 and f2a4c83). | `nathan_tackle_guest.h`, `nathan_module.cpp` | 2dbef11, db41842, f2a4c83, 0dd4d13, 022ee03 | no (2dbef11's refund seen only on an artificial MP drop, not a real throw; the later refinements and the Tackle not seen) |
| R6 | Pluto + Serpent's second sub-weapon looked for the throw's MP drop inside the native update; on v0.6.0 a sub-weapon's MP is spent after it, so the extra never came. | Also detect the drop between updates, with the buttons and the pair marked at the throw. | `nathan_module.cpp`, `nathan_dss_combinations.h` | db41842, f2a4c83, 0dd4d13, 022ee03 | no |
| R7 | (our port, not yours) Black Dog's aura: in our proxy port an enemy without a position left the whole contact hook, which skipped the heal too. Your hook calls `SummonHeal` after `SummonContact` either way. | Skip only the aura record. | `tools/hodproxy/nathan.h` | db41842 | no |
| R8 | (our port, not yours) In our first port the attack multiplier (82452658) sat outside Arma Custos on the hook chain, so it also multiplied Arma Custos's STR bonus. In your hub (Arma Custos 10, Nathan 20, both working after `next`; a lower order works later) the bonus is added after the multiplier. | Ordered as yours: the bonus added after the multiplier. | `tools/hodproxy/features.h` | db41842 | no |
| R9 | Saturn's familiar shot and Uranus + Unicorn's heal read the stats without a null check. | Checked. | `nathan_projectiles_guest.h`, `nathan_uranus_guest.h` | f2a4c83, 0dd4d13 | no |

### 3.2 Catacombs (the CotM enemies)

| # | Your original | Our fix | Where | Commit | In game |
| --- | --- | --- | --- | --- | --- |
| R10 | **The Skeleton Bomber stood half in the ground.** Your builder draws its frames and body box 8 px below CotM's offsets ("Bat-based floor walkers rest 8 px above the floor"), and your module's `kFeet = 8` makes the same assumption, but the game keeps its position exactly on the floor (memory read in game: y 1184 = the floor). | No drop: CotM's offsets already put the feet at the origin (the hitbox moves up with the art). | `tools/hodlib/cotm_bomber_art.py` (`FLOOR_DROP`) | 731e6aa | seen broken |
| R11 | The Skeleton Bomber's explosion stayed on screen after the bomber died (until the room changed). Found with it in our review: the death could run twice. | The explosion ends with the bomber; the death runs once. | `tools/cotmmodule/` | 817c8f3 | no |
| R12 | (found in our review) Cerberus's preloads were keyed by the object's address, so a later Cerberus at the same address skipped them. | Keyed so a new Cerberus preloads again. | `tools/cotmmodule/` | dbbc5f1 | no |
| R13 | (added) Cerberus placed above the ground (at Legion's float height) hovered there. | He starts on the floor below his placement. | `tools/cotmmodule/` | dbbc5f1 | seen broken (the hover); the fix not seen (the test level was moved to the floor) |

### 3.3 Glyphs, Shield Rod, Familiars, Charlotte's triple jump

| # | Your original | Our fix | Commit | In game |
| --- | --- | --- | --- | --- |
| R14 | (our port, not yours) Glyphs: our proxy reads the glyphs' settings from a file the Mod Loader writes (yours build the numbers in), and read them with `sscanf %lf`, which follows the locale; a decimal-comma locale (German, French...) would turn the glyphs off. | A small locale-free number reader. | 279b6f6 | no (tested under a de-DE locale) |
| R15 | (our port, not yours) The glyphs' cast art checked memory with a `VirtualQuery` per access: about 80 ms a frame. | Raw accesses under SEH: 0.05-0.3 ms a frame. | 964dc39 | yes (60 fps, the art right) |
| R16 | (our port, not yours) Shield Rod and Familiars had the same per-access cost on their busiest paths. | SEH block checks. | 3e313b1 | yes (16.7 ms a frame, 60 fps, with the Sword familiar and three Iron Shield casts) |
| R17 | Charlotte's triple jump (your idea, our own code patch, credited first in the mod's author line and description): in our version 1 she lost her air jumps after leaving water. | Both air jumps come back after water (mod version 2). | 9a33457 | yes (2026-11-22, Wrexxial v0.6.0; not tried with the jump kick mod) |

### 3.4 Known, not fixed

- **Nathan's Tackle stops dashing after one refusal for lack of MP**: afterwards it takes the MP but never dashes.
  The logic is the same as yours (`nathan_tackle_guest.h`), so it is probably in the original too; the cause isn't
  found yet.
- The Skeleton Bomber's `kFeet = 8` (yours, kept in our port): the bomb left from, and the throw ranges were
  measured from, 8 px below where you meant, since the game keeps the bomber on the floor (R10). Fixed 2026-11-29
  (`kFeet` dropped in `sbomb_module.cpp`); not seen in game yet.
- Accepted in review (small): an arc cast facing up a slope ends at once; the Golem ground wave climbs onto a step up
  to 3 blocks high; Saturn's familiar shots aimed steeply up with Nathan's back to a wall are lost; a Diana fireball
  can appear past a thin wall Nathan touches; level shots go into floor slopes (as in yours).

For writing or fixing a `.hodmod` with your own AI, see `docs/HODMOD_REFERENCE_FOR_AI.md` (every field, rule and
error message) and `docs/MARKUP_AND_BUILD.md` (the guide).

---

## 4. Where to find the ports

- Nathan: `tools/nathanmodule/` (module C++), `tools/hodproxy/nathan.h` and `cardicon.h` (proxy), the Mod Loader's
  `nathan.hodmod`.
- Familiars, Shield Rod, Glyphs: `tools/hodproxy/familiars.h`, `shieldrod.h`, `glyphs.h`, with their `.hodmod` files.
- Catacombs: `tools/cotmmodule/` (module C++) and `tools/hodlib/moduleclone.py` (the clones).
- The design reviews: `docs/research/NATHAN_PORT.md`, `FAMILIARS_PORT.md`, `SHIELD_ROD_PORT.md`, `GLYPHS_PORT.md`,
  `CATACOMBS_PORT.md`.
