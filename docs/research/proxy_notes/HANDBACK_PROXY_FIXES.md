# Fixes to Dana's mods, from the HoD proxy session (for DANA_HANDBACK.md)

Everything in tools/hodproxy (the proxy features) and tools/nathanmodule (Nathan's module code). Games and versions are Wrexxial's HarmonyRecomp v0.6.0.

"In game" says whether the fix was seen working in a game run:
- **yes**: seen working in a game run.
- **seen broken**: the original bug was seen in game; the fix isn't confirmed yet.
- **no**: offline tests or review only.

The 2026-11-25 hand-test run had every fix below. The user reported the Skeleton Bomber, the Uranus summon art and the Tackle from it, but nothing yet about the bomb, the new sounds or crashes.

## Nathan

| # | Dana's original | Our fix | File | Commit | In game |
| --- | --- | --- | --- | --- | --- |
| 1 | Enemies were read at +0x40/+0x44. On v0.6.0 that is 0 for enemies, whose position is at +0x58/+0x5C. Black Dog's aura and every target point used the map corner. (Handback N1) | Read +0x58/+0x5C, falling back to +0x40 | nathan_dss_guest.h EnemyPosition; proxy nathan.h enemy_position | 2dbef11, f1eda4a | yes (enemies found; the barrier and Saturn + Serpent use them) |
| 2 | The whip hit's damage was taken as the int at hit+364, which is always 0, so the held-spin scale never applied. (N2) | Scale the float at hit+0x110 | nathan_dss_guest.h RefreshWhip | 2dbef11 | yes (68.31 → 43 while spinning with Griffin) |
| 3 | Pluto + Manticore's half-cost sub-weapons came from a 70-byte row copy on every table lookup, an exe hook on a hot path. (N3) | Refund half of the MP spent (Dana's (cost+1)/2): inside the update, and between updates through an MP mark | nathan_module.cpp | 2dbef11; refined in db41842, f2a4c83 | no: seen only on an artificial MP drop in the 2026-11-24 DSS run, no real throw (an earlier "Bible 13.7 → 6.7" claim had no measurement behind it) |
| 4 | (found while porting) With the refund approach, the Tackle's Martial Art cost was also halved, and with Pluto + Serpent it fired an extra sub-weapon. Dana discounted only the sub-weapon rows. | BeginTackle records what it paid (kTackle+20), and both MP windows subtract it | nathan_tackle_guest.h, nathan_module.cpp | 0dd4d13, 022ee03 (test) | no |
| 5 | Pluto + Serpent's second sub-weapon looked for the throw's MP drop inside the native update. On v0.6.0 a sub-weapon's MP is spent after it, so the extra never came. | Also detect the drop between updates (the same mark), with the buttons and pair marked at the throw; Alive checked | nathan_module.cpp, nathan_dss_combinations.h | db41842, 0dd4d13, 022ee03 | no (the slot rule was checked in game: Y+Up+B threw from the up slot) |
| 6 | **Terrain was the water query.** SolidTerrain asked 823C2340, which only answers bit 0x08 (water). Dana's own Shield Rod notes say "never a floor". So Apollo + Salamander's bomb, the Serpent orb and the Golem ground wave never met a dry floor. The bomb fell about 300 px and exploded underground at its life end (the "bomb card" bug the user saw). | The stage's own probes, as his Shield Rod uses them: floor push 823C2D80, walls 823C2468/823C2720 (flag 1). Follow-ups in 8 review rounds: floors and one-way platforms stop only falling things; the ground wave climbs slopes; Apollo rain passes ceilings for 0.5 s; projectiles spawned inside terrain move out without crossing walls; rocks don't freeze or sink | nathan_projectiles_guest.h SolidTerrain / WallTerrain / SweepTerrain, nathan_dss_combinations.h ground wave | 9cb2e3c, 5cb932d, 2df60b4, 8d7d500, 18e3ce1, 6bb1569, 28f673f, 8d18c09, 40e3035, 02337d0 | seen broken (the bomb fell through in chapter 1 and in our level); the fix no |
| 7 | **Crash with only Nathan on.** Dana's core puts the collision lock (823C4C40, 823C5098) and the stale-request guard (823C4EC8) on for every mod; our port had them only for Familiars and Shield Rod. The crash was a stale request read in 823C4EC8 (its list reallocated by another thread). | nathan-dss chains the same lock and guard; the guard also probes the 24 bytes it reads of each request (SEH), where Dana's checked only the address range | proxy features.h, hubcore.h | dfe1695, 2df60b4 | seen broken (the user's crash); the fix loaded in game (22 hooks), short run without a crash |
| 8 | (added) Nine of CotM's DSS effect sounds were left out: Apollo with Serpent, Manticore, Griffin, Thunderbird, Unicorn and Black Dog; Mars with Golem, Griffin and Cockatrice; Diana with Golem. | 13 Sound() calls at CotM's moments (from the plan session's trace); the bank has 31 cues (plan, 2a45c16) | nathan_dss_combinations.h, nathan_projectiles_guest.h | dfe1695, 2df60b4 (timing fixes) | partly: the bank is built (31 waves) and the cast/blast cues reached the game's helper; the new cues not heard yet |
| 9 | **Our port's bug, not Dana's.** Black Dog's aura: an enemy without a position left the whole contact hook (our f1eda4a), which skipped the heal too. | Skip only the aura record | proxy nathan.h contact | db41842 | no |
| 10 | **Our port's bug, not Dana's.** In Dana's hub a lower order is outermost, so Arma Custos (10, works after next) adds its bonus after Nathan's multiplier (20). Our first port put Nathan at 20, outside Arma Custos at 61, so the multiplier also multiplied the STR bonus. | Order 62, inside Arma Custos's 61: Dana's relative order | proxy features.h | db41842 | no |
| 11 | Saturn's familiar shot and Uranus + Unicorn's heal read stats without a null check. | Checked | nathan_projectiles_guest.h, nathan_uranus_guest.h | f2a4c83, 0dd4d13 | no |
| 12 | Earlier port findings N4-N9 (Alive = HP > 0, no thread_local, SummonHeal through the recovery 8244E268, module stubs instead of exe hooks, X2/X3 kept on the exe, the DSS target from the entity table) | as the handback tables say | | 8266727, a6a27f2 and earlier | as listed there |

## Glyphs (Refectio, Arma Custos)

| # | Dana's original | Our fix | Commit | In game |
| --- | --- | --- | --- | --- |
| 1 | **Our port's bug, not Dana's.** Our settings reader used sscanf %lf, which follows the locale; a decimal-comma locale turned the glyphs off. | A small locale-free number reader | 279b6f6 | no (harness under a de-DE locale) |
| 2 | (port) The cast art's memory checks cost about 80 ms a frame (a VirtualQuery per access). | SEH raw accesses: 0.05-0.3 ms a frame | 964dc39 | yes (60 fps, the art looks right, user) |
| 3 | Handback G1-G6: Alive, the fixed sprite path, shared helpers, the heal through the recovery | as listed there | 125716d, 91091cf | yes (heal and buff logged in game, 2026-11-23) |

## Shield Rod and Familiars

| # | Dana's original | Our fix | Commit | In game |
| --- | --- | --- | --- | --- |
| 1 | (port) The same per-access VirtualQuery cost on their busiest paths (colliders, sprite draws) | SEH block checks | 3e313b1 | no (not measured in game) |
| 2 | Handback S1-S3 (heal through the recovery, the magic rule kept, the rod's sprite in the package that owns its WEPN row) and F1-F3 (Faerie heal through the recovery, dead SubmitContactHit dropped, try_lock for a remote Sword Brothers) | as listed there | 7108229, 814ceb8 | yes for the effects (2026-11-23 item test); the rod swing after the sprite move (user) |

## Not mine

- **Catacombs:** the CotM enemies' modules, art and the floor placements are the plan session's (cotmmodule, hodlib). The proxy side is only the modules.txt list for the seven shot modules (97aac84) and the marks (9af5ad6): infrastructure, not fixes to Dana's code.
- **Charlotte's triple jump:** a game mod (hodmod code patch), not the proxy.

## Known, not fixed (user: "Just keep track of the bug for now, we need to release")

- **Nathan's Tackle stops dashing after one refusal for lack of MP.** Afterwards it takes the MP but never dashes. The logic is the same as Dana's (nathan_tackle_guest.h), so it is probably in his original too. Cause not found. work/release_tests/tacklewatch.py is ready to log it in game.
- **Small terrain limits accepted in review:** an arc cast up a slope ends at once; the ground wave climbs onto a step up to 3 cells high; Saturn + attribute shots aimed steeply up with Nathan's back to a wall are lost; a Diana fireball can appear past a thin wall Nathan touches; level shots go into floor slopes (as in Dana's).
