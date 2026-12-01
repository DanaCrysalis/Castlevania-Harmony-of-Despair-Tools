# Release tests (HoD proxy session, 2026-11-24, from 16:39 KST)

The user asked "Are we ready to release?" and then said "okay lets test" (relayed by the plan session, daytime). Each test runs through COMPUTER_TEST_LOCK. The lock line was taken at 16:39 KST, expected end 18:39.

**Clock note:** this morning's two in-game checks (barrier offset, sub-weapon slot) took the lock when Python's clock read 05:33 KST. At 16:37 the clock read 16:37 KST. Either the system clock jumped, or that check ran in the daytime. Cause unknown.

## Setup

- **Game copy:** recomps\wrexxial\game_release, a fresh copy of the dev install made with work\nathan_spike\make_copy_release.py (logs, the editor bundle, user\cache and the proxy's runtime files left out). Never game_fresh_v060 or the dev install.
- **Dev install hash before:** 6102 files, 1f91ee43f5d18e1f (scratchpad hash_dev.py; the game data is compared by size and mtime).
- **Release kit:** work\release_kit, set up by work\release_kit_setup.py.
  - It holds a copy of the repo's current tools\ (working tree, including the plan session's uncommitted playerhost and cotmkit mark fix).
  - Its paths.json points at game_release.
  - Its tools\bin\hodproxy\dxgi.dll is the dev proxy (kit-local).
  - toolchain\ and recomps\wrexxial\{HarmonyRecomp, rexglue-sdk} are junctions to the repo's folders (the dev build profile for the player module).
  - **Do not Remove-Item -Recurse the kit:** take the junctions out with rmdir first.
- **Kit's Mod Loader:** port 8791, its own loader_data. The CotM ROM was given through /api/hodmods/resources/extract (the page's own call, with a path in place of the file dialog), for nathan and cotm-enemies. Both jobs finished.

## Test 1a: a Nathan save, then the mod off

- Nathan turned on through the kit's loader (◀ then Install) became HoDGameMod_63. The player module was built on Install (1.76 MB, 16:43) and its modules.txt line written.
- The Nathan item test level was installed as chapter 32 (work\release_tests\install_nathan_level.py).
- game_release's harmonyrecomp.toml got `mnk_mode = true`: the loader's Start launches without --mnk_mode, so the scripted menus need it.
- The game was started from the kit loader's Start (PID 1756) and the scripted menus reached stage31_99 as Nathan.
- All 22 chests opened: the save inventory holds all 20 cards. After the move to Death's arena the chapter ended: the Results screen shows Nathan, total score 40118.
- **About 17:05: the user came to the PC ("I am here", "tell me to test it"). They test by hand from here; the automation stopped.**

## The user's findings (hand testing)

1. **Apollo + Salamander: no explosion VFX.** The bomb is drawn, the blast isn't (user's screenshot: the Apollo and Salamander cards shown, chest room).
   - The module's code matches Dana's.
   - The generated header has kApolloBlast = frames 5507-5511 (kApolloBomb = 5503-5506).
   - The proxy logged 19 nathan-dss hooks (art in), and redirects are on (29 files).
   - Suspect: the art build's frames 5507-5511, or the blast list in nathan-dss.dat. Sent to the plan session (hodlib art build).
   - The plan session checked: the art and the data are fine (frames drawn, list 4 = 5507-5511).
   - **Cause found at run time (projwatch.py, while the user threw bombs):** the bomb (kind 2) never stops at the floor. It falls about 300 px through it (floor y 1184, blasts at y 1470-1540) and blasts at its 1.5 s life end, underground. So the blast is drawn, but out of sight. The user heard the explosion sound 322.
   - SweepTerrain → SolidTerrain → the game's 823C2340(x, y). Its PPC code: it reads the global 0x8291D918 (set in a stage), calls 823C3F30(mgr, x, y, 8, 0, 0), then 823C31D8. The final test needs bit 0x08 of the cell value, the water bit in our collision notes. So 823C2340 looks like a water query, not a solid one (Dana's SolidTerrain; nathanmodule is the proxy session's to fix).
   - The cells read at mgr+0x14 (200x80, 16 px) around Nathan's feet were all 0, so that array may not be the floor collision. Still open; the user was asked to try one bomb in base-game chapter 1.
2. **CRASH (17:06:08)** while the user played Nathan (the user: "It crashed/closed").
   - logs\crash_20261124_170608_1.txt: 0xC0000005 at exe+0xC5A53A reading guest address 0x0D370D4C (a stale pointer).
   - The stack (dev map, work\release_tests\mapsym.py): sub_823C4EC8 +0x9A ← sub_823C5098 +0x1340 ← sub_822417E0 ← sub_822BA5E0 ← sub_825BD7D0 ← sub_82607D20 ...
   - **Cause: the proxy (mine).** Dana's core installs the collision lock (823C4C40, 823C5098) and the request guard (823C4EC8) for every mod. core.json: "rejects stale or sentinel collision requests before the game's filter reads them (a Medusa Shield crash)". Our port gave them only to familiars and shield-rod, so a Nathan-only start ran without them.
   - **Fix:** features.h gives nathan-dss the same three hubcore entries (shared handlers, chained once). The dev build passes test_nathan 73/73 and test_hub 19/19; the release check is unchanged at 425472. It's in the kit's tools\bin\hodproxy (md5 613fc213) and goes next to the game at the next Start. **Committed dfe1695.** Not yet seen in game.
3. **DSS effect sounds added** (the user: "add them"; the plan session's bank 2a45c16 plus my module calls in dfe1695). The kit's tools were refreshed from the repo and its loader restarted.
   - The new bank was built at Start: VX_NATHN.xwb (out\ed5961e8b3113c57...) has 31 waves. In game (chapter 1), projwatch saw the module's cues reach the helper 82239218 with valid handles: S300 (cast), S322 (blast), S418. The 9 new pairs' cues weren't played in game.
   - ~~Loader cache issue~~ **Withdrawn:** the key's base already hashes VERSION + code_hash() (the converters, cotm_nathan_audio.py included). The new key is ed5961e8b3113c57; df02... was the old code's. I had looked before the restarted loader built anything. The bank is built at the next prepare/Start: check that VX_NATHN.xwb has 31 waves then. Deleting df02 did no harm.
4. **The bomb falls through floors everywhere, not just in our level.** Base-game chapter 1, about 17:30: thrown at y 2318 over the floor at 2352, blasted at y 2708.
   - **Cause: nathanmodule (mine).** SolidTerrain asked 823C2340, the whole-cell water query (bit 0x08). Dana's own Shield Rod notes say it answers bit 0x08 only and is never a floor.
   - **Fix:** 9cb2e3c, plus 5cb932d for a comment. SolidTerrain now uses the floor push 823C2D80 and the wall probes 823C2468/823C2720, as Dana's Shield Rod does. Test: the bomb blasts on a fake floor (65/65 pass).
   - It also affects the Serpent orb, the Diana + Golem ground wave and shot sweeps. **Not seen in game.**
   - The crash fix loaded in that run: the proxy logged nathan-dss with 22 hooks (was 19). No crash in the short run.
5. **Loader (the plan session's code):** twice, Start waited for the player module build, the build finished and the module was placed, and then the game was never launched, with no message. A second Start press launched it.

**About 17:38 the user said: "Do not launch the game, finish everything first to the best of your ability."** Game tests stopped and the lock was released. Review rounds on dfe1695 + 9cb2e3c + 5cb932d started (high + max).

Not done in game (needs a run): the new sounds by ear, the bomb on a floor after 9cb2e3c, rare card drops and the Hard boss chest card, Black Dog's aura, and the Catacombs items (small worms, laser, souls 116-118 and the Orb, Compendium). Saves were dropped by the user ("I dont care about saves").

## Reviews of today's Nathan and proxy fixes (offline, after "finish everything first")

8 rounds, high + max each; rounds 7 and 8 found no majors. Commits:
- dfe1695: the crash guard and the 13 cues
- 9cb2e3c: the floor push and wall probes in place of the water query
- 5cb932d: comment
- 2df60b4: the request guard SEH-probes 24 bytes of each request; the ground wave climbs; rain skips terrain for 0.5 s; platforms count only from above
- 8d7d500 and 18e3ce1: slopes; level shots fly up slopes again
- 6bb1569, 28f673f, 8d18c09 and 40e3035: projectiles spawned in terrain: young, centre inside, moving toward Nathan → free; an edge in terrain is ignored unless the step moves it deeper
- the test fix after them

75 module tests pass, and every proxy harness passes. The release proxy is unchanged at 425472.

**Confirmed from the generated game code (reviewers):**
- The crash read was `lwz r11,16(r4)` in 823C4EC8: the second request's +16, a stale pointer.
- 823C4C40 can reallocate the vector that 823C5098 walks, so the collision lock is the real fix and the guard is a second layer.
- The wall probes count bit 0x02 only, and flag 1 counts the solid part of ceiling slopes.
- The floor push counts bit 0x01, below a slope's surface.

**Accepted minors:** the Griffin spawner has no terrain check; a wave cast into a step up to 3 cells high pops onto it; level shots pass floor slopes; arcs cast up a slope die at spawn; familiar fire spawned 44 px or more deep in a wall; a Diana fireball appears past a thin wall when Nathan touches it; Saturn + attribute shots aimed 30° or more up with his back to a wall; per-frame clear 823C1CA0 unlocked (as Dana's).

**Still needs a game run (the user's OK first):** the bomb on a real floor; the 13 cues by ear; no crash; rocks and shots near walls and slopes; rare drops; Black Dog's aura; the Catacombs items. The kit (work\release_kit) has all of it, plus the loader's Start fix d0b2349.

## Test run for the user (2026-11-25, from 00:20 KST; the user: "Build the Catacombs enemies as a test level and launch the game. I will do Nathan's card tests")
- Lock taken 00:20 (expected end 01:50).
- CotM enemies turned on in the kit's loader (HoDGameMod_62). Its seven shot modules were built at Install, about 3 min.
- The Catacombs level was installed by work\release_tests\install_catacombs_level.py: chapter 31, package 9, stage09_99, id zz_catacombs_release. Custom enemies may only go in packages 9, 10 or 17-20. Its three enemy modules were added to hodmods.
- The Nathan item level stays chapter 32 (stage31_99).
- Started from the kit loader's Start (PID 45720). The proxy registered 11 modules (3 CotM enemies, 7 CotM shot modules, Nathan); nathan-dss has 22 hooks. The loader reports "all 2 of your chapters are in the game" (stage09_99, stage31_99).
- harmonyrecomp.toml in game_release has mnk_mode = true (keyboard and mouse on).
- **User finding (Catacombs):** the Skeleton Bomber's sprite is half in the ground, though it works. Memory: its position (1248, 1184) is on the floor (spawn 1500, 1184), so only the drawing is about 12-16 px low: the frame origins or the clone's draw offset. Sent to the plan session.
