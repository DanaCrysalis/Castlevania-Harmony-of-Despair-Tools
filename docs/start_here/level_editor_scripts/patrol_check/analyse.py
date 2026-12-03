"""Summaries of a patrol paths run (patrol_run.py's rows.jsonl): per enemy (handle, class by vtable) and per step
label: its x and y range, its velocity range, the states it was in, its facing changes, and how far it moved.
  py -3.12 analyse.py [run folder, default %TEMP%\\patrol_check\\run] [label ...: per-sample rows of those labels]"""
import json
import os
import sys

VT = {"0x821e54f8": "ya_skl", "0x821e3b00": "axe_am", "0x821e4800": "minoHD", "0x821e2f20": "eye",
      "0x821e4500": "imp", "0x821e38a0": "majo", "0x821e5090": "succ", "0x821e4f28": "sf_bor", "0x821e30e0": "harpy",
      "0x821e2ff8": "fu_he", "0x821e1960": "DLC"}
run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ["TEMP"], "patrol_check", "run")
labels = sys.argv[2:]
rows = [json.loads(ln) for ln in open(os.path.join(run, "rows.jsonl"))]
order, stats = [], {}
for r in rows:
    if "en" not in r:
        continue
    for e in r["en"]:
        key = (e["h"], r["label"])
        if key not in stats:
            stats[key] = {"cls": VT.get(e["vt"], e["vt"]), "x": [], "y": [], "vx": [], "st": set(), "face": [], "anim": set(),
                          "d466": set(), "t": [r["t"], r["t"]]}
            order.append(key)
        s = stats[key]
        s["x"].append(e["x"]), s["y"].append(e["y"]), s["vx"].append(e["vx"]), s["st"].add(e["st"])
        s["anim"].add(e["anim"]), s["d466"].add(e["d466"])
        s["t"][1] = r["t"]
        if not s["face"] or s["face"][-1] != e["face"]:
            s["face"].append(e["face"])
        if labels and r["label"] in labels:
            print(r["t"], r["label"], "player", r.get("ox"), r.get("oy"), e["h"], VT.get(e["vt"], e["vt"]), e)
by_h = {}
for k in order:
    by_h.setdefault(k[0], []).append(k)
for h, keys in by_h.items():
    print("== %s %s" % (h, stats[keys[0]]["cls"]))
    for k in keys:
        s = stats[k]
        xs = [v for v in s["x"] if v is not None]
        ys = [v for v in s["y"] if v is not None]
        vs = [v for v in s["vx"] if v is not None]
        path = sum(abs(a - b) for a, b in zip(xs, xs[1:]))
        print("  %-9s t %6.1f-%6.1f  x %7.1f..%7.1f (start %7.1f end %7.1f, moved %6.0f)  y %6.1f..%6.1f  vx %6.1f..%6.1f"
              "  states %s  anims %s  face %s  dying %s" % (
                  k[1], s["t"][0], s["t"][1], min(xs or [0]), max(xs or [0]), xs[0] if xs else 0, xs[-1] if xs else 0,
                  path, min(ys or [0]), max(ys or [0]), min(vs or [0]), max(vs or [0]), sorted(s["st"], key=str),
                  sorted(s["anim"], key=str), s["face"][:8], sorted(s["d466"], key=str)))
