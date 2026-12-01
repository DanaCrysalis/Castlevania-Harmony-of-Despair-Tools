# CVHDmods Phase 0: proxy spikes (HoD Proxy session, 2026-11-22)

**Update 2026-11-22 (the user, via the plan session): Phase 0b (virtual packages) is DROPPED.**
- Dana's packages install the way chapters do: the dlc folder plus the DLC list.
- Only 0a and 0c remain. Edits to existing game files still go through M1 redirects, including the Charlotte
  `data/opd/player/tpf/p_tpf.opd` overlay.
- The redirect table and the built files may live in `hodmods\`.
- The 0b parts below are kept as a record only. The spike's `HOD_SPIKE_VPKG` mode stays off, and **Run B is
  cancelled**.
- For M1, the facts that still matter are:
  - listing sizes must be patched for replaced files (the mount tree takes sizes from `FindFirstFileW`);
  - the `_wfopen` gap;
  - the write and delete APIs need hooks, so redirected targets are never written.

**Scope.** The plan was approved for building; not for the current release. Nothing here is in a shipped build, the
proxy or `CHANGELOG.md`. Nothing is committed, and the game has not been launched (no go-ahead yet).

**Spike code** (gitignored, outside `build_exe`'s package; `tools/hodproxy` is unchanged), in
`work/proxy_spike/`:
- `fsspike.cpp`, `fsspike.def`, `build_spike.cmd`;
- `test_fsspike.cpp`, the offline harness;
- `analyze_fslog.py`, the 0a analyser.

Static scripts are in my scratchpad (`phase0c.py`, `phase0c_out.txt`). See the HoD proxy owner note for the
earlier reading.

## 0c. Trampolines on Dana's exe functions: done (static, Wrexxial v0.6.0 harmonyrecomp.exe + .map)

**Sources.** `core/hooks.json`: 85 addresses, of which **43 are exe functions** (13 shared hub chains + 30 overrides)
and 42 are module functions.
- Module functions: Nathan's `836D....` (16) and the Catacombs modules (`857x`-`85Ax`, `893x`/`894x`, `8BF1`).

**Per-build fingerprint for all 43:** the size to the next map symbol, plus FNV-1a 64 over it (the same method as
`kCsFuncs`).
- **No base relocation falls inside any of the 43** (37,492 relocs in the exe). So the hash is stable under ASLR,
  exactly like the collshapes functions.
- The full table (address, size, hash) is ready to paste: scratchpad `phase0c_out.txt`.

**Entries:**
- **43 of 43 have prologues a whitelist decoder relocates as is:** push / sub rsp / mov reg,reg / mov reg,[rcx+x] /
  movaps [rsp+x] / mov imm.
- None has a RIP-relative operand, a branch, a ret or a reloc in the first 14 bytes. The covered entry length is
  14-20 bytes.

**Across all 34,306 recompiled functions:**
- **no direct branch targets bytes 1..13 of any function**, so a 14-byte entry jump is never jumped into;
- 98.5% have plain prologues. The rest (jmp tail thunks, tiny rets, 7 RIP-relative) are not among Dana's 43.

**Conflicts with our own hooks:**
- None of the 43 is one of Extended collision's 5 jumped functions (`823C31D8`, `823C2D80`, `823C29C8`,
  `823C2468`, `823C2720`).
- Dana's hub owns `823C4C40` (shape registration), `823C4EC8` and `823C5098`, which sit next to them but don't
  overlap. `823C3F30` (which our ports call) is only called by Dana's code, not hooked.
- Earlier I said Dana overrides `823C31D8`: **corrected**, it is only referenced in Dana's code, not in hooks.json.

**Plan rule (2026-11-22):** each of Dana's overrides goes into the proxy only if none of these does it cleanly, in
this order: data/recipes, then .hodmod patches, then calls to the game's own functions. So Phase 5 will likely hook
fewer than the 43 exe functions (the 61 counted earlier was the upper bound from grepping `REX_EXTERN`). Size the hub
and the trampoline table after each port's design review.

**Still to do in Phase 5:**
- unwind info for trampoline code (RtlAddFunctionTable) or a documented limit;
- module functions get per-DLL fingerprints, or source edits in clone-kit builds.

## 0a/0b. What the source says (rexglue-sdk at Wrexxial's pin; HarmonyRecomp src)

**All guest file access goes through the VFS.** This covers the guest CRT shims (`kernel/crt/file.cpp`) and
`NtCreateFile`.
- `HostPathDevice` builds its whole entry tree at mount time (`PopulateEntry`, recursive
  `FindFirstFileW`/`FindNextFileW`), and **file sizes come from the listing**.
- Opens are `CreateFileW` (`FileHandle::OpenExisting`, `MappedMemory::Open`).

**rexruntime links the STL statically**, so `std::filesystem` goes through its own imports: `GetFileAttributesExW`,
`FindFirstFileExW`, `CreateFileW` + `GetFileInformationByHandleEx`, `DeleteFileW`, `RemoveDirectoryW`,
`CreateDirectoryW`, `MoveFileExW`, `SetFileInformationByHandle`.

**`rex::filesystem::OpenFile` = `_wfopen`** (UCRT). It is used for content headers and license masks.
- **M1 therefore needs about 9 hooked imports**, not 4: `CreateFileW`, `GetFileAttributes(Ex)W`,
  `FindFirstFile(Ex)W`, `FindNextFileW`/`FindClose`, `_wfopen`/`_wfsopen`/`fopen`/`_fsopen`, `_stat64i32`.
- The write and delete APIs also need hooks, to refuse them on redirected paths.

**User content lives in the game install: `<game>\user\`.** Packages are at
`user\0000000000000000\58410A7A\00000002\<id>\` and headers at `...\58410A7A\Headers\00000002\<id>.header`.
- `ListContent` lists the package folders. A folder without a readable header (at least
  `sizeof(XCONTENT_AGGREGATE_DATA)` bytes; the license mask follows it) is skipped.

**Package mounts are writable** (`HostPathDevice`, read_only = false), and `Initialize` runs `create_directories`
when `exists()` is false. So a virtual folder must answer `exists` as a directory.

**The exe's `InstallDlcPackages` (dlc.cpp) runs at boot:**
- It **deletes** (`DeleteContent` = `remove_all` + header `remove`) every listed package whose name is not in
  `dlc_packages.txt`.
- It reinstalls listed packages that `ContentExists` says are missing.

**Consequences for M2:**
- A virtual package must be refused every delete. The spike refuses, and then dlc.cpp logs "could not be removed"
  and goes on.
- Its name should be in the list the game reads. `dlc_packages.txt` is read by the exe with `std::ifstream`, not
  through rexruntime, so serving a virtual list needs the exe's CRT open hooked too: the proxy can do that, by
  patching the exe's imports.
- **The virtual package's code modules must be registered** (modules.txt), or the game crashes loading its code, as
  dlc.cpp warns.


## The 0a spike: built, reviewed (5 rounds; rounds 4 and 5 clean), ready for one game-copy run

**Status:** `work/proxy_spike/out/fsspike.dll`, md5 **2c042043**. Offline tests: harness 33/33; `test_analyze.py` 19/19
(including an end-to-end run on a real spike log). The PE has no TLS directory.

**How it loads.** It is a dxgi stand-in, loaded by the unchanged HoD proxy as `dxgi.chain.dll`. It forwards dxgi and
does nothing unless `HOD_SPIKE_LOG` is set.

**What it logs:**
- Every loaded module's file-API import slots are patched. Later modules are patched on their second sighting by a
  rescan thread (3 minutes), pinned while they are walked.
- Each line carries the importer and a `#n` entry sequence number. A hook logs after its call returns, so on one
  thread an earlier line with a higher number is nested in the later call. This nesting is exact, with no timing.
- Hooked: `CreateFileW/A`, `GetFileAttributes(Ex)W`, `FindFirstFile(Ex)W`, `FindNextFileW`/`FindClose`, `DeleteFileW`,
  `RemoveDirectoryW`, `CreateDirectoryW`, `MoveFileExW`, `CopyFile(Ex)W`, `SetFileInformationByHandle`, `_wfopen(_s)`,
  `_wfsopen`, `fopen`, `_fsopen`, `_(w)stat64i32`, `remove`/`rename`/`_mkdir` (and the w versions), msvcp140's two
  `std::_Fiopen` (rexruntime's `std::fstream`), and `LoadLibraryW/A/ExW` (log only).
  - Reviewers checked this against rexruntime.dll's real import table: every path-taking file import is covered. It
    imports nothing from ntdll.
- `HOD_SPIKE_NT=1` adds the reference: the ntdll calls made by kernelbase and kernel32 (`NtCreateFile`, `NtOpenFile`,
  `NtQuery(Full)AttributesFile`, `NtQueryInformationByName`).

**`analyze_fslog.py <log> <game folder>`** reports:
- MISSES: game paths reached at the ntdll level that rexruntime never touched;
- uncovered accesses (per access): ntdll accesses, and other modules' calls, not nested in a rexruntime call;
- writes, deletes and creates under the game folder;
- relative-path calls, slots it couldn't patch, and DLL loads.

It gives **NO VERDICT** (exit 2) unless the four core ntdll hooks were written.

**Limits:**
- **DLL loads are not covered:** the loader opens DLLs inside ntdll. They are listed, and M1 doesn't need them.
- **Relative ntdll opens are counted, not checked.**
- **Some ntdll routes are invisible:** a rename destination inside `NtSetInformationFile`, and calls made from ntdll
  itself.
- **Paths containing ` [` or ` mode ` get cut** (false misses). The game folder must not contain them.
- **Attribution is by return address:** a tail call can blame the wrong module. Only false misses result.
- **Hooked kernel32 imports call kernelbase's version.** kernel32's own `LoadLibraryA` wrapper is skipped, which
  doesn't matter for the game.

## In-game run A (needs the user's go-ahead; on a game COPY only)

1. robocopy `recomps\wrexxial\game` (1.6 GB) to `recomps\wrexxial\game_spike`. Its path has no ` [`.
2. Put `work\proxy_spike\out\fsspike.dll` there as `dxgi.chain.dll`, next to the HoD proxy's `dxgi.dll`.
3. Start the copy's `harmonyrecomp.exe` with `HOD_SPIKE_LOG=<work\proxy_spike\runs\a.log>` and `HOD_SPIKE_NT=1`. Set
   no `HOD_SPIKE_VPKG`.
4. In the game, about 2 minutes: title, menus, Chapter 1 for about 30 s, and a DLC character.
5. Close the game by PID.
6. Run `analyze_fslog.py runs\a.log recomps\wrexxial\game_spike`.

**Pass:** no MISS and no uncovered access under `assets\`, `update\` and `user\` content, or each one explained. An
expected example is the exe's own `dlc.cpp` `std::ifstream` of `dlc_packages.txt`, which belongs to the install
rather than to game data reads.

**Standing check:** sha256 of the copy's `assets\`, `user\` and `dlc\` before and after (the spike only logs).

**Afterwards:** delete the copy, or keep it for Phase 2.

## Run A result (2026-11-22 23:31-23:33 KST; user's go-ahead; copy recomps\wrexxial\game_spike; lock taken and released)

**Verdict 0a: YES.** Every game-data access went through rexruntime.dll's own imports. The M1 import hooks will see
all of them.

**The runs:** spike 2c042043 chained behind the standard proxy. All patches went in: 25 rexruntime slots, 15 exe
slots, 5/5 kernelbase NT slots, 4 kernel32 NT slots, and none skipped.
- Run A: Soma, Chapter 1, fast start 10.9 s.
- Run B: Julius (DLC package11), Chapter 1, 10.6 s.
- Both games were closed by PID (9448, 38288).

**Per folder (`analyze_fslog.py`):**

| Run | Folder | Paths at ntdll level | MISS | Uncovered |
| --- | --- | --- | --- | --- |
| A | `assets` | 867 | 0 | 3 |
| A | `user` | 457 | 0 | 0 |
| B | `assets` | 864 | 0 | 3 |
| B | `user` | 464 | 0 | 0 |

- The 3 uncovered `assets` accesses are the exe's own startup existence checks (`GetFileAttributesExW` on `assets`,
  `default.xex`, `default.xexp`). They are not data reads.
- **Outside game data**, everything else came from:
  - the exe's own DLC installer (dlc.cpp: `dlc\*` packages and `dlc_packages.txt` through the exe's `_Fiopen`, and its
    `dlc` listing);
  - `harmonyrecomp.toml`, `logs\`;
  - the HoD proxy (hodmods\fastplay.*, modules.txt, baseclones.txt);
  - overlay probes (oculusmedium.exe, petromod…ogl).
  - None of these are M1 targets. The packages install like chapters now.
- **Relative opens (5):** four are the `d3d12.dll` search; one is rexruntime's optional `gamecontrollerdb.txt`, not
  found.
- **Writes under user\:** append-mode opens of the shader cache only, which changed nothing.
- **Standing check:** sha256 of the copy's assets\ + user\ + dlc\ (3,002 files) before and after: 0 added, 0 removed,
  0 changed.
- **DLL loads:** 104, out of scope as documented.

**Logs and reports:** `work/proxy_spike/runs/` (`a.log`, `b.log`, `a_report.txt`, `{a,b}_{assets,user}.txt`). The
copy was deleted afterwards; it takes about 3 s to recreate for Phase 2.

**Note for Phase 2:** the build exe itself imports `CreateFileW`, `FindFirstFileExW`, `GetFileAttributesExW` and
msvcp140 `_Fiopen`, for dlc.cpp, the toml and the logs. M1 hooks rexruntime only, as planned, so those are deliberately
left alone.
