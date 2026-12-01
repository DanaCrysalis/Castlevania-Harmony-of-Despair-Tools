"""Game tests 2026-11-15: level building, Play through the editor server (port 8811), fast memory reads of base clones
and frames, and closing ONLY the game this script found started (by PID)."""
import base64
import copy
import ctypes
import ctypes.wintypes as w
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.request

import numpy as np
from PIL import Image

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.dirname(HERE)
TOOLS = os.path.join(REPO, "tools")
sys.path.insert(0, TOOLS)
sys.path.insert(0, SCR)
from hodlib import gamepaths, library, procs  # noqa: E402
import play_chapter as pc  # noqa: E402
from fastgrab import Grabber  # noqa: E402

PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")
URL = "http://127.0.0.1:8811"
EXE = library.PATHS["exe"]
EXE_DIR = os.path.dirname(EXE)
LOG = os.path.join(EXE_DIR, "hodmods", "hodproxy.log")


def api(path, body=None):
    data = json.dumps(body if body is not None else {}).encode()
    req = urllib.request.Request(URL + path, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}") | {"http": e.code}


# ------------------------------------------------------------------------------------------------ level building
class Level:
    """A level from test_level_bosses: floor top at row 46 (y 736), air letters removed; cells 16 px."""

    def __init__(self, name):
        p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json")))
        self.p = p
        p["name"], p["id"], p["title"] = name, name, name
        self.W, self.H = p["width"], p["height"]
        self.hit = bytearray(base64.b64decode(p["hit"]))
        self.fg = bytearray(base64.b64decode(p["fg"]))
        self.wall_fg = bytes(self.fg[0:4])
        self.wall_hit = bytes(self.hit[0:2])
        self.empty_fg = bytes(self.fg[4 * (2 * self.W + 2):4 * (2 * self.W + 2) + 4])
        self.empty_hit = bytes(self.hit[2 * (2 * self.W + 2):2 * (2 * self.W + 2) + 2])
        for y in range(1, 46):   # clear the letters
            for x in range(1, self.W - 1):
                self.set(x, y, False)
        self.enemies, self.custom, self.players = [], [], None

    def set(self, x, y, solid=True, hitbyte=None):
        i = y * self.W + x
        self.hit[2 * i:2 * i + 2] = self.wall_hit if solid else self.empty_hit
        if hitbyte is not None:
            self.hit[2 * i] = hitbyte
        self.fg[4 * i:4 * i + 4] = self.wall_fg if (solid or hitbyte) else self.empty_fg

    def rect(self, x0, y0, x1, y1, solid=True):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, solid)

    def clone(self, cid, base, script, mode="replace", hp=None):
        c = {"id": cid, "base": base, "name": "T " + cid, "desc": "", "bestiary": False,
             "ai": {"mode": mode, "level": "script", "script": script}}
        if hp:
            c["hp"] = hp
        self.custom.append(c)

    def enemy(self, name, px, py, right=False, flags=0):
        self.enemies.append({"x": (px << 1) | (1 if right else 0), "y": py, "name": name, "flags": flags,
                             "params": "0000000000000000"})

    def build(self, players_x=200, players_y=735):
        p = self.p
        p["hit"] = base64.b64encode(bytes(self.hit)).decode()
        p["fg"] = base64.b64encode(bytes(self.fg)).decode()
        p["custom_enemies"] = self.custom
        pl = [[((players_x + 24 * i) << 1) | 1, players_y] for i in range(6)]
        for m in ("normal", "hard"):
            p[m]["enemies"] = copy.deepcopy(self.enemies)
            p[m]["spawners"] = []
            p[m]["gimmicks"] = []
            p[m]["players"] = pl
        p["spawner_x"] = "px"
        path = os.path.join(REPO, "projects", p["name"] + ".json")
        json.dump(p, open(path, "w"))
        return p


# ------------------------------------------------------------------------------------------------ the game
k32 = ctypes.WinDLL("kernel32", use_last_error=True)


def game_pids():
    return [pid for pid, exe in procs.processes() if exe == "harmonyrecomp.exe"]


def kill_pid(pid):
    h = k32.OpenProcess(0x0001 | 0x00100000, False, pid)
    if h:
        k32.TerminateProcess(h, 1)
        k32.WaitForSingleObject(h, 8000)
        k32.CloseHandle(h)
    print("killed my game PID", pid, "; harmonyrecomp PIDs now:", game_pids(), flush=True)


def export(project):
    test = dict(project, name="__playtest__", id="__playtest__", former_names=[])
    t0 = time.time()
    r = api("/api/export", test)
    print("export %.1f s:" % (time.time() - t0), json.dumps(r)[:600], flush=True)
    return r


def play(stage, timeout=300):
    if game_pids():
        raise SystemExit("a harmonyrecomp is already running (not mine): not launching")
    try:
        gamepaths.keep_listed(EXE, library.CONTENT)
    except OSError as e:
        print("keep_listed:", e)
    cmd = [PY, os.path.join(TOOLS, "play_chapter.py"), "--stage", stage, "--difficulty", "normal",
           "--exe", gamepaths.game_exe(EXE) or EXE, "--launch", json.dumps(gamepaths.launch_command(library.PATHS))]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True, timeout=timeout)
    pids = game_pids()
    print("play rc %d %.1f s, game PIDs %s" % (r.returncode, time.time() - t0, pids), flush=True)
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-800:])
    return r, (pids[0] if pids else None)


def proxylog():
    return open(LOG, encoding="utf-8", errors="replace").read() if os.path.exists(LOG) else ""


class Mem:
    def __init__(self, pid):
        self.h = k32.OpenProcess(0x0410, False, pid)
        self.base = None

    def raw(self, host, n):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(host), buf, n, ctypes.byref(got)):
            return None
        return buf.raw[:got.value]

    def find_base(self, obj, vt):
        for k in range(1, 4096):
            b = k << 32
            d = self.raw(b + obj, 4)
            if d and struct.unpack(">I", d)[0] == vt:
                self.base = b
                return b
        return None

    def rd(self, g, n):
        return self.raw(self.base + g, n)

    def u32(self, g):
        d = self.rd(g, 4)
        return struct.unpack(">I", d)[0] if d and len(d) == 4 else None

    def f32(self, g):
        d = self.rd(g, 4)
        return struct.unpack(">f", d)[0] if d and len(d) == 4 else None

    def u8(self, g):
        d = self.rd(g, 1)
        return d[0] if d else None


def objects(log):
    """[(class, obj, vtcopy)] from 'bcx: <cls> object X made with the copied vtable Y'."""
    out = [(m.group(1), int(m.group(2), 16), int(m.group(3), 16))
           for m in re.finditer(r"bcx: (\S+) object ([0-9A-F]{8}) made with the copied vtable ([0-9A-F]{8})", log)]
    seen = {o for _, o, _ in out}
    for m in re.finditer(r"^ai ([0-9A-F]{8}): (\S+)", log, re.M):
        o = int(m.group(1), 16)
        if o not in seen:
            seen.add(o)
            out.append(("ai-" + m.group(2), o, 0))
    for name, o in EXTRA:
        if o not in seen:
            seen.add(o)
            out.append((name, o, 0))
    return out


EXTRA = []   # (name, guest address) of other objects to read (originals found by a scan)


ORIG_VT = {}
RAW = False
EXTRA_OFFS = []


def scan_vt(m, vt, lo, hi):
    pat = struct.pack(">I", vt)
    out = []
    for a in range(lo, hi, 0x100000):
        d = m.rd(a, 0x100000)
        if not d:
            continue
        i = d.find(pat)
        while i >= 0:
            if i % 16 == 0:
                o = a + i
                s = state(m, o)
                if s and -100 < s["x"] < 10000 and -100 < s["y"] < 3000 and s["hp"] > 0:
                    out.append(o)
            i = d.find(pat, i + 1)
    return out


def state(m, o):
    """One object's fields (ENEMY_AI.md 4.1)."""
    b = m.rd(o, 0x220)
    if not b or len(b) < 0x220:
        return None
    f = lambda off: struct.unpack(">f", b[off:off + 4])[0]
    u = lambda off: struct.unpack(">I", b[off:off + 4])[0]
    s = {"x": f(88), "y": f(92), "face": f(120), "vx": f(128), "vy": f(132), "hp": f(152), "k": f(232),
         "wallhit": b[277], "act": b[278], "grav": b[285], "coll": b[293], "air": b[294], "ft": b[300],
         "nwall": u(428), "nfeet": u(432), "dying": b[466], "obj0": u(0), "f124": f(124)}
    if RAW:
        for off in (0xF3F0, 0xF3C0, 0xF3C8, 0xF458, 0xF3A4):
            d = m.rd(o + off, 4)
            s["x%X" % off] = (struct.unpack(">f", d)[0], d.hex()) if d and len(d) == 4 else None
    for key, lst in (("s260", 264), ("s244", 248)):
        beg, end = u(lst), u(lst + 4)
        s[key + "n"] = (end - beg) // 4 if beg and end >= beg and end - beg < 1024 else -1
        if beg and end > beg:
            sp = m.u32(beg)
            if sp:
                s[key + "flip"] = m.u32(sp + 0x30)
                a = m.rd(sp + 8, 2)
                s[key + "anim"] = struct.unpack(">H", a)[0] if a else None
                s[key + "vis"] = m.u8(sp + 0xC)
                s[key + "loop"] = m.u8(sp + 0x48)
                s[key + "play"] = m.u8(sp + 0x49)
                s[key + "cyc"] = m.u8(sp + 0x4A)
                if RAW:
                    r = m.rd(sp, 0x80)
                    s[key + "raw"] = r.hex() if r else None
                    s[key + "ptr"] = sp
    if RAW:
        for key, lst in (("L260", 264), ("L244", 248)):
            beg, end = u(lst), u(lst + 4)
            out = []
            if beg and end > beg and end - beg <= 64 * 4:
                ptrs = m.rd(beg, end - beg) or b""
                for i in range(0, len(ptrs) - 3, 4):
                    sp = struct.unpack(">I", ptrs[i:i + 4])[0]
                    d = m.rd(sp, 0x34) if sp else None
                    if d and len(d) >= 0x34:
                        out.append((struct.unpack(">I", d[0x30:0x34])[0], round(struct.unpack(">f", d[0x10:0x14])[0], 2),
                                    struct.unpack(">H", d[8:10])[0], d[0xC]))
            s[key] = out
        for off in EXTRA_OFFS:
            d = m.rd(o + off, 4)
            s["x%X" % off] = (struct.unpack(">f", d)[0], d.hex()) if d and len(d) == 4 else None
    nw = u(428)
    if 0 < nw <= 11:
        s["walls"] = [(round(f(320 + 8 * i), 1), round(f(324 + 8 * i), 1)) for i in range(nw)]
    nf = u(432)
    if 0 < nf <= 3:
        s["feet"] = [(round(f(400 + 8 * i), 1), round(f(404 + 8 * i), 1)) for i in range(nf)]
    return s


def run(tag, project, secs=14.0, walk=None, frames_every=2, extra_wait=0.0, crop=None, follow=None):
    """Export + Play + memory reads per ~frame + frames; returns (rows, log). Always closes the game it started."""
    out = os.path.join(HERE, tag)
    os.makedirs(out, exist_ok=True)
    r = export(project)
    if not r.get("ok"):
        raise SystemExit("export failed")
    stage = r["result"]["stage"]
    pid = None
    rows, frames, crops = [], [], []
    try:
        pr, pid = play(stage)
        if not pid:
            raise SystemExit("no game")
        time.sleep(extra_wait)
        log = proxylog()
        objs = objects(log)
        m = Mem(pid)
        t0 = time.perf_counter()
        hwnd = pc.find_window()
        g = Grabber(hwnd)
        held = set()
        k = 0
        while time.perf_counter() - t0 < secs:
            t = time.perf_counter() - t0
            for (a, b_, vk) in (walk or []):
                if a <= t < b_ and vk not in held:
                    pc.focus(hwnd); pc.send_vk(vk, False); held.add(vk)
                if t >= b_ and vk in held:
                    pc.send_vk(vk, True); held.discard(vk)
            if k % 20 == 0:
                log = proxylog()
                objs = objects(log)
            if objs and m.base is None:
                m.find_base(objs[0][1], objs[0][2])
                if m.base is not None and ORIG_VT:
                    lo = min(o for _, o, _ in objs) & ~0xFFFFF
                    for name, vt in ORIG_VT.items():
                        for a in scan_vt(m, vt, lo - 0x400000, lo + 0x1000000):
                            EXTRA.append(("orig-" + name, a))
                if m.base is not None:
                    for cls, o0, vt in list(objs):
                        if vt:
                            for a in scan_vt(m, vt, (o0 & ~0xFFFFF) - 0x400000, (o0 & ~0xFFFFF) + 0x1000000):
                                if a != o0:
                                    EXTRA.append(("clone-" + cls, a))
                    print("extra objects found:", [(n, hex(a)) for n, a in EXTRA], flush=True)
                    objs = objects(log)
            if m.base is not None:
                row = {"t": round(t, 3)}
                for i, (c, o, vt) in enumerate(objs):
                    row["%d_%s_%08X" % (i, c, o)] = state(m, o)
                rows.append(row)
            if k % frames_every == 0:
                a_ = g.grab()
                frames.append((t, a_[::2, ::2].copy()))
                if follow and rows:
                    sc, ox, oy = 1.324 * a_.shape[1] / 2560.0, 8 * a_.shape[1] / 2560.0, 426 * a_.shape[1] / 2560.0
                    fl = follow if follow != "all" else [(kk.split("_")[-1], kk, 70, 90, 50) for kk in rows[-1] if kk != "t"]
                    for (fn, sub, hw, up, down) in fl:
                        st = next((v for kk, v in rows[-1].items() if kk != "t" and sub in kk and v), None)
                        if st:
                            cx, cy = ox + st["x"] * sc, oy + st["y"] * sc
                            x0, x1 = int(cx - hw * sc), int(cx + hw * sc)
                            y0, y1 = int(cy - up * sc), int(cy + down * sc)
                            c = a_[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
                            if c.size:
                                crops.append((t, fn, c.copy()))
                if crop:
                    sc, ox, oy = 1.324 * a_.shape[1] / 2560.0, 8 * a_.shape[1] / 2560.0, 426 * a_.shape[1] / 2560.0
                    cl = crop if isinstance(crop[0], (list, tuple)) else [("c",) + tuple(crop)]
                    for (cn, c0, c1, c2, c3) in cl:
                        x0, y0, x1, y1 = [int(v) for v in (ox + c0 * sc, oy + c1 * sc, ox + c2 * sc, oy + c3 * sc)]
                        crops.append((t, cn, a_[max(0, y0):y1, max(0, x0):x1].copy()))
            k += 1
            time.sleep(0.004)
        for vk in held:
            pc.send_vk(vk, True)
        g.close()
        log = proxylog()
    finally:
        if pid:
            kill_pid(pid)
    open(os.path.join(out, "hodproxy.log"), "w", encoding="utf-8").write(log)
    with open(os.path.join(out, "mem.jsonl"), "w") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
    for i, (t, f) in enumerate(frames):
        if i % 2 == 0:
            Image.fromarray(f).save(os.path.join(out, "%04d_%05.2f.png" % (i, t)))
    if crops:
        os.makedirs(os.path.join(out, "crop"), exist_ok=True)
        for i, (t, cn, f) in enumerate(crops):
            os.makedirs(os.path.join(out, "crop", cn), exist_ok=True)
            if f.size:
                Image.fromarray(f).save(os.path.join(out, "crop", cn, "%05.2f.png" % t))
    if frames:
        per = 12
        for s in range(0, len(frames), per * 2):
            chunk = frames[s:s + per * 2:2]
            h_, w_ = chunk[0][1].shape[:2]
            sheet = Image.new("RGB", (w_ // 2 * 4, h_ // 2 * ((len(chunk) + 3) // 4)))
            for j, (t, im) in enumerate(chunk):
                sheet.paste(Image.fromarray(im[::2, ::2]), ((j % 4) * (w_ // 2), (j // 4) * (h_ // 2)))
            sheet.save(os.path.join(out, "sheet_%02d.jpg" % (s // (per * 2))), quality=70)
    print("%s: %d mem rows (%.1f/s), %d frames -> %s" % (tag, len(rows), len(rows) / max(secs, 1), len(frames), out), flush=True)
    return rows, log


def ai_lines(log):
    return [l for l in log.splitlines() if l.startswith("ai ") or l.startswith("bcx") or "baseclones" in l]
