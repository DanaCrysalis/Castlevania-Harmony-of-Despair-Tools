"""B5 in game: per-window handler CPU from the proxy's HOD_BH_TIMING lines (bh_tiertime.h).

The game holds 60 fps at every bench load the budgets allow, so frame times can't tell the tiers apart. With
`stage_bench.py --go --timing N`, the proxy logs every N stage frames one line per mod and tier:
  "<mod>: timing: tier=<lua|wasm3|aot> frames=<a>-<b> calls=<n> cpu_us=<t> per_call_us=<c> per_frame_us=<f> ..."
This reads a run's hodproxy.log in order. A timing line belongs to a bench window when it comes after the window's
BEGIN line and before its END line, minus the first such line (it covers frames from before BEGIN). The idle gaps are
the lines between an END and the next BEGIN, minus the first one, likewise.

  python -I timing_report.py <hodproxy.log>                 one table: median per-frame and per-call CPU per window
  python -I timing_report.py <wasm3 log> <aot log> [...]    the tables, then each later log's speed-up over the first
                                                            (first / later, per window; math and array decide the
                                                            user's ship rule: >= 2.0x)
Exit code 1 when a log has no timing lines (the variable wasn't set, or not the timing proxy)."""
import re
import statistics
import sys

WINDOWS = ("math", "array", "calls", "div", "all")
RE_TIMING = re.compile(r"^(\S+): timing: tier=(\w+) frames=(\d+)-(\d+) calls=(\d+) cpu_us=([\d.]+) "
                       r"per_call_us=([\d.]+) per_frame_us=([\d.]+) .*cycles=(\d+)")
RE_MARK = re.compile(r"^(bench-\S+): .*\1: (BEGIN|END) (\w+) frame=\d+")


def parse(path):
    """-> (tier, {window or 'idle': [(per_frame_us, per_call_us, calls_per_frame), ...]}, the mod)"""
    rows = {w: [] for w in WINDOWS + ("idle",)}
    tier, mod = None, None
    cur, first = None, True   # the open window (None: a gap, before the first BEGIN too), its first timing line pending
    seen_mark = False
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\r\n")
        m = RE_MARK.match(line)
        if m:
            seen_mark = True
            cur = m.group(3) if m.group(2) == "BEGIN" else None
            first = True
            continue
        m = RE_TIMING.match(line)
        if not m or not m.group(1).startswith("bench-"):
            continue
        mod, tier = m.group(1), m.group(2)
        if first:   # (its frames began before the mark)
            first = False
            continue
        if not seen_mark:
            continue
        frames = int(m.group(4)) - int(m.group(3)) + 1
        key = cur if cur in rows else "idle"
        rows[key].append((float(m.group(8)), float(m.group(7)), int(m.group(5)) / max(frames, 1),
                          int(m.group(9)) / max(frames, 1)))
    return tier, rows, mod


def med(xs):
    return statistics.median(xs) if xs else None


def table(path):
    tier, rows, mod = parse(path)
    if not tier:
        print("%s: no bench timing lines (HOD_BH_TIMING not set, or not the timing proxy)" % path)
        return None
    print("%s: %s, tier %s" % (path, mod, tier))
    print("  %-6s %6s %14s %14s %12s" % ("window", "lines", "us per frame", "us per call", "calls/frame"))
    out = {}
    for w in WINDOWS + ("idle",):
        r = rows[w]
        pf, pc, cf = med([x[0] for x in r]), med([x[1] for x in r]), med([x[2] for x in r])
        out[w] = (med([x[3] for x in r]), cf)
        if r:
            print("  %-6s %6d %14.2f %14.2f %12.2f" % (w, len(r), pf, pc, cf))
        else:
            print("  %-6s %6d %14s %14s %12s   WARNING: no whole timing line (use a smaller --timing N)" % (w, 0, "-", "-", "-"))
    return tier, out


def main():
    paths = sys.argv[1:]
    if not paths or any(p.startswith("-") for p in paths):
        sys.exit(__doc__)
    res = [table(p) for p in paths]
    if any(r is None for r in res):
        sys.exit(1)
    for p, r in zip(paths[1:], res[1:]):
        base_tier, base = res[0]
        print("speed-up of %s (%s) over %s (%s), cycles per frame net of the idle median:" % (p, r[0], paths[0], base_tier))
        for w in WINDOWS:
            (a, ca), (b, cb) = base[w], r[1][w]
            ia, ib = base["idle"][0] or 0.0, r[1]["idle"][0] or 0.0
            if ca is not None and cb is not None and abs(ca - cb) > 0.01 * max(ca, cb):
                print("  %-6s WARNING: calls per frame differ (%.2f vs %.2f): a declined or stopped handler" % (w, ca, cb))
            if a is None or b is None or b - ib <= 0:
                print("  %-6s -" % w)
                continue
            x = (a - ia) / (b - ib)
            ruled = w in ("math", "array") and base_tier == "wasm3" and r[0] == "aot"
            rule = ("  (ship rule >= 2.0x: %s)" % ("met" if x >= 2.0 else "NOT met")) if ruled else ""
            print("  %-6s %.2fx%s" % (w, x, rule))


if __name__ == "__main__":
    main()
