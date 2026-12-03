"""Compare walk-forward y profiles: stock45 (x0 96) vs po45 (x0 320), relative x; also pens (stock 124*16 vs po 90*16)."""
import json
import os
import sys

HERE = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
rows = [json.loads(l) for l in open(os.path.join(HERE, "run", "player.jsonl"))]


def prof(label, x0, span):
    d = {}
    for r in rows:
        if r["label"] == label:
            rx = int(r["ox"] - x0)
            if -8 <= rx < span and rx not in d:
                d[rx] = r["oy"]
    return d


pairs = [("stock45", 96, "po45", 320, 144)]
if len(sys.argv) > 1:
    pairs = [(sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))]
for la, xa, lb, xb, span in pairs:
    a, b = prof(la, xa, span), prof(lb, xb, span)
    diffs = 0
    line = []
    for rx in range(-8, span):
        ya, yb = a.get(rx), b.get(rx)
        if ya is not None and yb is not None and abs(ya - yb) > 1.5:
            diffs += 1
        line.append("%d:%s/%s" % (rx, "-" if ya is None else int(ya), "-" if yb is None else int(yb)))
    print(la, "vs", lb, "points differing >1.5 px:", diffs)
    for i in range(0, len(line), 12):
        print("  " + "  ".join(line[i:i + 12]))
