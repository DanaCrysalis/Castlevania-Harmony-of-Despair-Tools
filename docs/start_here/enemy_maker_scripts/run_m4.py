"""M3 Snort: python run_m3.py TAG SECS dojutsu|wrexxial LEVEL PLAN
PLAN: pen | chase | idle.  Reads Snort objects (vtable 0x87C012B0) every frame, the kill count (save+14080 idx 236),
and diffs guest 0x82900000-0x82A00000 + 0x40000000-0x42000000 u32s at start and end for a +200 score."""
import ctypes
import ctypes.wintypes
import json
import os
import shutil
import struct
import sys
import time

import gt
from PIL import Image

TAG, SECS, GAME, LEVEL, PLAN = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
VT = int(sys.argv[6], 16) if len(sys.argv) > 6 else 0
IMG = int(sys.argv[7], 16) if len(sys.argv) > 7 else 0x87400000   # find the vtable: an object whose +56 names DLL_<...>


def find_vt(m):
    """heap words in [IMG, IMG+0x10000) at 16-aligned addresses whose +56 word points to "DLL_" text in the image."""
    seen = {}
    for a in range(0x40000000, 0x42000000, 0x100000):
        d = m.rd(a, 0x100000)
        if not d:
            continue
        for i in range(0, len(d) - 64, 16):
            v = struct.unpack(">I", d[i:i + 4])[0]
            if IMG <= v < IMG + 0x10000:
                p = struct.unpack(">I", d[i + 56:i + 60])[0]
                if IMG <= p < IMG + 0x30000:
                    t = m.rd(p, 12) or b""
                    if t[:4].upper() == b"DLL_":
                        seen.setdefault(v, []).append(a + i)
                        print("vtable candidate %08X name %r at %08X" % (v, t, a + i), flush=True)
    return max(seen, key=lambda k: len(seen[k])) if seen else 0
ATK = 0x4C if GAME == "dojutsu" else 0x52
D, A, SP = 0x44, 0x41, 0x20
user32 = ctypes.windll.user32
OUT = os.path.join(gt.HERE, TAG)
os.makedirs(OUT, exist_ok=True)
KILL = 0x829345A0 + 14080 + 236 * 4


def click_focus(hwnd):
    r = ctypes.wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    cx, cy = (r.left + r.right) // 2, (r.top + r.bottom) // 2
    user32.SetForegroundWindow(hwnd)
    user32.SetCursorPos(cx, cy)
    user32.mouse_event(0x0002, 0, 0, 0, 0); time.sleep(0.03); user32.mouse_event(0x0004, 0, 0, 0, 0)


def key(vk, down):
    user32.keybd_event(vk, user32.MapVirtualKeyW(vk, 0), 0 if down else 2, 0)


# times are seconds after the AI clock starts (the stage is running)
rel = []
if PLAN == "pen":
    rel += [(0.3, D, 1.2)] + [(2.0 + i * 0.45, ATK, 0.1) for i in range(30)]
elif PLAN == "chase":
    # start x 560; A home 900
    rel += [(0.3, D, 0.8), (3.3, D, 0.5), (7.5, A, 2.6), (24.0, D, 12.0)]
elif PLAN == "approach":
    # player starts at x 700; A at 900: step right in short taps until the bite, stand, then walk into it
    rel += [(0.5 + 0.5 * i, D, 0.18) for i in range(10)] + [(9.0, D, 1.5), (13.0, A, 0.8)]
elif PLAN == "away":
    rel += [(0.8, A, 4.4), (1.0, SP, 0.3), (1.45, SP, 0.3)]
elif PLAN == "ledge":
    rel += [(0.8, D, 2.3), (1.5, SP, 0.35), (2.2, SP, 0.35), (2.9, SP, 0.35)]
elif PLAN.startswith("keys:"):
    # keys:t,VK,dur;t,VK,dur ... (VK hex)
    for part in PLAN[5:].split(";"):
        a_, b_, c_ = part.split(",")
        rel.append((float(a_), int(b_, 16), float(c_)))
plan = [(2.5, None, "focus")]

SCAN = [(0x82900000, 0x100000)] + [(a, 0x100000) for a in range(0x40000000, 0x42000000, 0x100000)] + [(a, 0x100000) for a in range(0x70000000, 0x70400000, 0x100000)]


def snap(m):
    out = {}
    for a, n in SCAN:
        d = m.rd(a, n)
        if d:
            out[a] = d
    return out


LV = json.load(open(os.path.join(gt.REPO, "projects", LEVEL)))
r = gt.export(LV)
stage = r["result"]["stage"]
pid = None
rows, frames, killc = [], [], []
s0 = s1 = None
try:
    pr, pid = gt.play(stage)
    m = gt.Mem(pid)
    for k in range(1, 4096):
        if m.raw((k << 32) + 0x82000000, 2) == b"MZ":
            m.base = k << 32
            break
    print("guest base", hex(m.base or 0), flush=True)
    hwnd = gt.pc.find_window()
    g = gt.Grabber(hwnd)
    objs = []
    t0 = time.perf_counter()
    held = {}
    k = 0
    while time.perf_counter() - t0 < SECS:
        t = time.perf_counter() - t0
        for (ts, vk, dur) in plan:
            if vk is None:
                if t >= ts and "f" not in held:
                    click_focus(hwnd); held["f"] = 1
            elif ts <= t < ts + dur and (ts, vk) not in held:
                user32.SetForegroundWindow(hwnd); key(vk, True); held[(ts, vk)] = (t, dur)
        for kk, v in list(held.items()):
            if isinstance(kk, tuple) and v is not None and t >= kk[0] + v[1]:
                key(kk[1], False); held[kk] = None
        if not objs and t > 3 and m.base:
            if not VT:
                VT = find_vt(m)
                print("VT found: %08X" % VT, flush=True)
                if not VT:
                    VT = 0xFFFFFFFF
            pat = struct.pack(">I", VT)
            for a in range(0x40000000, 0x42000000, 0x100000):
                d = m.rd(a, 0x100000)
                if not d:
                    continue
                i = d.find(pat)
                while i >= 0:
                    if i % 16 == 0:
                        objs.append(a + i)
                    i = d.find(pat, i + 1)
            print("objects", [hex(o) for o in objs], flush=True)
            s0 = snap(m)
            kc = m.rd(KILL, 4)
            killc.append((round(t, 2), struct.unpack(">I", kc)[0] if kc else None))
        if objs and len(plan) == 1:
            v0 = m.rd(objs[0] + 17632, 8)
            if v0 and struct.unpack(">d", v0)[0] > 0.02:
                plan += [(t + a, b, c) for (a, b, c) in rel]
                print("AI clock started at %.2f s" % t, flush=True)
        if objs:
            row = {"t": round(t, 3)}
            for o in objs:
                b = m.rd(o, 0x2C0) or b""
                c = m.rd(o + 17600, 200) or b""
                if len(b) >= 0x2C0 and len(c) >= 200:
                    f = lambda off: struct.unpack(">f", b[off:off + 4])[0]
                    dd = lambda off: struct.unpack(">d", c[off - 17600:off - 17600 + 8])[0]
                    u = lambda off: struct.unpack(">I", c[off - 17600:off - 17600 + 4])[0]
                    s = lambda off: struct.unpack(">i", c[off - 17600:off - 17600 + 4])[0]
                    row["%08X" % o] = {"x": f(164), "y": f(168), "vx": f(172), "vy": f(176), "hp": f(488),
                                        "box": struct.unpack(">4i", b[668:684]), "pend": b[688], "grav": b[553],
                                        "side": s(17600), "time": dd(17632), "homex": dd(17656), "state": u(17740),
                                        "pc": u(17744), "move": s(17748), "say": u(17780)}
            if k % 30 == 0:
                kc = m.rd(KILL, 4)
                killc.append((round(t, 2), struct.unpack(">I", kc)[0] if kc else None))
            rows.append(row)
        if k % 2 == 0:
            a_ = g.grab(); frames.append((t, a_[::2, ::2].copy()))
        k += 1
        time.sleep(0.004)
    if m.base:
        s1 = snap(m)
    g.close()
finally:
    for kk, v in list(locals().get("held", {}).items()):
        if isinstance(kk, tuple) and v is not None:
            key(kk[1], False)
    if pid:
        gt.kill_pid(pid)
hits = []
if s0 and s1:
    for a in s0:
        if a in s1:
            x, y = s0[a], s1[a]
            for i in range(0, min(len(x), len(y)) - 3, 4):
                p_, q_ = struct.unpack(">i", x[i:i + 4])[0], struct.unpack(">i", y[i:i + 4])[0]
                if q_ - p_ == 200 and 0 <= p_ < 10_000_000:
                    hits.append((hex(a + i), p_, q_))
kd = []
if s0 and s1 and 0x82900000 in s0 and 0x82900000 in s1:
    base = 0x82900000
    for i in range(256):
        off = 0x829345A0 + 14080 + 4 * i - base
        p_, q_ = struct.unpack(">I", s0[base][off:off + 4])[0], struct.unpack(">I", s1[base][off:off + 4])[0]
        if p_ != q_:
            kd.append((i, p_, q_))
print("snap keys", len(s0 or {}), len(s1 or {}), hex(min(s0)) if s0 else None)
print("kill-count array changes (index, before, after):", kd)
json.dump({"killdiff": kd, "killcount": killc, "score_candidates": hits[:200]}, open(os.path.join(OUT, "extra.json"), "w"), indent=0)
print("kill count", killc[:2], killc[-2:], "score candidates", hits[:20])
open(os.path.join(OUT, "hodproxy.log"), "w", encoding="utf-8").write(gt.proxylog())
with open(os.path.join(OUT, "mem.jsonl"), "w") as fh:
    for row in rows:
        fh.write(json.dumps(row) + "\n")
for i, (t, f) in enumerate(frames):
    if i % 2 == 0:
        Image.fromarray(f).save(os.path.join(OUT, "%04d_%05.2f.png" % (i, t)))
logs = os.path.join(gt.EXE_DIR, "logs")
last = sorted(os.listdir(logs), key=lambda f: os.path.getmtime(os.path.join(logs, f)))[-1]
shutil.copy(os.path.join(logs, last), os.path.join(OUT, "runtime.log"))
shutil.copy(os.path.join(gt.EXE_DIR, "hodmods", "modules.txt"), os.path.join(OUT, "modules.txt"))
print("rows", len(rows), "frames", len(frames))
