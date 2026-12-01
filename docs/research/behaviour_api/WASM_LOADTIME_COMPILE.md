# WASM compiled at load time on the player's PC, and "pure function" hooks (2026-11-30, Opus; design only)

User question: may the proxy compile a mod's WebAssembly to native code on the player's PC (JIT or AOT), so heavy
mods run near native speed? The rule "no compiled mod code ships" still holds: a `.hodmod` carries only `.wasm` (or
Lua). Any native code is made on the player's machine from that `.wasm`, kept in a local cache, and never shipped or
shared. Also wanted: a **pure function** hook kind. The engine may call it on hot paths or other threads: numbers in,
numbers out, no `hod.*` calls, no shared state.

**Status:** research and design. Nothing is built. Spec text in §6 takes the next free version number when merged.
It is called **v0.WC** here. v0.26 is taken (attack speed); item events will probably be v0.27; the
COMPILED_MODS_TO_LUA_PLAN's kinds are "v0.LK".
**Owner of any build:** the proxy writer (`tools/hodproxy`). This doc changes no code.

**Short answer:** yes, as an **optional second tier**. The tier is WAMR's AOT runtime inside `dxgi.dll`. The Mod
Loader runs `wamrc` on the player's PC to fill a local cache. wasm3 stays the default and the fallback. Metering
moves into a **gas-injection pass** that the proxy and the Mod Loader share, so both tiers count the same gas and
stop a mod at the same point. Pure functions are a WASM-only kind. They also run on wasm3 (slower), and where their
input range is small the engine **bakes them into tables at start**. That keeps COMPILED_MODS_TO_LUA_PLAN's
"tables first" rule for the hottest paths.

Sources are listed at the end. **(verified)** means I read it in the source or docs on 2026-11-30. **(guess)** is my
estimate. **(unverified)** means I looked and couldn't settle it.

---

## 1. Where we are today (facts from this checkout)

- **wasm3**, pinned to main `28ecb9af` (`tools/hodproxy/behaviour/wasm3/PATCHES.md`). It is compiled as C by
  `work/behaviour_dev/build_proxy.cmd` with the portable clang 20.1.8 (`toolchain/clang+llvm-20.1.8-x86_64-pc-windows-msvc`).
  It is linked statically into `dxgi.dll` with `-static`, `libcmt` and `/OPT:REF`. Flags are in `behaviour/vendor/flags.txt`:
  no guarded memory (software bounds checks, no `__try`), no thread-locals, gas metering on, and every post-MVP
  proposal off.
- **Gas** counts in 1/10,000 units. The budget is 1e8 units per handler (about 2M ops), 4e8 per owner per frame, and
  8e8 for host characters (v0.21 H, CH-4). Three local wasm3 patches add: the time guard every 64th gas check, a trap
  for it, and host functions charging their own work to the gas (v0.21 C).
- `bh_wasm.h` gives one runtime per module, arms gas before the compile, and compiles every function at load
  (`m3_CompileModule`, so nothing compiles lazily in a hot path). It sets a memory limit that is never 0, and maps
  traps to "gas budget spent" or "time guard". A separate validator `wasm_precheck` (`bh_wasmcheck.h`) runs first.
  It was fuzzed with 180,000 mutants (spec, H5 notes).
- **Sizes:** release `tools/bin/hodproxy/dxgi.dll` (no behaviour engine) is 963,584 bytes. The dev proxy with Lua 5.4
  and wasm3 (`work/behaviour_dev/out/speed_atk_proxy/dxgi.dll`) is 1,790,976 bytes.
- `check_proxy.ps1` checks each build: TLS directory exactly 8 bytes (from the C runtime), only listed imports added,
  no `SetConsoleCtrlHandler` and no `AddVectored*`. Every proxy build gets a boot check in game. Memory rule: no
  `thread_local` in our code (thread_local plus a 66 KB DllMain crashed the game at boot).
- **Threads (spec v0.5):** hooked functions run on 4+ host workers. Each mod has one lock. Return-value events block
  their worker under the mod's lock. Stat getters and collision never call scripts: they read declarative,
  lock-free data (modifiers, and the plan's `cell_shapes`).
- `toolchain/.../lib` holds LLVM 20's static libraries (`LLVMCore.lib`, `LLVMX86CodeGen.lib`, `LLVMOrcJIT.lib`, ...),
  so a `wamrc` can be built locally without downloading LLVM. One catch: WAMR pins LLVM **18.1.8**
  (`build-scripts/build_llvm.py`), and whether it builds against 20 is **unverified**.

---

## 2. Candidates

### 2.1 Comparison

| | **wasm3** (today) | **WAMR AOT** (`wamrc` at Mod Loader time + AOT runtime in the proxy) | **WAMR fast JIT** | **WAMR LLVM JIT** | **WAMR fast interpreter** |
| --- | --- | --- | --- | --- | --- |
| Added DLL size | Already in (~0.8 MB of the dev proxy's growth is Lua + wasm3 + engine together; wasm3 alone not split out) | AOT runtime: "~29.4K" text on Cortex-M4F (README, verified as a vendor claim); on x86-64 Windows with the loader, relocations and `invokeNative` **guess 80-150 KB**. `wamrc.exe` is a **separate tool** linking LLVM's X86 back end: **guess 30-60 MB** (not measured; release asset sizes didn't load) | asmjit + C++ codegen, fetched by CMake (`iwasm_fast_jit.cmake`, verified); size not quoted (**guess 300-600 KB**) | All of LLVM inside `dxgi.dll` (tens of MB): **out** | "~58.9K" text on M4F (vendor) |
| x86-64 Windows | Yes (in use) | wamrc: documented Windows build, `--target-abi=msvc`, and size-level 1 forced for msvc because Windows "can not memory map out 0-2GB memory" (`wamrc/main.c`, verified). Runtime: Windows platform layer, `invokeNative_em64.asm` (verified file names) | x86-64 only (cmake FATAL_ERROR for other targets, verified). Windows **not stated or tested** | Unverified | Yes |
| thread_local / TLS | Removed by flags (in use) | `win_thread.c`: `static os_thread_local_attribute uint8 *thread_stack_boundary` is **unconditional** `__declspec(thread)` (verified). `exec_env_tls` and `thread_signal_inited` are only under `OS_ENABLE_HW_BOUND_CHECK` (verified). The thread-data pointer uses `TlsAlloc` (an API call, not a TLS section). **Needs one local patch** (§4 W2) | Same as AOT, plus C++ statics in asmjit (**unverified**) | n/a | Same as AOT |
| Static constructors | None (C) | None expected (C). To check with a `.CRT$XC*` scan (§4) | asmjit is C++: likely (**unverified**). Boot risk | n/a | None expected |
| Fault handlers | Off (`d_m3GuardedMemory=0`) | `AddVectoredExceptionHandler` only under `OS_ENABLE_HW_BOUND_CHECK`, which is off when `WAMR_DISABLE_HW_BOUND_CHECK=1` (verified) | same | same | same |
| Interruption / budgets | Built-in weighted gas + our time-guard patch | **No built-in metering for AOT.** `WAMR_BUILD_INSTRUCTION_METERING` is "only supported by the interpreter (classic and fast)" (`build_wamr.md`, verified). AOT's suspend-flag checks at loop back-edges only run for shared memory (`check_suspend_flags`, verified), so they don't apply to us. `wasm_runtime_terminate` from another thread: **unverified** for AOT. So metering must be **injected into the module before `wamrc`** (§3.2). Then gas, time guard and call depth are ordinary wasm code that the AOT compiles natively | No metering (same doc). Injection would work too | n/a | Built-in instruction count (unweighted) |
| Memory sandbox | Software bounds checks | `wamrc --bounds-checks=1` emits software checks. It is required when HW bound checks are off (product-mini README, MinGW section, verified). The default on 64-bit is guard pages + VEH, which we refuse | HW checks by default (**unverified** whether a software mode exists) | | Software |
| Code memory | wasm3 "compiles" to its own threaded code (data, not executable) | The AOT loader maps code with `os_mmap`. On Windows, EXEC+WRITE gives `PAGE_EXECUTE_READWRITE` (`win_memmap.c`, verified). `os_mprotect` exists, so a patch can make code read+execute after relocation (§4 W2) | RWX pages for JIT output | | none |
| Host-call ABI cost | `m3_LinkRawFunction`: args through wasm3's value stack, plus our handle and lock work | Natives with signatures known at compile time (`wamrc --native-lib`) are called through a function-pointer table. Unknown ones go through `aot_invoke_native`, which is slow (`perf_tune.md` 8.1, verified). Host→wasm "quick AOT entry" covers 0-4 i32/i64 args (`perf_tune.md` 8.3). Our `hod` imports use f64 and i32, so most host→wasm entries would take the general path (**guess:** under 100 ns, small next to the engine's own handle and lock work) | similar | | interpreter call |
| Exceptions out of host calls | Trap codes (in use) | After a native call, AOT code checks `cur_exception` on Windows targets. Seen in `aot_emit_function.c` (`check_exception_thrown`; partly from a summary of the file, **to verify**). Our injected gas check never relies on it: it ends with `unreachable` (§3.2) | | | |
| Licence | MIT | Apache-2.0 WITH LLVM-exception (verified). Needs the NOTICE/licence text in the release's third-party notices. The wamrc binary also carries LLVM's licence (same) | same | same | same |
| Build with our toolchain | In use | CMake, documented for MSVC and MinGW. clang targeting `x86_64-pc-windows-msvc` is **not documented** (guess: works; WAMR's x64 `.asm` needs `ml64` or an `.s` variant; `invokeNative_em64.s` exists). Plan: compile the few AOT-only C files directly in `build_proxy.cmd`, like wasm3, with no CMake in the proxy build. `wamrc` is built once with CMake against `toolchain/.../lib` (LLVM 20 vs pinned 18: unverified) | asmjit fetched at configure (a download in the build: refused) | | |
| Maintenance / security | Single author. A 2026 burst of work, but the README still says "minimal maintenance". Bad CVE history. Pinned and fuzzed | Bytecode Alliance, regular releases (2.4.6 on 2026-11-17, verified). Many CVEs, fixed promptly; most are in WASI, libc-builtin, fast-interp and JIT, which we don't build. The AOT **loader** parses a file we made ourselves (§3.4), which lowers its exposure | | | |

### 2.2 Others considered (small C/C++ only)

- **wasm2c (WABT, Apache-2.0) and w2c2 (C89, MIT):** translate wasm to C, which a C compiler then builds. w2c2's README
  claims "~7% slower than native" on CoreMark. On a player's PC both need a C compiler at Mod Loader time: clang,
  the 4.0 GB toolchain here, or an embedded TinyCC with poor code. **Out** for players. Possibly useful later as a
  dev-only check (§5 B4).
- **WAVM** (C++, BSD, LLVM JIT): LLVM inside the DLL, and "doesn't seem to be maintained" (00f.net 2023). **Out.**
- **Wasmtime/Cranelift, Wasmer, WasmEdge:** Rust or large C++. Minimal executables are 22 MB, 16 MB and a 45 MB
  library (00f.net 2023). They bring Rust std or C++ runtimes into an injected DLL. **Out.**
- **WAMR classic or fast interpreter instead of wasm3:** fast-interp is ~2x classic (vendor). In 2021 libsodium it was
  "slower than wasm3 on every single test" (00f.net 2021). No reason to switch interpreters.

**Verdict:** WAMR AOT is the only candidate that fits: small runtime in the DLL, the compiler outside it, plain C,
and no fault handler or TLS left after one patch. Fast JIT is the runner-up but fails on C++ statics, a configure-time
download, Windows being untested, and HW bounds. LLVM JIT is out on size.

---

## 3. How the compiled tier would work

### 3.1 Flow

1. **Install** (unchanged): a `.hodmod` carries `.wasm` only. The installer **refuses** any `.aot`, `.o`, `.dll` or
   `.exe` entry (new check; this is the "never shipped" rule made concrete).
2. **Mod Loader Start**, for each enabled WASM module whose manifest doesn't say `"compile": "never"`:
   0. **No work when nothing changed (user, 2026-11-30):** the Mod Loader keeps `aotcache\index.json`, mapping
      the sha256 of the mod's original `.wasm` plus the injector, `wamrc` and AOT runtime versions to the line it
      wrote last time (key, output hash, depth cap). If that entry exists and its `.aot` file is still there, the
      line is reused and steps 1-4 are skipped: no prep, no compile, no stack-usage read. Only a changed or new
      module, a new tool version, or a missing or pruned `.aot` runs them. The proxy's own check (§3 below) still
      runs every start, so a stale index can never load wrong code; it only falls back to wasm3.
   1. `hodwasmprep` (a small CLI built from the **same C source** as the proxy's validator and injector, §3.2)
      validates the module, injects metering, and writes `prepped.wasm`.
   2. The cache key is the sha256 of: the prepped bytes, the injector version, the `wamrc` version, the proxy's AOT
      runtime version (`AOT_CURRENT_VERSION`), and the CPU feature flags passed.
   3. If `%LOCALAPPDATA%\HoDMapEditor\aotcache\<key>.aot` is missing, run
      `wamrc --target=x86_64 --target-abi=msvc --cpu=x86-64-v2 --bounds-checks=1 --stack-bounds-checks=0 --disable-simd --opt-level=3 --size-level=1 --native-lib=<hod imports> -o <key>.aot prepped.wasm`.
      `x86-64-v2` is a conservative fixed CPU so the cache stays valid when the user changes hardware; WAMR's
      `check_machine_info` refuses a wrong target anyway (verified). SIMD stays off because the validator is MVP-only.
      The time limit is 30 s per module. A failure means that module runs on wasm3, with one log line.
   4. Read the module's worst native frame size from `wamrc --stack-usage=<file>` (option name **to verify** in C1;
      if `wamrc` has no such output, the module gets no AOT and runs on wasm3) and compute its depth cap (§3.2).
   5. Write `aotcache.txt` for the start: `<mod> <script> <key> <sha256 of the finished .aot> <depth cap>` lines,
      in the start's environment like `stores.txt`. It is rewritten at every Start by the Mod Loader.
3. **Proxy load** (`bh_wasm` load path):
   1. Run the **same** validator and injector on the mod's `.wasm`, so the proxy never trusts the cache's input.
   2. Compute the key from the proxy's own prepped bytes. If `aotcache.txt` names that key, **hash the `.aot` file's
      bytes** (a small sha256 in proxy code, so no new import; or `BCryptHash`, then listed in `check_proxy.ps1`)
      and compare them with the line's output hash. Only on a match load it, read into proxy memory once, so the hash
      covers exactly the bytes loaded. Otherwise run the **same prepped bytes** on wasm3.
   3. A key or output-hash mismatch, a load error or a missing file → wasm3, with one log line. Never a refusal of
      the mod.
4. **The cache is local only.** It is never written into packages or uploads. `publish_snapshot.py` must exclude
   it; it sits outside the repo anyway. The Mod Loader prunes entries unused for 30 days.

### 3.2 One metering for both tiers: the injection pass

wasm3's built-in gas and an injected counter would count differently. The spec's rule is "budgets are instructions,
not wall-clock, so every machine turns a mod off at the same point" (§2). So the injected counter becomes **the** gas
for every WASM module once the compiled tier ships, on wasm3 too. wasm3's own gas is then compiled out
(`d_m3HasGasMetering=0`), and with it two of the three gas patches. The time-guard patch moves into the injected
check. This keeps one count, whichever tier a machine uses.

The pass (C, in `behaviour/bh_wasminject.h`; Python reference copy in `tools/hodlib/` for tests):
- Adds a mutable global `$gas` (i64, in the existing 1/10,000 units). At each **basic-block head** (function entry,
  loop head, after each `if`/`else`/`br_if` target, after each call) it adds a block cost `$gas -= cost` using the
  **same per-op weight table** as today's wasm3 build. That keeps budgets and the "~45 units per ALU op" figure;
  counts differ from today's wasm3 by block boundaries only.
- When `$gas < 0` it calls the import `hod.__gas(i32 site) -> i32`. The host checks the frame and owner budgets and
  the **time guard** (as the wasm3 patch does every 64 checks: the host hands out gas in slices of 1/64 of the
  budget, so the time check runs about 64 times per budget). It refills `$gas` with the next slice through the
  instance's global (WAMR `wasm_runtime_get_global`/set, or wasm3 `m3_SetGlobal`; both API names to check), or
  returns 1 = stop. The injected code then runs `unreachable`. A stop is a trap in both runtimes, whether or not
  AOT checks exceptions after host calls.
- **Call depth:** global `$depth` (i32), +1 at function entry and −1 before each return or tail. Past the
  module's **depth cap** → `unreachable`. This replaces wasm3's stack scans and WAMR's native stack check, which is
  off with HW bounds off. At entry the engine still checks for 256 KB native headroom (spec v0.16).
  The cap is **structural, never a guess**. On wasm3 it stays 512. On AOT each frame is a native frame (-O3 inlining
  can make one several KB), so the cap is `min(512, 128 KB ÷ worst frame size)`, taken from `wamrc`'s stack-usage
  output (§3.1). The 128 KB is half the headroom, leaving room for host calls made from the deepest frame. A
  module whose cap would fall below 64 gets no AOT (wasm3 fallback, logged). The cap is passed to the injected
  code as an instance global set at load; it is not baked into the prepped bytes, so the cache key and gas stay
  the same on both tiers. B2 checks the result; it is not the protection. **Determinism note:** a deep recursion
  that is fine on wasm3 (cap 512) could trap on AOT (lower cap). Budgets stop at the same gas, but a depth trap
  could differ between tiers, so mod makers are told to keep recursion under 64 (the floor both tiers honour). The
  debug overlay warns past 64.
- **Host-call charging (v0.21 C):** host functions keep charging their own work. They call
  `bh_wasm_spend(units)`, which subtracts from the `$gas` global through the runtime API.
- **Refused shapes:** the validator already refuses everything post-MVP. The pass also refuses a module that defines
  or imports a global named like ours, or exports `$gas`/`$depth`. They are internal and never exported.
- **Cost:** injected counters usually add **10-30%** on interpreters and about the same on compiled code with
  frequent short blocks (**guess**; no measurement for our weights). In exchange, both tiers count the same gas.

### 3.3 Memory, stack and traps on the compiled tier

- `--bounds-checks=1`: every load and store is checked in software. HW bounds stay off (no VEH, no 8 GB
  reservation). The memory limit is set exactly as today (never 0; 1 byte when no room is left), through WAMR's
  instantiation heap/memory arguments. **To check:** how WAMR caps `memory.grow` (`max_memory_pages` in the
  instantiation args, or the module's own max; the validator can rewrite the max).
- The code pages are made read+execute after relocation (`os_mprotect`, W2 patch). No RWX page stays mapped while
  mods run.
- A trap (OOB, `unreachable`, divide by zero) becomes `wasm_runtime_get_exception` → the same fail-closed path as
  wasm3's trap codes.
- **A trap inside AOT code** unwinds by returning through each frame, not with SEH or `longjmp`. With HW bounds off,
  every AOT function checks the exception flag at its return block (`EXCE_ALREADY_THROWN`, verified in
  `create_func_return_block`). No native unwinding crosses game frames, which keeps the spec v0.6 rule.

### 3.4 Trust model

- The `.aot` is made on the player's PC by the player's own Mod Loader, from bytes the proxy re-derives and
  re-hashes. The output hash in `aotcache.txt` catches a corrupt, stale or swapped cache file. It does **not** stop
  a local attacker who can rewrite both the cache and `aotcache.txt`, but such an attacker can already replace
  `dxgi.dll` or the Mod Loader. So the cache is no weaker than the files already on the PC. Mods from the internet
  can't place native code: the installer refuses it, and the cache folder is outside every package path.
- Online play needs no mod match (user 2026-11-23). One player compiling and another not changes speed only, since
  gas is the same (§3.2). A mod stops on the same gas on both machines.
- Determinism caveat: AOT and wasm3 agree on wasm semantics. The known non-determinism is NaN bit patterns, which
  both runtimes pass through from the CPU. Mods mustn't send NaN payloads over `hod.net` (already refused: "floats
  only as normal finite values", v0.6 F).

### 3.5 Threads on the compiled tier

The engine's rules don't change: one instance per mod, used only under the mod's lock (v0.5). WAMR needs an
`exec_env` per instance (`wasm_runtime_create_exec_env`), used by whichever worker holds the lock. That is the same
shape as today's wasm3 runtime, with no thread affinity, **once W2 removes `thread_stack_boundary`** (it caches one
worker's stack bounds in TLS). Pure functions (§4) are the one place where instances run without the mod lock: a
fixed pool of 16 instances per pure module, each claimed by one caller at a time.

---

## 4. The "pure function" hook kind

### 4.1 What it is for

COMPILED_MODS_TO_LUA_PLAN §2 says a script can't run on paths that are (a) very hot, (b) inside a game lock, or (c)
return-value paths that must answer at once. Those paths get declarative kinds (tables). A pure function sits
**between a table and a script**. It suits a rule too rich for a table that still only maps numbers to numbers. The
order of preference stays:

1. **A table / kind** (COMPILED_MODS_TO_LUA_PLAN, modifiers): always first.
2. **A pure function baked into a table at start:** when the input domain is small and finite, the engine calls the
   function at load for every input and stores the results. At run time it is a table read: no VM, no lock, the
   same on either tier.
3. **A pure function called live:** domain too large to bake, but numbers in and numbers out.
4. **A normal handler** (queued, or blocking under the mod's lock): anything that needs `hod.*`.

### 4.2 Declaration (in the `.hodmod` manifest's `behaviour` block)

```json
"pure": [
  { "id": "dmg_curve", "script": "rules.wasm", "export": "pure_dmg_curve",
    "kind": "damage_formula", "bake": false, "default": "native" },
  { "id": "slope_shape", "script": "shapes.wasm", "export": "pure_slope",
    "kind": "cell_height", "bake": true }
]
```

- `kind` comes from a **fixed engine list** (§4.4). Each kind fixes the signature, the call site, the value ranges and
  the default answer. A mod can't invent a call site.
- `bake`: allowed only for kinds whose domain the engine knows to be finite. For those it is required ("bake": true
  is the only accepted value), so the engine never calls them live.
- `default`: what a failed or missing call answers. `"native"` (the game's own value, the usual case) or a constant
  in range.

### 4.3 Rules (checked at load; the validator gets a "pure" profile)

- **Signature:** only i32/i64/f32/f64 params (≤8) and results (≤2), exactly as the kind lists. Anything else is
  refused at load.
- **No imports reachable.** The export's call graph (static: direct calls, plus `call_indirect` through the table
  conservatively counts every function in the table) may not reach any `hod` import. That includes `hod.log`; debug
  builds get a `hod.__pure_log` that is a no-op in release. The gas import is the engine's own, so it's allowed.
- **No shared state, enforced in release too.** No call can see what an earlier call wrote:
  - `global.set` on any mutable global except the toolchain's `__stack_pointer` and our `$gas`/`$depth` is refused
    in the reachable graph. `memory.grow` is refused.
  - The pure profile fixes the memory layout: memory min = max, the data segments end at `__data_end`, and a shadow
    stack of **≤4 KB** sits above it (authors link with `-z stack-size=4096`; the pass reads both from the module's
    `__stack_pointer` initial value and `__data_end`/`__heap_base`, and refuses a module without them).
  - The injection pass's pure mode adds a check before every store: address < stack low → `unreachable`. That makes
    data segments **read-only**. Loads anywhere stay allowed (lookup tables).
  - At each entry the engine resets `__stack_pointer`, `$gas` and `$depth`. After each **live** call it zeroes the
    4 KB stack region (a `memset` of 4 KB, **guess ~100 ns**). So even an uninitialized read sees zeros every time.
    Baked kinds also reset between inputs.
  - So a pure function's result depends only on its arguments, on every machine, whichever instance served it. The
    debug **pure check** (every 64th call re-run on a fresh instance; a mismatch turns it off) stays as a test of the
    engine, not as the enforcement.
- **Instances:** pure functions don't run in the mod's main instance. The engine makes a **fixed pool of 16 pure
  instances** per pure module at load, all at once. Too little memory for all 16 is a load error: the mod fails
  closed at start, never a silent `default` later. A call claims a free instance by an atomic flag (CAS over the 16)
  and releases it after. **No TLS, no thread-id keying.** If all 16 are busy (more concurrent calls than instances),
  the caller retries with `SwitchToThread` (already an allowed import) until one frees up. Every call still gets
  the same answer, only later, so no machine answers differently because it has more threads. An instance is never
  used by two threads at once. Instances share nothing with the mod's handlers. A pure function that wants the mod's
  settings gets them as **parameters** baked by the kind (e.g. a settings slot index) or from data segments.
- **Where live calls may run: lock-free sites only.** Spec §2 and COMPILED_MODS_TO_LUA_PLAN §2(b) forbid scripts
  inside game locks. A **live** pure call keeps that rule: it runs only at call sites outside every game lock. Each
  kind names its site in §4.4, and the spec text lists them. Inside game locks (collision lists, cell probes) only
  **baked** kinds exist, so no VM runs there at all, only a table read. A kind whose domain can't be baked has no
  call site inside a game lock. This keeps plan §2(b) as written; nothing is relaxed.
- **Budget:** a fixed gas cap per call of **1e6 units (~20,000 ops)**, with no time guard (gas bounds it). There is
  no per-frame budget, since the call count is the game's, not the mod's. The engine keeps a per-frame
  **informational** counter for the debug overlay (spec v0.19 budget warnings: past 75% of the cap is logged once).
  Baked kinds run at load under the load budget (×10, 200 ms CPU guard, spec v0.15).
- **Failure:** a trap, a spent cap, or a result out of range or NaN → that call answers `default`. The pure function
  is turned off for the start (every later call answers `default`), one log line is written, and the **whole mod
  fails closed** at its next queued point (spec §2 "failing closed"). That doesn't happen on the hot path itself:
  the hot path only reads an atomic "off" byte.
- **Lua:** no pure kind for Lua. One Lua state per worker, GC on hot paths, and a 200,000-instruction budget per
  call don't fit. Lua mods use tables and modifiers. A Lua mod may ship a small `.wasm` for its pure functions (a
  mod may carry both, spec §1).

### 4.4 What the engine guarantees, and the first kinds

**Guarantees for every pure kind:** a live call may happen on any worker, concurrently with other calls, zero or more
times per game event, and only at the kind's lock-free site. A baked kind is only ever called at load. Results may be cached by arguments. The function is never called during
or after a mod-off, and never re-entered on the same instance. Arguments come only from the game state the kind
names, already range-checked. Results are clamped to the kind's range before use.

Proposed first kinds (each is a separate engine feature for the proxy writer; none is required for the compiled tier
itself):

| Kind | Signature | Call site | Inside a game lock? | Bake? | Notes |
| --- | --- | --- | --- | --- | --- |
| `cell_height` | `(i32 code, i32 x_in_cell) → i32 y` | Collision probes: the plan's `cell_shapes` kind, extended to custom shapes | Yes | **Bake only** (15 codes × 16 px, baked into `g_shape`-style tables at boot) | Keeps the hottest path a table read (plan §2.1, §5). Collision **never** calls a VM |
| `stat_curve` | `(i32 stat, i32 level, f64 base) → f64` | Stat getters on any thread (spec §5.4) | No lock, but hot (any thread) | **Bake only** (level ≤ 99 × stats ≤ 16 = 1,584 entries per player character; larger domains refused at load) | Extends modifiers with a curve. `base` is applied after baking as `scale` |
| `damage_formula` | `(f64 power, f64 atk, f64 def, i32 element, i32 flags) → f64` | Incoming damage, before the `hurt` chain (spec v0.6 "damage rules") | **No**: `hurt` already takes a mod lock there, and the v0.5 lock order says a mod lock is never taken while a game lock is held. So the site is outside every game lock by the spec's own rule. P4 asserts it with the hub's lock-held check | No (f64 domain): **live** | Today this needs a blocking `hurt` handler under the mod lock. A pure function answers without the lock |
| `hit_filter` | `(i32 attacker_kind, i32 target_kind, i32 flags) → i32 allow` | Collision lists | Yes (the collision lock) | **Bake only** (≤256 × 256 kinds × ≤8 flag bits → a 512 KB bitset at most; a larger domain is refused at load) | Lets a mod say "my shots pass through allies of type X" without a queued event |
| `shot_path` | `(f64 t, f64 p0, f64 p1, f64 p2) → (f64 dx, f64 dy)` | Mod shots (M5 shot modules), at the shot's per-frame update, which already runs mod code outside game locks | No | No: **live** | Compiled tier recommended. On wasm3 it costs about 1-3 µs per shot per frame (**guess**) |

### 4.5 Fallback when the compile fails

- The compiled tier is a speed-up only. Every pure function runs on **wasm3 pure instances** with the same prepped
  module and the same gas, so behaviour is identical, only slower.
- A kind may declare `"needs_compiled_tier": false|true`. `true` is reserved for kinds whose live call site can't
  afford an interpreter. None of the first five needs it: `cell_height` and `hit_filter` are baked. If a future kind
  sets it, wasm3 answers `default` and logs "not compiled; using the game's value".
- **Baking makes most of this moot:** baked results are the same whichever tier computed them.

---

## 5. Expected speed (cite or guess)

Our workloads are mostly host-call bound (`strike`, `spawn_shot`, handles, JSON options). There the engine's own
handle and lock work dominates and compiling barely helps. The gains are in **compute**: pure functions, shot paths,
AI search in mod enemies, and the icon-sheet merge (v0.11 G).

| Comparison | Figure | Source |
| --- | --- | --- |
| wasm3 vs native C | CoreMark: native GCC 11.8× wasm3 (2019, i5-8250U). fib(40): ~17× (Linux) / ~23× (Win 10) native | wasm3 `docs/Performance.md` (verified; old numbers, the doc says so) |
| wasm3 vs native, crypto | "Native code is about 30 times faster than wasm3" (x86); ~3% of native on aarch64 | 00f.net 2021 libsodium benchmark (verified) |
| WAMR AOT vs native | 0.68 / 0.94 / 0.79 of GCC -O3 on matrix / gimli / CoreMark | WAMR wiki "Performance", 2020 run (verified; stale) |
| WAMR AOT vs wasm3 | 22.0× / 9.9× / 8.8× faster (matrix / gimli / CoreMark), x86-64 | same wiki (verified; stale) |
| Best AOT runtime vs native | ~2.32× slower (median) on libsodium; iwasm AOT "consistently the fastest runtime" | 00f.net 2023 (verified) |
| Fast JIT vs AOT | "~50% performance of AOT" | WAMR `product-mini/README.md` (verified, vendor) |
| Lua vs native | Lua **5.1** fib(40) ~72× native (wasm3's table); Benchmarks Game fannkuch "Lua" ratio 283 (version not stated) | wasm3 `Performance.md`; benchmarksgame (verified; **no Lua 5.4 figure found**) |
| Lua 5.4 vs wasm3 | **Guess:** 2-5× slower than wasm3 on numeric code (5.4 is somewhat faster than 5.1; wasm3 is a register-threaded interpreter running typed code) | guess, to measure in B5 |
| Our compiled tier vs wasm3 | **Guess:** 5-15× on compute-heavy handlers after injected gas and software bounds checks (each costs 10-30%, guess); ~1× on host-call-bound handlers | guess, to measure in B5 |
| Our compiled tier vs Lua 5.4 | **Guess:** 15-60× on compute | guess |

Every number above is from other machines and older versions. None is a current-version measurement on Windows
x86-64. The benchmark mod (§6 B5) is the real answer.

---

## 6. Recommendation and staged build plan (for the proxy writer)

**Recommendation:**
- Do the **pure function kind and baking first**, on wasm3. Most of the value (collision shapes, stat curves, hit
  filters) is baked, and baking needs no compiler. `damage_formula` live on wasm3 already removes a lock from a
  return-value path.
- Build the **compiled tier second**, behind the benchmark. Ship it only if B5 shows ≥5× on a realistic compute mod
  and boot checks pass. Until then wasm3 is the only tier.
- **One user decision before C3:** the release would ship `wamrc.exe` (LLVM's X86 back end, **guess 30-60 MB**,
  measured in C1) with the Mod Loader. Options: (a) ship it (release grows by that size); (b) dev-only (the tier works
  only for mod makers with the toolchain); (c) skip the tier. My recommendation: (a) if B5 passes. The release is
  1.2 MB of tools today, plus the game-side packages.
- **User decision (2026-12-01):** ship `wamrc.exe` with the Mod Loader if B5 shows **>= 2x** vs wasm3 (not 5x) and
  boot checks pass; below 2x the tier is not shipped.

### Stage P: pure functions on wasm3 (no new runtime)

- **P1** Validator "pure" profile in `bh_wasmcheck.h`: reachable-graph scan, no imports, global and grow refusals,
  signature against the kind. Offline: unit tests, plus fuzz extending `fuzz_precheck.cpp` (the pure profile never
  accepts a module that reaches an import). The pure store check and the gas/depth counters come from the
  injection pass, so **G1 (below) is built before P2**; G2 (switching normal handlers to injected gas) can wait.
- **P2** The pure pool: 16 wasm3 instances per pure module, all made at load (a shortfall fails the mod closed at
  start), claimed by CAS and released after the call, with a `SwitchToThread` retry when all are busy. No TLS, no
  thread-id keying. Per-call reset of `__stack_pointer`/`$gas`/`$depth` and the 4 KB stack zeroing. Offline: a
  thread stress test (32 threads × 1e6 calls against 16 instances; every result equals a single-threaded reference);
  a module with a C `static` counter is refused at load (its store hits the read-only data check), with a test.
- **P3** Baking (`cell_height` → the plan's `g_shape` tables; `stat_curve` → per-character tables; `hit_filter` →
  its bitset) at load, under the
  load budget. Offline: golden tables, and a baked `cell_height` reproducing the six legacy shapes **bit-identical**
  to `collshapes.h` (the plan's golden test).
- **P4** Live kinds `damage_formula` and `shot_path` (the call sites are the proxy writer's: the `hurt` pre-chain and
  the mod shot update; both outside game locks, with a debug assertion that no game lock is held at the call,
  added to the hub if it has none), the baked `hit_filter` table read in the collision-list hook, plus the atomic
  off byte, the debug pure check (every 64th call on a fresh instance), and the
  informational counter. Offline: `test_bh_pure.cpp`.
- **Game checks (owed after P4, with the user's OK and the test lock):** boot check; a Lua-free test mod with a baked
  `cell_height` that reproduces half-blocks; a `damage_formula` mod that doubles damage, checked on a hit; a trapping
  pure function falling back to the game's value without a stall.

### Stage G: the shared injection pass (still wasm3 only)

- **G1** `bh_wasminject.h` + `tools/hodlib/wasminject.py` (reference) + `hodwasmprep` CLI (same C source, built by a
  new `build_prep.cmd`). Offline: a differential test where C and Python give byte-identical output on the dev
  modules and 10,000 fuzz mutants; validator-after-inject accepts everything the validator accepted before.
- **G2** Switch wasm3 to the injected gas (`d_m3HasGasMetering=0`; the time guard moves to `hod.__gas`; remove two of
  the three gas patches from PATCHES.md). Offline: the existing budget tests (`test_bh_budget.cpp`,
  `test_budgetmeter.py`) re-run. The documented budgets keep their units, and a per-test table of old-vs-new gas at
  stop is recorded.
- **Game check:** boot check, and the existing WASM proof mods (`proof-refectio-wasm`) behave as before.

### Stage C: the compiled tier

- **C1** Build `wamrc.exe` from a pinned WAMR release **source** (2.4.6 or later; source tarball by the proxy
  writer, with sha256 recorded like wasm3's) against `toolchain/.../lib` LLVM 20. If that fails, build LLVM 18.1.8
  from source (hours) or get the user's OK for WAMR's official release binary. Measure its size. Offline:
  `wamrc --version`; compile the dev modules.
- **C2** The AOT runtime in the proxy: AOT loader, runtime common, the Windows platform files and
  `invokeNative_em64.s`, compiled as C in `build_proxy.cmd` with `WASM_ENABLE_AOT=1`, `WASM_ENABLE_INTERP=0`,
  `WASM_DISABLE_HW_BOUND_CHECK=1`, `WASM_DISABLE_STACK_HW_BOUND_CHECK=1`, no libc-builtin, no WASI, no thread manager,
  no shared memory, SIMD and ref-types off (macro names from `config.h`, to confirm). **Local patch W2:** remove
  `thread_stack_boundary` (TLS) and make `os_thread_get_stack_boundary` read `GetCurrentThreadStackLimits` each call
  (already an allowed import); make code pages RX after relocation. `check_proxy.ps1` additions: TLS still 8 bytes,
  no `AddVectored*`, **no new `.CRT$XC*` entries** (static constructors), new imports listed (`VirtualProtect`,
  `VirtualAlloc`/`Free` if not already present). Offline: a host test loading the dev modules' `.aot`, running the
  budget tests on both tiers, and asserting **the same gas at stop on both tiers** for every test.
- **C3** Mod Loader: run `hodwasmprep` + `wamrc` at Start, the cache, `aotcache.txt`, pruning, and the installer
  refusing `.aot/.o/.dll/.exe` in a `.hodmod`. Offline: `test_aotcache.py` (key changes on every input; a tampered
  cache file → wasm3 fallback, logged).
- **C4** Pure instances on the AOT tier (same pool; the pool's 16 instances share one loaded AOT module).
- **Game checks (with the user's OK and the test lock):** boot check of the C2 proxy with **no** WASM mods enabled
  (the AOT code is idle), then with one compiled mod; a gas-exhaustion mod and an OOB mod on the compiled tier, both
  failing closed with the game running on.

### B: benchmarks

- **B1** Offline host benchmark (`bench_tiers.cpp`): the same prepped module on wasm3 and on AOT, plus Lua 5.4 running
  the same algorithm. Workloads: integer loop (CoreMark-like), f64 shot paths, a 64-entry A* on a 32×32 grid, and a
  host-call-heavy loop (1,000 `hod.*` stubs).
- **B2** Measure the AOT frame sizes against the 512-depth / 256 KB headroom rule.
- **B3** Measure the injected gas overhead (prepped vs raw, wasm3 own gas vs injected).
- **B4** Optional, dev only: wasm2c + clang as a "native ceiling" line in B1.
- **B5** **In-game benchmark mod** (`proof-bench-tiers`): three scripts with the same work (Lua / WASM on wasm3 / WASM
  compiled), run from a debug key for 600 frames each. They log per-frame handler CPU (the engine's existing
  QueryThreadCycleTime numbers) and the frame time. Pass mark for shipping the tier: ≥5× vs wasm3 on the compute
  workloads, no frame-time regression with the tier on and mods idle, and no boot or stability change.

---

## 7. Spec additions (v0.WC; merge as the next free version when built)

1. **Compiled tier (optional, local):** a WASM module may run as native code compiled on the player's PC from the
   installed `.wasm`. The `.hodmod` never carries native code: the installer refuses `.aot`, `.o`, `.dll` and `.exe`
   entries. The compiled code is made by the Mod Loader with `wamrc` and kept in a local cache keyed by the prepped
   bytes and the tool versions. The proxy re-derives the key and falls back to wasm3 on any mismatch. Manifest
   `"compile": "auto"` (default) or `"never"`.
2. **Gas by injection:** from the compiled tier on, WASM gas is counted by code the engine injects at load (block costs
   with the existing weight table, the existing units and budgets). It is the same on both tiers, so a mod stops at the
   same gas everywhere. The time guard runs at gas-slice refills (1/64 of the budget). Call depth is capped at 512 on
   wasm3 and at `min(512, 128 KB ÷ worst native frame)` on the compiled tier (≥64, else no compile). Mods should keep
   recursion under 64.
3. **Pure functions** (`behaviour.pure`): kinds from a fixed engine list. Numbers in, numbers out. No reachable
   imports, no global writes except the stack pointer, no `memory.grow`, data segments read-only (checked stores),
   a ≤4 KB shadow stack reset and zeroed per call. Run on a fixed pool of 16 instances per module, never under a mod
   lock. Live calls only at the kind's lock-free site; inside game locks only baked tables exist. 1e6 gas per call.
   Answers `default` on failure; a failure turns the function off and the mod fails closed at its next queued point.
   Baked at load where the kind says so. WASM only.
4. First kinds: `cell_height` (bake only), `stat_curve` (bake only), `hit_filter` (bake only), `damage_formula`
   (live), `shot_path` (live).
5. Debug: the pure check (every 64th call re-run on a fresh instance); the debug overlay shows the tier per module
   ("compiled" / "wasm3: <why>") and pure-call counts.

## 8. Open questions and what I couldn't verify

- **Unverified:** WAMR on clang `x86_64-pc-windows-msvc`; `wamrc` against LLVM 20; a `wamrc` stack-usage output
  (without it the compiled tier can't set a safe depth cap, so no module would compile); `wamrc.exe` and AOT-runtime sizes
  on x86-64; `AOT_CURRENT_VERSION`'s value and mismatch behaviour (`check_machine_info` does refuse a wrong target);
  whether AOT checks `cur_exception` after every native call on Windows (we don't rely on it); fast JIT's C++
  statics; `wasm_runtime_terminate` on AOT code from another thread (not needed with injection); WAMR's memory-grow
  cap API name; Lua 5.4 figures (none found).
- **Decisions for the user:** shipping `wamrc.exe` (§6); none else. The pure kinds' call sites are proxy-writer design
  inside this doc's rules.
- **Not done:** no code downloaded or run; no binaries measured.

## Sources (read 2026-11-30)

- WAMR: `README.md`, `doc/build_wamr.md`, `doc/perf_tune.md`, `doc/xip.md`, `wamr-compiler/README.md`,
  `wamr-compiler/main.c`, `core/iwasm/fast-jit/iwasm_fast_jit.cmake`, `product-mini/README.md`,
  `core/iwasm/include/wasm_export.h`, `core/iwasm/aot/aot_runtime.h`, `core/iwasm/aot/aot_loader.c` (first part),
  `core/iwasm/compilation/aot_emit_function.c` and `aot_emit_control.c` (first parts + summary),
  `core/shared/platform/windows/win_memmap.c`, `win_thread.c`, `platform_internal.h`,
  `core/iwasm/common/wasm_runtime_common.c` (first part), `build-scripts/build_llvm.py`, at
  https://github.com/bytecodealliance/wasm-micro-runtime (main); releases page (2.4.6, 2026-11-17); wiki
  https://github.com/bytecodealliance/wasm-micro-runtime/wiki/Performance
- wasm3: https://github.com/wasm3/wasm3 README and `docs/Performance.md`
- Frank Denis, https://00f.net/2021/02/22/webassembly-runtimes-benchmarks and
  https://00f.net/2023/01/04/webassembly-benchmark-2023/
- Benchmarks Game fannkuch-redux: https://benchmarksgame-team.pages.debian.net/benchmarksgame/performance/fannkuchredux.html
- w2c2 README (https://github.com/turbolent/w2c2), WAVM README, WABT README
- This checkout: `RESEARCH_WASM_RUNTIME.md`, `BEHAVIOUR_API_SPEC.md` (§2, §8, v0.4-v0.6, v0.14-v0.16, v0.21 H, CH-4),
  `COMPILED_MODS_TO_LUA_PLAN.md` (§2, §5), `tools/hodproxy/behaviour/wasm3/PATCHES.md`, `vendor/flags.txt`, `bh_wasm.h`,
  `work/behaviour_dev/build_proxy.cmd`, `check_proxy.ps1`

## 9. C1 and the offline benchmark: results and verdict (2026-12-01, Opus; the user OK'd the WAMR download)

**Status of the plan:** done are the design (ee3e2ab, ccc5ecb), B5's first half (a34d06c: Lua vs wasm3), **C1**, and
**B1-B3 offline** (this section; `tools/wasmtier_bench`). Not started: P1-P4, G1-G2, C2-C4, B4, and the in-game B5
compiled variant. In-game B5 needs C2's AOT runtime in the proxy, which is the proxy writer's.

**C1 (done).** `wamrc 2.4.6` builds from the release source (github.com/wasm-micro-runtime/wasm-micro-runtime, formerly
bytecodealliance; tag `WAMR-2.4.6`, sha256 `6a8de3f74671a72698b4bd61a96c1ce8966db077b2adad7b720757cfd9caff62`) against
the repo's **LLVM 20.1.8**. No LLVM 18 build is needed. The prebuilt LLVM CMake package needs two shims (an empty
`LibXml2::LibXml2` target, and the DIA SDK path), recipe in `tools/wasmtier_bench/README.md`. **Size: 60.5 MB, 22.9 MB
zipped**; the release would grow by about 23 MB compressed. The official Windows zip is 20.7 MB. `--stack-usage=<file>`
exists (§3.1's "to verify"). It compiles the 11.4 KB benchmark module to a 22.7 KB `.aot` in 139 ms.

**B1 (offline, `bench_tiers`).** Same module and stubs on the engine's patched wasm3 and on WAMR AOT, configured as
C2: software memory and stack bounds checks, no interpreter, libc or WASI. The gas cost is measured with a gasified
copy of the module (a stand-in for G1's pass). Net µs per frame, checksums equal on every tier:

| window | wasm3 (gas armed, as the engine) | AOT gasified | speed-up |
| --- | --- | --- | --- |
| math | 61.6-62.0 | 9.2 | **6.7x** |
| array | 24.3-24.5 | 0.7 (1.3-1.4 without gas: noise and code layout) | **17x or more** |
| div | 1.8 | 0.2 | **9x** |
| calls (2,000 host calls) | 13.8 | 22.1 | **0.6x** (WAMR's native-call wrapper: about 4 ns more per call) |
| all | 99-104 | 32 | 3.2x (offline stubs; in the engine, `hod.get` itself dominates the calls part) |

**B2.** The deepest AOT native frame is 360 bytes; at 512 calls deep that's about 184 KB, inside the 256 KB rule.
**B3.** Per-iteration gas costs AOT about +40% on `math`, with its counter in linear memory (a wasm global should be
cheaper). **On wasm3 the same injected gas is +41% over its built-in metering** (87.5 vs 62 µs). This weighs against
G2 as written: switching wasm3 to the injected gas slows tight loops by about 40%. Decide G2 with this number
(option: inject only for the AOT tier, and keep wasm3's built-in gas with the same units).

**New finding for C2 (local patch W3, design for the proxy writer):** wamrc's default code model needs the AOT code
below 2 GB (`IMAGE_REL_AMD64_ADDR32`). WAMR's Windows `os_mmap` ignores `MMAP_MAP_32BIT`, so in the game's
large-address-aware, ASLR process the load fails ("relocation truncated to fit"). `--size-level=1` doesn't help, and
`--size-level=0` fails in 2.4.6 ("resolve symbol aot_func_internal#0"). Patch W3: `os_mmap` with `MMAP_MAP_32BIT`
reserves with `VirtualAlloc(hint)` from 0x10000000 upward in 64 KB steps below 2 GB and returns NULL when nothing is
free. The loader's own fallback then maps normally and the load fails closed (logged, wasm3). A C2 host test must
load the dev modules' `.aot` in a large-address-aware test program (bench_tiers avoids the issue with
`/LARGEADDRESSAWARE:NO`, which the game can't use). `check_proxy.ps1`: no new imports (VirtualAlloc already counted).

**Verdict against the user's bar (ship wamrc if B5 >= 2x vs wasm3 and boot checks pass):**
- **Offline, the compute windows pass with a wide margin:** 6.7x, 9x and 17x or more, even with the conservative
  gas stand-in. Host-call-bound handlers get no gain, and are about 8% slower in the engine.
- **Not shipped yet.** The bar names B5 (in-game) and boot checks, which need C2 (with W3) in the proxy, and the user
  said no release for now. The offline result says C2 is worth building. Ship wamrc (+23 MB compressed) when in-game
  B5 confirms >= 2x on `math`/`array` and the C2 boot checks pass.
- Mods mostly calling `hod.*` gain nothing and lose a little. `"compile": "auto"` keeps wasm3 for them only if the
  loader can tell, which it can't today, so the manifest key should stay opt-in per module. That's a spec note for
  §7's key.

## 10. C2 built: the dev AOT tier in the proxy (2026-12-01, Opus, proxy writer)

**Status:** C2 built behind two flags, dev only: compile time `HOD_WASM_AOT=1` (dev builds only; the release
`build.cmd` is unchanged and needs no WAMR source) and run time `HOD_WASM_AOT_DIR=<folder of .aot files>`. wasm3 stays
the default and the fallback. Code: `tools/hodproxy/behaviour/bh_wasm_aot.h`, `bh_wasminject.h`, `wamr/` (README).
Not built: C3 (Mod Loader cache, `aotcache.txt`, the installer refusal), C4, the manifest `compile` key, G1/G2.

**How it differs from §3 (decisions taken building it):**
- **Imports:** the bodies stay wasm3 raw functions. A module still loads through wasm3 (precheck, parse, the same import
  binder, compile = the same validator), so the handlers' signature checks, tables and `m3_GetUserData` are unchanged.
  One WAMR raw native per import name (`wm_aot_tramp`) lays WAMR's arguments out as wasm3's stack and calls the same
  body with the module's wasm3 runtime and WAMR's memory base. `m3ApiCheckMem` reads the tier's memory size.
- **Gas:** only the AOT copy is injected (as §9's B3 suggests): a mutable i64 global exported as `__hod_gas`, charged at
  each function entry and loop head (50 units per op of the region: an upper bound per pass); no refill import, the
  engine sets the entry's budget before a call and host work subtracts from it. **Gas counts differ from wasm3's**
  (B5 offline `all` window: 300,823 vs 702,438 ops for the same work): "the same gas at stop on both tiers" needs G1 on
  both tiers and isn't met. Results (checksums) are identical.
- **Time guard:** at host calls only on AOT (gas ends every loop).
- **Stack:** WAMR's software native-stack check, boundary 128 KB below the entry (the engine asks for 256 KB headroom).
  The shadow stack in linear memory usually runs out first (an OOB trap).
- **Cache key / integrity (dev form of §3.1):** `<folder>\<fnv64 of the gas copy>.aot` plus `.aot.fnv` (FNV-1a 64 of the
  .aot); a mismatch or missing file → wasm3, one log line; a missing .aot also writes the gas copy `<key>.wasm` for
  `wamr/make_aot.py`.
- **W2/W3:** in the proxy's own platform file (`wamr/hod_wamr_platform.c`), WAMR source unpatched. WAMR's loader
  already makes code RX after relocation. `check_proxy_aot.ps1`: TLS 8 bytes, exports unchanged, one new import
  (`GetSystemInfo`), no `.CRT$XC` entries.

**Offline results:** every WASM engine suite (14) passes on both tiers with every test module compiled (one store check
names the exe file and fails only because the AOT test exe is named differently); `test_bh_aottest` covers gas,
host-call gas, OOB, divide by zero, shadow and native stack overflow, a host trap and a tampered .aot. B5 offline
through the real engine path (`proof-bench/offline/engine_aot.cmd --runs 3`, net µs per frame, wasm3 → AOT):
math 61.3 → 6.7 (**9.1x**), array 24.1 → 1.3 (**18x**), div 1.8 → 0.1 (~18x), calls 103.2 → 120.3 (0.86x), all
195.1 → 128.0 (1.5x); checksums equal. **In-game B5 and the boot checks are the runner's** (check note
`hodproxy_wasm_c2_aot_checks_2026-12-01.md`); the ship rule (>= 2x in-game B5 and clean boot checks) is decided there.

## 11. In-game B5 met; C3 built: the Mod Loader's compile at Start (2026-12-01, Opus, proxy writer)

**In-game B5 (runner 17, C2 dev proxy, the 60 fps cap; `timing_report.py`, cycles per frame net of the idle median, AOT
over wasm3):** math **8.47x** (323.8 -> 40.1 us per frame), array **15.63x** (135.6 -> 10.9), div 10.14x (17.5 -> 3.7),
calls 0.88x (527.6 -> 594.8: host-call bound, the trampoline costs a little), all 1.43x (899.4 -> 625.7); idle 6.2 ->
2.6 us. The ship rule (>= 2x on the compute workloads, user 2026-12-01) is **met**: wamrc ships at the next release.
The in-game numbers are a little under the offline ones (§10: 9.1x / 18x), as expected with the game's cache pressure.
Report: side-session-notes `local_b0e9c068...\runner17\b5_report.txt`.

**C3 built (`tools/hodlib/aotcache.py`; Start hook `start_aot` in `tools/modloader/modloader.py`):**
- **At each Start**, every WASM script of the start's behaviour mods (`<feature root>\behaviour\<mod>\<script>.wasm`)
  goes through `hodwasmprep` (the proxy's precheck + gas pass, §10; it prints the key: FNV-1a 64 of the gas copy, the
  proxy's own key) and `wamrc` (the C2 flags, 30 s per run) into `<key>.aot` + `<key>.aot.fnv`, the files the C2 proxy
  already checks. `HOD_WASM_AOT_DIR` names the cache for that start (an earlier start's value is never passed on).
- **No work when nothing changed:** `index.json` keys an entry by the sha256 of the script's bytes, both tools' file
  sha256 (the injector and the wamrc version), the AOT runtime name and the flags; the entry's key and .aot hash are
  reused while its .aot and .aot.fnv still hash the same. A cached .aot (or .fnv) that no longer matches is logged,
  deleted and compiled again; a failed prep or compile leaves the script on wasm3 with one note in Start's summary
  ("compiled WASM tier: <mod>/<script>: <why>: runs on wasm3"); never a refused start. A refusal or compile error is
  remembered in the index (not tried again until the script or a tool changes; a timeout or a tool that did not start
  is tried again at the next Start), and one
  Start compiles for at most 120 s (later scripts wait for a later Start). No tools found: quietly wasm3.
- **`aotcache.txt`** (rewritten each Start while the tools are there, empty with no WASM script): `<mod> <script> <key>
  <aot fnv64> -` per compiled script. The depth cap
  field of §3.1 is "-": the C2 tier checks its native stack itself (§10). The proxy still decides from its own key and
  the `.aot.fnv` (a stale or tampered file: wasm3, one log line; `test_bh_aottest`); reading `aotcache.txt` in the proxy
  instead of the side file is left for the release build, which keeps the same trust model (§3.4).
- **Where:** `tools\modloader\loader_data\aotcache` (portable with the tools, never `%LOCALAPPDATA%`, never the game
  install; git-ignored and skipped by `make_package.py` / `build_exe.py`). Pruned at each Start: entries unused for 30
  days and their files, and cache files no entry names that are that old (a dev proxy's gas copies).
- **Tools:** `tools\bin\wamr\hodwasmprep.exe` + `wamrc.exe` (where the release will put them: not placed yet), else the
  dev builds (`work\behaviour_dev\out\hodwasmprep.exe`, `work\wamr_build_2.4.6\wamrc.exe`).
- **Install refusal:** `hodmod.Patch` refuses a `.hodmod` holding any `.aot`, `.o`, `.dll` or `.exe` entry, any case:
  "patch holds native code: ...". Game modules too (user 2026-12-01: no game .dll is distributed): player, enemy and
  shot modules are made on the player's PC from their own DLC (modpackage `make` kinds), never carried; only a test
  fixture in `test_nathan_mod.py` still carried one (now a `make` entry). None of the checkout's 88 `.hodmod` files is
  refused.
- **The variable:** each start sets `HOD_WASM_AOT_DIR` only when a script was compiled, and drops any value from the
  Mod Loader's own environment (a developer's manual folder too: launch the dev proxy by hand for that). The proxy
  skips the tier when the folder path is near MAX_PATH (bh_wasm_aot.h); the tools folder's usual paths are far below.
- **Not done here:** the manifest `"compile": "never"` key (§3.1 step 2; no manifest field yet), C4, the release
  build of the proxy with the AOT tier, and placing the two tools in `tools\bin\wamr` (release packaging; the frozen
  Mod Loader exe's tool path to check then).
- **Offline:** `tools/hodlib/test_aotcache.py` (40 checks: the index key changes with each input; reuse with no prep
  run; a changed script; a new wamrc; a tampered .aot compiled again; a tampered .aot whose compile fails removed with
  no line and a "runs on wasm3" note; the failure remembered until a tool changes (a tool that does not start is not); a disagreeing .fnv; a damaged index
  and malformed entries; the compile budget; pruning; the Start hook and the env; the install refusal, game .dll
  modules allowed; one real module through the dev hodwasmprep + wamrc).

## 12. Release packaging of the compiled tier (2026-12-01, Opus, proxy + release-packaging writer)

The next release ships C2 + C3 (scripts ready; no release built, no version bump):
- **Proxy:** `tools/hodproxy/build.cmd` builds with `HOD_WASM_AOT=1` and WAMR's AOT runtime (`behaviour/wamr/build_wamr.cmd`,
  the W2/W3 platform file, the flags of §6 Stage C), the same as `work/behaviour_dev/build_proxy_aot.cmd`. WAMR's
  runtime files are vendored unchanged in `behaviour/wamr/src` (`vendor_wamr.py`: 68 files, 1.5 MB, from the tarball
  with the sha256 of §9), so a release worktree needs nothing outside git; `__FILE__` maps to `wamr`. `build.cmd
  [out] [objects]` builds elsewhere for checks. `work/behaviour_dev/check_release_proxy.ps1`: TLS 8 bytes, exports
  unchanged, one import beyond the plain engine build (`GetSystemInfo`), no `AddVectored*` / console handler, no
  `.CRT$XC` in the 29 WAMR objects, leakcheck clean. +109 KB (1,944,576 bytes vs 1,835,520).
- **Tools:** `tools/bin/wamr/` (aotcache.py's first choice; in a package `HoD Editor Files\tools\bin\wamr`) gets
  `hodwasmprep.exe` (built fresh) and `wamrc.exe` from `tools/build_exe.py build_wamr_tools` (`--wamrc` or
  `work/wamr_build_2.4.6`, also the main checkout's from a release worktree; version 2.4.6 and leakcheck checked).
  `behaviour/wamr/build_wamrc.cmd` (+ `wamrc_shims.cmake`) rebuilds wamrc with C1's recipe and `/d1trimfile` (C1's exe
  named the checkout path in an assert string; the trimmed one compiles byte-identical `.aot` files). Notices next
  to them: WAMR-LICENSE.txt, LLVM-LICENSE.txt, zydis/zycore (MIT, compiled into wamrc's runtime part), README.txt;
  NOTICE.md lists WAMR and LLVM. `make_package.py` refuses a package without the five files. **+23.0 MB zipped.**
- **Fallback (packaged layout, offline):** no `tools\bin\wamr` or one tool missing: "hodwasmprep / wamrc not found:
  every WASM script runs on wasm3"; a broken wamrc or hodwasmprep: "<mod>/<script>: wamrc did not run (OSError): runs
  on wasm3". The proxy without `HOD_WASM_AOT_DIR` runs wasm3 only.
- **Still to confirm with a full build:** `build_exe.py` + `make_package.py` end to end (the frozen exe's `_ROOT` is
  `HoD Editor Files`, so `tools\bin\wamr` resolves as in the checkout), and the release proxy's boot check in game.
