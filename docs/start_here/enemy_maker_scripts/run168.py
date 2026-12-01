"""Owed 168 (Wrexxial): DLC clone gravity. python run168.py TAG [check]
Level = the Enemy Maker's test room for Grave Ghoul (u4g7s, a DLL_FCzombi clone, modules rebuilt 2026-11-22 18:15) with
four placements: e1 as built (gravity 1.0), g05 (Gravity 0.5 + `every 3: jump 48`), g20 (Gravity 2.0 + the same), gna
(Gravity 0.5, no AI of its own). Reads each stand-in's +232 (the gravity scale) and the DLL objects' y every frame."""
import copy
import json
import os
import struct
import sys
import time

import gt
from hodlib import customenemies

TAG, VAR = sys.argv[1], sys.argv[2]   # VAR: g05 | g20 | gna (one clone per level: they share one module)
OUT = os.path.join(gt.HERE, TAG)
os.makedirs(OUT, exist_ok=True)
base = json.load(open(os.path.join(gt.HERE, "arena_u4g7s.json")))
p = copy.deepcopy(base)
p["name"] = p["title"] = p["id"] = "zz_test_slot9_168"
e1 = p["custom_enemies"][0]
JUMP = {"mode": "extend", "level": "script", "script": "state a:\n    every 3:\n        jump 48\n"}
if VAR == "gna":
    e1["gravity"] = 0.5
    e1.pop("ai", None)
else:
    e1["gravity"] = 0.5 if VAR == "g05" else 2.0
    e1["ai"] = JUMP
p["custom_enemies"] = [e1]
y = p["normal"]["enemies"][0]["y"]
places = [("@e1", 384), ("@e1", 544), ("DLL_FCzombi", 704)]   # the stock DLC zombie beside it (gravity 1.0)
for m in ("normal", "hard"):
    if isinstance(p.get(m), dict):
        p[m]["enemies"] = [{"x": (x << 1), "y": y, "name": n, "flags": 0, "params": "0000000000000000"} for n, x in places]
print("check:", customenemies.check_project(copy.deepcopy(p))[1] if True else "")
if len(sys.argv) > 3 and sys.argv[3] == "check":
    raise SystemExit(0)

IMG = int(e1["clone"]["image_base"], 16)
r = gt.export(p)
if not r.get("ok"):
    raise SystemExit("export failed: %s" % json.dumps(r)[:600])
stage = r["result"]["stage"]
pid = None
rows = []
try:
    pr, pid = gt.play(stage)
    m = gt.Mem(pid)
    for k in range(1, 4096):
        if m.raw((k << 32) + 0x82000000, 2) == b"MZ":
            m.base = k << 32
            break
    time.sleep(3)
    # DLL objects: heap words in the clone's image whose +56 points at "DLL_" text; stand-ins: words = object address at +62424
    objs = []
    for a in range(0x40000000, 0x42000000, 0x100000):
        d = m.rd(a, 0x100000)
        if not d:
            continue
        for i in range(0, len(d) - 64, 16):
            v = struct.unpack(">I", d[i:i + 4])[0]
            if IMG <= v < IMG + 0x100000:
                q = struct.unpack(">I", d[i + 56:i + 60])[0]
                if IMG <= q < IMG + 0x100000 and (m.rd(q, 4) or b"")[:4].upper() == b"DLL_":
                    objs.append(a + i)
    stands = {}
    for a in range(0x40000000, 0x42000000, 0x100000):
        d = m.rd(a, 0x100000)
        if not d:
            continue
        for o in objs:
            j = d.find(struct.pack(">I", o))
            while j >= 0:
                if j % 4 == 0:
                    s = a + j - 62424
                    v = m.rd(s, 4)
                    if v and 0x82000000 <= struct.unpack(">I", v)[0] < 0x83000000:
                        stands[o] = s
                j = d.find(struct.pack(">I", o), j + 1)
    print("DLL objects", [hex(o) for o in objs], "stand-ins", {hex(k): hex(v) for k, v in stands.items()}, flush=True)
    t0 = time.time()
    while time.time() - t0 < 30:
        row = {"t": round(time.time() - t0, 3)}
        for o in objs:
            b = m.rd(o, 0x2C0)
            s = stands.get(o)
            g = m.rd(s + 232, 4) if s else None
            if b:
                row["%08X" % o] = {"x": round(struct.unpack(">f", b[164:168])[0], 1), "y": round(struct.unpack(">f", b[168:172])[0], 2),
                                   "grav": struct.unpack(">f", g)[0] if g else None}
        rows.append(row)
        time.sleep(0.01)
finally:
    if pid:
        gt.kill_pid(pid)
with open(os.path.join(OUT, "rows.jsonl"), "w") as fh:
    for r_ in rows:
        fh.write(json.dumps(r_) + "\n")
for k in [k for k in (rows[0] if rows else {}) if k != "t"]:
    ys = [r_[k]["y"] for r_ in rows if k in r_]
    print(k, "x0 %.0f" % rows[0][k]["x"], "grav", rows[-1][k]["grav"], "y range %.1f..%.1f (rise %.1f px)" % (min(ys), max(ys), max(ys) - min(ys)))
open(os.path.join(OUT, "hodproxy.log"), "w", encoding="utf-8").write(gt.proxylog())
