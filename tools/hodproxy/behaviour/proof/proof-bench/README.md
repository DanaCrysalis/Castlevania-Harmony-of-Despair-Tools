# proof-bench: Lua vs WASM (vs the compiled tier) benchmark mods

WASM_LOADTIME_COMPILE.md step B5, first half: the same fixed work per frame in Lua and in WebAssembly, plus a slot for
the future compiled tier. Whether WASM is faster than Lua in our engine was general interpreter knowledge until this;
the offline numbers below are the first measurement, the in-game ones are the game-test runner's
(`bench_lua_wasm_game_checks_2026-11-30.md` in the coordinator's notes folder).

| Folder | What |
| --- | --- |
| `bench-lua/` | the Lua variant (`main.lua`, `settings.json`, `behaviour.txt`) |
| `bench-wasm/` | the WASM variant: `main.c` (source), `main.wasm` (built by `build.cmd`, committed), same settings |
| `bench-compiled/` | the slot for the compiled tier: same `main.wasm`, manifest `compile auto`; see its README |
| `offline/` | `engine.cmd` builds `engine_test.cpp` against the engine headers and runs `compare.py` (offline numbers) |
| `game/stage_bench.py` | stages the mods into a `bh_proof.py setup` game copy and writes the env files (never launches) |
| `build.cmd` | builds `bench-wasm\main.wasm` with the toolchain clang |

## The work (identical in both variants; the checksums must match)

Five windows, each `window_frames` (300) frames, `gap_frames` (120) idle frames between, `lead_frames` (180) first. The idle
gaps are the baseline. Per frame, in the window:

- **math**: 6,000 iterations of a 32-bit integer LCG with mixing, then 4,000 iterations of a float recurrence (`+ - *`).
- **array**: fill 1,500 entries, insertion-sort the first 64, weighted sum of all 1,500.
- **calls**: 2,000 cheap `hod.get` reads (`hp`, `x`, `y`, `mp` of the local player).
- **div**: 200 integer remainders and 200 f64 divides. Kept out of the other windows on purpose: wasm3's gas table charges
  each divide or remainder 36,000 units (720 ops: the 2,000,000-op handler budget lasts about 2,700 of them), an add or
  multiply 0.9 ops. A real finding for mod makers (the Lua budget has no such weight): division-heavy WASM burns its budget fast.
- **all**: math + array + calls in one frame.

`only` in `settings.json` runs one window (0 all, 1 math, 2 array, 3 calls, 4 div). `reps` (1-4) registers that many
frame handlers that each do the work once, to raise the load past one handler's budget (each handler has its own
200,000-instruction / 2,000,000-op budget; the mod's frame budget is 1,000,000 / 4,000,000). Every window logs
`bench-<x>: BEGIN <name> frame=N` and `END <name> frame=N sum=<checksum>`; the log's own timestamps give the time.
The engine has no in-script clock (no `hod.time`, no `os`), so scripts cannot time themselves: all times come from the
log timestamps, the engine's `budget peak` line (cost in instructions / ops, not time), or the offline runner.

## Offline numbers (2026-11-30; OFFLINE: the real engine's handler path against a mock game, no render, no game)

`engine.cmd --runs 3`: median frame time in microseconds, best of three runs, the idle baseline (about 1 us) subtracted
for the "net" columns. Machine: the dev PC, one thread, nothing else tuned.

| window | Lua net | WASM net | Lua / WASM | checksums |
| --- | --- | --- | --- | --- |
| math | 201.6 | 63.1 | 3.2x | same |
| array | 78.3 | 23.9 | 3.3x | same |
| calls (2,000 reads) | 91.5 | 103.0 | 0.9x | same |
| div (200 + 200) | 4.5 | 1.9 | 2.4x | same |
| all | 373.1 | 196.0 | 1.9x | same |

Budget peaks of the `all` window (one handler): Lua 154,253 of 200,000 instructions per handler, WASM 702,438 of
2,000,000 ops (the `budget peak` line, 15% and 17% of the mod's owner budget).

Reading: on pure compute wasm3 is about 3x faster than Lua 5.4.9 in our engine (the plan's guess was 2-5x). Host-call
work (`calls`) is a tie, slightly in Lua's favour: the cost is the engine call, not the interpreter. The compiled tier can
only help the compute windows. These are offline; the game numbers decide (the render thread, cache pressure and the other
mods are in the game, not here).

## Offline run

```powershell
tools\hodproxy\behaviour\proof\proof-bench\offline\engine.cmd --runs 3
tools\hodproxy\behaviour\proof\proof-bench\offline\engine.cmd --set window_frames=100 --set reps=4
```

Builds into `%TEMP%\hod_bench_engine` (patched Lua and wasm3 objects, as the Nathan proof's `engine.cmd`). Exit code 1 and the
engine log if a variant does not finish (e.g. a budget stop: lower the sizes).

## In game: handler timing (HOD_BH_TIMING, 2026-12-01)

Runner 15 found that the game holds 60 fps with every load the budgets allow (Lua, wasm3 and the AOT tier alike), so the
log's timestamps show no difference. The proxy can time the handlers itself: with `HOD_BH_TIMING=<N>` (1-36000) set when
the mods load, every N stage frames it logs one line per mod and runtime tier that ran
(`bh_tiertime.h`):

    bench-wasm: timing: tier=aot frames=241-300 calls=240 cpu_us=... per_call_us=... per_frame_us=... wall_us=... max_call_us=... cycles=...

`cpu_us` is the handlers' own CPU (the thread's cycles from entry to return: the CPU time guard's clocks, so a preempted
or blocked handler isn't charged for the time it didn't run), in the game's own threads; `cycles` is the same in raw
thread cycles. Only
the entries the frame budget counts are timed (handlers and timers, not the load). Off, it costs one branch per entry.

1. `stage_bench.py --go --set reps=4 --set window_frames=600 --timing 30` (writes `HOD_BH_TIMING=30` into each env file;
   30 leaves a few whole lines in each 120-frame idle gap). The proxy must be a timing build with the AOT tier
   (`HOD_WASM_AOT=1`, `check_proxy_aot.ps1`).
2. Run bench-wasm without `HOD_WASM_AOT_DIR` (wasm3), then with it (the AOT tier: the folder needs the module's `.aot`,
   from a dump run and `wamr\make_aot.py`, and the log must say "compiled tier"), and bench-lua if wanted; save each
   hodproxy.log.
3. `python -I timing_report.py <wasm3 log> <aot log>`: per window the median µs per frame and per call (the timing lines
   that lie wholly inside the window), the idle baseline, and the AOT log's speed-up over the wasm3 one, from raw
   cycles per frame (not the µs figures, whose calibration differs per launch). It warns when a window or the idle gap
   has no whole line, or when calls per frame differ between the logs (a declined or stopped handler). The user's ship
   rule reads the math and array rows: >= 2.0x.

## Not here yet

- The compiled tier itself (`bench-compiled`): it needs the engine's `compile` manifest key (WASM_LOADTIME_COMPILE.md
  section 7, step 1) which does not exist; the slot is the README and its settings.
- Frame-time cost with the tier on and mods idle, and boot/stability: the game-test runner's checks (the notes file).
