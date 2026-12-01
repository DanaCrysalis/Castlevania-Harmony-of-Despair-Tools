# CVHDmods in the Mod Loader: research and plan (runtime only)

Status: **approved by the user (2026-11-22), starting with Phase 0's spikes. Not for the current release**: nothing
from this plan ships, or goes into a release's changelog, until the user says so.

Source read: https://github.com/DanaCrysalis/CVHDmods, branch `main`, all commits dated 2026-11-22. I downloaded it as a
zip to `work/cvhdmods_dl/` and read it as data. Nothing was run. The repo holds no executables: it is Python, C++, JSON
and docs.

The user's requirements, in order:

1. **Mods get their own resources folder,** `MODNAME-RESOURCES-HASH`. The ⚙ gear in the Mod Loader extracts the needed
   files from the player's own dumps. Only then can the mod be installed.
2. **Runtime only (hard rule).** Never write into the game install: no files replaced in `assets/` or the DLC copies,
   no backups needed. Turning a mod off means the next start runs the stock game, with nothing to restore.
3. **The C++ that Dana compiles into `harmonyrecomp.exe` becomes memory patches,** like our Charlotte jump and dive
   kick mods. There are no exe rebuilds, and the HoD proxy is the only native code we ship.
4. **Package numbers are handled on the fly** by the loader. Not a concern for this plan.

**Permission:** Dana's repo has no LICENSE file, but Dana has given permission (Discord, 2026-11-22). We may port the
mods, clean them up, repackage them (e.g. Shield Rod and Familiars in one package; Refectio need not be its own
package), and fix anything Dana has wrong. The user chose not to merge packages: the loader assigns numbers instead. Dana has paused their own work until this is done.

---

## 0. Summary

- **Inputs are not .iso/.3ds.** The player supplies:
  - a PS1 *Symphony of the Night* USA disc (SLUS-00067; `.cue`/`.bin` or `.iso`);
  - a GBA *Circle of the Moon* USA ROM (`.gba`, whole-file SHA-1 `d661b01e…c522`);
  - optionally, an NDS *Order of Ecclesia* USA ROM (`.nds`, per-file SHA-1).

  HoD's own files and official DLC are needed too.
- **Every Dana edit fits one of four runtime mechanisms. None writes the install:**
  - **M1 – file redirection in the proxy.** The proxy serves a mod's version of a game file, or a new file, from the
    loader's own data folder whenever the game opens it. This replaces all of Dana's on-disk file edits and our own
    on-disk overlays.
  - **M2 – virtual DLC packages.** The same redirection makes a mod's package appear in the game's content folder
    without unpacking anything there.
  - **M3 – memory patches.** Guarded writes, exactly as `.hodmod` groups do today (Charlotte's jump). They cover small
    data changes and short code changes.
  - **M4 – proxy features.** Dana's C++ logic is ported into the proxy, the same way Extended collision already runs
    there: each game function Dana overrode gets a **14-byte jump written in memory** at its entry, after a per-build
    byte check. This is the "memory patch" form of Dana's exe code. The ≤64-byte in-place limit of `code-patch` is far
    too small for ~360 KB of C++, so the logic itself has to live in the proxy. The patch is only the jump.
- **Code modules** (Nathan's rebased Simon module, the Catacombs enemies) go through the existing **clone kit**
  route (modules registered by the proxy from `hodmods\modules.txt`), not through any exe build.
- **One footprint stays next to the exe:** the proxy itself (`dxgi.dll`) and its `hodmods\` folder, which the loader
  already uses today. The plan moves every new file out of the install (§5.5).

---

## 1. What CVHDmods is

Dana calls it "hod-mods": five sections that share a **hook hub** compiled into one exe. A text file
(`hod_native_mods.txt`) or the package list switches each section on or off at run time. Each section touches the game
in three layers (their `docs/LOADER_INTEGRATION.md`, which was written for our Mod Loader):

1. its own LIVE STFS package;
2. native code in the exe (and, for Nathan and the Catacombs, code modules);
3. edits to files it does not own, written **in place** (with backups) into `<game>/assets/…`,
   `<game>/.setup/package/src/assets/…` and official DLC copies.

| Section | Adds | Pkg | Inputs | Native code | State |
| --- | --- | --- | --- | --- | --- |
| **shield-rod** | SotN Shield Rod + 13 shield spells for Alucard | 19 | SotN disc | exe `shield_rod.cpp` (76 KB); 5 own overrides + 9 hub hooks; a ~22 MB header traced from the disc | released (ShieldRodInstaller 1.5.3) |
| **familiars** | 5 familiar cards for Alucard's Enchanted row, Sword Brothers | 21 | SotN disc (`SERVANT/FT_00x.BIN`, `SD_*.VH/VB`) | exe `alucard_familiar.cpp` (104 KB); 8 hub hooks | all five work; online untested |
| **glyphs** | Shanoa: Refectio (heal over time), Arma Custos (STR buff) | 20 (+10) | optional OoE ROM | exe `refectio.cpp`, `arma_custos.cpp` (47 KB); hub hooks | both work |
| **nathan** | Nathan Graves, 12th character, CotM DSS (100 pairs), Tackle | 17 | CotM ROM, agbplay-cli, Simon (8-bit) DLC | exe: 17 overrides (`nathan_dss_damage.cpp`); module `dllTest12` = Simon's module rebased, +16 module overrides | playable; many pairs untested |
| **catacombs** | Chapter 14: CotM Poison Worm, Cerberus, Skeleton Bomber; 3 souls; Charlotte's Lightning Orb | 10 | CotM ROM, agbplay, a Level Editor chapter, official DLC 02/04 | 10 rebased modules generated with the recomp toolchain; test exe | test install only |

Their hook table (`core/hooks.json`) lists **85 overrides**: 13 shared hub chains, plus own overrides in the exe and in
modules. It also lists **same-shard call-site rewrites** in 8 generated shards. Those calls bypass the runtime's
dispatcher, which is why Dana needed a rebuild. An entry jump catches them without one: see M4.

Their recomp patch (`harmonyrecomp-v0.6.0.patch`) adds a CMake hook and three fixes:
- the DLC long-file-name fix, which we already track;
- a test build's userdata folder;
- one more build-only change.

**Edits outside their packages** (layer 3), all of which M1/M2/M3 must cover:
- **base sprites with frames appended:** `opd/weapon/ar/P_ARSH00–0B.OPD`, `C_ARSH00/01.COL` (shield-rod);
  `opd/player/aru/P_ARU_00.OPD` (familiars); `menu/p_ui_equip0.opd`, `f_ui_equip1a.csr` (card icon);
- **new files in the base folder:** `T_SF*.CSR`, `T_SRFX00–0A.CSR`, `T_SFNOTICE.CSR`, `SE_SHIELDROD.xsb/.xwb`,
  `T_ARFM01–04.CSR`, `C_ARFM.COL`, `SE_FAMILIAR.xsb/.xwb`;
- **table rows:**
  - chest entries in `stage00_03_set_hard.dat` (three sections), `stage00_04_set[_hard].dat` and other Hard boss
    chests (several of these live in official DLC packages);
  - `EnemyParam.dat` / `EnemyParam07.dat` drop slots;
  - the `player_default.def` row mask;
  - `guardset*.dat` / `subweaponset*.dat` bit 0x800 (base and DLC);
  - the `martialartsset.dat` Tackle row;
- **fonts and text:** `data/arc/font.arc` arrow glyphs, `textres_*.txrc`.

**How they read the dumps** (`core/tools/`):

| Dump | Reader | Check | Conversion |
| --- | --- | --- | --- |
| SotN disc | `sotn_disc.py` (ISO9660 at stride 2048/2352) | volume id `SLUS_00067`; installer SHA-256s `SLUS_000.67` | PS1 4bpp VRAM → OPD/CSR/COL; audio via a GPL-2.0 PCSX-ReARMed SPU renderer (C) → XACT; spell geometry traced from SotN code |
| CotM ROM | `cotm_extract.py` | whole-ROM SHA-1 | ROM table 0xDEA88 sprites and palettes; audio via agbplay (external exe) |
| OoE ROM | `ndsfs.py` (FNT/FAT) | per-file SHA-1 | DS sprite → OPD |

Their outputs are SHA-256-checked against the tested build before they install. The packages they build **contain
other games' art** ("this package now contains OoE art: do not share it"). Built outputs are per player and never
shared.

---

## 2. What the runtime offers (checked in our sources)

- **The recomp's file system** (`recomps/wrexxial/rexglue-sdk`, commit `1bd0a6a` = Wrexxial's `sdk-pin.txt`):
  - `Runtime::SetupVfs` mounts `game_data_root` as **one** `HostPathDevice` (`game:`, `d:`) and `update_data_root` as
    `update:`.
  - The VFS picks the first device whose prefix matches. **There is no layering, mod folder or overlay mount.**
  - `game_data_root` can point elsewhere (`--game_data_root` or the toml), but only at a whole copy of the game data.
    A full copy per mod set is far too heavy.

  So the runtime itself has **no content-override feature**.
- **Every game file open goes through four Win32 calls in `rexruntime.dll`** (`src/core/filesystem_win.cpp`,
  `mapped_memory_win.cpp`):
  - `CreateFileW` (open and read; also behind mapped files);
  - `GetFileAttributesExW` (exists and size);
  - `FindFirstFileW` / `FindNextFileW` (directory listing; `HostPathDevice` resolves children lazily through it).

  The XContent manager that mounts DLC content uses the same `HostPathDevice` paths under
  `<user data>/content/0000000000000000/58410A7A/00000002/<package>/`.
- **The proxy** (`tools/hodproxy/hodproxy.cpp`, `dxgi.dll` next to the exe; built and owned by the HoD Proxy session,
  `hod-proxy`):
  - already **patches an import slot** of the exe (`RegisterRecompiledModule`) to register extra module libraries;
  - already **redirects guest functions** through the runtime's `FunctionDispatcher::SetFunction` (Fast Play);
  - already **writes 14-byte entry jumps** into host functions after a size + FNV-1a fingerprint check per build
    (Extended collision; direct calls bypass `SetFunction`, so the jump is the only reliable hook);
  - is switched per start by environment variables the loader sets (`HOD_COLLSHAPES`, `HOD_FASTPLAY`).

  All four mechanisms below extend what the proxy already does.

---

## 3. The four runtime mechanisms

### M1. File redirection (replaces every on-disk overlay)

The proxy patches `rexruntime.dll`'s import slots for `CreateFileW`, `GetFileAttributesExW`, `FindFirstFileW` and
`FindNextFileW`. These hooks see only the game's own file access: the exe's own code (e.g. the DLC installer in
`dlc.cpp`) uses other imports.

- **Redirect table.** The loader writes it for one start into its **own data folder**
  (`loader_data/runtime/<nonce>/redirects.txt`). The proxy finds it through an environment variable the loader sets
  when it starts the game (`HOD_REDIRECTS=<path>`, with a nonce, like Fast Play). Each line maps a game path to a file
  the loader made:
  ```
  # game-relative path (lower case)            -> absolute file the loader made (in loader_data)
  data/opd/player/aru/p_aru_00.opd             -> ...\loader_data\built\<stack hash>\data\opd\player\aru\p_aru_00.opd
  data/sound/se_familiar.xwb                   -> ...\loader_data\hodmods\familiars-RESOURCES-…\out\se_familiar.xwb   (a new file)
  ```
- **Opening.** A path under `game_data_root`, `update_data_root` or a content package folder that matches the table
  opens the mapped file instead, read-only. Every other path passes through unchanged.
- **Listing.** A directory listing gets the table's *new* files added, so the lazy resolver finds them. Replaced files
  keep their place in the listing but report the new size.
- **Safety.**
  - Read-only opens only: a write open of a redirected path fails.
  - Paths are matched after normalising (case, slashes, `..` rejected).
  - The table may only point into the loader's data folder.
  - A missing target logs the problem and falls back to the stock file.
- **Mod off** means the path is not in the table at the next start, so the game reads the stock file. Nothing to
  restore.
- **Built files.** Today's overlay stack (several mods building one file in order, `expect_sha256`/`sha256`, compatible
  vs potential) stays as it is. Its output goes to `loader_data/built/<stack hash>/…` instead of over the game file.
  The game's own file is read and never written, so backups are no longer needed for these mods.

This also converts **our existing on-disk overlays** (e.g. `charlotte-jump-kick`'s sprite overlay) to runtime. That is
recommended, so one model covers every mod (Q3).

### M2. Virtual DLC packages

Dana's sections ship whole packages. In the stock game, `dlc.cpp` (in the exe) unpacks packages listed in
`dlc_packages.txt` into the user content folder. That writes the user data folder, not the game install, but it is
still a disk change.

Runtime alternative: the loader assembles the package's **unpacked folder** in `loader_data/built/pkg/<content id>/`
from:
- the mod's own carried files (tables, text, `000info`);
- resource-made files;
- for official-DLC chest edits, a redirect of that package's file (M1).

The redirect table then maps the whole folder
`<user data>/content/0000000000000000/58410A7A/00000002/<content id>/` there. The content enumerator lists it, and
`XamContentCreateEx` mounts it.

**Needs checking** (Phase 0 spike):
- whether the enumerator wants the **content header** (`…/Headers/00000002/<id>.header`) and the license data that the
  STFS unpack records; if so, those get virtualised as well;
- whether the content manager uses only those four calls.

**Fallback,** if virtual packages fail the spike: install them the way the loader installs chapters today. That is
additive and removed cleanly, but it is a disk change, so it is the user's call (Q4).

**Package numbers:** assigned on the fly by the loader (the user's decision). Packages are **not merged and not
renumbered by hand**: every section keeps its own package. The tables that refer to a package number are rebuilt
with the assigned number when the package is made.

Number-dependent facts the loader must honour, from Dana's notes:
- enemy packages (the Catacombs) need a number ≤ 20, because Compendium keys index the save's kill counters;
- the icon sheets come from the highest-numbered package that ships them;
- Arma Custos's rows live in the Catacombs package.

### M3. Memory patches (as `.hodmod` groups today)

Small, guarded, in-memory writes, each checked against its expected bytes and read back:
- data inside a game module (`guest-module`);
- a few bytes of exe code (`host-rva` / `host-func`);
- module program code (`host-module-func`).

M3 covers:
- the small Dana changes that are just a value, a bit or a call in game code;
- the **rows Dana appends to tables the game loads into memory at boot**, when a whole-file redirect (M1) is not
  wanted.

Most of Dana's table edits are simpler as M1 built files (`table-rows` recipe, §4.3), because the game reads those
tables from files. M3 is the tool when the change is in code or in a module's data.

### M4. Proxy features: Dana's C++ as hooks the proxy installs in memory

**Rule: Dana's code is ported as little as possible** (user, 2026-11-22: "if we can implement Dana's code better or
through our markup and it's cleaner, do that"). Each piece of Dana's C++ is first checked against our own means, in
this order, and goes to the proxy only if none of them does it cleanly:

1. **Data the game already reads**: table rows, `.def` fields, chest lists, text, sprites (recipes, §4.3). For
   example: Refectio is a glyph row cloned from Luminatio with other numbers, and Alucard's row mask is one field.
2. **Memory patches** (`.hodmod` groups): a changed value, branch or constant in the game's or a module's code, like
   Charlotte's jump kick and triple jump. For example: Shield Rod's "+5 physical attack with a shield" or a buff's
   size may be a constant in the game's own formula.
3. **The game's own functions, called instead of copied** (our "copy the engine" rule): spawning shots, playing
   sounds, drawing sprites, dealing damage. Dana sometimes reimplements what the game already has a function for.
4. **Proxy features (M4)**, only for logic the game has no place for: SotN's spell behaviours, the familiars' AI, the
   DSS card pairs.

Each port (Phase 6 onward) starts with a short **design review** that sorts every one of Dana's overrides and
generated headers into these four bins, and fixes anything Dana has wrong while doing it (Dana allowed this). The
review is written into the mod's research note before any code. The goal is a smaller proxy, more of each mod
visible in its `.hodmod`, and fewer hooks per Wrexxial build to fingerprint.

This is how "the C++ compiled into the exe" becomes memory patches.

- **Logic.** Dana's handlers (`shield_rod.cpp`, `alucard_familiar.cpp`, `refectio.cpp`, `arma_custos.cpp`,
  `nathan_dss_damage.cpp` and the hub chains in `hod_overrides.cpp`) are ported into the proxy, **one feature per
  section**, each in its own source file next to `collshapes.h`. Our make tools build them into the one `dxgi.dll`.
- **Hook site.** For each overridden guest function, the proxy finds its host function through the runtime's function
  map. It checks size + FNV-1a against the fingerprint recorded for that Wrexxial build (as Extended collision does),
  then writes a 14-byte jump at its entry, in memory only. The jump goes to the feature's handler. Same-shard direct
  calls hit the same entry, so the 8 shard rewrites Dana needed are not needed.
- **Calling the game's own function** ("next()" in Dana's chains). Our current hook only replaces whole functions
  (Extended collision ports them in full). Dana's handlers mostly run the game's function *and* their own code. So the
  proxy needs a **trampoline**: the overwritten entry bytes are relocated into executable memory and followed by a jump
  back. That requires a small x64 instruction-length decoder with RIP-relative fix-ups, built and fully self-tested on
  the fingerprinted functions at boot. If any check fails, the feature stays off.
  - Alternative where a function is short: port it whole, as Extended collision does.
- **Hub.** Dana's `HOD_HOOK` chains (order, consume, pass-through) become one dispatcher per hooked function inside the
  proxy, so several sections can share a function. The order matches `docs/HOOKS.md`.
- **Switching.** The loader turns a feature on per start: `HOD_FEATURES=shield-rod,familiars,…` in the game's
  environment (one variable for all; `HOD_COLLSHAPES` keeps working). A feature that is not named writes no jump at
  all. Dana's `hod_native_mods.txt` is not used.
- **Per-feature data** is read at start from the loader's data folder (path in the environment):
  - Shield Rod's traced spell geometry, currently a ~22 MB generated header, becomes a data file made from the
    player's disc in the resources folder;
  - Dana's generated balance headers become JSON or binary tables.
- **Manifest.** As today for Extended collision: the mod `needs` the feature's capability and names it in `features`.
  New capability ids are `shield-rod`, `familiars`, `refectio`, `arma-custos`, `nathan-dss` (built-in mods only, like
  `code-patch`).
- **Off:** the variable lacks the feature, so no jump is written and the next start is stock.

**Code modules** (Nathan's `dllTest12`, the Catacombs enemies, shots and souls) are *game* modules, not exe code. They
take our existing **clone-kit** route:
- the module is rebased from the player's own official DLC file;
- its host library is generated on the player's machine with the clone kit;
- the proxy registers it from `hodmods\modules.txt`.

Dana's module-internal overrides become source edits in the generated module, which our clone kit already supports for
Enemy Maker clones. Where they hook exe functions, those go through M4.

---

## 4. Resources: the folder and the gear

### 4.1 Hard rules

1. **A .hodmod holds none of the game's files, nor any other game's.** It carries only the author's own work, plus
   recipes, offsets, sizes and hashes.
2. **Only loader functions extract and convert.** Every reader and converter is a `hodlib` function named by `kind`.
   Nothing from a mod is executed, and Dana's installer is never run.
3. **Every output is checked against the manifest's sha256.** A wrong dump is refused with a message naming what was
   found.
4. **Resources and built files are never shared:** never put in `.hodlist`, share packs, release zips, or anything
   that leaves the machine.
5. **Nothing goes into the game install** (runtime-only rule): resources and built files live in the loader's data
   folder.

### 4.2 The folder

```
loader_data/hodmods/
  shield-rod.hodmod
  shield-rod-RESOURCES-3f9a1c0b7d42/
    resources.json        what was made: each file's sha256 and size, the source kinds and their check values
                          (never the dump's path), the loader version, the date
    raw/sotn/DRA.BIN      stage 1: bytes taken from the dump
    out/...               stage 2: converted files used by redirects, packages and proxy features
  shield-rod-RESOURCES-3f9a1c0b7d42.partial/   only while extracting; renamed when everything verifies
loader_data/built/<stack hash>/...             files made by recipes for one set of mods (M1/M2); rebuilt when needed
```

- **HASH** = the first 12 hex digits of sha256 over the canonical JSON of the manifest's `resources` block: sources,
  file list, expected sha256s, converter kinds and parameters.
  - Not the mod version: an update with the same resources reuses the folder.
  - Not the dump: a `.bin` and an `.iso` of the same disc give the same files.
- **MODNAME** is the mod's `id`. The folder sits next to the installed copy in `loader_data/hodmods/` (built-in mods
  too), never in `tools/` and never in the game folder.

### 4.3 Manifest additions

```jsonc
"needs": ["resources", "file-redirect", ...],
"resources": {
  "sources": [
    {"id": "sotn", "label": "Castlevania: Symphony of the Night (USA) disc", "required": true, "kind": "ps1-disc",
     "accept": [{"volume_id": "SLUS_00067", "files": {"SLUS_000.67": "<sha256>"}}],
     "hint": "Your own USA disc image (.cue + .bin, .iso or .chd). Other regions are not supported."},
    {"id": "ooe", "label": "Order of Ecclesia (USA) ROM", "required": false, "kind": "nds-rom",
     "accept": [{"game_code": "YR9E", "files": {"so/p_rbc09.dat": "<sha256>"}}]},
    {"id": "cotm", "label": "Circle of the Moon (USA) ROM", "required": true, "kind": "gba-rom",
     "accept": [{"game_code": "AAME", "sha256": "<whole-ROM sha256>"}]}
  ],
  "files": [ {"name": "raw/sotn/DRA.BIN", "from": "sotn", "get": {"path": "DRA.BIN"}, "size": 0, "sha256": "..."},
             {"name": "raw/cotm/anims.bin", "from": "cotm", "get": {"offset": "0xDEA88", "size": 4096}, "sha256": "..."} ],
  "make":  [ {"name": "out/T_SRFX00.CSR", "kind": "ps1-vram-to-csr", "inputs": ["raw/sotn/BIN/F_GAME.BIN"], "params": {}, "sha256": "..."} ]
},
"redirects": [   // M1: replaces "overlays" for runtime mods (same fields: file / build, expect_sha256, sha256, enabled_if)
  {"id": "aru", "target": "data/opd/player/aru/p_aru_00.opd", "build": {"kind": "opd-append-art", "art": "res:out/aru_frames.bin"}, "expect_sha256": "...", "sha256": "..."},
  {"id": "se", "target": "data/sound/se_familiar.xwb", "file": "res:out/se_familiar.xwb", "new": true}
],
"packages": [    // M2
  {"id": "alucard-pack", "files": "files/package/", "add": {"data/opd/weapon/ar/P_ARSW1B.OPD": "res:out/P_ARSW1B.OPD"}, "sha256": "..."}
],
"features": [{"id": "shield-rod", "families": ["wrexxial"], "data": ["res:out/shield_trace.bin"]}]   // M4
```

- `res:` references point into the verified resource folder. A **new** file (not in the game) needs `"new": true`.
- **Optional sources** (OoE) become an implied option `resources.ooe = present|absent` for the mod's own overlays
  (`enabled_if`). They are not part of the set code (no online restriction by mods: §7).
- **New recipe kinds,** each reviewed like `opd-append`:
  - `opd-append-art` (new frames with new art pages);
  - `table-rows` (chests, drops, permission bits, def masks, martial arts rows, with a fixed order for shared files);
  - `font-glyphs`, `txrc-add`;
  - `xact-bank-from-pcm` (reuses `xact.py`);
  - `ps1-vram-to-csr`, `gba-tiles-to-opd`, `nds-sprite-to-opd`;
  - `ps1-spu-render`, `gba-m4a-render` (§6).
- **Author-side check in `make_hodmods.py`:** no carried file may equal, or contain a long run of, a declared resource
  output.

### 4.4 The gear (⚙) flow

A mod with a `resources` block shows the gear even without options, and gets a new status **"needs files"**: its
toggle is disabled with the tooltip "Choose your files in ⚙ first".

```
Shield Rod: settings
─ Files from your own games ─────────────────────────────────────
 Castlevania: Symphony of the Night (USA) disc      ✔ ready (41 files)
 Order of Ecclesia (USA) ROM — optional              not chosen   [Choose file…]
 [Delete extracted files]
─ Options ───────────────────────────────────────────────────────
                                                      [Cancel] [OK]
```

1. **Choose file…** opens the native dialog (`dialogs.open_file`), filtered by kind. Accepted inputs are **exactly
   what Dana supports** (user decision 2026-11-22):
   - SotN: the USA disc SLUS-00067 as ISO (2048-byte sectors), CUE/BIN (2352-byte sectors) or the first data-track BIN;
   - CotM: the USA ROM, whole-file SHA-1;
   - OoE: the USA ROM, per-file SHA-1.

   **Plus CHD** (user request, 2026-11-22; Dana's tools don't read it): a SotN disc as a MAME `.chd` (CD, v5). No
   other regions, no zip.
2. **Identify** (headers only): the PVD volume id, the NDS game code at 0x0C, the GBA game code at 0xAC, then the
   hashes. Messages are specific, e.g. "This is the Japanese disc SLPM-86023; this mod needs SLUS-00067", or "This
   CHD needs a parent CHD file, which isn't supported: make a stand-alone one with chdman".
3. **Extract and convert** as a background job into `.partial/`, with polled progress ("Reading DRA.BIN (3/41)…").
   Each file is verified as it is written. On any mismatch, the job stops, deletes `.partial` and names the file.
4. **Commit:** atomic rename, then write `resources.json`. The row re-checks, and the toggle becomes active.
5. **Re-runs** only re-verify hashes. A mod update with new resources gets a new HASH and goes back to "needs files".
   The dump path is remembered only if the player opts in (default off, local only).
6. **Extracted files are deleted only when the mod is fully deleted** (user decision). Turning a mod off (inactive)
   keeps them. Deleting the mod deletes its resource folder with it. A startup sweep removes resource folders whose mod
   was deleted, leftover `.partial` folders, and unused `built/` sets.
7. **Regional variants:** only what a manifest's `accept` lists. The loader never guesses offsets.


### 4.5 CHD support (the SotN disc as `.chd`)

The player's SotN disc may be a MAME CHD (made by `chdman createcd`). The `ps1-disc` reader opens it as one more
container, beside ISO and CUE/BIN, and gives the same 2048-byte sectors of the data track to the ISO9660 reader. So
the extracted files, and their sha256s, are the same as from a `.bin`. Nothing in a manifest changes.

- **Reader:** our own pure-Python CHD **v5** reader in `hodlib`. No `chdman` or other program is run.
  1. Read the header (version, hunk size, unit size, compressors, map offset; SHA-1s).
  2. Decompress the hunk map (v5's Huffman-coded map, with CRC16 per hunk).
  3. Read the CD track metadata (`CHT2`/`CHTR`): track 1 must be `MODE2_RAW` / `MODE2/2352` (or `MODE1`), the data
     track.
  4. For each sector the ISO reader asks for, read its hunk from a small cache, then take the 2048 user bytes at
     the sector's mode offset.
- **Hunk codecs** (the CD codecs chdman uses):
  - `cdzl`: deflate, via Python's `zlib`;
  - `cdlz`: LZMA, via Python's `lzma` (raw LZMA1);
  - `cdzs`: zstd, via Python 3.15's `compression.zstd` (the tools' Python is 3.15.0);
  - `cdfl`: FLAC. chdman picks it mostly for audio hunks, which the mods never read; a data hunk in FLAC needs a
    small pure-Python FLAC decoder (planned with the reader, tested on hunks we make ourselves);
  - plus uncompressed hunks, "self" and "parent" references in the map. **Parent CHDs** (diff files) are refused with
    a clear message.
- **Checks:** each hunk's CRC16 from the map, and the CHD's own raw-data SHA-1 when the whole disc is read.
  Identification still goes by the volume id (`SLUS_00067`) and the hashes of the files read.
- **Tests:** synthetic CHDs we write ourselves in the tests (each codec, a parent reference, damaged hunks); no
  copyrighted disc.
- **Phase:** part of Phase 1 (readers).
- **CotM / OoE:** ROMs are not CHDs; only the SotN disc needs this.

---

## 5. Per-mod mapping: which mechanism covers what, and how it switches off

"Off" in every row means: the loader leaves the mod out of the redirect table, the package list and `HOD_FEATURES` at
the next start, so the game starts stock. Nothing on disk to restore.

### 5.1 Glyphs: Refectio + Arma Custos

| Dana's change | Runtime mechanism |
| --- | --- |
| Glyph rows 8/9 (packages 20/10) | **M2**, Refectio's own package (number assigned by the loader; Arma Custos's rows stay in the Catacombs package); rows cloned from HoD's own Ch 11 glyph table by `table-rows` |
| Text | M2 (`txrc-add`) |
| Optional OoE cast art / head sprite | resources (`nds-rom`) → M2 |
| Chests in Ch 7 `stage00_04_set[_hard].dat` (official DLC 01) | **M1** redirect of that package's file, built by `table-rows` |
| `refectio.cpp`, `arma_custos.cpp` hub hooks (skill preload, skill factory, player update, owner draw, status summary, attack value) | **M4** features `refectio`, `arma-custos` |

New proxy hooks: 6 guest functions (shared with the other sections). Smallest port: **the pilot**.

### 5.2 Shield Rod

| Dana's change | Runtime mechanism |
| --- | --- |
| Package 19 (WEPN 0xA0 row, rod sprite from the disc, text) | **M2**, its own package (number assigned by the loader) |
| Spell frames appended to `P_ARSH00–0B.OPD`, `C_ARSH00/01.COL` | **M1** built files (`opd-append-art`) |
| New `T_SF*.CSR`, `T_SRFX*.CSR`, `T_SFNOTICE.CSR`, `SE_SHIELDROD.xsb/.xwb` | **M1** new files from resources |
| Ch 8 Hard boss chest (official DLC 02) | **M1** (`table-rows`) |
| `shield_rod.cpp`: 5 own overrides (guard start, physical attack, INT total, 2 bank-creation logs) + 9 hub hooks | **M4** feature `shield-rod`; the 22 MB traced geometry becomes a data file from the disc |

### 5.3 Familiars

| Dana's change | Runtime mechanism |
| --- | --- |
| Package 21 (souls 111–115, text, icon sheets) | **M2**, its own package (number assigned by the loader) |
| `player_default.def` row mask 0x4FFF→0x6FFF | **M1** (`table-rows`), or **M3** if the game keeps the def in memory where a guarded write is simpler |
| `P_ARU_00.OPD` frames + palette switch to `C_ARFM.COL`; new `T_ARFM01–04.CSR`, `C_ARFM.COL`, `SE_FAMILIAR.*` | **M1** |
| `font.arc` arrow glyphs | **M1** (`font-glyphs`) |
| `EnemyParam.dat` drops; chests in Ch 7 and Ch 8 Hard | **M1** (`table-rows`) |
| `alucard_familiar.cpp` hub hooks (spawn event, collider prepare and attack, enemy HP, player update, owner draw, shape observer) | **M4** feature `familiars` |
| Core: Enchanted-row card icon (`equip_card_icon.cpp`, 6 functions; `p_ui_equip0.opd`, `f_ui_equip1a.csr`) | **M4** feature `card-icon` + **M1** |

### 5.4 Nathan

| Dana's change | Runtime mechanism |
| --- | --- |
| Package 17 (player def ID 12, whip and card rows, sprites from the CotM ROM, menu art, icons, VX_NATHN banks, text) | **M2** + resources |
| `dllTest12`: Simon's module rebased, + 16 module overrides | **clone kit** module (built on the player's machine), registered by the proxy |
| 17 exe overrides (`nathan_dss_damage.cpp`) + hub hooks | **M4** feature `nathan-dss` |
| `guardset`/`subweaponset` bits (base + 4 DLC), Tackle in `martialartsset.dat`, text, drops, 11 Hard boss chests | **M1** (`table-rows`, `txrc-add`) |
| Audio | resources + `gba-m4a-render` (§6) |

Largest. Dana marks many DSS pairs untested.

### 5.5 Catacombs (last; upstream is test-only)

| Dana's change | Runtime mechanism |
| --- | --- |
| Chapter package 10 (the user's own Level Editor chapter, enemy rows, sprites, sounds) | the loader's chapter install, or **M2** |
| 10 rebased enemy, shot and soul modules | **clone kit**: the same model as Enemy Maker clones |
| Test exe (`POISONWORM`: a userdata folder) | not needed |

### 5.6 Things that remain next to the exe

The proxy `dxgi.dll` and its `hodmods\` folder (`modules.txt`, clone host libraries) are the loader's existing
footprint. To keep even that minimal:
- the redirect table, feature data and new built files go in `loader_data/` (passed by environment variable);
- `modules.txt` could move there the same way.

That last move is a proxy change, so the HoD Proxy session would build it (Q5).

---

## 6. Reimplement, never run their tools

We port Dana's Python readers and converters into `hodlib`, with permission. Their installer and any downloaded binary
are never run.

Two parts do not port cheaply. **How Dana does them:**
- **SotN audio.** Dana's installer ships a compiled helper, `render_sotn_spu.exe`: their adapter around the
  GPL-2.0-or-later P.E.Op.S./PCSX-ReARMed SPU emulator, with its full source in `SOURCE_AND_LICENSES.zip`. The
  installer runs it as a subprocess (`installer_core.py`: `build_shield_audio.main(resources / 'render_sotn_spu.exe')`).
  Its input is a 512 KiB SPU RAM image and a register-write stream made from the disc. Its output is raw 44.1 kHz
  stereo PCM16, which their Python packs into XACT banks.
- **CotM audio.** Dana does not ship agbplay. The player downloads `agbplay-cli.exe` (github.com/ipatix/agbplay)
  themselves and passes its path (`setup_nathan.py --agbplay <path>`). Dana's Python runs it to render the GBA
  sequences to PCM16. It is needed only once, until the sounds are rendered.

**Our options** (decided: (b), Python ports):
- **(a) Same as Dana.** Build the GPL renderer ourselves from its source and ship it as a second native helper, and
  ask the player for their own agbplay. Fast and byte-identical to Dana's output, but it adds native binaries beside
  the proxy, and the GPL obligations (ship source) apply to that helper.
- **(b) Python ports.** Port the PS1 SPU playback (ADPCM is easy; envelopes and reverb take more work), checked
  against hashes of Dana's outputs. CotM audio is deferred, or ported later. No binaries, but slower to build, and
  the port is a GPL-derived work if it follows the PCSX code closely; a clean implementation from the SPU docs
  avoids that.

---

## 7. Set code and mod lists

- **The `resources`, `redirects`, `packages` and `features` blocks are part of `hodmod.json`,** so they are already in
  the mod's content hash and therefore in the set code. No algorithm change is needed.
- **No online restriction by mods (user, 2026-11-23):** Harmony of Despair's networking doesn't need the players to
  have the same mods, so nothing in this plan requires matching mods, resources or proxy builds for online play. The
  set code stays what it is (a summary for sharing mod lists), with no resource values or proxy build added.
- **`.hodlist`** carries the .hodmod only. On import, the mod is in "needs files", and the summary says "N mods need
  files from your own games".
- **Packers** exclude `*-RESOURCES-*`, `built/` and `runtime/`, with tests that fail if any of them slips in.

---

## 8. Build plan (after approval)

Owners:
- **ML** = a Mod Loader / hodlib session;
- **PX** = the HoD Proxy session `hod-proxy` (owns `tools/hodproxy/`: all proxy code, its own rules, boot-check every build).

Every phase ends with the 3-reviewer rounds (until 2 clean in a row). In-game tests run only with the user's go-ahead.

| Phase | What | Owner | Tests |
| --- | --- | --- | --- |
| **0. Spikes** | (a) Do the four imports in `rexruntime.dll` see every game file open, and do mapped opens use `CreateFileW`? (b) Does a virtual package folder (plus header) get enumerated and mounted? (c) Trampoline feasibility on the ~43 exe functions Dana hooks: fingerprint each, measure the entry instructions | PX (a, c), PX + ML (b) | a logging-only proxy build on a game **copy**; no gameplay changes |
| **1. Resources** | the `resources` block, folder + HASH, readers `ps1-disc` (ISO, CUE/BIN, CHD)/`nds-rom`/`gba-rom`, stage-1 extraction, "needs files" status, gear section, progress job, delete, sweep, packer exclusions | ML | unit tests on **synthetic dumps** we generate (tiny ISO/CHD/NDS/GBA); no copyrighted file in tests |
| **2. M1 redirect** | proxy import hooks + `HOD_REDIRECTS`; loader writes the table and builds into `loader_data/built/`; existing overlays move to redirects | PX (proxy), ML (loader) | proxy self-test; loader tests; in game: our Charlotte jump-kick overlay served by redirect, game install hashes unchanged before and after |
| **3. M2 packages** | virtual package folders (or the fallback, per Q4); on-the-fly numbers | ML + PX | a test package with one table row |
| **4. Recipes** | `table-rows`, `opd-append-art`, `font-glyphs`, `txrc-add`, `xact-bank-from-pcm`, sprite converters | ML | byte-exact against Dana's tested outputs (hashes from their tools or installer manifest, if Dana can share them) |
| **5. M4 base** | trampolines, hook dispatcher (chains, order, consume), `HOD_FEATURES`, per-build fingerprints, boot self-check, feature data loading | PX | the proxy's boot self-check; a no-op feature hooking one function, in game |
| **6. First targets: the SotN mods** (user decision) | design review first (§3 M4 rule: data → memory patches → game functions → proxy), then **Shield Rod**, then **Familiars**, each its own .hodmod with its own package (numbers assigned by the loader); they share the SotN reader, the sprite converters and the audio path (Q-A) | ML + PX | in game: all 13 spells, buffs, chest drop; all five familiars, Sword Brothers; online with two machines if possible; mod off = stock start |
| **7. Glyphs** | Refectio (own package, optional OoE art); Arma Custos waits for the Catacombs | ML + PX | in game: cast, heal, mastery; OoE art present/absent |
| **8. Nathan** | §5.4 incl. clone-kit module, m4a audio | ML + PX | Dana's DSS checklist |
| **9. Catacombs** | §5.5 | ML + PX (clone kit) | in game |
| **10. Hand-back** | integrated versions for Dana; push only on the user's go-ahead | — | — |
| **11. Final step: `MARKUP_AND_BUILD.md`** | written **last**, after the integration has settled the .hodmod format. A self-contained guide for someone else's AI to make their own .hodmod with no access to our sessions: the full manifest reference (every field, limit and target kind, including whatever the integration adds), the Mod Loader's rules (built-in-only capabilities), the proxy's features, version and switches, how to find patch sites and build and test a mod, and worked examples (Charlotte's dive kick, triple jump, sound memory, Extended collision, one of Dana's mods) | ML + PX | another AI builds a small mod from the guide alone |

**Phase 0 result (2026-11-22, HoD Proxy session; details in its shared note `cvhdmods-phase0.md`):**
- **0a passed in game.** The logging build ran on a game copy, with Soma in Chapter 1 and Julius from a DLC
  package. Every game-data access (assets and user content, about 1,330 paths) went through `rexruntime.dll`'s own
  imports, with 0 misses. The copy's 3,002 files were unchanged afterwards.
  - Not through rexruntime: the exe's own startup checks, its DLC installer, the toml and logs. These are not M1
    targets and stay unhooked.
- **0c passed, from static analysis.** All 43 exe functions Dana hooks take a 14-byte entry jump: their entries are
  plain, relocatable instructions, no branch lands inside the covered bytes, and none overlap Extended collision's 5.
- **0b was dropped** (packages install like chapters).
- **For Phase 2:**
  - About 9 import hooks are needed, not 4: `CreateFileW`, `GetFileAttributesExW`, `FindFirstFileW`,
    `FindFirstFileExW`, `FindNextFileW`, `_wfopen` and related calls, plus the `std::fstream` route through
    msvcp140.
  - Mount-time listings must report a replaced file's size.

A standing check, added in Phase 2 and run on every in-game test: sha256 of every file under the game install and of
the DLC content folder **before and after**. They must be identical.

---

## 9. Risks

1. **Trampolines on recompiled host code.** These functions are long, generated code, so entries should relocate
   easily, but every one needs its fingerprint per build. A new Wrexxial build turns features off until it is
   fingerprinted. That is safe but means work for every release.
2. **The import hook sees only `rexruntime.dll`'s own calls.** If some game reads go through another module (for
   example the CRT in `msvcp140`), they miss the redirect. Spike 0a settles it.
3. **Virtual packages** may need the header and license records. Spike 0b settles it, and the fallback exists.
4. **Porting ~360 KB of C++ into the proxy.** The proxy's frame limits apply (the 4 KB note in `hodproxy.cpp`, and no
   `thread_local`, which crashed the game at boot before). Plan these as separate files with heap state, boot-checked
   on every build.
5. **Shared files edited by several mods** (`stage00_03_set_hard.dat` × 3, `EnemyParam.dat` × 2). The ordered build
   stack handles this. `table-rows` needs Dana's fixed entry order.
6. **Sound heap** (16 MB). Nathan alone adds ~5 MB. The loader's sound check must count these banks; our *Bigger sound
   memory* mod helps.
7. **Legal hygiene.** Built packages and files contain other games' art. They must never be shared, and the packer
   tests above enforce that.
8. **Moving upstream.** Pin Dana's commit in each manifest's notes.

---

## 10. Decisions and open questions

### 10.1 Decided by the user (2026-11-22)

- **Inputs:** exactly what Dana supports (§4.4). USA SotN as ISO, CUE/BIN or first data-track BIN; USA CotM; USA OoE.
  Plus CHD for the SotN disc (§4.5). No zip.
- **Packages:** not merged. Each section keeps its own package, and the loader assigns numbers on the fly; nothing is
  hardcoded and nothing is reserved.
- **Resources folder:** `loader_data/hodmods/<id>-RESOURCES-<hash of the resource list>`, next to the installed copy.
- **Extracted files are deleted only when the mod is fully deleted,** not when it is turned off.
- **First targets:** the mods that use the SotN disc, Shield Rod then Familiars.
- **`hod_native_mods.txt`:** not written. Dana's exe hub is the only thing that reads it, and under this plan Dana's
  code runs as proxy features switched by `HOD_FEATURES` in the game's environment for one start.
- **GitHub:** not part of this plan.
- **Sound rendering:** Python ports (option (b) in §6). `ps1-spu-render` is our own Python, a clean implementation from the PS1 SPU documentation that must match Dana's outputs to the sha256. No helper programs are shipped or run. CotM audio (`gba-m4a-render`, for Nathan and the Catacombs) is deferred and ported later the same way.
- **The plan is approved,** starting with Phase 0. It is **not for the current release** until the user says so.
- **Dana's C++ lives in the proxy,** with only the hook jumps written into game memory.
- **The install rule, clarified:** new files may be added to the installation folder. No existing file may be
  changed, even temporarily, except the DLC list (`dlc_packages.txt`).
- **Dana's packages install like chapters.** They are additions: the package goes in the `dlc` folder, its line in
  the DLC list, its header next to the others, under a number the loader picks, and everything is removed when the mod
  goes off. A .hodmod gains a "brings a package" entry, and the loader installs it with its chapter code. The virtual
  packages (M2) and Phase 0b are dropped.
- **Edits to existing game files run at runtime** through the proxy's redirect (M1). That includes our own Charlotte
  jump-kick sprite overlay, which today copies over `data/opd/player/tpf/p_tpf.opd` while on (confirmed by the user).
- **Packages are only for standalone content** (user, 2026-11-23): things that work on a normal game without any
  patch or proxy, such as level chapters, music packs and certain DLC characters. A mod that needs memory patches, code
  patches, proxy features or file edits gets no package. Its new data (item, soul and glyph rows, text) is appended to
  the game's own base tables and text banks by recipes and served at run time (M1), and its new files are served the
  same way. The official-DLC chest edits use the redirect's `content:` rows. So Shield Rod, Familiars, Glyphs and
  Nathan carry no packages; the global indexes of appended rows must not clash with the official DLC's (each port's
  design review settles them).
- **No online restriction by mods** (user, 2026-11-23): HoD's networking doesn't need players to run the same mods;
  the set code gets no resource values or proxy build (§7).
- **The proxy's `hodmods\` folder** (`modules.txt`, clone host libraries) stays next to the exe: it only adds files.
  The redirect table and built files may live there too.
- **New item, soul and glyph rows (user, 2026-11-23):** option 1 of the question below: a new `<set>_dlcNN.dat`
  served inside an official DLC package the mod already needs (redirect `content:` row), numbered above the
  official range. No packages for them.
- **Glyphs (user, 2026-11-23):** Arma Custos uses Dana's live STR buff (route A, the proxy's 4 hooks, as committed in
  125716d). Refectio without the OoE ROM uses Dana's procedural art (not "no effect").
- **Nathan (user, 2026-11-23):** one package for Nathan (an exception to "no packages for patch mods"), his two
  weapon rows in that package as Dana's mod has them, ship only once the CotM card sounds work (our own m4a renderer),
  clone building accepted as a "needs" status. Details: docs/research/NATHAN_PORT.md §8.
- **SotN sounds (user, 2026-11-23):** made with the full SPU port (`hodlib/ps1audio.py`, matched to Dana's outputs),
  packed into each mod's own XACT bank (`xact-bank-from-pcm`), served as M1 new files and loaded by the mod's proxy
  feature at each stage, as Dana does (Shield Rod E7 fallback, Familiars #18 bin 3). Not appended to the game's boot
  banks.

### 10.2 Still open


**Decided (user, 2026-11-23): option 1. Where new item, soul and glyph rows live without a package** (found 2026-11-23).

The official DLC continue the global numbering right after the base tables, from the player's own files:
- weaponset: base 0-134, then DLC 135-144;
- guardset: base 0-230, then DLC 231-249;
- soulset: base 0-52, then DLC 53-89;
- glyphset: base 0-4, then DLC 5-7.

So rows appended to a base table would take numbers the official DLC already use. The game loads the `<set>_dlcNN.dat`
tables, which set their own first number, only from installed packages. Dana used packages at high numbers (weapon
0xA0, souls 111-115, glyphs 8 and 9). Options:

1. **(Recommended)** Serve a new `<set>_dlcNN.dat` inside an official DLC package the mod already needs, as a new
   file through the redirect's `content:` rows. Only a table that package doesn't have qualifies: Chapter 8
   (package 02) has no weaponset table, and Chapter 7 (01) has no soulset table. Its first number puts the rows above
   the official range.
   - Nothing is installed, and the next start without the mod is stock.
   - Shield Rod, Familiars and Glyphs already need Chapters 7 and 8 for their chests.
   - Needs one in-game test, both with and without Nathan's rows: the game must accept a gap in the numbers (e.g.
     souls 90-110 empty).
2. Allow one small data-only package per mod for these tables. It goes against "no packages for patch mods", but it
   is how Dana did it.
3. Replace a base table (`<set>_dlcNN_base.dat`). Also a package, and it hides other mods' tables: no.

Test of option 1 (HoD Proxy session, 2026-11-23 01:33, on a game copy):
- A new `weaponset_dlc02.dat` (one Mace row, first 0xA0, made by the table-row recipe) was served by a `content:` row
  inside Chapter 8's package folder.
- The game's package scan opened and loaded it in the same pass as the other packages' tables, and its log shows no
  failure.
- The game ran a stage with Charlotte without trouble, and the copy was unchanged.
- **Not yet tested:** whether the item at 0xA0 is usable (chest, inventory, save). The next test is a chest that
  gives it.
None. Phase 0a and 0c are next (the HoD Proxy session); Phase 0b is dropped.
