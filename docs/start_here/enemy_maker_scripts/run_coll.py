"""Collision fix retest (slot 9, Wrexxial): projects/zz_test_collshapes.json through the EDITOR's Play (it adds
--collision-shapes / HOD_COLLSHAPES=1 for a level that needs it). python run_coll.py TAG [EXPECT_MD5]
Player feet = (obj+2260, obj+2264): player list [[0x8291D968]+20], handle h -> [[0x8291D9F0]+172] + (h<<4 & 0xFFFF0)
= {h, obj}; the local player has obj+2352 == 1. Blocks on the floor row 146 (floor top y 2352; the player stands at
2336... read, not assumed): 0x11 col 28 (solid x 448-456), 0x12 col 31 (504-512), 0x15 col 34 (544-552, lower half),
0x16 col 37 (600-608, lower half), 0x13 col 40 (640-648, upper half), 0x14 col 43 (696-704, upper half)."""
import ctypes
import ctypes.wintypes
import hashlib
import json
import os
import struct
import sys
import time
import urllib.request

import gt

TAG = sys.argv[1]
WANT = sys.argv[2] if len(sys.argv) > 2 else "bd4ff976edca1f43e968812b50bb480e"   # the fixed proxy (tools/bin/hodproxy, 2026-11-22)
OUT = os.path.join(gt.HERE, TAG)
os.makedirs(OUT, exist_ok=True)
user32 = ctypes.windll.user32
D, A, SP = 0x44, 0x41, 0x20
LOG = open(os.path.join(OUT, "log.txt"), "w", encoding="utf-8")
TRACE = open(os.path.join(OUT, "feet.jsonl"), "w")
T0 = time.perf_counter()


def say(*a):
    s = "%7.2f " % (time.perf_counter() - T0) + " ".join(str(x) for x in a)
    print(s, flush=True); LOG.write(s + "\n"); LOG.flush()


def key(vk, down):
    user32.keybd_event(vk, user32.MapVirtualKeyW(vk, 0), 0 if down else 2, 0)


def api(path, body=None):
    req = urllib.request.Request("http://127.0.0.1:8811" + path, data=json.dumps(body or {}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=600).read())


def my_game_pids():
    """harmonyrecomp.exe processes started from recomps\wrexxial\game only (never the user's other installs)."""
    k32 = ctypes.windll.kernel32
    want = os.path.normcase(os.path.abspath(gt.EXE))
    out = []
    for pid in gt.game_pids():
        h = k32.OpenProcess(0x1000, False, pid)
        if not h:
            continue
        buf = ctypes.create_unicode_buffer(1024); n = ctypes.c_uint(1024)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) and os.path.normcase(buf.value) == want:
            out.append(pid)
        k32.CloseHandle(h)
    return out


dx = os.path.join(gt.EXE_DIR, "dxgi.dll")
say("tools proxy md5", hashlib.md5(open(os.path.join(gt.TOOLS, "bin", "hodproxy", "dxgi.dll"), "rb").read()).hexdigest(), "want", WANT)
say("game dxgi md5 before Play (Play syncs the tools proxy)", hashlib.md5(open(dx, "rb").read()).hexdigest())
say("HOD_COLLSHAPES_TRACE in this env (a trace run starts the EDITOR SERVER with it set):", os.environ.get("HOD_COLLSHAPES_TRACE"))
p = json.load(open(os.path.join(gt.REPO, "projects", "zz_test_collshapes.json")))
r = gt.export(p)
stage = r["result"]["stage"]
say("export", stage, "needs_hodmods", r["result"].get("needs_hodmods"), "warnings", r["result"].get("warnings"))
say("/api/play", api("/api/play?stage=%s&difficulty=normal" % stage, {}))
pid = None
t = time.time()
while time.time() - t < 60 and not pid:
    ps = my_game_pids()
    pid = ps[0] if ps else None
    time.sleep(0.5)
st = {}
while time.time() - t < 150:
    st = api("/api/play/status", {})
    if not st.get("running"):
        break
    time.sleep(1)
say("play status", json.dumps(st)[:300], "pid", pid)
say("game dxgi md5 after Play", hashlib.md5(open(dx, "rb").read()).hexdigest(), "(want %s)" % WANT)
results = []
try:
    if not pid or st.get("code") != 0:
        raise SystemExit("the stage did not start")
    m = gt.Mem(pid)
    for k in range(1, 4096):
        if m.raw((k << 32) + 0x82000000, 2) == b"MZ":
            m.base = k << 32
            break
    hwnd = gt.pc.find_window()

    def u32(a):
        b = m.rd(a, 4)
        return struct.unpack(">I", b)[0] if b else 0

    def player():
        lst = u32(u32(0x8291D968) + 20)
        tab = u32(u32(0x8291D9F0) + 172)
        for i in range(4):
            h = u32(lst + 4 * i)
            if not h:
                continue
            e = m.rd(tab + ((h << 4) & 0xFFFF0), 8)
            if not e:
                continue
            hh, obj = struct.unpack(">II", e)
            if hh == h and obj and u32(obj + 2352) == 1:
                return obj
        return None

    obj = None
    for _ in range(100):
        obj = player()
        if obj:
            break
        time.sleep(0.1)
    say("player object", hex(obj or 0))
    if not obj:
        g1 = u32(0x8291D968); lst = u32(g1 + 20); g2 = u32(0x8291D9F0); tab = u32(g2 + 172)
        say("probe: base", hex(m.base or 0), "[0x8291D968]", hex(g1), "list", hex(lst), "[0x8291D9F0]", hex(g2), "tab", hex(tab))
        raw = m.rd(lst, 32) if lst else None
        say("probe: list words", raw.hex() if raw else None)
        for i in range(8):
            h = u32(lst + 4 * i) if lst else 0
            if h:
                e = m.rd(tab + ((h << 4) & 0xFFFF0), 8)
                say("probe: h", hex(h), "entry", e.hex() if e else None)
                if e:
                    o2 = int.from_bytes(e[4:8], "big")
                    say("   obj", hex(o2), "+2352", (m.rd(o2 + 2352, 4) or b"").hex(), "feet", (m.rd(o2 + 2260, 8) or b"").hex())
    if not obj:
        raise SystemExit("no player object")

    def feet():
        b = m.rd(obj + 2260, 8)
        x, y = struct.unpack(">ff", b)
        TRACE.write(json.dumps({"t": round(time.perf_counter() - T0, 3), "x": x, "y": y}) + "\n")
        return x, y

    # focus
    rc = ctypes.wintypes.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(rc))
    user32.SetForegroundWindow(hwnd); user32.SetCursorPos((rc.left + rc.right) // 2, (rc.top + rc.bottom) // 2)
    user32.mouse_event(2, 0, 0, 0, 0); time.sleep(0.03); user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(3.0)
    say("start feet", feet())

    def push(vk, label, limit=6.0):
        """Hold a direction until the feet stop moving for 0.4 s; return the feet."""
        user32.SetForegroundWindow(hwnd); key(vk, True)
        t1 = time.time(); last = feet(); still = time.time()
        while time.time() - t1 < limit:
            time.sleep(0.01)
            f = feet()
            if abs(f[0] - last[0]) > 0.05 or abs(f[1] - last[1]) > 0.05:
                still = time.time(); last = f
            elif time.time() - still > 0.4:
                break
        key(vk, False)
        time.sleep(0.2)
        f = feet()
        say("PUSH", label, "-> feet x %.2f y %.2f" % f)
        results.append((label, f))
        return f

    def goto(xt, tol=3.0, limit=12.0):
        """Walk to feet x ~ xt, jumping when stuck (over a block), then stand still."""
        t1 = time.time(); stuck_since = None; last = feet()
        while time.time() - t1 < limit:
            f = feet()
            if abs(f[0] - xt) <= tol and abs(f[1] - last[1]) < 0.5:
                break
            vk = D if f[0] < xt else A
            other = A if vk == D else D
            key(other, False); user32.SetForegroundWindow(hwnd); key(vk, True)
            time.sleep(0.02)
            g = feet()
            if abs(g[0] - f[0]) < 0.05:
                stuck_since = stuck_since or time.time()
                if time.time() - stuck_since > 0.25:
                    key(SP, True); time.sleep(0.25); key(SP, False); stuck_since = None
            else:
                stuck_since = None
            if abs(g[0] - xt) <= tol:
                key(vk, False)
                time.sleep(0.35)
            last = g
        key(D, False); key(A, False)
        time.sleep(0.4)
        f = feet()
        say("GOTO %.0f ->" % xt, "feet x %.2f y %.2f" % f)
        return f


    def hop_onto(xt, side, label, tries=4):
        """Stand beside the block on its free side (side +1 = right of it), jump straight up, then steer toward xt in the
        air until the feet are within 1.5 px, let go and land; read y. Up to `tries` attempts."""
        for i in range(tries):
            goto(xt + side * 14, tol=2.0)
            user32.SetForegroundWindow(hwnd); key(SP, True)
            t1 = time.time(); vk = A if side > 0 else D; held = False
            while time.time() - t1 < 1.6:
                f = feet()
                if abs(f[0] - xt) > 1.5 and time.time() - t1 > 0.12:
                    if not held:
                        key(vk, True); held = True
                elif held:
                    key(vk, False); held = False
                if time.time() - t1 > 0.35:
                    key(SP, False)
                time.sleep(0.005)
            key(vk, False); key(SP, False)
            time.sleep(0.5)
            f = feet()
            say("HOP", label, "try %d: feet x %.2f y %.2f" % (i + 1, f[0], f[1]))
            if abs(f[0] - xt) <= 5 and f[1] < 2351:
                break
        results.append((label, f))
        return f
    if len(sys.argv) > 3 and sys.argv[3] == "short":
        hop_onto(548, -1, "SHORT stand on 0x15 (expect y 2344)")
        goto(621); push(D, "SHORT right into 0x13 col 40 (expect feet ~635, body ~639)")
        hop_onto(700, +1, "SHORT land on 0x14 (expect y 2336)")
        raise SystemExit(0)
    if len(sys.argv) > 3 and sys.argv[3] == "trace":
        goto(621); push(D, "TRACE right into 0x13 col 40")
        goto(724); push(A, "TRACE left into 0x14 col 43")
        hop_onto(700, +1, "TRACE landing on 0x14", tries=1)
        raise SystemExit(0)
    push(D, "right into 0x11 col 28 (expect stop: body edge 448 -> feet ~444)")
    goto(484); push(A, "LEFT into 0x11 col 28 (expect body edge 456 -> feet ~460; bug: 464 -> 468)")
    goto(484); push(D, "right into 0x12 col 31 (expect body edge 504 -> feet ~500)")
    goto(528); push(A, "left into 0x12 col 31 (expect body edge 512 -> feet ~516)")
    goto(528); push(D, "right into 0x15 col 34 lower quarter (stop at 544 -> feet ~540, or steps up)")
    f = hop_onto(548, -1, "STAND on 0x15 (expect y 2344)")
    goto(576); push(A, "LEFT into 0x15 col 34 (expect body edge 552 -> feet ~556; bug 560 -> 564)")
    goto(576); push(D, "right into 0x16 col 37 lower quarter (stop at 600 -> feet ~596, or steps up)")
    f = hop_onto(604, +1, "STAND on 0x16 (expect y 2344)")
    goto(624); push(A, "left into 0x16 col 37 (expect body edge 608 -> feet ~612)")
    goto(624); push(D, "right into 0x13 col 40 upper quarter (expect body edge 640 -> feet ~636)")
    goto(672); push(A, "LEFT into 0x13 col 40 (expect body edge 648 -> feet ~652; bug 656 -> 660)")
    goto(672); push(D, "right into 0x14 col 43 upper quarter (expect body edge 696 -> feet ~692)")
    goto(724); push(A, "left into 0x14 col 43 (expect body edge 704 -> feet ~708)")
    # landings: walk into the block, goto jumps when stuck and lands on top
    f = hop_onto(508, -1, "LAND on 0x12 col 31 (expect y 2336)")
    f = hop_onto(644, -1, "LAND on 0x13 col 40 upper quarter (expect y 2336, no sideways push)")
    f = hop_onto(700, +1, "LAND on 0x14 col 43 upper quarter (expect y 2336)")

    def walk_across(x_from, x_to, label, limit=6.0):
        """No jumping: walk from x_from to x_to and trace the feet; stuck = x still for 0.4 s before the end."""
        goto(x_from)
        vk = D if x_to > x_from else A
        user32.SetForegroundWindow(hwnd); key(vk, True)
        t1 = time.time(); tr = []; still = time.time(); last = feet()
        while time.time() - t1 < limit:
            time.sleep(0.01)
            f = feet(); tr.append(f)
            if (vk == D and f[0] >= x_to) or (vk == A and f[0] <= x_to):
                break
            if abs(f[0] - last[0]) > 0.05:
                still = time.time(); last = f
            elif time.time() - still > 0.4:
                break
        key(vk, False); time.sleep(0.2)
        ys = [y for _, y in tr]
        say("WALK", label, "end feet x %.2f y %.2f;" % tr[-1], "y range %.1f..%.1f;" % (min(ys), max(ys)),
            "reached" if ((vk == D and tr[-1][0] >= x_to) or (vk == A and tr[-1][0] <= x_to)) else "STUCK")
        results.append(("walk " + label, tr[-1], (min(ys), max(ys)), tr[::5]))

    walk_across(820, 930, "right over the slope joints cols 52-57 (0x45 52, 0x11 53, 0x12 55, 0x41 56)")
    walk_across(930, 820, "left over the slope joints cols 57-52")
finally:
    key(D, False); key(A, False); key(SP, False)
    try:
        os.makedirs(OUT, exist_ok=True)
        g = gt.Grabber(gt.pc.find_window())
        from PIL import Image
        Image.fromarray(g.grab()[::2, ::2]).save(os.path.join(OUT, "end.png")); g.close()
    except Exception:
        pass
    if pid:
        gt.kill_pid(pid)
    log = gt.proxylog()
    open(os.path.join(OUT, "hodproxy.log"), "w", encoding="utf-8").write(log)
    say("collshapes lines:", [l for l in log.splitlines() if "collshape" in l.lower()])
    json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
