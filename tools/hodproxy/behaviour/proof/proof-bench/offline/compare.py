"""proof-bench offline comparison: copies bench-lua and bench-wasm into <out>\\data\\behaviour\\<id>\\ (the layout the
Mod Loader writes), runs engine_test.exe once per variant and run, and prints one table: per workload window the median
frame time of each variant, the idle baseline subtracted, the Lua/WASM ratio, and whether the checksums agree.
OFFLINE numbers (mock game, no render): they say how the two runtimes compare in the engine's own handler path.
usage: python -I compare.py <out folder> [--runs N] [--set key=value ...]
  --set overrides settings.json keys for both variants (e.g. --set window_frames=120 --set only=1)."""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROOF = os.path.normpath(os.path.join(HERE, ".."))
VARIANTS = ["bench-lua", "bench-wasm"]
ORDER = ["math", "array", "calls", "div", "all"]
LINE = re.compile(r"RESULT \S+ (\S+) frames=(\d+) mean_us=([\d.]+) median_us=([\d.]+) min_us=([\d.]+) p95_us=([\d.]+) sum=(\S+)")


def stage(out, overrides):
    data = os.path.join(out, "data")
    shutil.rmtree(data, ignore_errors=True)
    for v in VARIANTS:
        dst = os.path.join(data, "behaviour", v)
        shutil.copytree(os.path.join(PROOF, v), dst, ignore=shutil.ignore_patterns("main.c"))
        sp = os.path.join(dst, "settings.json")
        s = json.load(open(sp))
        s.update(overrides)
        json.dump(s, open(sp, "w"))
    return data


def run(out, data, mod):
    p = subprocess.run([os.path.join(out, "engine_test.exe"), data, mod], capture_output=True, text=True, timeout=600)
    res = {}
    for m in LINE.finditer(p.stdout):
        res[m.group(1)] = dict(frames=int(m.group(2)), mean=float(m.group(3)), median=float(m.group(4)),
                               min=float(m.group(5)), p95=float(m.group(6)), sum=m.group(7))
    peaks = [l for l in p.stdout.splitlines() if "budget" in l]
    return p.returncode, res, peaks, p.stdout


def main():
    a = sys.argv[1:]
    out = a.pop(0)
    runs, overrides = 1, {}
    while a:
        x = a.pop(0)
        if x == "--runs":
            runs = int(a.pop(0))
        elif x == "--set":
            k, v = a.pop(0).split("=")
            overrides[k] = int(v)
    data = stage(out, overrides)
    best, peaks = {}, {}
    for v in VARIANTS:
        for _ in range(runs):
            rc, res, pk, text = run(out, data, v)
            if rc or not res:
                print(text)
                return 1
            for w, d in res.items():   # (the run with the lowest median per window: the least disturbed)
                if w not in best.setdefault(v, {}) or d["median"] < best[v][w]["median"]:
                    best[v][w] = d
            peaks[v] = pk
    print("OFFLINE benchmark (mock game, engine handler path; median frame time in us, best of %d run(s))" % runs)
    print("%-6s | %10s %10s | %9s %9s | %8s | %s" % ("window", "lua tot", "wasm tot", "lua net", "wasm net", "lua/wasm", "checksums"))
    idle = {v: best[v].get("idle", {}).get("median", 0.0) for v in VARIANTS}
    for w in ORDER:
        if not all(w in best[v] for v in VARIANTS):
            continue
        l, m = best["bench-lua"][w], best["bench-wasm"][w]
        ln, wn = l["median"] - idle["bench-lua"], m["median"] - idle["bench-wasm"]
        ratio = "%.2fx" % (ln / wn) if wn > 0.05 else "n/a"
        same = "same" if l["sum"] == m["sum"] else "DIFFER lua=%s wasm=%s" % (l["sum"], m["sum"])
        print("%-6s | %10.1f %10.1f | %9.1f %9.1f | %8s | %s" % (w, l["median"], m["median"], ln, wn, ratio, same))
    print("idle baseline (us/frame): lua %.1f, wasm %.1f" % (idle["bench-lua"], idle["bench-wasm"]))
    for v in VARIANTS:
        for l in peaks[v]:
            print(l)
    return 0


if __name__ == "__main__":
    sys.exit(main())
