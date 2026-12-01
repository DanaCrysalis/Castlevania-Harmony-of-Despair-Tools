"""B3 stand-in until the injection pass (WASM_LOADTIME_COMPILE.md G1) exists: proof-bench's bench-wasm/main.c with a
gas charge and check in every work loop's body, the cost the pass's per-block metering adds to compiled code.

  python -I gasify.py <main.c> <out.c>

The counter is a C global (linear memory: a load, a subtract, a store and a branch per iteration). The pass would use a
mutable wasm global, which AOT keeps cheaper, so this overstates its cost a little: a conservative estimate. Each
charge is the loop body's rough instruction count; the module traps (unreachable) when the counter goes below zero.
Refuses (exit 1) when the source's loops are not the ones it knows, so a changed benchmark is never measured wrong."""
import re
import sys

PREFIX = """/* gasify.py: per-iteration gas, the injection pass's cost stand-in */
static long long g_gas = 0x3FFFFFFFFFFFFFFFll;
#define GAS(n) do { if ((g_gas -= (n)) < 0) __builtin_trap(); } while (0)
#define GASX(n) ((g_gas -= (n)) < 0 ? (__builtin_trap(), 0) : 1)
"""
# (line regex, replacement) for every loop of the work functions; each must match exactly once
LOOPS = [
    (r"for \(int i = 0; i < g_ni; i\+\+\) \{", "for (int i = 0; i < g_ni; i++) { GAS(9);"),
    (r"for \(int i = 0; i < g_nf; i\+\+\) \{", "for (int i = 0; i < g_nf; i++) { GAS(12);"),
    (r"for \(int i = 0; i < g_na; i\+\+\) g_arr\[i\] = \(i \* 7919 \+ 13\) & 1023;",
     "for (int i = 0; i < g_na; i++) { GAS(8); g_arr[i] = (i * 7919 + 13) & 1023; }"),
    (r"for \(int i = 1; i < g_ns; i\+\+\) \{", "for (int i = 1; i < g_ns; i++) { GAS(8);"),
    (r"while \(j >= 0 && g_arr\[j\] > v\) \{", "while (j >= 0 && g_arr[j] > v) { GAS(10);"),
    (r"for \(int i = 0; i < g_na; i\+\+\) s = s \+ \(u32\)g_arr\[i\] \* \(u32\)\(\(i & 7\) \+ 1\);",
     "for (int i = 0; i < g_na; i++) { GAS(10); s = s + (u32)g_arr[i] * (u32)((i & 7) + 1); }"),
    (r"for \(int k = 0; k < g_nc / 4; k\+\+\)\n", "for (int k = 0; k < g_nc / 4; k++) if (GASX(20))\n"),
    (r"for \(int i = 0; i < g_nd; i\+\+\) \{", "for (int i = 0; i < g_nd; i++) { GAS(12);"),
]


def main(src, out):
    s = open(src, encoding="utf-8").read()
    for pat, rep in LOOPS:
        n = len(re.findall(pat, s))
        if n != 1:
            print("gasify: %r matches %d times (the benchmark changed?)" % (pat, n))
            return 1
        s = re.sub(pat, lambda m: rep, s)
    # (after the includes and typedefs: the first "static int slen")
    i = s.index("static int slen")
    open(out, "w", encoding="utf-8", newline="\n").write(s[:i] + PREFIX + s[i:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
