"""The one-way collision master game check: ONE launch of ONE level (ow_level.json) through my editor server's Play
(server_nomnk.py: no mnk mode), driven by a ViGEm pad, the player's position read every frame, frames grabbed.
Closes only the game PID it found started. Run with py -3.12 (vgamepad):  ow_run.py <port>"""
import json
import os
import queue
import re
import sys
import threading
import time

import vgamepad as vg
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\docs\start_here\level_editor_scripts")
import cxbase  # noqa: E402
import play_chapter as pc  # noqa: E402
from fastgrab import Grabber  # noqa: E402

cxbase.URL = "http://127.0.0.1:%s" % sys.argv[1]
WORK = os.path.join(os.environ.get("TEMP", HERE), "oneway_check")   # (generated level, layout and run data)
os.makedirs(WORK, exist_ok=True)
OUT = os.path.join(WORK, "run")
os.makedirs(OUT, exist_ok=True)
C = 16
RAW = re.compile(os.environ["OW_RAW"]) if os.environ.get("OW_RAW") else None
STEPS = [
    ("mark", "start"), ("wait", 1.5),
    ("mark", "stock45"), ("walk", 15 * C),
    ("mark", "stock45_drop"), ("left", 162, 6), ("wait", 0.4), ("drop",), ("wait", 1.2),
    ("mark", "po45"), ("walk", 28 * C),
    ("mark", "po45_drop"), ("left", 386, 6), ("wait", 0.4), ("drop",), ("wait", 1.2),
    ("mark", "po2"), ("walk", 48 * C),
    ("mark", "po4"), ("walk", 84 * C),
    ("mark", "pen_po"), ("walk", 93 * C), ("wait", 6),
    ("mark", "pen_stock"), ("walk", 110 * C), ("wait", 6),
    ("mark", "pen_eu"), ("walk", 127 * C), ("wait", 6),
    ("mark", "wall_left_pass"), ("walk", 146 * C),
    ("mark", "wall_left_block"), ("left", 136 * C, 3),
    ("mark", "wall_right_block"), ("walk", 153 * C, 3),
    ("mark", "wall_right_jump"), ("runjump", 0.45, 153 * C),
    ("mark", "wall_right_pass"), ("left", 147 * C, 4),
    ("mark", "wall_right_rejump"), ("runjump", 0.45, 154 * C),
    ("mark", "stairs_up"), ("walk", 162 * C + 8),
    ("mark", "ceil_fall"), ("walk", 166 * C), ("wait", 1.5),
    ("mark", "ceil_jump"), ("jump", 0.5, 1.3),
    ("mark", "open_jump"), ("walk", 169 * C + 4), ("wait", 0.5), ("jump", 0.5, 1.3),
    ("mark", "floor_jump_up"), ("walk", 173 * C), ("wait", 0.5), ("jump", 0.5, 1.3),
    ("mark", "floor_drop"), ("drop",), ("wait", 1.2),
    ("mark", "floor_walk_off"), ("left", 169 * C, 3), ("wait", 1.2),
    ("mark", "end"), ("wait", 0.5),
]
if os.environ.get("OW_STEPS") == "climb":   # (mkclimb.py: stand on the plateau's left end, watch the axe armor)
    STEPS = [("mark", "start"), ("wait", 1.0), ("mark", "go"), ("walk", float(os.environ.get("CLIMB_PX", "680")), 20),
             ("mark", "pen_watch"), ("wait", 16), ("mark", "end"), ("wait", 0.5)]
if os.environ.get("OW_STEPS") == "top":   # (mktop.py: four passes over every top, each at its own sub-pixel phase)
    STEPS = [("mark", "start"), ("wait", 1.5)]
    for k in range(2):
        STEPS += [("mark", "right%d" % k), ("walk", 136 * C, 40), ("mark", "left%d" % k), ("left", 300, 40)]
    STEPS += [("mark", "end"), ("wait", 0.5)]
if os.environ.get("OW_STEPS") == "under":   # (mkunder.py's level: the stairs from behind and from below)
    STEPS = [("mark", "start"), ("wait", 1.5),
             ("mark", "walk_right"), ("walk", 170 * C, 30),
             ("mark", "walk_left"), ("left", 40, 30)]
    V = (("po45", 20, 33), ("po2", 38, 59), ("po4", 64, 101), ("stock45", 124, 137), ("stock2", 142, 163))
    for name, a0, _ in V:   # going right: under the falling flight's high end (col a0, top piece on row 42), from below
        STEPS += [("mark", name + "_fall_go"), ("walk", a0 * C + 8, 15)]
        for hop, hold in (("hop", 0.12), ("jump", 0.5)):
            STEPS += [("mark", "%s_fall_%s" % (name, hop)), ("jump", hold, 1.3)]
    STEPS += [("mark", "to_right_end"), ("walk", 170 * C, 30)]
    for name, _, b1 in reversed(V):   # going left: under the rising flight's high end (col b1)
        STEPS += [("mark", name + "_rise_go"), ("left", b1 * C + 8, 15)]
        for hop, hold in (("hop", 0.12), ("jump", 0.5)):
            STEPS += [("mark", "%s_rise_%s" % (name, hop)), ("jump", hold, 1.3)]
    STEPS += [("mark", "end"), ("wait", 0.5)]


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
    proj = json.load(open(os.path.join(WORK, "ow_level.json"), encoding="utf-8"))
    pad = vg.VX360Gamepad()   # (one pad for the whole run, plugged before the game starts)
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
        m = cxbase.Mem(pid)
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
        a = g.grab()
        Image.fromarray(a).save(os.path.join(OUT, "first.png"))
        label, si, k = "start", 0, 0
        step_t0 = time.perf_counter()
        st_state = {}

        def stick(x, y):
            pad.left_joystick_float(x_value_float=x, y_value_float=y)
            pad.update()

        def btn(b, down):
            (pad.press_button if down else pad.release_button)(button=b)
            pad.update()
        A = vg.XUSB_BUTTON.XUSB_GAMEPAD_A
        t_start = time.perf_counter()
        while si < len(STEPS) and time.perf_counter() - t_start < 300:
            now = time.perf_counter()
            o2 = m.player() or o
            s = m.pstate(o2)
            if s is None:
                time.sleep(0.005)
                continue
            st = STEPS[si]
            s.update(t=round(now - t_start, 3), label=label, step=si)
            if RAW and RAW.match(label):   # (OW_RAW: the player's object and its control object's bytes, to find
                try:                       #  the state that flips at the stair tops: a landing pose, the user)
                    s["raw"] = (m.raw(m.base + o2, 0xA00) or b"").hex()
                    ctl = m.u32(o2 + 2340)
                    s["ctl"] = (m.raw(m.base + ctl, 0x400) or b"").hex() if ctl else ""
                except Exception:  # noqa: BLE001
                    pass
            rows.append(s)
            every = 1 if label.startswith("pen") else 3
            if k % every == 0:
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
                st_state.clear()
                si += 1
                step_t0 = time.perf_counter()
            if kind == "mark":
                label = st[1]
                say("mark", label, "at", s["ox"], s["oy"])
                nxt()
            elif kind == "walk":
                stick(1.0, 0)
                lim = st[2] if len(st) > 2 else 15
                if s["ox"] >= st[1] or el > lim:
                    say("walk to", st[1], "ended at", s["ox"], s["oy"], "timeout" if s["ox"] < st[1] else "")
                    nxt()
            elif kind == "left":
                stick(-1.0, 0)
                if s["ox"] <= st[1] or el > st[2]:
                    say("left to", st[1], "ended at", s["ox"], s["oy"], "timeout" if s["ox"] > st[1] else "")
                    nxt()
            elif kind == "drop":   # down + A
                if "t" not in st_state:
                    stick(0, -1.0)
                    time.sleep(0.06)
                    btn(A, True)
                    st_state["t"] = now
                elif now - st_state["t"] > 0.25:
                    nxt()
            elif kind == "jump":
                if "t" not in st_state:
                    btn(A, True)
                    st_state["t"] = now
                elif now - st_state["t"] > st[1]:
                    btn(A, False)
                    if now - st_state["t"] > st[1] + st[2]:
                        nxt()
            elif kind == "runjump":
                stick(1.0, 0)
                if "t" not in st_state:
                    btn(A, True)
                    st_state["t"] = now
                elif now - st_state["t"] > st[1]:
                    btn(A, False)
                if s["ox"] >= st[2] or el > 6:
                    say("runjump to", st[2], "ended at", s["ox"], s["oy"])
                    nxt()
            elif kind == "wait":
                if el > st[1]:
                    nxt()
            time.sleep(0.004)
        stick(0, 0)
        btn(A, False)
        a = g.grab()
        Image.fromarray(a).save(os.path.join(OUT, "last.png"))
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
