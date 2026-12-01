r"""Vendors wasm3 at commit 28ecb9af6d2040e474a70f7cb7f43666740141fb (main, 2026-09-29; work/behaviour_dev/
src_wasm3_main, tarball sha256 5ecbb885...) into tools/hodproxy/behaviour/wasm3 with the HoD behaviour engine's patches
(spec v0.4, v0.6 E, v0.14, v0.15). The built-in gas metering, M3_THREAD_LOCAL and d_m3GuardedMemory are on main only:
the v0.9.0 tag has none of them. Each patch is an exact replacement that must match once.
usage: python -I apply_wasm3.py [unpacked source folder]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "work", "behaviour_dev", "src_wasm3_main", "wasm3-28ecb9af6d2040e474a70f7cb7f43666740141fb", "source")
DST = os.path.join(ROOT, "tools", "hodproxy", "behaviour", "wasm3")
# the core only: no WASI, libc, tracer or uvwasi bindings (spec §8.1: no WASI)
SKIP = {"m3_api_libc.c", "m3_api_libc.h", "m3_api_wasi.c", "m3_api_wasi.h", "m3_api_uvwasi.c", "m3_api_meta_wasi.c",
        "m3_api_tracer.c", "m3_api_tracer.h", "m3_api_wasi_host.h", "m3_api_wasi_posix.h", "m3_api_wasi_win32.h",
        "m3_wasi.h", "CMakeLists.txt"}

# The build flags these sources need (also written to PATCHES.md; build.cmd and the tests pass them)
FLAGS = ["-Dd_m3GuardedMemory=0", "-DM3_THREAD_LOCAL=", "-DM3_HAS_THREAD_LOCAL=0",
         "-Dd_m3HasRefTypes=0", "-Dd_m3HasExtendedConst=0", "-Dd_m3HasMultiMemory=0", "-Dd_m3HasMemory64=0",
         "-Dd_m3HasCompactImports=0", "-Dd_m3HasWideArithmetic=0", "-Dd_m3HasAtomics=0",
         "-Dd_m3HasExceptionHandling=0", "-Dd_m3HasTypedRefs=0", "-Dd_m3HasStackSwitching=0", "-Dd_m3HasSnapshots=0",
         "-Dd_m3HasGasMetering=1", "-Dd_m3VerboseErrorMessages=0", "-Dd_m3RecordBacktraces=0", "-Dd_m3MaxFunctionStackHeight=2048"]

P = []


def patch(f, why, old, new):
    P.append((f, why, old, new))


patch("m3_env.h", "a counter of gas checks for the time guard (v0.15: every 64th gas check)",
      """    i64 gasLimit;
    i64 gasRemaining;
#endif""",
      """    i64 gasLimit;
    i64 gasRemaining;
    u32 bhGasChecks;  /* HoD: gas checks since the last time-guard check */
#endif""")
patch("wasm3.h", "a trap for the time guard",
      """d_m3ErrorConst(trapOutOfGas,                   "[trap] out of gas")""",
      """d_m3ErrorConst(trapOutOfGas,                   "[trap] out of gas")
d_m3ErrorConst(trapTimeGuard,                  "[trap] CPU time guard")  /* HoD */""")
patch("wasm3.h", "the engine's time-guard callback (nonzero: trap)",
      """M3Result       m3_SetResourceLimit (IM3Runtime i_runtime, M3ResourceLimit i_limit, uint64_t i_value);""",
      """M3Result       m3_SetResourceLimit (IM3Runtime i_runtime, M3ResourceLimit i_limit, uint64_t i_value);
/* HoD: called at every 64th gas check; nonzero traps with m3Err_trapTimeGuard (v0.14/v0.15) */
extern int   (* bh_wasm_time_check) (IM3Runtime i_runtime);""")
patch("m3_exec.h", "the gas op checks the time guard every 64 checks (v0.14/v0.15)",
      """    runtime->gasRemaining -= (i64)cost;

    if (M3_UNLIKELY(runtime->gasRemaining < 0)) {""",
      """    runtime->gasRemaining -= (i64)cost;

    if (M3_UNLIKELY(++runtime->bhGasChecks >= 64)) {  /* HoD */
        runtime->bhGasChecks = 0;
        if (bh_wasm_time_check and bh_wasm_time_check(runtime))
            newTrap(m3Err_trapTimeGuard);
    }

    if (M3_UNLIKELY(runtime->gasRemaining < 0)) {""")
patch("m3_env.c", "(the callback's definition)",
      """M3Result m3_SetResourceLimit (IM3Runtime i_runtime, M3ResourceLimit i_limit, uint64_t i_value)""",
      """int (* bh_wasm_time_check) (IM3Runtime i_runtime) = NULL;  /* HoD */

M3Result m3_SetResourceLimit (IM3Runtime i_runtime, M3ResourceLimit i_limit, uint64_t i_value)""")


patch("wasm3.h", "host functions pay for their own work from the gas budget (v0.21 C)",
      """extern int   (* bh_wasm_time_check) (IM3Runtime i_runtime);""",
      """extern int   (* bh_wasm_time_check) (IM3Runtime i_runtime);
/* HoD: takes i_units of gas from inside a host function (v0.21 C); nonzero when the budget is spent (the host traps
   with m3Err_trapOutOfGas). An unarmed runtime (no gas limit) pays nothing. */
int            bh_wasm_spend_gas   (IM3Runtime i_runtime, uint64_t i_units);
/* HoD: the gas units left in the running (or last) entry's budget, 0 when spent or unarmed (per-frame budgets) */
uint64_t       bh_wasm_gas_left    (IM3Runtime i_runtime);""")
patch("m3_env.c", "(the gas spend's definition)",
      """int (* bh_wasm_time_check) (IM3Runtime i_runtime) = NULL;  /* HoD */""",
      """int (* bh_wasm_time_check) (IM3Runtime i_runtime) = NULL;  /* HoD */

int bh_wasm_spend_gas (IM3Runtime i_runtime, uint64_t i_units)  /* HoD */
{
#if d_m3HasGasMetering
    if (!i_runtime->gasLimit) return 0;
    i_runtime->gasRemaining -= (i64)M3_MIN(i_units, (u64)INT64_MAX / 2);
    return i_runtime->gasRemaining < 0;
#else
    return 0;
#endif
}

uint64_t bh_wasm_gas_left (IM3Runtime i_runtime)  /* HoD */
{
#if d_m3HasGasMetering
    return i_runtime->gasRemaining > 0 ? (uint64_t)i_runtime->gasRemaining : 0;
#else
    (void)i_runtime;
    return 0;
#endif
}""")


patch("m3_compile.c", "a divide or remainder costs 900 units, 20 adds (upstream's ewasm table: 36,000, 800 adds, ~2,500 per handler)",
      """    c_gasDivide  = 36000""",
      """    c_gasDivide  = 900   /* HoD: was 36000 (ewasm's), 800 adds for a ~20-40 cycle op (benchmark a34d06c) */""")

def main():
    os.makedirs(DST, exist_ok=True)
    for f in os.listdir(DST):
        if f.endswith((".c", ".h")):
            os.remove(os.path.join(DST, f))
    files = {}
    for f in sorted(os.listdir(SRC)):
        if f in SKIP or not f.endswith((".c", ".h")):
            continue
        files[f] = open(os.path.join(SRC, f), encoding="utf-8", newline="").read()
    for f, why, old, new in P:
        t = files[f]
        n = t.count(old)
        if n != 1:
            sys.exit("%s: %r matched %d times (%s)" % (f, old[:60], n, why))
        files[f] = t.replace(old, new)
    for f, t in files.items():
        open(os.path.join(DST, f), "w", encoding="utf-8", newline="").write(t)
    open(os.path.join(DST, "LICENSE"), "w", encoding="utf-8", newline="").write(open(os.path.join(SRC, "..", "LICENSE"), encoding="utf-8").read())
    lines = ["# wasm3 for the HoD behaviour engine",
             "",
             "wasm3 (MIT licence, LICENSE here) at commit 28ecb9af6d2040e474a70f7cb7f43666740141fb (main, 2026-09-29),",
             "from https://github.com/wasm3/wasm3/archive/28ecb9af6d2040e474a70f7cb7f43666740141fb.tar.gz",
             "(sha256 5ecbb8851bd9acb54a83be10f0536167cb0da13b007406578761672b0bd94b18). The built-in gas metering, the",
             "`M3_THREAD_LOCAL` switch and `d_m3GuardedMemory` exist on main only (the v0.9.0 tag has none of them).",
             "Made by work/behaviour_dev/wasm3_patch/apply.py; left out: the WASI, libc, tracer and uvwasi bindings.",
             "",
             "Build flags (every compile of these sources): `" + " ".join(FLAGS) + "` (the last: the compile's stack scans cost up to this height per",
             "step; 2048 slots is locals + operands per function, far above compiled C)",
             "",
             "| File | Patch |",
             "| --- | --- |"]
    for f, why, old, new in P:
        lines.append("| %s | %s |" % (f, why))
    open(os.path.join(DST, "PATCHES.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    open(os.path.join(HERE, "flags.txt"), "w", encoding="utf-8", newline="\n").write(" ".join(FLAGS) + "\n")
    print("vendored %d files, %d patches into %s" % (len(files), len(P), DST))


if __name__ == "__main__":
    main()
