"""Extended collision in-game tests (slot 6, 2026-11-22): Play zz_test_collshapes through MY editor server (port 8823,
/api/export + /api/play?collision=1, so the server's checks run), drive the player, read its position each frame,
find the placed skeleton and read its HP (Hard strength), and close ONLY the game PID found started.
  cxtest.py A|B"""
import json
import os
import struct
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cxbase as cb  # noqa: E402

cb.URL = "http://127.0.0.1:8823"
REPO = cb.REPO
LOG = os.path.join(os.path.dirname(cb.EXE), "hodmods", "hodproxy.log")


def post(path):
    req = urllib.request.Request(cb.URL + path, data=b"{}", method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}") | {"http": e.code}


def get(path):
    with urllib.request.urlopen(cb.URL + path, timeout=30) as r:
        return json.loads(r.read())


DIFF = "normal"


def play_via_server(stage, timeout=300):
    if cb.game_pids():
        raise SystemExit("a harmonyrecomp is already running (not mine): not launching")
    r = post("/api/play?stage=%s&difficulty=%s&collision=1" % (stage, DIFF))
    print("api/play:", json.dumps(r)[:600], flush=True)
    if not r.get("ok"):
        return r, None
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = post("/api/play/status")
        if not st.get("running"):
            print("play run ended: code", st.get("code"), "last:", st.get("last"), flush=True)
            break
        time.sleep(0.5)
    pids = cb.game_pids()
    print("game PIDs", pids, "%.1f s" % (time.time() - t0), flush=True)
    return r, (pids[0] if pids else None)


cb.play = play_via_server


def find_enemy(m, x_spawn=1064.0, y_lo=2200.0, y_hi=2400.0):
    """Stand-ins whose x (+88) is the spawn x and y (+92) in range: [(obj, y, hp, maxhp, rec_hp, vt)]."""
    pat = struct.pack(">f", x_spawn)
    out = []
    for a in range(0x30000000, 0xC0000000, 0x100000):
        d = m.raw(m.base + a, 0x100000)
        if not d:
            continue
        i = d.find(pat)
        while i >= 0:
            if (i - 88) % 4 == 0 and i >= 88:
                o = a + i - 88
                b = m.raw(m.base + o, 0x100)
                if b and len(b) == 0x100:
                    x = struct.unpack(">f", b[92:96])[0]   # (y here)
                    hp, mx = struct.unpack(">f", b[152:156])[0], struct.unpack(">f", b[156:160])[0]
                    vt = struct.unpack(">I", b[0:4])[0]
                    rec = struct.unpack(">I", b[0xC0:0xC4])[0]
                    if y_lo <= x <= y_hi and 0 < hp < 1e6 and 0x82000000 <= vt < 0x84000000:
                        rh = m.u32(rec + 4) if 0x30000000 <= rec < 0xC0000000 else None
                        out.append((hex(o), round(x, 1), round(hp, 2), round(mx, 2), rh, hex(vt)))
            i = d.find(pat, i + 1)
    return out


orig_run = cb.run


def run(tag, project, steps, **kw):
    """cb.run, plus: the proxy log's collshapes line and the enemy HP scan once the player stands still."""
    hooks = {"done": False}
    real_player = cb.Mem.player

    def player(self):
        o = real_player(self)
        if o and not hooks["done"] and self.base is not None:
            hooks["done"] = True
            time.sleep(1.0)
            try:
                found = find_enemy(self)
                print("ENEMY SCAN (%s):" % DIFF, found, flush=True)
            except Exception as e:  # noqa: BLE001
                print("enemy scan failed:", e, flush=True)
            log = open(LOG, encoding="utf-8", errors="replace").read() if os.path.exists(LOG) else ""
            print("PROXY LOG collshapes:", [l for l in log.splitlines() if "collshapes" in l], flush=True)
            print("PROXY LOG baseclones:", [l for l in log.splitlines() if "stage hook" in l][:1], flush=True)
        return o
    cb.Mem.player = player
    try:
        return orig_run(tag, project, steps, **kw)
    finally:
        cb.Mem.player = real_player


def level():
    p = json.load(open(os.path.join(REPO, "projects", "zz_test_collshapes.json"), encoding="utf-8"))
    return dict(p, package=31, chapter=32, stage="stage31_99")


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "A":   # 227 + 228 on Normal (+ HP)
        steps = [("mark", "R-course"), ("walk", 720),
                 ("mark", "under-TL-solid"), ("walk", 740), ("jump", 0.6, 1.2),
                 ("mark", "under-TL-open"), ("walk", 750), ("jump", 0.6, 1.2),
                 ("mark", "under-TR-solid"), ("walk", 797), ("jump", 0.6, 1.2),
                 ("mark", "slopes"), ("walk", 905),
                 ("mark", "L-course"), ("left", 420)]
        run("A_normal", level(), steps, max_secs=150, frame_every=3)
    elif which == "C":   # stand on each bottom quarter (and a half) and read the height
        steps = [("mark", "to-BL"), ("walk", 530), ("mark", "jump-onto-BL"), ("runjump", 0.25, 547), ("mark", "on-BL"), ("wait", 1.2),
                 ("mark", "to-BR"), ("walk", 590), ("mark", "jump-onto-BR"), ("runjump", 0.25, 604), ("mark", "on-BR"), ("wait", 1.2),
                 ("mark", "to-LH"), ("left", 470), ("left", 452)]
        run("C_quarters", level(), steps, max_secs=80, frame_every=3)
    elif which in ("B", "N"):   # HP on Hard (B) or Normal (N), and the skeleton patrol (229)
        DIFF = "hard" if which == "B" else "normal"
        real_pstate = cb.Mem.pstate
        st = {"enemies": None}

        def pstate(self, o):
            s = real_pstate(self, o)
            if s and st["enemies"] is None and s["ox"] >= 860:
                st["enemies"] = find_enemy(self, 1064.0) or []
                print("ENEMY SCAN near (%s):" % DIFF, st["enemies"], flush=True)
            if s and st["enemies"]:
                o2 = int(st["enemies"][0][0], 16)
                b = self.raw(self.base + o2 + 88, 72)
                if b and len(b) == 72:
                    s["ex"] = round(struct.unpack(">f", b[0:4])[0], 1); s["ey"] = round(struct.unpack(">f", b[4:8])[0], 1)
                    s["ehp"] = round(struct.unpack(">f", b[64:68])[0], 2)
            return s
        cb.Mem.pstate = pstate
        steps = [("wait", 7), ("mark", "to-skeleton"), ("walk", 880), ("mark", "watch"), ("wait", 20)]
        run(which + "_" + DIFF, level(), steps, max_secs=60, frame_every=6)
