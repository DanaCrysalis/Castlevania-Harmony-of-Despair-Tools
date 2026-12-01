# wasmtier_bench: the offline WASM tier benchmark (WASM_LOADTIME_COMPILE.md B1-B3)

Dev only, never shipped. It answers one question offline: how much faster is a mod's WebAssembly on WAMR's AOT tier
than on the engine's wasm3? It runs the same module (`proof-bench/bench-wasm/main.c`, the B5 benchmark's compute,
array, host-call and divide windows) on:

| tier | what |
| --- | --- |
| `wasm3` | the engine's patched wasm3 (`tools/hodproxy/behaviour/wasm3`, `vendor/flags.txt`), gas not armed |
| `wasm3gas` | the same with its gas metering armed, as the engine runs every handler |
| `aot` | WAMR 2.4.6's AOT runtime configured as plan step C2: AOT only, no interpreter, no libc or WASI, software memory and native-stack bounds checks (`WAMR_DISABLE_HW_BOUND_CHECK`, `WAMR_DISABLE_STACK_HW_BOUND_CHECK`), from a `.aot` made by `wamrc --bounds-checks=1 --stack-bounds-checks=1 --disable-simd` |

`gasify.py` makes the module's gas-metered copy (`main_gas`: a charge and check in every work loop). It stands in for
the injection pass (G1), which isn't built yet. The hod.* imports are identical stubs on both runtimes, and the
module's checksums must agree on every tier.

## Run

```powershell
tools\wasmtier_bench\bench.cmd
```

It needs the WAMR source and a `wamrc.exe`. Both are local, under `work\` (git-ignored), so the WAMR source is never
in git. The defaults are `work\wamr_src_2.4.6\wasm-micro-runtime-WAMR-2.4.6` and `work\wamr_build_2.4.6\wamrc.exe`.
Pass other paths as arguments 1 and 2, and settings overrides (`window_frames=100`, `only=1`) as 3-5. It builds into
`%TEMP%\hod_wasmtier_bench` with the VS 2022 Build Tools' CMake/Ninja and the toolchain's clang-cl, then prints
`RESULT <tier> <window> median_us=... net_us=... sum=...` lines, the module sizes and the AOT stack-usage file (B2).

## Building wamrc (plan step C1)

From the WAMR release source (2.4.6: github.com/wasm-micro-runtime/wasm-micro-runtime, formerly bytecodealliance, tag
`WAMR-2.4.6`, tarball sha256 `6a8de3f74671a72698b4bd61a96c1ce8966db077b2adad7b720757cfd9caff62`), configure
`wamr-compiler` against the repo's own LLVM 20.1.8. LLVM 18 isn't needed:

- `WAMR_BUILD_WITH_CUSTOM_LLVM=1`, `LLVM_DIR=toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\lib\cmake\llvm`, MSVC
  14.44 (vcvars64), Ninja, Release, `CMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded` (the LLVM libraries use the static CRT).
- The prebuilt LLVM's CMake package needs two shims, given with `CMAKE_PROJECT_INCLUDE_BEFORE`:
  - an empty `LibXml2::LibXml2` imported target (only `LLVMWindowsManifest` links it, and wamrc never uses it);
  - `LLVMDebugInfoPDB`'s `diaguids.lib` re-pointed from the LLVM build machine's VS 2019 path to this PC's
    `...\2022\BuildTools\DIA SDK\lib\amd64\diaguids.lib` (a deferred call once the imported targets exist).
- Result: `wamrc 2.4.6`, **60.5 MB** (22.9 MB zipped). The official `wamrc-2.4.6-x86_64-windows-2022.zip` is 20.7 MB.

## Findings for C2/C3 (the proxy writer's)

- **The AOT code must load below 2 GB.** wamrc's default code model emits 32-bit absolute relocations
  (`IMAGE_REL_AMD64_ADDR32`). WAMR's loader asks `os_mmap` for `MMAP_MAP_32BIT`, but the Windows platform file
  (`core/shared/platform/windows/win_memmap.c`) ignores that flag. In a large-address-aware process with ASLR, the
  code then lands above 2 GB and the load fails ("relocation truncated to fit"). `--size-level=1` keeps those
  relocations. `--size-level=0` (the large model) fails in 2.4.6 with "resolve symbol aot_func_internal#0".
  bench_tiers links with `/LARGEADDRESSAWARE:NO`, so its whole address space is below 2 GB. The game can't do that,
  so C2 needs one more local patch, **W3**: `os_mmap` with `MMAP_MAP_32BIT` reserves in the low 2 GB, walking 64 KB
  steps from 0x10000000 up with `VirtualAlloc(hint, ...)` until one succeeds, and returns NULL when none does. The
  loader then falls back to an ordinary map, and the load fails closed to wasm3.
- **Host calls are slower on AOT.** In the `calls` window (2,000 `hod.get` stubs), AOT is about 1.6x slower than wasm3
  (22 vs 14 µs, about 4 ns more per call: WAMR's native-call wrapper). In the engine a real `hod.get` costs far more
  (proof-bench's engine numbers: 104 µs for the window on wasm3), so the difference is under 10% there. A handler that
  mostly calls `hod.*` gains nothing from the tier.

## Results (2026-12-01, dev PC, best median of 3-5 runs, net µs per frame; checksums equal on every tier)

| window | wasm3 (gas, as the engine) | AOT | AOT, gasified | gasified AOT vs wasm3 |
| --- | --- | --- | --- | --- |
| math (6,000 int + 4,000 float iterations) | 61.6-62.0 | 6.5-6.7 | 9.2 | **6.7x** |
| array (1,500 fill, sort 64, sum) | 24.3-24.5 | 1.3-1.4 | 0.7 | **17x or more** (taken from the ungassed 1.3-1.4 to stay conservative; at this size the 100 ns timer quantises) |
| div (200 + 200) | 1.8 | 0.2 | 0.2 | **about 9x** (6-18x within the timer's 100 ns steps) |
| calls (2,000 host calls) | 13.8 | 22.1-22.6 | 22.1 | **0.6x** |
| all (math + array + calls) | 99.4-104.1 | 30.1-30.5 | 32.0-32.4 | 3.2x |

- **B2** (frames): the deepest AOT native frame of this module is 360 bytes (`--stack-usage`; 16 functions). 512 calls
  deep is about 184 KB, inside the 256 KB headroom.
- **B3** (gas): the gasified copy costs AOT about +40% on `math` (its counter is in linear memory; the pass's mutable
  wasm global should cost less). The same copy on wasm3, with no own gas, is +41% over wasm3's built-in metering
  (87.5 vs 62 µs). That bears on G2: switching wasm3 to injected gas makes tight loops about 40% slower there.
- `.aot` size: 22.7 KB for the 11.4 KB `.wasm`. wamrc takes 139 ms to compile it.
