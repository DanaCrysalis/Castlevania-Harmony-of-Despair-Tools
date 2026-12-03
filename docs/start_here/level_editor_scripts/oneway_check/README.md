# One-way collision game check kit (2026-12-03)

The one level and the pad runner behind the one-way collision game checks (owed-game-tests.md 239-252 and the re-run
items after them; ONE_WAY_COLLISION.md §6). The first run (2026-12-03 20:52) is in game-test-results.md. **Game
launches need the user's OK in chat and the Desktop test lock.**

Run from the repo root, in this order (outputs go to `%TEMP%\oneway_check`, never into the repo):
1. `tools\hodproxy\build.cmd` → tools\bin\hodproxy\dxgi.dll. Check that it holds `hodkinds 4`, `oneway-walls`,
   `stair support` and `oneway-floor`. Play copies it into the game copy.
2. `py -3.12 -I docs\start_here\level_editor_scripts\oneway_check\mklevel.py` writes ow_level.json and layout.json.
3. `py -3.12 ...\lockow.py take`. Set `OW_SESSION` to your session id first; the lock refuses if it is held.
4. Start `.venv\Scripts\python.exe -I ...\server_nomnk.py <free port>` with run_in_background. This is the editor
   server with Play forced to no mnk mode, and with `HOD_COLLSHAPES_TRACE=1` so the proxy logs probe meetings with
   shapes.
5. `py -3.12 ...\ow_run.py <port>`: one launch. It plugs one ViGEm pad, exports the level, presses Play, walks the
   steps, logs the player every frame and grabs frames. Then it closes its own game PID.
6. Wait for the server log's "The save is put back" line. Stop the server by its PIDs (the venv launcher and its child).
   Then `lockow.py release "<summary>"`.
7. Check the results:
   - `analyse.py` gives a per-step summary; `analyse.py <label>...` gives per-frame rows.
   - `cmp.py` compares the stock and player-only 45° y profiles.
   - Check `recomps\wrexxial\game\hodmods\hodproxy.log` for the kinds line, the collshapes self-check, the features
     line (`oneway-walls: 1 hooks`) and the trace lines.
   - The frames are in `run\`.

Layout:
- Floor row 46 (feet y 735).
- Flights: stock-code one-way 45° (plain floor slope codes) at cols 6-13; player-only 45° / 2-cell / 4-cell at 20-27 / 32-47 / 52-83.
- Pens of two axe armors each:
  - one with a player-only flight (cols 86-101);
  - one with an enemies-use flight (cols 120-135).
- One-way walls, 3 cells tall: "stops going left" at col 142, "stops going right" at col 150.
- Stock stairs with solid under them (cols 156-162), leading up to a one-way ceiling at row 40 (cols 163-168).
- 2nd re-run (2026-12-04, ONE_WAY_COLLISION.md §7):
  - a control pen with a stock 45° flight over 0x03 fill, as the base stages build stairs (cols 103-118, flight
    107-114). If its axe armor can't climb either, the axe AI does not climb stairs at all;
  - a one-way floor at row 43 (cols 171-174), steps `floor_jump_up` (jump up through and land, feet y 687),
    `floor_drop` (Down + jump: must stay at 687) and `floor_walk_off` (walks off its left end to the floor).
  - What to compare: the 45° flights should walk like the filled stock stairs (`stairs_up`). The walls must stop
    the player at the face (col 142 going left, col 150 going right) and let it through the other way.

Round 2 additions (2026-12-04, results in game-test-results.md):
- `mktiles.py` (repo venv) makes the custom tileset `oneway_stairs`: each floor slope code's tile drawn in its
  collision shape, plus one-way floor and ceiling bars. Run it before the mk*.py scripts, which paint those tiles.
- `mkunder.py` + `OW_STEPS=under`: each stair kind as "\  /", walked under from behind both ways, with hops and full
  jumps up through each high end.
- `mktop.py` + `OW_STEPS=top`: 45° stairs onto solid ground and "^" peaks. Each is player-only, stock-code one-way and
  stock filled (the base game's build, the reference). Four passes.
- `OW_RAW=<label regex>`: also logs the player object's first 0xA00 bytes and its control object's (+2340) first
  0x400 bytes for those labels. Player +2400 is the ground class (0 none, 1 solid, 2 one-way, 3/4 slopes); control
  +580 reads 15 then 21 on a landing.
- `mkclimb.py <filled|code|po> [enemy] [col]` + `OW_STEPS=climb` (`CLIMB_N` steps, `CLIMB_PX` where the player stands):
  one enemy and one flight on the floor, to see whether it walks up / through. Enemies tried 2026-12-04: axe armor,
  ya_skl, minoHD, zombi (from zz_test_mb_mb5.json). None of them crosses a flight on its own (results file).
  Use `walker` as the enemy instead: an Enemy Maker scripted copy of the axe armor that only walks, turning 24 px
  right of its home and `WALK_RANGE` (240) px left of it (`WALK_SPEED`, default 1.0). Run it with
  `CLIMB_N=4 CLIMB_PX=300 mkclimb.py <kind> walker 60`. It crossed all three kinds both ways on 2026-12-04: up and
  over filled and enemies-use, and through player-only.
- Release review MAJOR 3 (2026-12-04): stair support only in stages with a code table. `OW_PLAIN=1 mktop.py` makes
  the same flights as a 0.7.0-style level (no Extended collision, needs nothing). `m3chapter.py install <port>` /
  `uninstall` puts the opted-in mktop level in as its own chapter. The server takes `OW_PROXY=<dxgi.dll>` (Play
  places that build) and `OW_ALSO_ON=collision-shapes` (the mod on for Play's run only).
