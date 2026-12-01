# HoD proxy: owner note (HoD Proxy session, from 2026-11-22)

The user decided on 2026-11-22 that the HoD proxy gets its own session. That session is now its owner. Before this,
the Make-new-enemy tool session (local_6be41279-df8b-4da8-8fd6-d4a37a36f38a) owned it.

**Owned:** `tools/hodproxy/` (`hodproxy.cpp`, `collshapes.h`, `build.cmd`, `dxgi.def`, `test_collshapes.cpp/.py`) and
the `tools/bin/hodproxy/dxgi.dll` it builds.

**Not owned:** `tools/enemyai/hodai_exe.h`. The proxy includes this AI engine, but it stays with the Enemy Maker
session unless that session hands it over. Same for `hodlib/enemyproxy.py` (sync and placement; its keep-files are
`fastplay.keep` and `collision-shapes.keep`) and `play_chapter.py`. Other sessions ask this session for proxy changes.

Status: takeover only. No code changed, nothing built, committed or launched.

## What the proxy is (as of 2026-11-22, `hodproxy 2`)
- A `dxgi.dll` next to `harmonyrecomp.exe`. It forwards the 20 dxgi exports through jump stubs to
  `dxgi.chain.dll` (refused if it is another HoD proxy, detected by `kMark`) or to the system dxgi.
- **DllMain** (`proxy_attach`, small frame, heap buffers, no `thread_local`):
  - only in `harmonyrecomp.exe`, it opens `hodmods\hodproxy.log`;
  - `arm_fastplay` (the `HOD_FASTPLAY` nonce must match `hodmods\fastplay.json`, which is then renamed `.used`);
  - `patch_exe` patches the exe's import slot for `rexruntime!KernelState::RegisterRecompiledModule`.
- **At the first registration** (`hook_register`; no guest thread is running yet):
  - `install_hooks` finds the FunctionDispatcher by scanning `Runtime::instance()` for the vtable[0] == SetFunction.
  - Then, in this order:
    1. `collshapes_boot` when `HOD_COLLSHAPES=1`;
    2. H5 stage-enter (`sub_82479490`) for base clones, plus the bcx thunks (`AllocateThunk`);
    3. if Fast Play is armed, H0/H1 (logos and title) and H3/H4 (menus).
  - Finally it registers the `hodmods\modules.txt` modules, only when their `runtime` line matches rexruntime's
    TimeDateStamp and SizeOfImage.
- **Base clones / bcx:**
  - At each stage start, H5 inserts `hash(name) -> factory` into the exe's class map using the game's own insert.
  - Clones with their own AI or sprites get a per-object copy of the class vtable, with think (+112) and first update
    (+8) set to proxy functions.
  - `hodmods\baseclones.txt` (`engine`/`clone`/`gravity`/`opd` lines) is untrusted and checked line by line.
  - Every service is checked against the known code at the first stage; a mismatch turns off only that service.
- **Extended collision** (`collshapes.h`, Wrexxial v0.6.0 only):
  - Each function gets a size + FNV-1a 64 fingerprint check (`kCsFuncs`, 8 functions).
  - A boot self-check of 1,596,036 comparisons runs on scratch memory.
  - Then 14-byte `jmp [rip]` entry jumps go over the 5 functions. There is no trampoline: the ports replace the
    functions entirely.
- **Log lines other tools parse:**
  - Play and the Mod Loader read `hodproxy.log`: "hooks in place (logos, title)", "hooks in place (menus)", "the
    stage started", "baseclones: stage hook in place", "collshapes: on/off (...)".
  - The tools find the proxy by `kMark` ("dxgi.dll proxy for HarmonyRecomp enemy modules").
  - Don't change these strings without updating the readers.
- **Build:** `tools\hodproxy\build.cmd` (portable clang 20.1.8 in `toolchain\`, MSVC libraries via `tools\vsenv.cmd`;
  `-static`, `/DEF:dxgi.def`, libcmt).
- **Offline check:** `.venv/Scripts/python.exe -I tools/hodproxy/test_collshapes.py`.

## Rules I follow (standing + proxy-specific)
- **Native code:** no exe/runtime rebuilds; the proxy is the only native code we ship. No `thread_local`. DllMain work
  stays small, with heap buffers.
- **Every build:**
  - Fingerprint per build, fail closed: an unknown build logs "off (why)" and runs stock.
  - Boot-check: start with and without each `HOD_*` switch, still alive after ~25 s, and the expected log lines.
  - Record the md5 of every build given to testers.
- **Game launches:** only with the user's go-ahead in chat. Close the game and test servers by PID; never kill by
  image name.
- **Commits:** ask before committing. In shared files, partial commits with a private index.
- **Line endings:** LF, except CHANGELOG.md (CRLF).
- **Changelog:** every change goes in `CHANGELOG.md` (Unreleased).
- **Reviews:** 3-reviewer rounds (medium/high/max) until 2 clean rounds in a row.

## Hand-over received 2026-11-22 ~21:45 (proxy-handover-from-enemy-maker.md, the authoritative list)
- **Uncommitted work:** none. The last proxy commit is 99812ac, and tools/hodproxy plus hodai_exe.h are clean.
- **Builds:**
  - tools/bin dxgi.dll is **471b2df5**, the 0.4.0 rebuild of the 99812ac source. It is **not boot-checked**; the
    user said no more re-tests.
  - The game folder has **789e31c6**, partly checked.
  - Builds that passed in game: bd4ff976 (full) and 6a78ff05.
- **Owed in-game tests:** 226 (Chapter 1 with the mod on), 230 (two players online) and 231 (game_v060_tag).
- **Couplings:**
  - kEngine=2 must equal enemyproxy.EXE_ENGINE.
  - The parsed log lines are listed in the hand-over §3.
  - baseclones.txt limits: 8 MB and 64 clones.
- **Minor follow-ups:**
  - trace label wording;
  - restore-protect failure ignored;
  - the moving-platform (object) paths are not in the boot self-check;
  - build_exe could reuse the tested dll when the source hash is unchanged (rebuilds aren't byte-identical).

## Open items inherited (before the hand-over; superseded by the section above where they differ)
- **Extended collision:**
  - Passed in game with proxy bd4ff976: 224, 225 and section 5.
  - Still owed: two players online (230), another build (231), and the procs test (232, not proxy).
  - Risks noted in COLLISION_SHAPES.md §6.
- **Base clones** (owed-game-tests.md): many items of rounds 54-57 were tested on 2026-11-22 (part 31).
  - Still open: 162/163 (walls off in mode 1), and 168's Wrexxial gravity FAIL (+232 = 1.0).
  - Also open: "present" path (same stage twice), skeletal classes, and armc02 bat.
- **Unreviewed builds** noted earlier: f9cc12aa, 730959c6 and cd40ddcc. Which dxgi.dll is current (repo vs. game
  folder) is asked in the hand-over.
- **Plan Q5** (later): move `modules.txt` and the clone libraries out of `<exe>\hodmods\`.

## CVHDmods: status 2026-11-22 late
- **Approval:** the plan is approved (not for the current release). Phase 0b and Phase 3 (virtual packages) are
  dropped: Dana's packages install like chapters.
- **Phase 0c:** done (static).
- **Phase 0a:** the spike is built in `work/proxy_spike` (gitignored, not shipped; `tools/hodproxy` unchanged) and
  reviewed in 5 rounds (rounds 4 and 5 clean). Offline tests pass.
- **Game-copy run:** done 23:31-23:33 on the user's yes. **Verdict: YES**, every game-data access goes through
  rexruntime's imports. The copy was unchanged and then deleted.
- **Phase 0 status:** complete for the proxy side. Phase 2 (M1) and Phase 5 wait for the plan session's go.
- **Details:** `cvhdmods-phase0.md`.

## CVHDmods plan (docs/research/CVHDMODS_PLAN.md): proxy phases 0, 2, 3, 5 are mine. NOT built until the user approves.

### Phase 0 feasibility, from reading the sources (rexglue-sdk commit pinned by Wrexxial v0.6.0, the v0.6.0 binaries)

**(a) Which game file opens go through rexruntime's imports.**
- **Guest file access always goes through the VFS:**
  - The guest CRT shims (`kernel/crt/file.cpp`: `CreateFileA_entry`, `FindFirstFileA_entry`, ...) and `NtCreateFile`
    all go through `VirtualFileSystem::OpenFile` / `ResolvePath`. None touches host files directly.
  - A `HostPathDevice` mount (`game:`/`d:`, `update:`, and each DLC package root) **builds its whole entry tree at mount
    time** (`PopulateEntry`, recursive `ListFiles` = `FindFirstFileW` / `FindNextFileW`).
  - Sizes come from that listing (`nFileSize*` -> `entry->size_`).
  - Opens use `FileHandle::OpenExisting` -> `CreateFileW`; mapped opens use `MappedMemory::Open` -> `CreateFileW`.
  - Missing entries are resolved lazily through `ListFiles` again.
  - So **listing hooks must report the replacement's size** (mandatory, not cosmetic), and the hooks must be live
    before `SetupVfs`.
- **Timing is fine:**
  - `rexruntime.dll` imports `dxgi.dll`, so the proxy's DllMain runs before any rexruntime code.
  - The IAT is already bound then; `patch_exe` relies on the same fact for the exe.
  - Patching a few rexruntime IAT slots in DllMain is the same small kind of work as today.
- **rexruntime's KERNEL32 imports:**
  - Relevant to the four hooks: `CreateFileW`, `GetFileAttributesExW`, `FindFirstFileW`, `FindNextFileW`.
  - Also imported: `CreateFileA`, `FindFirstFileExW`, `GetFileInformationByHandleEx`, `GetFileSize(Ex)`,
    `ReadFile`, `CreateFileMappingW`.
  - The STL (`std::filesystem`) is linked **statically** into rexruntime: MSVCP140 exports no `__std_fs_*`.
    `std::filesystem::exists`/`file_size`/`is_directory`/`directory_iterator` therefore go through rexruntime's own
    `GetFileAttributesExW` / `FindFirstFileExW` / `CreateFileW` + `GetFileInformationByHandleEx`.
  - **Add `FindFirstFileExW`** to the hook list.
- **Gap the plan does not list:** `rex::filesystem::OpenFile` = **`_wfopen`** (UCRT, `api-ms-win-crt-stdio`). The UCRT
  calls `CreateFileW` from its own imports, so the rexruntime `CreateFileW` hook never sees these opens. They are:
  - the **content header** reads (`ReadContentHeaderFile`, `LoadPackageLicenseMask`);
  - `HostPathEntry::Truncate`;
  - other `OpenFile` callers.
  - rexruntime imports `_wfopen`, `_fsopen`, `fopen` and `_stat64i32`, so these can be hooked the same way, through
    the import slot. **Add `_wfopen` (and `_fsopen`/`fopen`/`_stat64i32` for safety)**.
- **The exe's own imports** (`CreateFileW`, `FindFirstFile(Ex)W`, `GetFileAttributesExW`) belong to its `dlc.cpp`
  installer and other host code. Leave them unhooked, as the plan says.
- **Conclusion:** M1 is feasible with about 8 import hooks, not 4. The rest of the design stands: per-start table,
  read-only, normalised paths, targets only inside loader_data.
- **Spike 0a still needs a logging-only build on a game copy** to confirm that no game read goes another way.

**(b) Virtual packages.**
- **How the content manager enumerates:**
  - `ListContent` lists `content_root/<xuid>/58410A7A/00000002/` with `FindFirstFileW` (directories only).
  - For each directory it then needs `Headers/00000002/<id>.header`: `std::filesystem::exists`, then `_wfopen`, then
    `file_size`, then a `XCONTENT_AGGREGATE_DATA` read. A license mask follows it, via `LoadPackageLicenseMask`.
  - Without a header, the package is skipped.
- **The mount is writable:** each package is mounted as a **writable** `HostPathDevice`
  (`ContentPackage`, read_only = false).
  - Its `Initialize` **creates the folder** when `exists()` says it is missing.
  - So the virtual folder must answer `GetFileAttributesExW` as a directory, or the runtime writes a real folder into
    the user content tree. That would break the runtime-only rule.
- **Design implication:**
  - Use a **prefix redirect** (the whole `<content>/<id>/...` tree maps to `loader_data/built/pkg/<id>/...` in
    `CreateFileW`/`GetFileAttributesExW`/`FindFirstFile(Ex)W`), not per-file lines.
  - Inject `<id>` into the parent's listing, and virtualise the header file (served through the `_wfopen` hook).
- Feasible on paper. The spike is still needed: the game may also check something through Xam (license, content
  flags).

**(c) Trampolines on the recompiled host functions** (capstone over harmonyrecomp.exe v0.6.0 with its .map).
- **Across all 34,306 `sub_` functions:**
  - 98.5% have a plain prologue in the first 14 bytes (push/mov/sub/movaps): copy it as is.
  - 297 have a `jmp` there (tail thunks), 173 return within 14 bytes, 45 have a `jcc`, and 7 have a RIP-relative
    operand.
  - None is shorter than 14 bytes to the next symbol.
  - **No direct branch anywhere targets bytes 1..13 of any function.** The recompiler never loops back into the host
    prologue, so a 14-byte entry jump cannot be jumped into.
- **The 61 exe functions Dana's code names** (`REX_EXTERN(sub_...)`; an upper bound, since some are only called):
  - **all 61 have plain prologues**, with no RIP-relative, branch or ret in the first 14 bytes;
  - their sizes are 336-20,032 bytes.
  - A small x64 length decoder is therefore enough: push/pop, mov/lea reg-mem with no RIP, sub/add imm, movaps
    [rsp+x], nop. Refuse anything else, so that function's feature stays off. The fingerprint gate stays as in
    collshapes.
- **Conflict:** Dana overrides `sub_823C31D8` (the cell read) and uses `823C3F30`/`823C5098`. Extended collision
  replaces `823C31D8` fully.
  - Phase 5's hub must own that entry and run collshapes as one chain participant (or its port as the "original").
  - Don't write two jumps on one entry.
- **Also:** about 44 of Dana's 105 addresses are module functions (`836D....`, `85xx`/`89xx`/`8BF1....`). Those live
  in the module host DLLs (`harmonyrecomp_DLL_*.dll` / clone-kit builds), so they need their own fingerprints per DLL.
  For clone-kit modules, a source edit is preferable.
- **Unwinding:** while the relocated prologue runs in the trampoline, there is no unwind info for that address. An
  exception or a stack walk (Tracy, crash dumps) in those few instructions would fail. Add RtlAddFunctionTable entries
  for the trampoline pages, or accept this and document it.

### My view of the CVHDmods proxy phases
- **Phase 0:** a logging-only build on a game copy settles (a) and (b) in one launch. (c) is answered statically
  above and is favourable.
- **Phase 2 (M1): feasible, medium.**
  - The hook list grows to `CreateFileW`, `GetFileAttributesExW`, `FindFirstFileW`, `FindFirstFileExW`,
    `FindNextFileW`, `_wfopen`/`_fsopen`/`fopen`/`_stat64i32`.
  - Plus the size patching in listings, and a per-handle find-state for injected entries.
- **Phase 3 (M2): feasible on paper, highest uncertainty.**
  - Prefix redirect, header virtualisation, and avoiding the writable mount's `create_directories`.
  - The fallback (Q4) exists.
- **Phase 5 (M4): feasible, low risk for the 61 exe functions.** Trampolines with a whitelist decoder, the hub with
  chain order, `HOD_FEATURES`, and folding collshapes into the hub for `823C31D8`.
  - Porting ~360 KB of C++ into the proxy is the real cost. It must follow the proxy rules: heap state, no
    `thread_local`, nothing in DllMain.
  - Recommend separate .h/.cpp files per feature and per-feature self-tests like `test_collshapes`.

Scratch scripts (read-only), in `C:\Users\<you>\AppData\Local\Temp\claude\5884175b14474b45\c2b5988a-7624-4dca-a7fb-2b9912a395d8\scratchpad\`:
- `entries.py` (all functions);
- `dana_entries.py`, `dana_targets.py` (Dana's 61 functions and the branch-target scan);
- `dana_funcs.txt`.
