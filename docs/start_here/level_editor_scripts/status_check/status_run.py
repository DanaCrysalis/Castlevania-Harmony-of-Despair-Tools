"""The status-infliction game check (spec "Statuses inflicted", S1-S4): ONE launch of status_level.json (mklevel.py),
exported through an editor server already running on <port>, started by play_chapter directly with the dev proxy
(--proxy), no mnk mode (--no-mnk), and the behaviour mod statustest.lua (HOD_BEHAVIOUR / HOD_FEATURE_DATA through
--start-env). A ViGEm pad whips the penned zombie; the player (+2812 poison timer, +2816 curse timer) and the enemy
(+152 HP, +216 poison table value, +524 poisoned flag, +528 its timer) are read every frame. The zombie's +216 is set
to -100 (always poisoned by a poison hit) before the whip. Closes only the game PID it found started.
Run with py -3.12 (vgamepad), the test lock held:  status_run.py <port> <proxy dll>"""
import ctypes
import json
import os
import struct
import subprocess
import sys
import time

import vgamepad as vg
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
sys.path.insert(0, os.path.dirname(HERE))
import cxbase  # noqa: E402
import play_chapter as pc  # noqa: E402
from fastgrab import Grabber  # noqa: E402
from hodlib import gamepaths, library  # noqa: E402

cxbase.URL = "http://127.0.0.1:%s" % sys.argv[1]
DLL = os.path.abspath(sys.argv[2])
WORK = os.path.join(os.environ["TEMP"], "status_check")
OUT = os.path.join(WORK, "run")
os.makedirs(OUT, exist_ok=True)
DATA = os.path.join(WORK, "data")
MODE = sys.argv[3] if len(sys.argv) > 3 else "status"   # status | stone (stonetest.lua) | stonetimed (no mashing)
MASH_AT = float(sys.argv[4]) if len(sys.argv) > 4 else 18.0   # (stone: when the pad mashing starts)
LUA, TAB = {"stone": ("stonetest.lua", 214), "stonetimed": ("stonetimed.lua", 214)}.get(MODE, ("statustest.lua", 216))
if MODE == "stone":
    OUT = os.path.join(WORK, "run_stone" if MASH_AT == 18.0 else "run_stone_%d" % MASH_AT)
    os.makedirs(OUT, exist_ok=True)
if MODE == "stonetimed":
    OUT = os.path.join(WORK, "run_stonetimed")
    os.makedirs(OUT, exist_ok=True)
k32 = ctypes.windll.kernel32
ENEMY_MGR, HANDLES = 0x8291D8F4, 0x8291D9F0
GAME_DIR = os.path.dirname(cxbase.EXE)
PLOG = os.path.join(GAME_DIR, "hodmods", "hodproxy.log")


class Mem(cxbase.Mem):
    def __init__(self, pid):
        super().__init__(pid)
        self.h = k32.OpenProcess(0x0438, False, pid)

    def f32(self, g):
        d = self.raw(self.base + g, 4)
        return struct.unpack(">f", d)[0] if d and len(d) == 4 else None

    def s16(self, g):
        d = self.raw(self.base + g, 2)
        return struct.unpack(">h", d)[0] if d and len(d) == 2 else None

    def u8(self, g):
        d = self.raw(self.base + g, 1)
        return d[0] if d else None

    def w16(self, g, v):
        n = ctypes.c_size_t()
        return bool(k32.WriteProcessMemory(self.h, ctypes.c_void_p(self.base + g), struct.pack(">h", v), 2, ctypes.byref(n)))

    def enemies(self):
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
            if o:
                out.append(o)
        return out

    def enemy(self, o):
        return {"o": hex(o), "x": round(self.f32(o + 88) or 0, 1), "hp": self.f32(o + 152), "tab216": self.s16(o + 216),
                "pois524": self.u8(o + 524), "t528": self.f32(o + 528), "curse536": self.u8(o + 536), "tab214": self.s16(o + 214),
                "stone544": self.u8(o + 544)}


def main():
    if cxbase.game_pids():
        raise SystemExit("a harmonyrecomp is already running (not mine): not launching")
    mod = os.path.join(DATA, "behaviour", "statustest")
    os.makedirs(mod, exist_ok=True)
    open(os.path.join(mod, "behaviour.txt"), "w", newline="\n").write("api 1\nlua main\n")
    open(os.path.join(mod, "main.lua"), "w", newline="\n").write(open(os.path.join(HERE, LUA)).read())
    env_file = os.path.join(WORK, "start_env.json")
    json.dump({"HOD_BEHAVIOUR": "statustest", "HOD_FEATURE_DATA": DATA}, open(env_file, "w"))
    log_at = os.path.getsize(PLOG) if os.path.exists(PLOG) else 0
    proj = json.load(open(os.path.join(WORK, "status_level.json"), encoding="utf-8"))
    pad = vg.VX360Gamepad()
    time.sleep(1.0)
    pid, rows, log = None, [], []

    def say(*a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        log.append(s)
    try:
        r = cxbase.export(proj)
        if not r.get("ok"):
            raise SystemExit("export failed")
        stage = r["result"]["stage"]
        try:
            gamepaths.keep_listed(cxbase.EXE, library.CONTENT)
        except OSError as e:
            say("keep_listed:", e)
        cmd = [cxbase.PY, os.path.join(cxbase.TOOLS, "play_chapter.py"), "--stage", stage, "--difficulty", "normal",
               "--exe", gamepaths.game_exe(cxbase.EXE) or cxbase.EXE, "--no-mnk", "--proxy", DLL,
               "--start-env", env_file, "--launch", json.dumps(gamepaths.launch_command(library.PATHS, keys=False))]
        t0 = time.time()
        pr = subprocess.run(cmd, cwd=cxbase.TOOLS, capture_output=True, text=True, timeout=300)
        pids = cxbase.game_pids()
        pid = pids[0] if pids else None
        say("play rc", pr.returncode, "%.1f s" % (time.time() - t0), "pid", pid)
        say(pr.stdout[-1200:])
        if pr.returncode or not pid:
            say(pr.stderr[-800:])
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
        say("player", hex(o) if o else None, last)
        if not o:
            raise SystemExit("no player")
        hwnd = pc.find_window()
        pc.focus(hwnd)
        time.sleep(0.3)
        g = Grabber(hwnd)
        Image.fromarray(g.grab()).save(os.path.join(OUT, "first.png"))
        ens = m.enemies()
        say("enemies", [m.enemy(e) for e in ens])
        for e in ens:   # (poison always: the table value -100)
            say("set +%d -100 on" % TAB, hex(e), m.w16(e + TAB, -100), m.s16(e + TAB))
            hp = struct.pack(">f", 500.0)
            n = ctypes.c_size_t()
            say("set HP 500 on", hex(e), bool(k32.WriteProcessMemory(m.h, ctypes.c_void_p(m.base + e + 152), hp, 4, ctypes.byref(n))), m.f32(e + 152))
        X = vg.XUSB_BUTTON.XUSB_GAMEPAD_X
        ts = time.perf_counter()
        phase, k = "walk", 0
        A = vg.XUSB_BUTTON.XUSB_GAMEPAD_A
        END = MASH_AT + 24 if MODE == "stone" else 24 if MODE == "stonetimed" else 30
        if MODE == "stonetimed":
            shots = {12.5: "stoned", 14.5: "stoned_2s", 16.0: "freed"}
        elif MODE == "stone":
            shots = {6.0: "enemy_hit", 12.0: "stoned", 16.0: "stoned_late", 22.0: "mashing", 30.0: "after_mash", 38.0: "immune"}
        else:
          shots = {3.0: "curse_on", 4.0: "attack1", 5.0: "attack2", 6.0: "attack3", 9.0: "after_hit", 14.0: "poison_on", 21.0: "immune"}
        while time.perf_counter() - ts < END:
            el = time.perf_counter() - ts
            s = m.pstate(o) or {}
            row = {"t": round(el, 3), "ox": s.get("ox"), "p2812": m.f32(o + 2812), "p2816": m.f32(o + 2816),
                   "p2824": m.f32(o + 2824), "p2820": m.f32(o + 2820), "p2832": m.f32(o + 2832),
                   "p2844": m.f32(o + 2844), "phase": phase}
            if k % 3 == 0:
                row["en"] = [m.enemy(e) for e in ens]
            rows.append(row)
            k += 1
            if phase == "walk":
                pad.left_joystick_float(x_value_float=-1.0, y_value_float=0)
                pad.update()
                if (s.get("ox") or 999) <= 199 or el > 5:
                    pad.left_joystick_float(x_value_float=0, y_value_float=0)
                    pad.update()
                    phase, t_rise = "rise", el
                    say("at", s.get("ox"), "waiting for the rise from", round(el, 2))
            elif phase == "rise":   # (a zombie sets its HP when it rises: 500 after that, then the whip)
                hps = [m.f32(e + 152) for e in ens]
                if all(h is not None and 0 < h < 100 for h in hps) and el - t_rise > 1.0 or el - t_rise > 6:
                    for e in ens:
                        n = ctypes.c_size_t()
                        k32.WriteProcessMemory(m.h, ctypes.c_void_p(m.base + e + 152), struct.pack(">f", 500.0), 4,
                                               ctypes.byref(n))
                    phase, t_att = "attack", el
                    say("risen", hps, "-> HP 500; attack from", round(el, 2), [m.enemy(e) for e in ens])
            elif phase == "attack":
                down = int((el - t_att) / 0.125) % 2 == 0
                (pad.press_button if down else pad.release_button)(button=X)
                pad.update()
                if el - t_att > 4.0:
                    pad.release_button(button=X)
                    pad.update()
                    phase = "watch"
                    say("attack done", round(el, 2), [m.enemy(e) for e in ens])
            elif phase == "watch" and MODE == "stone" and el >= MASH_AT:
                phase = "mash"
                say("mash from", round(el, 2))
            elif phase == "mash":   # (A and X alternately every 0.1 s, the stick flipping left / right)
                q = int((el - MASH_AT) / 0.1)
                (pad.press_button if q % 2 == 0 else pad.release_button)(button=A)
                (pad.press_button if q % 2 == 1 else pad.release_button)(button=X)
                pad.left_joystick_float(x_value_float=1.0 if q % 4 < 2 else -1.0, y_value_float=0)
                pad.update()
                if el >= MASH_AT + 12:
                    pad.release_button(button=A)
                    pad.release_button(button=X)
                    pad.left_joystick_float(x_value_float=0, y_value_float=0)
                    pad.update()
                    phase = "after"
                    say("mash done", round(el, 2))
            for at, name in list(shots.items()):
                if el >= at:
                    Image.fromarray(g.grab()).save(os.path.join(OUT, name + ".png"))
                    del shots[at]
            time.sleep(0.008)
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
        with open(os.path.join(OUT, "rows.jsonl"), "w") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        if os.path.exists(PLOG):
            with open(PLOG, "rb") as fh:
                fh.seek(log_at if os.path.getsize(PLOG) >= log_at else 0)
                text = fh.read().decode("utf-8", "replace")
            open(os.path.join(OUT, "proxylog.txt"), "w", encoding="utf-8").write(text)
            for line in text.splitlines():
                if "statustest" in line or "behaviour" in line and ("error" in line or "loaded" in line):
                    log.append(line)
        with open(os.path.join(OUT, "log.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(log) + "\n")
        print("rows", len(rows), "->", OUT, flush=True)


main()
