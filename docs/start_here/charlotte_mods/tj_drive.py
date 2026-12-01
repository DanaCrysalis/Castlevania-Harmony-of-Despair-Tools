"""Drive Charlotte in the water test level and log her jump state from memory.

  python tj_drive.py PID PHASE      PHASE: land | water2 | water1 | walkin | all

Finds her controller (first word = her ctrl vtable 0x831B2EA0, +556 == 1 local), then logs every change of
+598 (air jumps used), +724 (in water), +576 (state; 12 = double jump) while sending keys (Space jump, D right,
A left). Spawn x ~1857; the pool is x 2144-2431, from the floor (y 736) up to y 448.
"""
import ctypes, ctypes.wintypes as wt, os, struct, sys, threading, time
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
import play_chapter as pc
from hodlib import hodmod

k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wt.DWORD),
                ("PartitionId", wt.WORD), ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD), ("Protect", wt.DWORD),
                ("Type", wt.DWORD)]


VT = struct.pack(">I", 0x831B2EA0)


def find_ctrl(proc):
    G = hodmod.GUEST_BASE
    addr, end, hits = G, G + 0x1_0000_0000, []
    mbi = MBI()
    while addr < end:
        if not k32.VirtualQueryEx(proc.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
            break
        base, size = mbi.BaseAddress or 0, mbi.RegionSize
        if mbi.State == 0x1000 and mbi.Protect in (0x04, 0x40) and not (0x831B0000 <= base - G < 0x83200000):
            for off in range(0, size, 1 << 22):
                n = min(1 << 22, size - off)
                try:
                    b = proc.read(base + off, n)
                except OSError:
                    continue
                if not b:
                    continue
                i = b.find(VT)
                while i >= 0:
                    if i % 4 == 0:
                        hits.append(base + off + i)
                    i = b.find(VT, i + 1)
        addr = base + size
    good = []
    for h in hits:
        b = proc.read(h, 760)
        if b and struct.unpack_from(">I", b, 556)[0] == 1 and b[598] < 4 and b[724] < 2:
            good.append(h)
    return good, hits


def snap(proc, c):
    b = proc.read(c, 760)
    return b[598], b[724], struct.unpack_from(">I", b, 576)[0]


log = []
stop = threading.Event()


def watcher(proc, c, t0):
    last = None
    while not stop.is_set():
        try:
            s = snap(proc, c)
        except Exception:
            break
        if s != last:
            last = s
            log.append((time.time() - t0, s))
            print("%7.3f  used=%d water=%d state=%d" % (time.time() - t0, *s), flush=True)
        time.sleep(0.002)


def down(k): pc.send_vk(pc.VK[k][0][0], up=False)
def up(k): pc.send_vk(pc.VK[k][0][0], up=True)


def tap(k, hold=0.07):
    down(k); time.sleep(hold); up(k)


def mark(t0, what):
    log.append((time.time() - t0, what))
    print("%7.3f  --- %s" % (time.time() - t0, what), flush=True)


def wait_water(proc, c, want, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if snap(proc, c)[1] == want:
            return True
        time.sleep(0.005)
    return False


def phase_land(proc, c, t0):
    mark(t0, "LAND: jump + 3 presses in the air")
    for _ in range(4):
        tap("space"); time.sleep(0.32)
    time.sleep(1.5)


def phase_water(proc, c, t0, air_before):
    mark(t0, "walk right into the pool first")
    down("d"); wait_water(proc, c, 1, 20.0); up("d"); time.sleep(0.3)
    mark(t0, "step left out of the pool")
    down("a"); wait_water(proc, c, 0, 15.0); time.sleep(0.7); up("a"); time.sleep(0.8)
    mark(t0, "WATER: jump + %d air jumps toward the pool, drift in" % air_before)
    down("d"); time.sleep(0.05)
    tap("space")
    for _ in range(air_before):
        time.sleep(0.22); tap("space")
    ok = wait_water(proc, c, 1, 3.0)
    up("d")
    mark(t0, "in water: %s" % ok)
    strokes = 0
    while snap(proc, c)[1] == 1 and strokes < 30:
        tap("space"); strokes += 1; time.sleep(0.33)
    mark(t0, "out of water after %d strokes" % strokes)
    time.sleep(0.12)
    for _ in range(3):
        tap("space"); time.sleep(0.3)
    time.sleep(2.0)


def phase_walkin(proc, c, t0):
    mark(t0, "WALK IN: walk into the pool along the floor, then stroke out")
    down("d"); tw = time.time(); ok = wait_water(proc, c, 1, 15.0); mark(t0, "walked %.2f s" % (time.time() - tw)); time.sleep(0.4); up("d")
    mark(t0, "in water: %s" % ok)
    time.sleep(1.0)
    strokes = 0
    while snap(proc, c)[1] == 1 and strokes < 30:
        tap("space"); strokes += 1; time.sleep(0.33)
    mark(t0, "out of water after %d strokes" % strokes)
    time.sleep(0.12)
    for _ in range(3):
        tap("space"); time.sleep(0.3)
    time.sleep(2.0)


def back_left(t0, secs):
    mark(t0, "walk back left %.1f s" % secs)
    down("a"); time.sleep(secs); up("a"); time.sleep(0.8)


if __name__ == "__main__":
    pid, phase = int(sys.argv[1]), sys.argv[2]
    proc = hodmod.Proc(pid)
    good, hits = find_ctrl(proc)
    print("ctrl candidates:", ["%X" % (g - hodmod.GUEST_BASE) for g in good], "of", len(hits), flush=True)
    if len(good) != 1:
        sys.exit("need exactly one controller")
    c = good[0]
    hwnd = pc.find_window()
    pc.focus(hwnd)
    t0 = time.time()
    th = threading.Thread(target=watcher, args=(proc, c, t0), daemon=True)
    th.start()
    time.sleep(0.3)
    try:
        if phase in ("land", "all"):
            phase_land(proc, c, t0)
        if phase in ("water2", "all"):
            phase_water(proc, c, t0, 2)
        if phase in ("water1", "all"):
            phase_water(proc, c, t0, 1)
            back_left(t0, 6.0)
        if phase in ("walkin", "all"):
            phase_walkin(proc, c, t0)
    finally:
        for k in ("d", "a", "space"):
            up(k)
        stop.set()
        th.join(1)
    import tempfile
    with open(os.path.join(tempfile.gettempdir(), "tj_log_%s_%d.txt" % (phase, int(t0))), "w") as f:
        for t, s in log:
            f.write("%.3f %s\n" % (t, s))
