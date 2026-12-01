# Research: WebAssembly runtime for the dxgi.dll proxy (2026-11-25)

Method: GitHub pages via web fetch, plus shallow clones of wasm3 and WAMR (HEAD) grepped for
TLS / exception handlers / metering. No compiler on this machine, so NO binary sizes were measured
(sizes below are vendor claims). Things marked (?) are unverified.

## Comparison

| | wasm3 | WAMR (iwasm) | wasmi (C API) | Gas injection (wasm-instrument / Binaryen) |
|---|---|---|---|---|
| Licence | MIT | Apache-2.0 WITH LLVM-exception | MIT or Apache-2.0 | wasm-instrument MIT/Apache; Binaryen Apache-2.0 |
| Maintenance | README still carries the 2022 "minimal maintenance phase" notice, BUT the author has been very active again: v0.9.0 tagged 2026-08-24, v0.9.1-beta.1 2026-09-10, ~100 commits Jun-Sep 2026, HEAD 2026-09-29 (atomics, exceptions API, continuations, snapshots). Before that: v0.5.0 (2021-06) and nothing between 2024-09 and 2026-06. | Active (Bytecode Alliance). 2.4.6 on 2026-11-17, 2.4.5 2026-06-29, 2.4.4 2025-11-24; HEAD 2026-11-22. Regular bug-fix releases | Active; 1.x and 2.0 (2.0.0-beta Mar 2026, 2.0.0 on docs.rs) | wasm-instrument (Rust) is a fork of parity-wasm-based pwasm-utils; low activity (?). Binaryen is active but has no stock gas pass |
| Metering | Built in (new in 0.9.x): `d_m3HasGasMetering` (default 1), `m3_SetResourceLimit(c_m3Limit_GasUnits)`, weighted per-op cost table, charged per basic-block segment; also memory/table/stack limits and a `d_m3DeterministicProfile` | Built in since 2.3.1 (2025-06): `WAMR_BUILD_INSTRUCTION_METERING=1`, `wasm_runtime_set_instruction_count_limit()`. Classic + fast interpreter only (not AOT/JIT). Plain instruction count, not weighted | Built in "fuel" (store fuel API) | Load-time injection: adds a counter global + decrement/check at each basic block, runtime-independent |
| TLS | `M3_THREAD_LOCAL` (`__declspec(thread)`/`__thread`) in `m3_core.c:321` (one pointer, stack base) and in `m3_host_posix.h` (guard frame + 64 KB `static M3_THREAD_LOCAL u8 stack[]`, POSIX only). Overridable: `-DM3_THREAD_LOCAL= -DM3_HAS_THREAD_LOCAL=0` | Windows: `os_thread_local_attribute` = `__declspec(thread)` (platform_internal.h:101): `exec_env_tls` pointer (wasm_runtime_common.c:183), `thread_stack_boundary`, `thread_signal_inited` (win_thread.c) plus Win32 `TlsAlloc`. All small. Not gated by a clean single flag (?) | Rust std; `thread_local!` possible inside std (?) | none (offline tool) |
| Exception / signal handlers | Default on MSVC x64: `d_m3GuardedMemory=1` -> 8 GiB VirtualAlloc reservation per memory + `__try/__except` (no VEH). Turn off with `-Dd_m3GuardedMemory=0` -> software bounds checks, no handler | Default x86-64 Windows: `OS_ENABLE_HW_BOUND_CHECK` -> `AddVectoredExceptionHandler(1, ...)` (wasm_runtime_common.c:440, ref-counted, called at runtime init) and `SetThreadStackGuarantee`. Turn off with `-DWAMR_DISABLE_HW_BOUND_CHECK=1` (cmake; = `WASM_DISABLE_HW_BOUND_CHECK=1` macro) | Rust panics/aborts; wasmi uses software checks, no signal handlers (?) | none |
| Bounds checks | software or guard pages (option) | software or HW (option) | software | n/a |
| Security record | OSS-Fuzz; ~19 CVE records 2021-2025 (mostly v0.5.0: heap overflow, OOB write, DoS, leak CVE-2025-15572); upstream fixed none for years. 0.9.x is a large rewrite-ish surface (atomics, continuations, snapshots) with little field time | Many CVEs but fixed promptly: 2.4.6 (OOB write in strtol/realloc/module_malloc, WASI double fetch), 2.4.5 (CVE-2026-54912/13/14: fast-interp heap overflow, uninit read, poll_oneoff), 2.4.4 (CVE-2025-64704/64713), 2.4.2, 2.3.0. Most are WASI/libc-builtin/fast-interp/JIT; disable those | Rust memory safety; very few advisories | Tool bug = metering bypass only |
| Size | README: ~64 KB code, ~10 KB RAM minimum (vendor claim; source tree is now 812 KB of C, so a full 0.9.x build is bigger) | docs: interpreter-only core is ~tens of KB to ~100 KB; fast-interp is ~2x faster, ~2x memory (vendor, not measured) | Rust static lib, several MB (?) | tool only; adds a few % code |
| Windows | Win32 host layer; MSVC / clang-cl / MinGW supported (guarded memory needs MSVC/clang-cl) | First-class (MSVC/cmake, win_thread.c, win_memmap) | Rust toolchain needed to build the C API | n/a |
| C API | `wasm3.h`: `m3_NewEnvironment/Runtime/ParseModule/LoadModule/LinkRawFunction/Call` - tiny, simple | `wasm_export.h` (native, richer) and standard `wasm_c_api` | Standard Wasm C API (`wasm.h`) | n/a |
| Build | plain C99, no deps, ~50 source files, drop into our tree | CMake, many options, C | Cargo + C header; adds Rust to our build | Rust/C++ tool in the build chain |

## Build options that satisfy our constraints

wasm3 (compile as part of our DLL, MSVC):
```
-Dd_m3GuardedMemory=0            # IMPORTANT: default is 1 on MSVC x64 (reservations + __try/__except)
-DM3_THREAD_LOCAL= -DM3_HAS_THREAD_LOCAL=0   # removes the only Windows-reachable TLS (m3_core.c stack-base cache)
-Dd_m3HasGasMetering=1           # default; use m3_SetResourceLimit(rt, c_m3Limit_GasUnits, n)
# do not define d_m3HasWASI / uvwasi unless wanted (we want no WASI: host functions only)
# optionally -Dd_m3DeterministicProfile=1 for reproducible runs; c_m3Limit_MemoryBytes to cap memory
```
Verify after build: `dumpbin /imports` shows no AddVectoredExceptionHandler/SetUnhandledExceptionFilter,
`dumpbin /headers` has no .tls directory (IMAGE_DIRECTORY_ENTRY_TLS size 0). Check native-stack-limit
(`d_m3MaxNativeStack`, `m3_NativeStackLimit`) still works with TLS off (it re-reads the base each call).

WAMR (cmake, interpreter only):
```
-DWAMR_BUILD_PLATFORM=windows -DWAMR_BUILD_TARGET=X86_64
-DWAMR_DISABLE_HW_BOUND_CHECK=1 -DWAMR_DISABLE_STACK_HW_BOUND_CHECK=1   # no VEH, no stack guarantee
-DWAMR_BUILD_INTERP=1 -DWAMR_BUILD_FAST_INTERP=0 (classic) -DWAMR_BUILD_AOT=0 -DWAMR_BUILD_JIT=0 -DWAMR_BUILD_FAST_JIT=0
-DWAMR_BUILD_INSTRUCTION_METERING=1
-DWAMR_BUILD_LIBC_BUILTIN=0 -DWAMR_BUILD_LIBC_WASI=0 -DWAMR_BUILD_THREAD_MGR=0 -DWAMR_BUILD_SHARED_MEMORY=0
-DWAMR_BUILD_REF_TYPES=0 -DWAMR_BUILD_SIMD=0 -DWAMR_BUILD_BULK_MEMORY=0  (MVP only)
```
The remaining `__declspec(thread)` in WAMR (`exec_env_tls`, win_thread.c) is NOT removable by a flag as far as I
saw (?); it is tiny (pointers/bool) but it is still an implicit TLS section, i.e. the thing we want to avoid.
Would need a local patch (stub `os_thread_local_attribute` to empty, single-threaded use) - verify by grep + dumpbin.

## Alternatives

- wasmi C API: safest (Rust), built-in fuel, no signal handlers; cost: Rust toolchain, multi-MB library, Rust std
  in a game-injected DLL (TLS/panic machinery to audit). Overkill for tiny mods.
- Gas injection (wasm-instrument or own pass in our editor/packager): runtime-agnostic, gives deterministic cost
  independent of interpreter, can be done at mod build time and re-verified at load time (reject modules whose
  gas global/check is missing). Pairs with any runtime; useful as defence in depth, not required if the
  runtime has built-in metering.

## Recommendation

Primary: **wasm3 (v0.9.0 or later, pin a commit)**, built with the options above. Reasons: pure C99 drop-in with a
~15-function C API; interpreter with built-in weighted gas, memory/table/stack caps; the only TLS and the
only fault handler are config-switchable (both default ON for MSVC x64, so we must switch them off explicitly);
small footprint; MIT.
Risks to accept/mitigate: (1) the README still says "minimal maintenance" and the author's 2026 burst is a single-person
effort with a big new surface (atomics, continuations, snapshots, exceptions) - we use none of it, so pin a commit,
compile only what we need, and avoid enabling extra proposals; (2) its CVE history is bad (v0.5.0-era); re-check
those CVEs against 0.9.x and fuzz our load path (modules are validated at load by us first: size caps, import
whitelist); (3) no binary size measured yet.

Fallback: **WAMR classic interpreter** with `WAMR_DISABLE_HW_BOUND_CHECK=1` if wasm3 proves unstable. Better maintained and
better security response, but heavier, more build options, instruction-count (unweighted) metering, and a residual
`__declspec(thread)` we would have to patch out.

Not recommended: wasmi (Rust in the DLL), AOT/JIT modes of WAMR (excluded from metering and larger attack surface).

Next steps before committing: build wasm3 with MSVC flags above, run dumpbin checks (no TLS directory, no VEH imports),
boot-test in the game (per the "Proxy: no thread_local" rule), run a gas-exhaustion and an OOB-memory test.

## Sources
- https://github.com/wasm3/wasm3 (README notice, tags v0.5.0 / v0.9.0 2026-08-24 / v0.9.1-beta.1, source/m3_config.h, m3_config_platforms.h, m3_core.c, m3_host_posix.h, m3_host_win32.h)
- https://github.com/wasm3/wasm3/commits/main
- https://github.com/bytecodealliance/wasm-micro-runtime/releases
- https://github.com/bytecodealliance/wasm-micro-runtime/blob/main/doc/build_wamr.md
- https://github.com/bytecodealliance/wasm-micro-runtime/blob/main/core/shared/platform/windows/win_thread.c
- https://github.com/bytecodealliance/wasm-micro-runtime/blob/main/core/shared/platform/windows/platform_internal.h
- https://github.com/bytecodealliance/wasm-micro-runtime/blob/main/core/iwasm/common/wasm_runtime_common.c (AddVectoredExceptionHandler at ~line 440)
- https://feedly.com/cve/vendors/wasm3_project , https://security.snyk.io/vuln/SNYK-RUST-WASM3-8401860 (wasm3 CVEs)
- https://github.com/wasmi-labs/wasmi/releases , https://docs.rs/crate/wasmi/2.0.0
