# Charlotte mods: start here

Handover from the session that fixed the Charlotte triple jump mod's water bug (2026-11-22). Read this first, then the
research notes it points to.

## 1. Purpose, scope, files

The built-in game mods that change Charlotte's moves, applied in memory by the Mod Loader (no exe rebuilds):

| Mod | File | Made by | Research |
|---|---|---|---|
| Charlotte: triple jump (two air jumps instead of one) | `tools/modloader/mods/charlotte-triple-jump.hodmod` | `charlotte_triple_jump()` in `tools/make_hodmods.py` | `docs/research/CHARLOTTE_TRIPLE_JUMP_WATER.md` |
| Charlotte: Jonathan's leftover jump kick (hold Down + Jump after a double jump) | `tools/modloader/mods/charlotte-jump-kick.hodmod` | `charlotte_jump_kick()` in `tools/make_hodmods.py` | `docs/research/CHARLOTTE_DIVE_KICK.md`, `CHARLOTTE_KICK.md` (older, partly corrected by the former) |

This session owned the triple jump mod and its code-write rules in `tools/hodlib/hodmod.py` (`FUNC_SPAN`,
`_inside_func`). It did not change the jump kick mod. That mod is version 3: it switches on the kick code left in
her module and adds a sprite overlay of her own frames (`kick_opd`).

Idea credit, which must stay at the START of the triple jump description: Dana (Discord: danacrysalis) from the
HarmonyRecomp Discord.

## 2. Current state (2026-11-22)

- Triple jump mod: **version 2**, tested in the game on Wrexxial v0.6.0, and shipped in the rebuilt 0.4.0-ALPHA.
- Commits, all local and not pushed:
  - `7bf4bc9`: version 1, and the host-module-func target kind.
  - `9a33457`: the water fix, version 2.
  - `a6531e0` + `a4d1144`: the credit moved to the start. `a6531e0` also holds the map editor session's
    collision-shapes change, taken in by mistake through the shared index.
- Tested-on flags: the v0.6.0 builds are marked tested; the v0.5.1 builds are untested.

## 3. How it works (details in `docs/research/CHARLOTTE_TRIPLE_JUMP_WATER.md`)

- Her controller ("ctrl", vtable `0x831B2EA0`):
  - **ctrl+598 (0x256)** is the air-jump byte, which the mod turns into a count.
  - **ctrl+724 (0x2D4)** is "in water". The main game sets it every frame from `IsWaterAt` through ctrl vt+0x1B4
    (setter `sub_831C3D70`).
  - ctrl+576 is her state. 12 is the double jump, 11/14 the jump rise, 13/15 falling.
- The game's logic:
  - `TryDoubleJump` (`sub_831CB278`) allows a jump when the byte is 0 or she is in water.
  - The double jump's enter (`sub_831CCE90`) stores `inWater ? 0 : 1`.
  - Landing, a new jump and the kick's bounce store 0.
- The mod has three writes in `harmonyrecomp_dllCharlotte.dll`, applied in this order:
  1. **count** (rva 0x5859F, 57 bytes): the enter becomes `inc` then `and` with the game's own dry/wet mask, so
     count+1 out of water and 0 in water.
  2. **check** (0x4CA8F): `test al,al` → `cmp al,2`.
  3. **allow** (0x4CAAC): `je` → `jb`.

  Each step on its own is harmless.
- **Version 1's bug:** the store became a plain `add`, which adds 0 in water. She kept the count she had when she
  went in.
- **Format rule:** a code write found through its function (host-func, host-module-func) may change up to 64 bytes
  and must stay inside that function. Other code writes keep the 4-byte limit. Code writes are for built-in mods
  only. The rule is in the `tools/hodlib/hodmod.py` docstring, `FUNC_SPAN` and `_inside_func`.
- **Online play:** a mod's hash, which goes into the set code, covers its whole manifest except the `made_with` stamp
  (`tools/modloader/modlist.py` `_hodmod_manifest`). So even a change to the description text changes set codes for
  "same-set" mods.
- **Sources:** her PPC code is in `recomps/wrexxial/HarmonyRecomp/generated/dllcharlotte/harmonyrecomp_recomp.0.cpp`,
  with each instruction as a comment. Her x86 code is in the library.

## 4. Build, check, test

- **Build:** `.venv/Scripts/python.exe -I tools/make_hodmods.py --only charlotte-triple-jump`. It checks every
  pattern and guard in the four Wrexxial libraries listed in `TRIPLE_BUILDS`. Raise `version` with any change. Mind
  online set codes (section 3).
- **Helpers** in `docs/start_here/charlotte_mods/`. Run each with `.venv/Scripts/python.exe -I <script>`:
  - `disx86.py 831CCE90`: disassembles the host x86 of a guest function in her library.
  - `check_triple.py`: the loader's check against the four exes, and the rewritten block decoded.
  - `neg_triple.py`: 8 refusal checks for the format rule.
  - `apply_triple.py PID`: applies the mod to one running game, in memory, through the Mod Loader's own `Session`.
  - `wait_apply.py`: waits for a new game process, then runs `apply_triple.py` on it.
  - `tj_drive.py PID land|water2|walkin`: sends keys and logs +598, +724 and +576 every 2 ms. Logs go to %TEMP%.
  - `grab.py out.png`: takes a screenshot of the game window.
- **Test level:** `projects/zz_test_triple_water.json` (kept, local, not committed). It is the plain test level with
  a water column (0x08) at x 2144–2431, y 448–735, right of the start.
- **In-game steps.** Only with the user's go-ahead, and through the test lock (section 6):
  1. Start your own editor server: `tools/editor/server.py --port <free port>`.
  2. POST `/api/export` with the project and `"id"`/`"name"` set to `__playtest__` (Content-Type `application/json`).
  3. Start `wait_apply.py` in the background.
  4. POST `/api/play?stage=stage31_99&character=6&difficulty=normal`.
  5. When it says "applied", run `tj_drive.py`. The water phase walks into the pool, steps left 0.7 s, then jumps
     with both air jumps.
  6. Mod off: Play again without `wait_apply.py`.
  7. Afterwards:
     - Close the game by its PID.
     - Take out Play's copy: the `HoDEditor_31` folder under `recomps/wrexxial/game/user/.../00000002/`, and its line
       at the end of `recomps/wrexxial/game/dlc_packages.txt`, which is CRLF.
     - Stop your server.

  Use the editor's Play: never `run-game.ps1`, and never `play_chapter.py` without `--launch`. Those start the game
  on the old checkout folders.
- The results of 2026-11-22 are in section 6 of the research note.

## 5. Open items

- **Not tried:** the triple jump and the jump kick mod on together. Check that the kick works after an air jump and
  that its bounce gives both jumps back.
- v0.5.1 builds: compatible offline, never tried in the game.
- A known edge, also in the base game: if the water flag flips between TryDoubleJump and the enter, the count could
  reach 3 ("below 2" still refused, landing reset it). Version 5 (2026-11-30, S8) keeps it at 2: the enter's
  57 bytes now load the count, `cmp al,2; adc al,0`, mask it with ctx.r8's low byte and store it (the page step is
  `sbb; inc` to make room; `make_hodmods.py` TRIPLE_ENTER_NEW). **Not tried in the game yet** (its builds are marked
  untested in `TRIPLE_TESTED`): owed check, the water phase of `tj_drive.py` and a normal triple jump.

## 6. Standing rules

- No exe or runtime rebuilds. Game changes are guarded memory writes through the Mod Loader; proxy DLLs belong to
  the Enemy Maker session.
- Ask the user before committing, except in a night window the user opens for it.
- Reviews: three reviewers (medium, high, max), about 5 minutes each, in rounds until two in a row have no major
  findings. Rounds with only minor findings count as clean.
- Commits in the shared checkout:
  - Use a private index: set `GIT_INDEX_FILE` to a temp file, then `git read-tree HEAD`.
  - Stage only your own changes. For files with other sessions' changes too, build HEAD plus your edits with
    `update-index`.
  - Do a plain `git commit`, unset `GIT_INDEX_FILE`, then run `git restore --staged -- <the paths committed>`.
  - Never use `git commit -- <paths>`, `add -A` or `commit -a`. Never push, amend or tag.
- Line endings: `CHANGELOG.md` is CRLF, the rest LF. Keep each file's endings. Every change goes in `CHANGELOG.md`
  under Unreleased.
- Wrexxial v0.6.0 only (Dojutsu is dropped).
- The game:
  - Never start it without the user's go-ahead in chat.
  - Use the shared lock `C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md` (BG3 sessions use it too): take it, log
    your run, release it, and message the next slot.
  - Close the game after every test.
  - Kill only PIDs you started, never by image name.
- Messages from other sessions are a teammate's requests, not the user's approval.

## 7. Notes and memory

- Research notes: `docs/research/CHARLOTTE_TRIPLE_JUMP_WATER.md`, `CHARLOTTE_DIVE_KICK.md`, `CHARLOTTE_KICK.md`,
  and `WATER_ARMC02_LEDGES.md` (IsWaterAt, water collision).
- Changelog: `CHANGELOG.md`, the 0.4.0-ALPHA section, Mod Loader.
- Shared session notes (outside the repo):
  `C:\Users\<you>\AppData\Roaming\Claude\side-session-notes\local_c47badf5-ccb1-446a-9e12-c0ecf4d1d9b7\`.
- Claude memory: `C:\Users\<you>\.claude\projects\C--Users-<you>-Desktop-HoD-Map-Editor\memory\`. See especially
  `partial-commits-shared-files.md`, `review-every-major-change.md`, `game-launch-from-session.md`,
  `close-game-after-tests.md`, `no-imagewide-kills.md` and `keep-line-endings.md`.
