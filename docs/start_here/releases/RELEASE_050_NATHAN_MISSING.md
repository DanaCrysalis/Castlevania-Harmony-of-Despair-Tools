# 0.5.0 -> 0.5.2 release investigation log

(Copied from the side-session notes folder on 2026-11-25; home-folder paths shown as %USERPROFILE%. The summary and pointers are in ../RELEASES_START_HERE.md.)


Investigated 2026-11-25 by a side session (read-only; nothing changed, built or launched).

## Root cause

The released package is the **compiled** kind (`make_package.py` without `--python`). In that mode the
`tools/` folder of the package is a straight copy of `work/exe/tools` (what `tools/build_exe.py` makes with
Nuitka); `make_package.TOOL_DIRS` is used **only** for the old `--python` package.

`build_exe.py` compiles the Python of `nathanmodule`/`cotmmodule` into `hodtools.exe` (the strings are in the
exe: `nathanmodule` x28, `cotmmodule` x14), but its `DATA` list (the folders shipped as files beside the exe) has
only `editor/static`, `modloader/static`, `modloader/mods`, `enemyai`, `hodlib/ai_originals`. **The C++ that the
player's PC compiles, `tools/nathanmodule/src/` and `tools/cotmmodule/src/`, is in neither the exe nor the
package.** (`TOOL_DIRS` lacks them too, so a `--python` package would be broken the same way.)

The frozen `nathanmodule.py` still resolves `HERE` to `<package>\HoD Editor Files\tools\nathanmodule`, so
`SOURCES = <that>\src\nathan_module.cpp` points at a file that isn't there — exactly the player's path.

### Why the raw `[Errno 2]` text

`hodmods.py:249-256` → `playerhost.status()` (`playerhost.py:532`). For each package it computes the cache key
**before** asking whether clone building is set up:

1. `extra_for()` imports `nathanmodule` (works: it is in the exe) and calls `extra(headers_dir)`. `extra()` checks
   only the *generated headers* — they exist (the player's gear/"cog" run wrote them; Dana's report that "the cog
   said it did" matches) — and returns `SOURCES` unchecked.
2. `extra_digest()` opens each source → `FileNotFoundError`. `status()` catches only `PlayerHostError` around it,
   so the `OSError` propagates to `hodmods.py`, which shows `str(e)` as an "incompatible" reason.

So it is reached whether or not clone building is set up, and setting up the kit can't fix it.

### CotM enemies: same gap, clearer message

`cotmmodule.extra()` checks its own sources (`cotmmodule.py:116-119`), so `cotmkit.status()` returns
`("incompatible", "the CotM module code for DLL_PWorm can't be built: the CotM module sources lack ...")`.
CotM enemies **can't be turned on either** in 0.5.0 (not yet reported by players, but certain from the code).

## Every player-side build input missing from the package

| needed by | path (under `HoD Editor Files\tools\`) | in 0.5.0? |
|---|---|---|
| Nathan (`playerhost` → `nathanmodule.extra`) | `nathanmodule/src/` — `nathan_module.cpp` + 10 headers (`nathan_*_guest.h`, `nathan_dss_*.h`, `nathan_tackle_state.h`) | **missing** |
| CotM enemies (`cotmkit.extra` → `cotmmodule.extra`) | `cotmmodule/src/` — 10 `.cpp` (pworm/cerbs/sbomb module/shot/soul/spell) + `cotm_common.h`, `cotm_orb_spell.h`, `cotm_puppet_shot.h` | **missing** |
| every clone build (`enemymodule.ENGINE_DIR`) | `enemyai/` (`hodai_engine.cpp`, `hodai_exe.h`, `hodai_game.h`, `hodai_vm.h`) | present |
| | `nathanmodule/test`, `cotmmodule/test`, `test_*.py` | not needed |

Other things `enemymodule`/`clonekit` read (rexglue, the runtime build tree, `default.xex`, the TU2 toml) come
from the clone kit / the game install, not the package. `tools/enemymodule/CMakeLists.txt` is not read by the
player-side path (clonekit keeps `CMakeLists.txt` from the downloaded kit's own trees). glyphs / shield-rod /
familiars have no player-module or cotmkit code path, so they are not affected by this.

## Which downloads are affected

* **Full package** (`dist/HoD-Editor-0.5.0-SUPERALPHA.zip` and `.7z`, `dist/HoD Editor/`): affected. The zip has 0
  entries containing `nathanmodule` or `cotmmodule`; `tools/enemyai/` has its 5 files.
* **GitHub release** (`dist/github-release-0.5.0-SUPERALPHA/…zip`): made by copying the package, so the sources are
  missing there too — but it also leaves out `nathan.hodmod` / `cotm-enemies.hodmod`, so no player sees the error
  there. (Note for the fix: if Dana's code is meant to stay out of the GitHub release, `make_github_release.py`
  should also drop `tools/nathanmodule/src` and `tools/cotmmodule/src` once they are shipped — user's call.)

## The fix (proposed, not applied)

1. **`tools/build_exe.py` `DATA`** — add
   `("nathanmodule/src", "nathanmodule/src"), ("cotmmodule/src", "cotmmodule/src")`
   (comment: the C++ the player's PC compiles through the clone kit). This is the one that matters for the
   released kind. Optional but safer: add `"nathanmodule", "cotmmodule"` to `PACKAGES` (or `--include-module`
   `nathanmodule.nathanmodule`, `cotmmodule.cotmmodule`) so the dynamic `importlib` imports never depend on Nuitka
   happening to follow them. `sources_hash()` already walks every `DATA` root, so the stamp check in
   `make_package` will force the rebuild. (Side note: `sources_hash` does not cover `nathanmodule/*.py` or
   `cotmmodule/*.py` themselves — only `PACKAGES` dirs — so a change there would not be caught by the stamp;
   adding them to `PACKAGES` fixes that too.)
2. **`tools/make_package.py` `TOOL_DIRS`** — add `"nathanmodule": ("test", "__pycache__")`,
   `"cotmmodule": ("test", "__pycache__")` for the `--python` package.
3. **Clearer message** — in `nathanmodule.extra()`, check `SOURCES` and `SRC` exist like `cotmmodule.extra()` does
   (raise `NathanModuleError("the Nathan module sources lack …: reinstall the tools")`); `extra_for` then wraps it
   as `PlayerHostError`. Also catch `OSError` around `extra_digest(...)` in `playerhost.status()` (and `pending()`
   already does) so a missing file never surfaces as raw `[Errno 2]`.
4. **Check that would have caught it** — in `make_package.py`, after the tools are copied (both kinds), a
   `check_build_inputs(tools)` that fails the build unless every file of `tools/nathanmodule/src`,
   `tools/cotmmodule/src` and `tools/enemyai/*.cpp|*.h` exists at the same relative path in the package; derive
   the list from the code, not by hand: for each `playerhost.CODE` package and `cotmmodule`, every file in its
   `src/`, plus each `cotmmodule.source(name)` for `name in MODULES` and `nathanmodule.SOURCES` (relative to
   `tools/`). Plus a unit test (e.g. `tools/test_make_package.py`) asserting that every `playerhost.CODE`
   package's `src` and `cotmmodule/src` are covered by both `build_exe.DATA` and `make_package.TOOL_DIRS`, so the
   lists can't drift without the test failing.

### Player workaround until a rebuild

Copy the two folders from the repo into the unpacked release:
`tools/nathanmodule/src` → `HoD Editor Files\tools\nathanmodule\src\` and
`tools/cotmmodule/src` → `HoD Editor Files\tools\cotmmodule\src\`.
The frozen modules look exactly there, so this should clear the error (then "needs clone building" if the kit
isn't set up). Not tested here (no game launches / builds allowed in this task).

## Is a rebuilt 0.5.0 package needed?

**Yes.** Both shipped CVHDmods with native code (Nathan and the CotM enemies) can never be turned on from the
0.5.0 full package. After the fix: `build_exe.py` (forced anyway by the stamp), `make_package.py`, then
`make_github_release.py` (not strictly needed for players, but its zip is a copy of the package and should
match). Whether it is a rebuild in place of 0.5.0 or a 0.5.1 is the user's / main session's call; a CHANGELOG
entry is due either way (memory: keep a changelog). A boot check plus one Nathan clone build on a test copy (not
`game_fresh_v060`) would confirm it end to end.

## Update: second missing input (found from a player's hotfix-1 test)

After hotfix 1 the player got `[Errno 2] ... tools\hodlib\playermodule.py`. `playerhost.build_step_files()` hashes
the build steps' own source files into the cache key: `inspect.getsourcefile(m) or m.__file__` for
`playermodule` and `enemymodule`, plus the file of `extra["patch"]` (`nathanmodule.py`). In the compiled exe there
are no `.py` files, so `getsourcefile` gives None, `__file__` points at a missing file, and `open()` fails. This hits
Nathan and the CotM enemies alike (cotmkit's digest calls the same function).

Hotfix 2 (`dist/HoD-Editor-0.5.0-SUPERALPHA-hotfix2.7z`, includes hotfix 1) adds `hodlib/playermodule.py`,
`hodlib/enemymodule.py`, `nathanmodule/nathanmodule.py` from 7c360c6, plus both `src/` folders. All 27 files are
byte-identical to 7c360c6. Not tested in the real exe.

Proper fix, in addition to the above: either ship those `.py` files as data (`build_exe.DATA`), or better, make
`build_step_files`/`extra_digest` not need source files in a frozen build: hash the version
(`hodlib.version.VERSION` + `build_exe` stamp) when the file isn't there. The package check should then also cover
every file `extra_digest` opens (call `playerhost.extra_digest` for Nathan and each CotM module against the built
package's layout, e.g. by running the frozen exe's own self-check command).

## Update 2: "DSS isn't working" after hotfix 2 (no details yet)

Hotfix 2 got Nathan on (the module built). No further missing file found in the code: the only reads of the tools'
own files are playerhost.build_step_files (fixed by hotfix 2) and resrecipes.code_hash (tolerates missing files).
The released proxy (tools/bin/hodproxy/dxgi.dll) has nathan-dss. Open questions for the player: do they own any
cards (a new Nathan has none; they drop from enemies and Hard boss chests, never tested in game per
CVHDMODS_KNOWN_BUGS_0.5.0), does holding Y show cards, what exactly fails. Asked for <game folder>\hodmods\hodproxy.log
and modules.txt.

Player detail: "the sound goes off but nothing happens, no gold pulse, no fire whip; Card Swap shows no cards".
The cast sound is the module's own code (it runs); the gold palette, the whip clips and the card/effect layers are
all the proxy's nathan-dss handlers (nathan.h E2/E3/E4/E6, "only with the art"). So nathan-dss isn't drawing.
Likeliest: the game was started without the Mod Loader's Start (Steam / the exe), so HOD_FEATURES isn't set and
the hub runs only the implied collision guard (hub.h boot), while modules.txt still loads the module. Otherwise
hodproxy.log names it: "nathan-dss: no DSS art (...)", "no data file nathan-dss.dat", a fingerprint refusal
(not Wrexxial v0.6.0's exe), or "the effect palette (p_wpf0's) is still not loaded". Not a missing package file.

## Update 3: the player's hodproxy.log: their exe fails the hub fingerprints

Log: redirects on; `features: refectio/arma-custos/familiars off (sub_8244FFF8 ...)`, `shield-rod off (sub_82450658)`,
`collision-guard off (sub_823C4C40)`, `nathan-dss off (sub_8244CA98 is not the one of Wrexxial v0.6.0)`; only
card-icon on (6 hooks). The player module registered. So DSS visuals are off AND the collision guard (the Nathan-only
crash fix, dfe1695) is off for this player.

Wrexxial ships no prebuilt exe: HarmonyRecomp-Setup.exe compiles the game on each player's PC (README). Our
installs are all our own builds (build-wrexxial.cmd): `game` (dev 2d977c2, sha e0a7cbae..., copied to game_release,
game_nathanmod, game_itemtest, game_catacombs) and the tag build `game_v060_tag` = `game_fresh_v060` (d463df3f...).
The fingerprints were taken from `game` (test_collshapes.build_check). Checked with
scratchpad fpcheck.py: every kSpecs fingerprint matches BOTH our builds (all 9 features ok), so two different
compiles agree; the player's differs in 4 big functions, while card-icon's match.

Not known yet which: (a) a CVHDmods exe of Dana's own (their core overrode exactly these functions: player update,
guard start, collision lock, spawn event), (b) a different DLC set or toolchain in their Setup compile shifting the
code, (c) a newer Wrexxial build. Ask the player: sha256 of harmonyrecomp.exe, the top of setup.log, dlc_packages.txt,
and whether that folder ever had CVHDmods' own exe/core.

If (b)/(c): every 0.5.0 player may lose these features. Proxy follow-up (hod-proxy session's): fingerprint with
rel32/RIP displacements masked, or a few known variants, and the Mod Loader should surface "features: ... off"
lines from hodproxy.log after a Start instead of letting the mod look on.

## Update 4: ROOT CAUSE of the features being off: the fingerprints depend on the install path (all players)

Player's exe (Downloads\harmonyrecomp.rar, sha 1584c415..., 48240640 bytes, PE stamp 2026-11-24 10:00:00): an
official HarmonyRecomp-Setup build (its .rdata names `D:/Games/.../(XBLA)/.setup/package/src/src/dlc.cpp` etc.),
v0.6.0. Compared with our tag build (scratchpad hookcmp.py, capstone, displacements and branch targets masked):
**all 34 hooked functions are the same code at the same RVA**; 13 match byte for byte (card-icon's 6 among them),
21 differ **only in address displacements**.

Why: the exe embeds `__FILE__` paths of the build tree (assert/log strings). Their path is longer than ours, so
.rdata grows 0x130 bytes, constants after them move, and every RIP-relative reference to them changes its disp32.
The hub's FNV-1a over the raw host bytes (hub.h:529) therefore fails for any function touching moved constants.
Our two builds matched only because both were built in the same folder.

**Impact: every 0.5.0 player** (Setup builds in `<their install>\.setup\package`) gets nathan-dss, shield-rod,
familiars, refectio, arma-custos and the collision guard switched off; only features whose functions touch no moved
data (card-icon) run. Nathan plays with no DSS visuals and without the crash guard; Shield Rod / Familiars / Glyphs
don't work either.

Fix (hod-proxy session's code): fingerprint with relocatable fields masked. E.g. test_collshapes.build_check
(capstone) also emits, per hooked function, the offsets of disp32 / rel32 fields; the proxy zeroes those bytes
before FNV (or compares against a masked reference). Verified offline that this makes all 34 match the player's
exe. Then: a test on two builds from different-length paths, a new hodproxy dxgi.dll, and a rebuilt package
(with the nathanmodule/cotmmodule fixes). No workaround for players without a new proxy.

## Update 5: 0.5.1-SUPERALPHA built (user's request), 2026-11-25 ~20:25 KST

Worktree `work/release051` (branch release/0.5.1-superalpha from main d352b51, UNCOMMITTED): package fixes (build_exe
DATA/MODULES, make_package BUILD_INPUTS + test_make_package.py, playerhost compiled-program key + code_missing,
Mod Loader warning from hodproxy.log, make_github_release drops the two src folders) + hod-proxy's 2f297f8, bef9b3d,
050f72c (AOB masked fingerprints; warn, never block). Two clean review rounds each side. Outputs in main dist/:
HoD-Editor-0.5.1-SUPERALPHA.zip/.7z, github-release-0.5.1-SUPERALPHA/, DISCORD_/RELEASE_NOTES_0.5.1-SUPERALPHA.md.
Packaged Mod Loader on a game copy with Nathan's headers: no error (0.5.0 package: the players' [Errno 2]).
Pending: user's OK for the dxgi.dll boot check; commits (release branch, and the package fixes onto main).

## Update 6: 0.5.1 boot check passed; committed (2026-11-25 20:31-20:40 KST)

User's OK in this session's chat. game_release: Mod Loader Start (kit loader, 0.5.1 dxgi.dll): collision-guard,
nathan-dss (22 hooks) and card-icon on, self-check passed, no off/warning lines, 53 s alive; plain start as Nathan in
stage31_99: collision-guard on, 51 s, no crash. Lock released; kit's dxgi.dll restored. Commits (not pushed):
release/0.5.1-superalpha af04d2e (proxy) + aa46896 (package fixes, the package's tree); main 8d71c5f (same package
fixes on top of the proxy commits). Follow-up left: resrecipes.code_hash in the compiled program (pre-existing).
