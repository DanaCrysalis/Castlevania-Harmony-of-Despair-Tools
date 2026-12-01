**Title:** DLC package files named over 42 characters are deleted and reinstalled on every launch

**Version:** HarmonyRecomp v0.6.0 (Windows)

A DLC package file in `dlc/` whose name is longer than 42 characters (a renamed or retyped official package; official names are exactly 42) loses its installed copy on every start and is unpacked again. Each launch logs:

```
[dlc] <first 42 characters of the name> was not part of this build; removed its installed copy
[dlc] installed <full file name>
```

**Cause:** `XCONTENT_DATA::file_name_raw` is `char[42]` (`rex/system/xam/content_manager.h`) and `set_file_name` truncates silently, so `InstallContent` installs the package under the first 42 characters and `ListContent` reports that short name. `InstallDlcPackages` (`src/dlc.cpp`) then checks `built.count(name)` with the short installed name against the full file names from `dlc_packages.txt`, never finds it, and deletes the copy; the install pass reinstalls it. `DlcIdOf` has the same blind spot (short installed name looked up in a map keyed by full file names), which may break the lobby's DLC id mapping for such a package.

**Effect:** the DLC still plays, but every start re-extracts the package, and any change to the installed copy (mods) is undone each time.

**Steps:** rename a DLC package in `dlc/` to 43+ characters, run the setup so it is listed in `dlc_packages.txt`, start the game twice.

**Possible fix:** compare installed copies by their installed name, e.g. `ContentData(name).file_name()` (the SDK's own truncation) when building the set used by the removal pass and in `DlcIdOf`; or have `step_dlc` refuse/rename package files over 42 characters (doesn't help lists written by older builds). Warning when two listed names truncate to the same 42 characters would also help.

Workaround for players: rename the file to its first 42 characters and edit its line in `dlc_packages.txt` to match (keep the `\tpackageNN` id), or run the setup again after renaming.
