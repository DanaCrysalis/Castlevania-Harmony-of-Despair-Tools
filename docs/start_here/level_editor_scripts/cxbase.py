"""Collision game tests (map editor session, 2026-11-15): build a level of test cells, Play it through my own editor
server (port 8812), drive the player with a step script (walk right with D, jump with Space) while reading the player's
position from guest memory every frame, grab frames, and close ONLY the game PID this script found started."""
import base64
import copy
import ctypes
import json
import os
import queue
import struct
import subprocess
import sys
import threading
import time
import urllib.request

import numpy as np
from PIL import Image

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(REPO, "tools")
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from hodlib import gamepaths, library, procs  # noqa: E402
import play_chapter as pc  # noqa: E402
from fastgrab import Grabber  # noqa: E402

PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")
URL = "http://127.0.0.1:8812"
EXE = library.PATHS["exe"]
VK_D, VK_SPACE = 0x44, 0x20
PLAYER_MGR = 0x8291D968   # lis r11,-32110; lwz r11,-9880(r11) in sub_8245CCE8 (first local player); slots at [mgr+20]


def api(path, body=None):
    data = json.dumps(body if body is not None else {}).encode()
    req = urllib.request.Request(URL + path, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}") | {"http": e.code}


class Level:
    """test_level_bosses: floor top at row 46 (y 736), letters removed; cells 16 px. hit = 2 bytes a cell
    (collision, room)."""

    def __init__(self, name):
        p = json.load(open(os.path.join(REPO, "projects", "test_level_bosses.json")))
        self.p = p
        p["name"], p["id"], p["title"] = name, name, name
        self.W, self.H = p["width"], p["height"]
        self.hit = bytearray(base64.b64decode(p["hit"]))
        self.fg = bytearray(base64.b64decode(p["fg"]))
        self.wall_fg = bytes(self.fg[0:4])
        self.empty_fg = bytes(self.fg[4 * (2 * self.W + 2):4 * (2 * self.W + 2) + 4])
        for y in range(1, 46):
            for x in range(1, self.W - 1):
                self.set(x, y, 0)

    def set(self, x, y, code):
        i = y * self.W + x
        self.hit[2 * i] = code
        if not self.hit[2 * i + 1]:
            self.hit[2 * i + 1] = 1
        self.fg[4 * i:4 * i + 4] = self.wall_fg if code else self.empty_fg

    def row(self, x0, y, codes):
        for k, c in enumerate(codes):
            self.set(x0 + k, y, c)

    def build(self, players_x):
        p = self.p
        p["hit"] = base64.b64encode(bytes(self.hit)).decode()
        p["fg"] = base64.b64encode(bytes(self.fg)).decode()
        p["custom_enemies"] = []
        pl = [[((players_x + 24 * i) << 1) | 1, 735] for i in range(6)]
        for m in ("normal", "hard"):
            p[m]["enemies"], p[m]["spawners"], p[m]["gimmicks"], p[m]["players"] = [], [], [], pl
        json.dump(p, open(os.path.join(HERE, p["name"] + ".json"), "w"))
        return p


k32 = ctypes.WinDLL("kernel32", use_last_error=True)


def game_pids():
    return [pid for pid, exe in procs.processes() if exe == "harmonyrecomp.exe"]


def kill_pid(pid):
    h = k32.OpenProcess(0x0001 | 0x00100000, False, pid)
    if h:
        k32.TerminateProcess(h, 1)
        k32.WaitForSingleObject(h, 8000)
        k32.CloseHandle(h)
    print("closed my game PID", pid, "; harmonyrecomp PIDs now:", game_pids(), flush=True)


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

    def u32(self, g):
        d = self.raw(self.base + g, 4)
        return struct.unpack(">I", d)[0] if d and len(d) == 4 else None

    def player(self):
        """The first local player object (control type +2352 == 1), or None."""
        if self.base is None:
            for k in (1,) + tuple(range(2, 64)):
                d = self.raw((k << 32) + PLAYER_MGR, 4)
                if d and len(d) == 4:
                    self.base = k << 32
                    break
            if self.base is None:
                return None
        mgr = self.u32(PLAYER_MGR)
        if not mgr or not (0x30000000 <= mgr < 0xC0000000):
            return None
        arr = self.u32(mgr + 20)
        if not arr:
            return None
        g = self.u32(0x8291D9F0)   # (sub_8245CD58: a slot holds a handle; [[0x8291D9F0]+172] + (h<<4 & 0xFFFF0) = {h, obj})
        table = self.u32(g + 172) if g else None
        if not table:
            return None
        for i in range(6):
            h = self.u32(arr + 4 * i)
            if not h:
                continue
            e = table + ((h << 4) & 0x000FFFF0)
            if self.u32(e) != h:
                continue
            o = self.u32(e + 4)
            if o and 0x30000000 <= o < 0xC0000000 and self.u32(o + 2352) == 1:
                return o
        return None

    def pstate(self, o):
        b = self.raw(self.base + o + 2256, 200)
        if not b or len(b) < 200:
            return None
        f = lambda off: struct.unpack(">f", b[off - 2256:off - 2256 + 4])[0]
        ox, oy = f(2260), f(2264)
        x0, y0, x1, y1 = f(2432), f(2436), f(2440), f(2444)
        return {"ox": round(ox, 2), "oy": round(oy, 2), "box": [round(v, 1) for v in (x0, y0, x1, y1)],
                "cx": round(ox + (x0 + x1) / 2, 2), "cy": round(oy + (y0 + y1) / 2, 2)}


def export(project):
    test = dict(project, name="__playtest__", id="__playtest__", former_names=[])
    t0 = time.time()
    r = api("/api/export", test)
    print("export %.1f s:" % (time.time() - t0), json.dumps(r)[:400], flush=True)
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


def saver(q, out):
    while True:
        item = q.get()
        if item is None:
            return
        name, a = item
        Image.fromarray(a).save(os.path.join(out, name), quality=80)


def run(tag, project, steps, max_secs=120.0, frame_every=4, dump_every=0, dump_size=0x1000):
    """steps: ("walk", x_px) hold D until the player's x >= x_px; ("left", x_px) hold A until x <= x_px;
    ("jump", hold_s, then_wait_s); ("wait", s); ("mark", label). Rows: every frame's player state + label."""
    out = os.path.join(HERE, tag)
    os.makedirs(out, exist_ok=True)
    r = export(project)
    if not r.get("ok"):
        raise SystemExit("export failed")
    stage = r["result"]["stage"]
    pid, rows = None, []
    dumps = []   # (row index, raw bytes of the player object) every dump_every frames
    q = queue.Queue(maxsize=400)
    th = threading.Thread(target=saver, args=(q, out), daemon=True)
    th.start()
    try:
        pr, pid = play(stage)
        if not pid:
            raise SystemExit("no game")
        m = Mem(pid)
        hwnd = pc.find_window()
        g = Grabber(hwnd)
        t0 = time.perf_counter()
        # wait for the player and a settled position
        o, last, still = None, None, 0
        while time.perf_counter() - t0 < 30:
            o = m.player()
            s = m.pstate(o) if o else None
            if s:
                if last and abs(s["oy"] - last["oy"]) < 0.01 and abs(s["ox"] - last["ox"]) < 0.01:
                    still += 1
                else:
                    still = 0
                last = s
                if still > 60:
                    break
            time.sleep(0.01)
        print("player object", hex(o) if o else None, "state", last, flush=True)
        if not o:
            raise SystemExit("no player found")
        pc.focus(hwnd)
        held, label, k, si = set(), "start", 0, 0
        step_t0, jump_end, wait_end = time.perf_counter(), None, None

        def key(vk, down):
            if down and vk not in held:
                pc.send_vk(vk, False); held.add(vk)
            elif not down and vk in held:
                pc.send_vk(vk, True); held.discard(vk)

        t_start = time.perf_counter()
        while time.perf_counter() - t_start < max_secs and si < len(steps):
            t = time.perf_counter() - t_start
            o2 = m.player() or o
            s = m.pstate(o2)
            if s is None:
                time.sleep(0.005)
                continue
            st = steps[si]
            s.update(t=round(t, 3), label=label, step=si)
            rows.append(s)
            if dump_every and k % dump_every == 0:
                d = m.raw(m.base + o2, dump_size)
                if d and len(d) == dump_size:
                    dumps.append((len(rows) - 1, d))
            if k % frame_every == 0:
                a = g.grab()
                H, W = a.shape[:2]
                crop = a[H // 4:3 * H // 4, W // 4:3 * W // 4].copy()
                try:
                    q.put_nowait(("%05d_%06.2f_%s.jpg" % (k, t, label), crop))
                except queue.Full:
                    pass
            k += 1
            now = time.perf_counter()
            kind = st[0]
            if kind == "mark":
                label = st[1]; si += 1; step_t0 = now
            elif kind == "walk":
                key(VK_D, True)
                if s["ox"] >= st[1]:
                    key(VK_D, False); si += 1; step_t0 = now
                elif now - step_t0 > 12:
                    print("walk timeout at", s, flush=True); key(VK_D, False); si += 1; step_t0 = now
                else:   # stuck (a wall): jump over it
                    recent = [rw["ox"] for rw in rows[-40:]]
                    if len(recent) == 40 and max(recent) - min(recent) < 0.5 and now - step_t0 > 0.7 and jump_end is None:
                        rows[-1]["note"] = "stuck: auto jump"
                        key(VK_SPACE, True); jump_end = now + 0.35
            elif kind == "runjump":   # ("runjump", hold_s, x_end): jump while walking right, walk on to x_end
                key(VK_D, True)
                if wait_end is None:
                    key(VK_SPACE, True); jump_end = now + st[1]; wait_end = now
                elif s["ox"] >= st[2] or now - step_t0 > 12:
                    key(VK_D, False); wait_end = None; si += 1; step_t0 = now
            elif kind == "probe":   # ("probe", x_target): walk right until x_target, or stop at the first knockback
                key(VK_D, True)
                back = [rw["ox"] for rw in rows[-20:]]
                hurt = len(back) == 20 and max(back) - back[-1] > 6
                if hurt:
                    rows[-1]["note"] = "knockback"
                if s["ox"] >= st[1] or hurt or now - step_t0 > 8:
                    key(VK_D, False); si += 1; step_t0 = now
            elif kind == "left":
                key(0x41, True)
                if s["ox"] <= st[1] or now - step_t0 > 12:
                    key(0x41, False); si += 1; step_t0 = now
            elif kind == "jump":
                if wait_end is None:
                    key(VK_SPACE, True); jump_end = now + st[1]; wait_end = now + st[1] + st[2]
                elif now >= wait_end:
                    wait_end = None; si += 1; step_t0 = now
            elif kind == "wait":
                if wait_end is None:
                    wait_end = now + st[1]
                elif now >= wait_end:
                    wait_end = None; si += 1; step_t0 = now
            if jump_end is not None and now >= jump_end:
                key(VK_SPACE, False); jump_end = None
            time.sleep(0.003)
        for vk in list(held):
            key(vk, False)
        g.close()
    finally:
        if pid:
            kill_pid(pid)
        q.put(None)
        th.join(30)
    with open(os.path.join(out, "player.jsonl"), "w") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
    if dumps:
        with open(os.path.join(out, "dumps.bin"), "wb") as fh:
            for i, d in dumps:
                fh.write(struct.pack("<I", i) + d)
    print("%s: %d rows -> %s" % (tag, len(rows), out), flush=True)
    return rows
