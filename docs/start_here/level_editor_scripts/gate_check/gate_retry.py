"""EG-5 (ENEMY_GATES.md §5): the group door after a retry, through the editor's Play (gate_level_retry.json: E3 is also
"must be beaten", so the boot line shows a need row next to the gate rows). Kill E2 and E1 (the group fires), walk through
door 1, then the player dies (HP 0 by memory write), "Start the Game" again from the Single Player page; door 1 must be
shut again, and stay shut after E2 alone. Zombies only (no projectile enemies). Run with py -3.12:  gate_retry.py <port>"""
import ctypes
import json
import os
import queue
import struct
import sys
import threading
import time

import vgamepad as vg
from PIL import Image

sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\docs\start_here\level_editor_scripts")
import cxbase  # noqa: E402
import play_chapter as pc  # noqa: E402
from fastgrab import Grabber  # noqa: E402

cxbase.URL = "http://127.0.0.1:%s" % sys.argv[1]
WORK = os.path.join(os.environ["TEMP"], "gate_check")
OUT = os.path.join(WORK, "retry")
os.makedirs(OUT, exist_ok=True)
k32 = ctypes.windll.kernel32
ENEMY_MGR, HANDLES = 0x8291D8F4, 0x8291D9F0
STEPS = [
    ("mark", "start"), ("wait", 2.5), ("hp1",),
    ("mark", "killE2"), ("left", 215, 4), ("attack", 3.0), ("wait", 1.0),
    ("mark", "into_penB"), ("left", 225, 4), ("jumpleft", 0.45, 160), ("wait", 0.5),
    ("mark", "killE1"), ("attack", 3.0), ("wait", 1.5),
    ("mark", "out_penB"), ("runjump", 0.45, 200), ("walk", 400, 6), ("wait", 0.3),
    ("mark", "die"), ("die",), ("menu_retry",), ("wait", 3.0),
    ("mark", "run2"), ("hp1",), ("walk", 400, 6), ("wait", 0.5),
    ("mark", "run2_killE2"), ("left", 215, 4), ("attack", 3.0), ("wait", 1.5),
    ("mark", "run2_door"), ("walk", 400, 6), ("wait", 0.5),
    ("mark", "end"), ("wait", 0.5),
]


class Mem(cxbase.Mem):
    def __init__(self, pid):
        super().__init__(pid)
        self.h = k32.OpenProcess(0x0438, False, pid)   # (read, write, operation, query)

    def f32(self, g):
        d = self.raw(self.base + g, 4)
        return struct.unpack(">f", d)[0] if d and len(d) == 4 else None

    def u8(self, g):
        d = self.raw(self.base + g, 1)
        return d[0] if d else None

    def wf32(self, g, v):
        b = struct.pack(">f", v)
        n = ctypes.c_size_t()
        return bool(k32.WriteProcessMemory(self.h, ctypes.c_void_p(self.base + g), b, 4, ctypes.byref(n)))

    def enemies(self):
        """[(handle, obj, x, y, hp, dying +466, +23)] of the enemy manager's list (+20..+24), live handles only."""
        mgr = self.u32(ENEMY_MGR)
        if not mgr:
            return []
        lo, hi = self.u32(mgr + 20), self.u32(mgr + 24)
        g = self.u32(HANDLES)
        table = self.u32(g + 172) if g else None
        if not lo or not hi or hi < lo or hi - lo > 4 * 512 or not table:
            return []
        out = []
        for a in range(lo, hi, 4):
            h = self.u32(a)
            if not h:
                continue
            e = table + ((h << 4) & 0x000FFFF0)
            if self.u32(e) != h:
                continue
            o = self.u32(e + 4)
            if not o:
                continue
            out.append((h, o, self.f32(o + 88), self.f32(o + 92), self.f32(o + 152), self.u8(o + 466), self.u8(o + 23)))
        return out


def saver(q):
    while True:
        it = q.get()
        if it is None:
            return
        name, a = it
        Image.fromarray(a).resize((a.shape[1] // 2, a.shape[0] // 2)).save(os.path.join(OUT, name), quality=75)


def main():
    if cxbase.game_pids():
        raise SystemExit("a harmonyrecomp is already running (not mine): not launching")
    proj = json.load(open(os.path.join(WORK, "gate_level.json"), encoding="utf-8"))
    for lay in ("normal", "hard"):   # (E3 also "must be beaten": a need row next to the gate rows)
        proj[lay]["enemies"][2]["boss_need"] = True
    pad = vg.VX360Gamepad()
    time.sleep(1.0)
    pid, rows, log = None, [], []
    q = queue.Queue(maxsize=600)
    th = threading.Thread(target=saver, args=(q,), daemon=True)
    th.start()

    def say(*a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        log.append(s)
    try:
        r = cxbase.export(proj)
        say("export:", json.dumps(r)[:600])
        if not r.get("ok"):
            raise SystemExit("export failed")
        stage = r["result"]["stage"]
        t0 = time.time()
        pr = cxbase.api("/api/play?stage=%s&difficulty=normal" % stage, {})
        say("play:", json.dumps(pr)[:800])
        if not pr.get("ok"):
            raise SystemExit("play refused")
        for _ in range(240):
            pids = cxbase.game_pids()
            if pids:
                pid = pids[0]
                break
            time.sleep(0.5)
        say("game pid", pid, "after %.1f s" % (time.time() - t0))
        if not pid:
            raise SystemExit("no game")
        m = Mem(pid)
        o, last, still = None, None, 0
        while time.time() - t0 < 150:
            o = m.player()
            s = m.pstate(o) if o else None
            if s:
                if last and abs(s["oy"] - last["oy"]) < 0.01 and abs(s["ox"] - last["ox"]) < 0.01:
                    still += 1
                else:
                    still = 0
                last = s
                if still > 80:
                    break
            time.sleep(0.01)
        say("player", hex(o) if o else None, last, "at %.1f s" % (time.time() - t0))
        if not o:
            raise SystemExit("no player")
        hwnd = pc.find_window()
        pc.focus(hwnd)
        time.sleep(0.5)
        g = Grabber(hwnd)
        Image.fromarray(g.grab()).save(os.path.join(OUT, "first.png"))
        label, si, k = "start", 0, 0
        step_t0 = time.perf_counter()
        st_state = {}

        def stick(x, y):
            pad.left_joystick_float(x_value_float=x, y_value_float=y)
            pad.update()

        def btn(b, down):
            (pad.press_button if down else pad.release_button)(button=b)
            pad.update()

        def rt(v):
            pad.right_trigger_float(value_float=v)
            pad.update()
        A, X = vg.XUSB_BUTTON.XUSB_GAMEPAD_A, vg.XUSB_BUTTON.XUSB_GAMEPAD_X
        t_start = time.perf_counter()
        while si < len(STEPS) and time.perf_counter() - t_start < 300:
            now = time.perf_counter()
            o2 = m.player() or o
            s = m.pstate(o2)
            if s is None and STEPS[si][0] in ("die", "menu_retry"):
                s = {"ox": None, "oy": None}
            if s is None:
                time.sleep(0.005)
                continue
            st = STEPS[si]
            s.update(t=round(now - t_start, 3), label=label, step=si)
            if k % 6 == 0:
                s["en"] = [[hex(h), round(x or 0, 1), round(hp or 0, 1), d466, d23] for h, _o, x, _y, hp, d466, d23 in m.enemies()]
            rows.append(s)
            if k % 3 == 0:
                try:
                    q.put_nowait(("%05d_%07.2f_%s.jpg" % (k, now - t_start, label), g.grab()))
                except queue.Full:
                    pass
            k += 1
            kind, el = st[0], now - step_t0

            def nxt():
                nonlocal si, step_t0
                stick(0, 0)
                btn(A, False)
                btn(X, False)
                rt(0.0)
                st_state.clear()
                si += 1
                step_t0 = time.perf_counter()
            if kind == "mark":
                label = st[1]
                say("mark", label, "at", s["ox"], s["oy"], "enemies", json.dumps(
                    [[hex(h), round(x or 0, 1), hp, d466, d23] for h, _o, x, _y, hp, d466, d23 in m.enemies()]))
                nxt()
            elif kind == "hp1":
                got = []
                for h, eo, x, _y, hp, _d, _e in m.enemies():
                    got.append((hex(h), x, hp, m.wf32(eo + 152, 1.0), m.f32(eo + 152)))
                say("hp1:", got)
                nxt()
            elif kind == "walk":
                stick(1.0, 0)
                if s["ox"] >= st[1] or el > st[2]:
                    say("walk to", st[1], "ended at", s["ox"], s["oy"], "timeout" if s["ox"] < st[1] else "")
                    nxt()
            elif kind == "left":
                stick(-1.0, 0)
                if s["ox"] <= st[1] or el > st[2]:
                    say("left to", st[1], "ended at", s["ox"], s["oy"], "timeout" if s["ox"] > st[1] else "")
                    nxt()
            elif kind == "attack":   # X pressed and released every 0.25 s
                phase = int(el / 0.125) % 2
                btn(X, phase == 0)
                if el > st[1]:
                    say("attack ended at", s["ox"], s["oy"])
                    nxt()
            elif kind == "rt":
                if "t" not in st_state:
                    rt(1.0)
                    st_state["t"] = now
                elif now - st_state["t"] > 0.25:
                    say("rt at", s["ox"], s["oy"])
                    nxt()
            elif kind in ("runjump", "jumpleft"):
                stick(1.0 if kind == "runjump" else -1.0, 0)
                if "t" not in st_state:
                    btn(A, True)
                    st_state["t"] = now
                elif now - st_state["t"] > st[1]:
                    btn(A, False)
                done = s["ox"] >= st[2] if kind == "runjump" else s["ox"] <= st[2]
                if done or el > 4:
                    say(kind, "to", st[2], "ended at", s["ox"], s["oy"])
                    nxt()
            elif kind == "die":   # (HP 0 by memory write: +0x924 -> +0x58 -> +4, runner 26's; then the menu)
                if "t" not in st_state:
                    st_state["t"] = now
                    say("die at", s["ox"], s["oy"])
                c = m.u32(o2 + 0x924)
                pb = m.u32(c + 0x58) if c else 0
                if pb and el < 3.0 and (m.f32(pb + 4) or 0) > 0:
                    m.wf32(pb + 4, 0.0)
                if el > 4.0 and not m.enemies():
                    say("enemies gone (menu) after %.1f s" % el)
                    nxt()
                elif el > 60:
                    raise SystemExit("no menu after the death")
            elif kind == "menu_retry":   # (Single Player page: Down x4 then A = Start the Game, every 20 s until back)
                DOWN = vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN
                seq = [(0.0, DOWN, 1), (0.2, DOWN, 0), (0.6, DOWN, 1), (0.8, DOWN, 0), (1.2, DOWN, 1), (1.4, DOWN, 0),
                       (1.8, DOWN, 1), (2.0, DOWN, 0), (2.6, A, 1), (2.8, A, 0)]
                k2 = st_state.setdefault("k", 0)
                base_ = 8.0 + 20.0 * st_state.get("tries", 0)
                if el >= base_:
                    if k2 == 0 and "focused" not in st_state:
                        pc.focus(hwnd)
                        st_state["focused"] = 1
                    if k2 < len(seq) and el - base_ >= seq[k2][0]:
                        btn(seq[k2][1], bool(seq[k2][2]))
                        st_state["k"] = k2 + 1
                    elif k2 >= len(seq) and el - base_ > 20.0:
                        st_state["tries"] = st_state.get("tries", 0) + 1
                        st_state["k"] = 0
                        st_state.pop("focused", None)
                if m.enemies() and k2 > 0:
                    say("enemies back after %.1f s: a new run" % el)
                    nxt()
                elif el > 120:
                    raise SystemExit("no new run")
            elif kind == "wait":
                if el > st[1]:
                    nxt()
            time.sleep(0.004)
        stick(0, 0)
        Image.fromarray(g.grab()).save(os.path.join(OUT, "last.png"))
        g.close()
    finally:
        if pid:
            cxbase.kill_pid(pid)
        try:
            pad.reset()
            pad.update()
        except Exception:  # noqa: BLE001
            pass
        del pad
        q.put(None)
        th.join(60)
        with open(os.path.join(OUT, "player.jsonl"), "w") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        with open(os.path.join(OUT, "log.txt"), "w") as fh:
            fh.write("\n".join(log) + "\n")
        print("rows", len(rows), "->", OUT, flush=True)


main()
