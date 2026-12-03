# Online co-op report, 2026-12-04: "The Moonlight Within", Cerberus, boss chest, lag

A tester's report (both players on HoD Tools 0.6.1, passed on by the user on 2026-12-04, trimmed):
co-op has lag spikes here and there compared with the game's own online play. In "The Moonlight Within", Cerberus did
not appear on the tester's side. On the other player's side it appeared but died in about 3 hits. The boss chest was
there from the start of the stage. Survival stage 1 (Hard) worked with no lag.

Labels: **[code]** read in the recompiled game code or our sources; **[game]** seen in one of our game tests;
**[inferred]** follows from those but not seen; **[open]** only a two-player run can settle it.

## 1. Summary

- **The chapter:** "The Moonlight Within" is chapter 14, the Catacombs. A stage designer made it in our Level Editor,
  and Dana (danacrysalis) added three Circle of the Moon enemies (`CATACOMBS_PORT.md` §1). Cerberus is the boss. It is
  a clone of Legion's module (`DLL_Cerbs`, template `DLL_Region`).
- **What the tester ran:** the 0.6.1 package's `cotm-enemies` mod (version 4, scripted). The first 0.6.1 archives
  carried Dana's five mods by mistake. They were repacked without them on 2026-12-03, and main dropped them in 72559a4,
  which came after the 0.6.1 release. In version 4, Cerberus, the Poison Worm and the Skeleton Bomber are Lua scripts
  that replace their templates' think (`"think": "instead"`). The CHANGELOG says this build was "not tried in the
  game as shipped".
- **Not caused by tonight's two bugs.** In 0.6.1 these were not in play:
  - The hub decoder bug (fixed in 0017435) only hit the hooks added in 563c379 on 2026-12-04, which were enemySwitch
    and warpMirror.
  - The missing `boss_rules.txt` (fixed in c4d75de) belongs to the boss rules from 5cf44c8 on 2026-12-03.
  - Neither existed in 0.6.1, and the Catacombs uses neither feature.
- **Main finding:** an enemy script with `think = instead` runs its own AI separately on **every** machine, and nothing
  keeps the copies in step. Section 2 explains why. That is the likely root of the Cerberus and chest symptoms. The
  low HP is most likely a separate problem in the mod's data (section 3a, item 3) that happens offline too.

## 2. How the game runs DLC enemies online, and what an `instead` script changes [code]

- The stand-in's think wrapper `sub_82252E88` first calls `sub_82254F80`.
  - That function asks `sub_82441B00` (the host check).
  - It passes the answer (0 on a non-host, else the value of `sub_82441F48`) into the module's slot `vt+344` (s86).
  - So every DLC module is told whether it runs on the host [code; what the passed value means is inferred].
- Later in the same wrapper (`0x822539C4`) the module's think, s7 `vt+28`, is called with no host gate. Every machine
  runs every DLC enemy's think, and the module's own code splits the work:
  - the host decides and sends boss-AI messages (type 10, `ONLINE_SYNC_AND_DESYNC.md` §1.2);
  - the others apply those messages.
- The HoD proxy's think thunk (`features.h` `behaviour_enemy_think`) has no host check. With `instead`, the template's
  think never runs while the enemy lives, so Legion's host/guest split and its type-10 messages are gone. Each machine
  runs its own Lua Cerberus:
  - it wakes for whoever is near on that machine;
  - it walks and leaps after that machine's target;
  - it rolls `hod.rand` with its own state, which is not synchronised by design.
  - So Cerberus's position and attacks differ between the machines.
- What stays shared:
  - **HP deltas:** the attacker's machine applies the hit and sends type 3, keyed by net id.
  - **Deaths:** type 9 calls the death on every machine.
- The boss chest [code, `sub_823A9A50`]:
  - On message 533, once (+364 still 0), the chest calls `sub_82377978`, the gimmick event path (type 14), when the
    gimmick manager exists, then sets its +364 ("shown").
  - So the first machine whose local stage clear fires (`sub_825950B0`: its boss slot `+652` holder's `+467`, set from
    module `+65`) shows the chest. That machine very likely makes it appear on the others too [inferred: the type-14
    receive side was not traced].
- So `BEHAVIOUR_API_SPEC.md` §3's line "enemy scripts run where the game runs the enemy" is literally true: every
  machine runs them. But an `instead` script also takes over the module's host/guest split, and the engine has nothing
  to replace that split with. That spec's open question E.2 ("where enemy AI runs online") is answered by this reading.

## 3. Causes, ranked

### a. Cerberus missing on one machine, weak on the other

1. **The tester's Cerberus died or left the arena early, on the tester's machine only** (most likely; [inferred]).
   - Each machine's Cerberus acts alone, so on one machine it can wake from the remote player's position and leap or
     fall somewhere else. A local death sets `+65` → `+467` → stage clear → chest.
   - That one event explains both of the tester's symptoms: no Cerberus to fight, and the chest already there.
   - A death could also come over the network: a type-9 record with a net id that means Cerberus on the tester's
     machine but another enemy on the partner's (risk R1 in `ONLINE_SYNC_AND_DESYNC.md`). That needs the two enemy
     lists to differ, for example different chapter or mod versions, or a module that failed to load on one machine.
2. **The script didn't run on the tester's machine** ([inferred]).
   - If the behaviour engine refused or switched off `cotm-enemies` there (for example a proxy without the behaviour
     engine, or a failed start), Legion's own think runs on the clone.
   - On a non-host machine it waits for the host's type-10 messages, which the host's Lua Cerberus never sends. Its
     body layers show Legion's animation numbers, which are blank frames in Cerberus's art. So it would be invisible.
   - This explains "didn't spawn" but not the early chest by itself.
3. **Weak on the partner's side: the HP is most likely low everywhere, online or not** [inferred; consistent with one
   game reading, max HP not read yet: owed test 278].
   - Legion's setup splits its HP between its 9 corpse groups and the core, from the placement flags (`0x8BF117E8`:
     `0x25025` gives the core 25 %, 0 gives 20 %; `BOSS_STAGE_DEPENDENCIES.md` §3).
   - Cerberus has no corpse groups, so only the core's share would count: the mod's HP 1200 would give a **300 HP**
     core with flags `0x25025` (240 with flags 0). Which flags the chapter's placement has is not checked.
   - Our scripted game test read "Cerberus HP 300 -> 3" (runner 20, 2026-12-01, `game-test-results.md`). That fits a
     300 HP core, but it was read during a fight, not as the max HP at spawn.
   - A leveled character's three hits plausibly remove 300. Partner hits also arrive as type-3 deltas.
   - This is the mod's data, so the fix belongs to Dana: raise the row HP to about 4× the wanted value, or have the
     clone set the core fraction to 100 %.

### b. Boss chest present from the start

- Not a gating bug in the chapter. The style-4 chest appears only on message 533, and only from the local stage clear
  (above).
- The cause is a.1 (an early local Cerberus death on one machine, then the chest shown there and very likely sent on)
  [inferred].
- A single-player run of the scripted build in the real chapter has never been done (`owed-game-tests.md` 278).
  That run would rule out a plain offline gating bug.

### c. Lag spikes

- **Transport:** 0.6.1 already has the Online dialog's "Steadier connection" (Steam UnreliableNoNagle, R9, 1d).
  - Our co-op goes through the Steam tunnel (Steam relays). The game's own online goes straight over UDP, so some
    extra delay and spikes are expected.
  - Whether the tester used the tunnel or the game's own online for each mode is unknown (question for the tester).
- **Content:** Survival stage 1 is stock content with stock enemies.
  - The Catacombs runs Lua thinks for 50 Skeleton Bombers, 8 Poison Worms and Cerberus on every machine, plus their
    script shots.
  - Divergent AI also makes the game send extra corrections (type 3/9 for enemies in different places, type-14 chest).
  - So the extra frame cost there is the likelier local cause [inferred; no frame-time capture yet].
- **Proxy logging:** not a cause.
  - Dana's compiled `cerberus_module.cpp` caps its per-hit log at 400 lines and reads `cerberus_tuning.txt` once.
  - The scripted build has no per-frame file I/O.
  - The proxy's think thunk logs only "first ..." lines.

## 4. Fixes

None committed. Nothing here can be proven offline, and the parts involved belong to others:
- **Cerberus's HP** is Dana's data. Her mods stopped shipping on 2026-12-02 (fixes go to her as pull requests), so it
  goes to her as a note.
- **Online sync for scripted bosses** is a behaviour-engine design change (HoD-proxy session; `tools/hodproxy` is being
  edited tonight). Possible designs, to be settled in a spec first (Opus):
  1. `hod.is_host()` for scripts. A boss script decides on the host only and sends its choices with `hod.net`, and the
     others follow them. The same model as the game's type 10.
  2. An `instead` think that runs only on the host, with the engine sending position, velocity and animation each few
     frames. Generic, but more traffic.
  3. Until then, a Mod Loader warning for chapters with `instead` enemies: "enemy scripts are not synced online".

## 5. Still unverified

- Which side was the host, and whether both players had the same chapter file and mod version.
- Whether the tester's Cerberus died early or was never drawn. Their HoD proxy log would show `first death` or
  `first dying`, or no `think thunk` line for `cerbs`.
- That the chest appears on the other machines through the type-14 event (the receive side was not traced).
- The lag cause. A frame-time capture in the Catacombs against stock Chapter 1, both with two players.
- Owed tests: `docs/start_here/enemy_maker_scripts/owed-game-tests.md` 278-283.

## 6. Questions for the tester

1. Who hosted? Did you start co-op through the Mod Loader's Online (Steam) or the game's own online, and was that the
   same for Survival?
2. Did both of you install the same chapter file and the same HoD Tools package (downloaded on the same day)?
3. Did you see Cerberus anywhere on your side, or a boss health bar, or hear its howl?
4. Did the lag happen in stock chapters too, or only in the Catacombs?
5. Which `cotm-enemies` each of you had: the 0.6.1 built-in (v4) or Dana's v5 added through Add (the Mod Loader's
   Game mods line shows "built-in v4" or "update v5 added").

## 7. Logs to ask for (from both PCs, right after a run, before starting the game again)

| Log | Where | Why |
| --- | --- | --- |
| `hodproxy.log` | the game folder's `hodmods\` (next to `harmonyrecomp.exe`) | **The main one.** It is rewritten at every game start, so copy it before relaunching. It shows whether `cotm-enemies` was on (`think thunk` lines for `cerbs`, `pworm`, `sbomb`), any refusal, and Cerberus's `first dying` / `first death` with the time. |
| `harmonyrecomp_NNN.log` (newest) and any `crash_*.txt` | the game folder's `logs\` (Mod Loader Settings > Open in Explorer > game logs) | The game's own log: the online session (host or guest, connects, drops, stalls), errors, and the time of each. |
| `online_desync.log` | the Mod Loader's data folder (`loader_data` next to the tools) | Only if "Check for desyncs" was ticked in the Online dialog. It names the enemy whose HP or alive/dead state differs between PCs, which is exactly the Cerberus question. **Ask them to tick it for the next run.** |
| The Mod Loader's window log (copy the text) | the Mod Loader page | The Online dialog's player table: route, ping, "unstable" warnings at the lag spikes. |
| A screenshot of the Mod Loader's Game mods list | | which mod versions each player had on |

## 8. Dana's latest release (checked 2026-12-04)

- Her repository (github.com/DanaCrysalis/CVHDmods) has no GitHub releases and no `.hodmod` or `.hodchapter` file. Her
  mods are source folders under `hodmods/`, built with her scripts on top of the tools' shipped version.
- Latest: `cotm-enemies` **v5** (aec434a, 2026-12-03). It changes the souls' tick rate, wall contacts and the small
  worm's death. `cerbs.lua` is the same as v4 apart from one comment, and Cerberus's row HP is still 1200. So **v5 has
  the same online behaviour and the same 300 HP core**: nothing in it fixes this report.
- "The Moonlight Within" itself is not in her repository: it is the stage designer's `.hodchapter`. Ask the tester
  where they got it, and whether both players used the same file.

## 9. The tester's own files (sent by the user, 2026-12-04)

- **`cotm-enemies.hodmod`:** Dana's **v5** (`cerbs.lua` byte-identical to her GitHub v5; the other four scripts
  differ from 0.6.1's v4). Added as an update on 0.6.1. Its Cerberus row says HP 1200, but the chapter overrides it.
- **`Catacombs-mwld6cy6dcg6.hodchapter`:** "The Moonlight Within", package 31, made with Level Editor 0.5.3 (level
  format 7), `needs_hodmods: ["cotm-enemies"]`, three custom enemies.
  - **Cerberus HP 2500** in the chapter's `custom_enemies` (defense2 15). Placed once per difficulty at (5071, 1246),
    **flags 0**. By Legion's split (flags 0 → core 20 %), the core would have about **500 HP**
    [inferred; read the max HP at spawn, test 278].
  - **Two boss chests (style 4) on top of each other** at (2526, 1247), in Normal (`gimmicks[0]` and `[126]`) and in
    Hard. They hold different contents. Also two style-3 chests at (5550, 1319).
  - The game registers only the **first** style-4 chest as the boss chest [code: `sub_823A8B58` stores itself at
    gimmick manager +168 only while that is 0]. Only that one gets message 533; the other one's contents are likely
    never given. All chests wait for +364 before showing: set by 533 or by gimmick event 13 (`sub_823A9B20`, very
    likely the network copy of a shown chest) [code]. Whether a duplicate changes when a chest shows was not traced.
  - **The boss chest is about 2,500 px left of Cerberus**, at Legion's old spot ((2528, 1248) in Dana's notes). After
    the kill, the players have to go back to that room for the chest.
- **For the level check (follow-up, Level Editor):** warn when a level has more than one style-4 chest. Only the first
  is used.
