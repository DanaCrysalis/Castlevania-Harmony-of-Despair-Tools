# Wrexxial's HarmonyRecomp deletes DLC it didn't build (v0.3.2 and later)

**Found 2026-11-08.** Release check of both HarmonyRecomp builds against our tools.

| Build | Ours | Newest upstream | Effect on our tools |
|---|---|---|---|
| Dojutsu/Harmony-of-Despair | release v2026.10.18 (zip SHA-256 matches) | the same | None |
| Wrexxial/HarmonyRecomp | v0.5.1 (f966936), since 2026-11-08 (before: v0.3.1, 9255d5a) | v0.5.1 (f966936), `main` e147200 | v0.3.2 and later, ours now too, delete unlisted installed levels at every start |

## What happens

Commit e4f7d20 (v0.3.2), `src/dlc.cpp`, `InstallDlcPackages`:

- At every start, the game lists the installed marketplace content (`<user_data_root>/0000000000000000/58410A7A/00000002/`).
- It deletes, with `DeleteContent`, every folder whose name isn't a line of `dlc_packages.txt` next to the exe, together with its header.
- If that file is missing, it deletes all of them.

Why upstream does it: the list names the packages whose code modules this build recompiled. A package with code it never recompiled would crash the game as soon as that code loads.

Our packages (`HoDMod_NN` from the Mod Loader, `HoDEditor_NN` from the editor, including Play's `HoDEditor_31`) hold no code, only stage data, pictures, text and music. They are never in that list, so:

- Install and the Mod Loader's installs survive only until the next game start.
- Play installs its copy and starts the game, and that start deletes it ("stage31_99 is not installed").
- Both builds default to `Documents\harmonyrecomp`. One start of Wrexxial v0.3.2+ there therefore also wipes levels installed for Dojutsu's build, and any official DLC folder whose name isn't in Wrexxial's list.

The tools recognise such a build by that log message ("was not part of this build; removed its installed copy") inside its `harmonyrecomp.exe` (`gamepaths.prunes_unlisted_dlc`). v0.3.1 already has `dlc_packages.txt` but not this cleanup.

## What our tools do about it

For such a build, the editor and the Mod Loader keep their own packages listed in that `dlc_packages.txt` (`gamepaths.keep_listed`):

- **What is listed:** exactly the `HoDMod_NN` and `HoDEditor_NN` folders that are installed. The build's own lines stay as they are, and the file's line endings are kept.
- **When:**
  - after every Install and every Play copy;
  - right before Play starts the game;
  - whenever either tool starts or the loader refreshes.
- **A missing list** is left alone: that build installs no DLC at all then.
- **An unwritable list:** Install and Play refuse, saying why.

Limits:

- **Updates:** updating or rebuilding that game rewrites `dlc_packages.txt`. Open the Mod Loader (or the editor) once before playing, so the names go back in. A start before that deletes the installed levels; install them again from the loader's list.
- **Online lobbies (v0.5.0+):** the lobby compares DLC lists and only notes differences ("N DLC package(s) you don't have; their DLC stages and characters may not work", `src/netplay/lobby.cpp`). It doesn't block joining. Up to 24 names are sent.

## Decision (2026-11-08): no request upstream

The user decided against asking upstream. The default is to **start the game from the Mod Loader**
(**▶ Start the game**, `modloader.launch_game`). Right before every start it lists our packages in
`dlc_packages.txt`, which also covers a list rewritten by an update. After the start it checks that the game kept the
package folders and that every installed chapter is in the game's own chapter list, read from its memory once the
main menu is up (`_watch_launch`, `dev_unlock_lib.stage_list`).

## Request for upstream (kept for reference, not sent)

Our rule is requirements, not patches to the runtime. A comment on Wrexxial/HarmonyRecomp issue #12 ("MOD Support", where map mods through the DLC system are on the roadmap) could ask for one of these:

1. Delete only unlisted packages that contain code modules (the ones that can crash), and keep data-only packages such as map mods.
2. Or keep folders matching a mod pattern (for example `HoDMod_*`, `HoDEditor_*`), or read a second, user-owned list (for example `dlc_packages.local.txt`) that builds never overwrite.
3. Or offer a `harmonyrecomp.toml` setting that turns the cleanup off.

Any of these would let us stop editing the build's own list.

## Other upstream changes checked (no action needed)

- **v0.3.7 to v0.4.0, F6 keyboard rebinding:** the defaults are unchanged, so Play's keys still fit. A player who rebinds Start, Back, A or the stick breaks Play's menu walk.
- **v0.4.1, game language follows `user_language`:** we write all six text files.
- **v0.5.0:** all controllers act as player 1, and lobbies compare version and DLC list. Neither affects us.
- **Crash fixes for DLL modules and the thunk pool (SDK changes 15 and 27):** they help levels with DLC enemies. Dojutsu's SDK has the same thunk-pool code (`AllocateThunk` never reuses slots), so very long sessions there might crash with "Thunk address space exhausted". Unconfirmed; a long Play session would settle it.
- **Guest memory base, TU2 addresses (GAME_STATE, STAGE_MANAGER), save path and content layout:** unchanged.

## Update to v0.5.1 (2026-11-08)

Ours is now **v0.5.1**, commit `f966936` (`f96693680cd184816b4b98487c8748427f3e279b`), built on 2026-11-08 with
`recomps/wrexxial/build-wrexxial.cmd` (log: `recomps/wrexxial/build.log`). It is still the newest release tag.

- **harmonyrecomp.exe:** 48,130,560 bytes, SHA-256 `40b8b57890e9373a2a24be0860d3f6d0cd783885641f1b9677ae21293e836b6a`.
  v0.3.1's was 47,782,912 bytes, `e76bcc931161b1a2c751bb3dbb414f2a06ca1294498ef8f1f025ac4afb6ffd4e`.
- **Build:**
  - The SDK pin is unchanged (birabittoh/rexglue-sdk `1bd0a6a`), so the SDK clone stayed as it was.
  - build.py applied 63 new SDK text patches (its SDK changes 11 to 26) on top of the 42 from v0.3.1. Three optional
    ones, which update SDK folders that got an earlier version of changes 15 and 16, didn't apply, as intended.
  - Then it rebuilt the SDK incrementally, ran codegen again (default.xex and 116 DLL modules, all 13 DLC packages) and
    recompiled the game.
  - No errors. It took about 2 minutes on this PC.
- **Backups of v0.3.1** (checked by SHA-256), all in `recomps/wrexxial/`:
  - `backup_v0.3.1_user`: all of `game/user`;
  - `backup_v0.3.1_bin`: the exe, DLLs, `.map` and `dlc_packages.txt`;
  - `build_v0.3.1.log`: the old build log.
- **Version label `dev`:** there is no `release.txt` next to the checkout, so build.py compiles the version as `dev`.
  The F6 title says "HarmonyRecomp dev", and the startup update check (a request to api.github.com) is skipped. Online
  lobbies compare the game version (2.04) and the DLC list, not this label.

What matters to us:

- **The DLC cleanup now runs on our install.**
  - The build's `dlc_packages.txt` has the same 13 names as v0.3.1's, byte for byte.
  - Before the first start, `gamepaths.keep_listed` added `HoDEditor_31`. The build's lines stayed as they were.
  - After any rebuild, open the Mod Loader (or run `keep_listed`) before the game starts.
- **Detection:** both marker strings are unchanged. `build_family` returns `wrexxial` and `prunes_unlisted_dlc` returns
  True. For the v0.3.1 exe they return `wrexxial` and False.
- **Launch options:** unchanged, since the SDK is the same: `--user_data_root`, `--game_data_root`, `--update_data_root`
  and `--mnk_mode`. The content and save layout under the user data root is unchanged too.
- **Keys:**
  - The keyboard defaults are unchanged (Space A, Shift B, Escape Start, Tab Back, WASD stick, arrows D-pad), so Play's
    keys still fit.
  - New: F6 > Controls rebinds keys (`keybind_*`) and controller buttons (`remap_*`). If a player rebinds Start, A, B or
    the stick, Play's menu walk breaks.
  - SDK change 14: while a dialog that takes input is open (system dialogs, the F6 menu), the game gets no keyboard
    input and the mouse is let go. So a fresh install's "Create save data now?" box can now be clicked.
- **New settings, harmless at their defaults:**
  - `check_for_updates` (on, but skipped for `dev` builds);
  - `merge_controllers` (on: every controller is player 1);
  - `vsync_rate` (0, which means 60 Hz);
  - `netplay_server` (87.106.10.23, used only with `netplay_enabled = true`; ours is false).
  - `user_language` now sets the game's language. Its default is 1 (English), and ours doesn't set it.
- **Memory:** the codegen configs, the manifest and the main function table (0x8C000000) are unchanged, so the TU2
  addresses our tools read should be the same. No memory read was run against v0.5.1.
- **Not in v0.5.1:** SDK change 27, the thunk pool fix for "crash after a while in co-op", is on `main` after the tag
  (6b62248, 2026-11-04). Long sessions with DLC enemies can still hit that crash until the next release.

Checked:

- **Start:** with `Play Harmony of Despair.cmd`, when no other harmonyrecomp.exe was running. The title screen ("Press
  the START button") was up after about 7 s (window capture). The game was closed with `taskkill /F` after about 45 s,
  and no process was left.
- **Log** (`game/logs/harmonyrecomp_006.log`):
  - "HarmonyRecomp dev" and 13 lines "[dlc] … is installed";
  - no "removed its installed copy" line, no crash report;
  - no update check, no online lines.
- **After the start:** the 13 official folders, `HoDEditor_31` and the 14 headers are all still there. `HoDEditor_31`'s
  19 files and the save files (`B13EBABEBABEBABE/…/dchd_savedata`) are byte-identical.
- **Not checked:** Play and Install from the editor or the Mod Loader against v0.5.1, the main menu, stages, online play.
