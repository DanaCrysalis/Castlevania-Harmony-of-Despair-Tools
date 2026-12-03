"""Per-label summary of run/player.jsonl: x range, y min/max, y at sampled x points."""
import collections
import json
import os
import sys

HERE = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
rows = [json.loads(l) for l in open(os.path.join(HERE, "run", "player.jsonl"))]
lay = json.load(open(os.path.join(HERE, "layout.json")))
print("table:", collections.Counter((t["room"], t["shape"][:12]) for t in lay["table"]))
print("keys:", list(rows[0].keys()))
by = collections.OrderedDict()
for r in rows:
    by.setdefault(r["label"], []).append(r)
for lab, rs in by.items():
    xs = [r["ox"] for r in rs]
    ys = [r["oy"] for r in rs]
    print("%-18s n=%4d t=%.2f-%.2f x %.1f..%.1f  y min %.1f max %.1f  first(%.1f,%.1f) last(%.1f,%.1f)" % (
        lab, len(rs), rs[0]["t"], rs[-1]["t"], min(xs), max(xs), min(ys), max(ys), xs[0], ys[0], xs[-1], ys[-1]))
if len(sys.argv) > 1:
    for lab in sys.argv[1:]:
        rs = by.get(lab, [])
        last = None
        for r in rs:
            k = (round(r["ox"]), round(r["oy"]))
            if k != last:
                print(lab, r["t"], k, {kk: r[kk] for kk in r if kk not in ("t", "label", "step", "ox", "oy", "box")})
                last = k
