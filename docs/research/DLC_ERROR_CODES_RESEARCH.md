# DLC error codes: research notes (DLC long-name session, 2026-11-22)

Source: recomps/wrexxial/HarmonyRecomp at v0.6.0 (installer/, scripts/build.py, src/dlc.cpp).

## The chain, from the player's DLC to "installed" in the Mod Loader
1. **Setup's DLC folder** (HarmonyRecomp-Setup.exe, installer/MainForm.cs): "DLC folder (optional)" box, saved in
   HKCU\Software\HarmonyRecomp value `DlcDir` (also InstallDir, GameFile, Version). Every run ("Update / Repair")
   prefills it and passes `--dlc-dir <DlcDir>` to build.py. EMPTY DlcDir -> build.py uses ROOT/dlc =
   <InstallDir>\.setup\package\src\dlc (freshly unzipped, empty) -> NO DLC listed at all.
2. **build.py step_dlc**: find_packages(DlcDir) (recursive, depth 5, first file name wins), keeps title 58410A7A type 2;
   skips names in generated/dlc_skipped.txt ("#sdk <hash>" header: a package whose code once failed stays LEFT OUT
   until the SDK patch hash changes); needs the title update (000B0000) or ALL DLC is left out ("##warning ... LEFT
   OUT"); writes generated/dlc_packages.txt "<name>\t<packageNN>" (dlc_id from extracted 000info/packageNN.dat).
   Extract cache: <src>/assets/dlc/<name>/.extracted stamp "size:mtime".
3. **step_install**: copies dlc_packages.txt to <InstallDir>, copies the LISTED packages from DlcDir into
   <InstallDir>\dlc (install_copy; never deletes files already there). So a package only put into <InstallDir>\dlc by
   hand is never listed after a setup re-run (setup rebuilds the list from DlcDir only) = likely the user's
   "cache not updating" case (stale/other DlcDir in the registry).
4. Installer cleanup: removes <InstallDir>\.setup\* except downloads\ and msvc\ (unless "keep build files": then
   generated\dlc_skipped.txt and the extract cache stay too).
5. **Game start (src/dlc.cpp)**: list read from next to the exe; dlc folders = <game_data_root parent>\dlc and
   <exe dir>\dlc; removal pass deletes installed copies not listed (by installed <=42-byte name); install pass installs
   listed files with STFS header, title 58410A7A, type 2, into <user_data_root>\content\0000000000000000\58410A7A\00000002\<name>
   (+ Headers\00000002\<name>.header). Not installed until the game has started once since.
6. **Mod Loader**: packages() lists folders in its content_root's 00000002 with 000info/package*.dat; other_dlc()
   says "installed" from that only. Wrong content_root (config/paths.json pointing elsewhere than the game's
   --user_data_root, e.g. "Play Harmony of Despair.cmd" passes %~dp0user) -> everything "not installed".

## Candidate codes (to confirm)
- not in <exe>\dlc (nor game-data\dlc) at all
- in dlc\ but not in dlc_packages.txt -> sub-cases: setup's DlcDir (registry) lacks it / DlcDir empty / in
  dlc_skipped.txt / title update missing
- listed but not installed yet (no start since) / header missing
- name > 42 (long-name fix)
- loader's content root != the game's user_data_root
