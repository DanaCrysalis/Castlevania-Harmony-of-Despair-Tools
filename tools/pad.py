"""Drive the game with the runtime's offline scripted controller (XInput-style pad).

Launch with `run-game.ps1 -Pad` (adds --input_script=game/pad_script.txt --input_script_append=true).
Then:
  python tools/pad.py right 3000          hold the left stick right for 3 s
  python tools/pad.py a                   tap A           (also b x y start back lb rb up down left right)
  python tools/pad.py hold a 500          hold A for 0.5 s
  python tools/pad.py seq "right:2000 a right:1500 a"

Rows are `ms buttons LT RT LX LY RX RY`, appended slightly in the future of the controller's clock,
which starts at the game's first pad poll; its start tick is read from the newest log.
"""
import ctypes
import glob
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "game", "pad_script.txt")
BUTTONS = {"up": 0x0001, "down": 0x0002, "left": 0x0004, "right": 0x0008, "start": 0x0010, "back": 0x0020,
           "ls": 0x0040, "rs": 0x0080, "lb": 0x0100, "rb": 0x0200, "a": 0x1000, "b": 0x2000, "x": 0x4000, "y": 0x8000}
STICK = {"right": (32767, 0), "left": (-32768, 0), "upstick": (0, 32767), "downstick": (0, -32768)}
LEAD_MS = 300


_k32 = ctypes.windll.kernel32
_k32.GetTickCount64.restype = ctypes.c_uint64


def tick():
    """Same clock the runtime logs as monotonic_ms on Windows."""
    return _k32.GetTickCount64()


def start_tick(since=0.0):
    """Controller clock of the current game run: only the newest log counts (each launch writes a new one)."""
    logs = sorted(glob.glob(os.path.join(ROOT, "game", "logs", "*.log")), key=os.path.getmtime)
    if logs and os.path.getmtime(logs[-1]) >= since:
        m = re.findall(r"append clock: monotonic_ms=(\d+)", open(logs[-1], errors="replace").read())
        if m:
            return int(m[-1])
    raise SystemExit("controller clock not found in the log: start the game with run-game.ps1 -Pad and wait for the title")


def last_ms():
    rows = [l.split() for l in open(SCRIPT).read().splitlines() if l.strip() and not l.startswith("#")]
    return int(rows[-1][0]) if rows else 0


def append(rows):
    with open(SCRIPT, "a", newline="\n") as f:
        for r in rows:
            f.write(" ".join(str(v) for v in r) + "\n")


def schedule(actions):
    """actions: list of (buttons, lx, ly, duration_ms). Appends them back to back, ending neutral."""
    t = max(last_ms() + 1, tick() - start_tick() + LEAD_MS)
    rows = []
    for buttons, lx, ly, dur in actions:
        rows.append((t, buttons, 0, 0, lx, ly, 0, 0))
        t += max(dur, 60)
        rows.append((t, 0, 0, 0, 0, 0, 0, 0))
        t += 200
    append(rows)
    return t


def parse(token):
    name, _, ms = token.partition(":")
    dur = int(ms) if ms else 250
    if name in STICK:
        return (0, *STICK[name], dur)
    if name in BUTTONS:
        return (BUTTONS[name], 0, 0, dur)
    raise SystemExit("unknown input %r" % name)


def main():
    main_args(sys.argv[1:])


def main_args(a):
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "seq":
        actions = [parse(t) for t in " ".join(a[1:]).split()]
    elif a[0] == "hold":
        actions = [parse("%s:%s" % (a[1], a[2]))]
    elif len(a) == 2 and a[1].isdigit():
        actions = [parse("%s:%s" % (a[0], a[1]))]
    else:
        actions = [parse(t) for t in a]
    end = schedule(actions)
    wait = (end - (tick() - start_tick())) / 1000.0
    if wait > 0:
        time.sleep(wait)


if __name__ == "__main__":
    main()
