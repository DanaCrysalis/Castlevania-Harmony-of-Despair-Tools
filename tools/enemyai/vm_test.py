"""The C++ engine's interpreter (hodai_vm.h, built as vm_test.exe) against the Python reference VM
(hodlib/enemyai.Vm): the same programs, the same scripted world, the same output frame by frame.

  python tools/enemyai/vm_test.py      (builds vm_test.exe with the portable LLVM in toolchain/ first)
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import enemyai as ai  # noqa: E402
from hodlib.enemymodule import find_vs  # noqa: E402  (HOD_VS_DIR, else vswhere, else the Build Tools 2022 folder)

CLANG = os.path.join(ROOT, "toolchain", "clang+llvm-20.1.8-x86_64-pc-windows-msvc", "bin", "clang++.exe")

PROGRAMS = {
    "chase": """
state idle:
    move stop
    face player
    if distance(player) < 300:
        goto chase
    wait 0.5
state chase:
    move toward player 2
    every 1.5:
        if chance(60):
            shoot "axe" speed 3 angle -10
    if distance(player) < 40 and hp_percent > 20:
        attack 2
        wait 0.25
    if distance(player) > 450 or distance(home) > 250:
        goto idle
""",
    "math": """
state a:
    n = n + 1
    x = (n * 3 - 7) % 5 / 2
    if not (x >= 1) or n == 3:
        shoot "bone" speed x angle -n
    y = random(10, 20) + abs(-3) + min(4, 2) + max(4, 2)
    if y > 30:
        say "big"
    while n % 7 == 0 and k < 3:
        k = k + 1
    every 0.1:
        jump 24
    if time_in_state > 1:
        goto b
state b:
    gravity off
    walls off
    leash 120
    turn
    move fly toward player 1.25
    anim 3
    wait random(0.1, 0.4)
    if time_in_state > 2:
        goto a
""",
    # the shot caps (enemyai.SHOTS_PER_FRAME / SHOTS_PER_SECOND): a tight loop of shoots, timed ones beside it, and a
    # state that shoots each frame
    "shotcap": """
state a:
    while distance(player) < 400 and k < 300:
        shoot "fireball" speed 3 angle k
        k = k + 1
    every 0.25:
        shoot "bone" speed 2
    if time_in_state > 3:
        k = 0
        goto b
state b:
    shoot "axe" speed 1
    shoot "axe" speed 2
    if hp < 50:
        wait 0.05
    if time_in_state > 2:
        goto a
""",
    # attack own (engine 2): its own attack counts toward the shot caps as a shoot does
    "attackown": """
state a:
    attack own
    if distance(player) < 300:
        attack own 2
        shoot "axe" speed 2
    every 0.5:
        attack own 3
    while k < 12:
        attack own 1
        k = k + 1
    if time_in_state > 2:
        k = 0
        goto b
state b:
    attack own 4
    wait 0.3
    if time_in_state > 1:
        goto a
""",
    "format2": """
state a:
    n = n + 1
    s = sin(n * 7) + cos(n * 3) * sqrt(n) - atan2(n - 50, 20) + floor(n / 3) + round(n / 4) + sign(50 - n)
    r = randint(2, 9) + randint(5, 5)
    velocity vx + s / 10, vy - 0.5
    offset 0, sin(n * 6) * 16
    if hit or room(player) == room(home) or room > 2:
        sound 190
        effect n % 5 at 3, -4
    opacity 100 - n % 100
    rotate n * 5
    scale 1 + n % 3
    if n % 50 == 0:
        hide
        teleport 4, -2
        harmless on
        heal
    elif n % 50 == 25:
        show
        teleport home
        harmless off
    if hard_mode + in_water + sees_player + frame_time > 0.5:
        t = t + 1
""",
}


class TestHost:
    """The same world as vm_test.cpp's TestHost."""

    def __init__(self):
        self.frame, self.seed, self.tis, self.line = 0, 12345, 0.0, ""

    def random01(self):
        self.seed = (self.seed * 1103515245 + 12345) & 0x7FFFFFFF
        return self.seed / 2147483648.0

    def time_in_state_set(self, t):
        self.tis = t

    def sensor(self, i):
        f = self.frame
        d = float(500 - 2.5 * (f % 400) if f % 400 < 200 else 2.5 * (f % 400 - 200))
        return {0: d, 1: float(f % 300), 2: d, 3: 0.0, 4: -float(f % 300), 5: 0.0, 10: float(100 - f % 100),
                11: float(100 - f % 100), 12: self.tis}.get(i, float(f % 2))

    def move(self, m, s): self.line += " move %d %.3f" % (m, s)
    def gravity(self, on): self.line += " gravity %d" % on
    def walls(self, on): self.line += " walls %d" % on
    def leash(self, r): self.line += " leash %.3f" % r
    def face(self, t): self.line += " face %d" % t
    def turn(self): self.line += " turn"
    def jump(self, h): self.line += " jump %.3f" % h
    def anim(self, n): self.line += " anim %d" % int(n)
    def attack(self, n): self.line += " attack %d" % int(n)
    def shoot(self, n, s, a): self.line += " shoot %s %.3f %.3f" % (n, s, a)
    def spawn(self, n, x, y): self.line += " spawn %s %.3f %.3f" % (n, x, y)
    def say(self, t): self.line += " say %s" % t
    def attack_own(self, n): self.line += " attack_own %d" % n
    def ext(self, i, a):   # (as vm_test.cpp: values from the frame, actions logged)
        if i < 32:
            return float((self.frame * (i + 3) + int(sum(a))) % 7)
        self.line += " ext %d" % i + "".join(" %.3f" % v for v in a)
        return 0.0


class _TimeHost(TestHost):
    @property
    def time_in_state(self):
        return self.tis

    @time_in_state.setter
    def time_in_state(self, t):
        self.tis = t


def python_trace(blob, frames):
    vm, h, out = ai.Vm(blob), _TimeHost(), []
    for h.frame in range(frames):
        h.line = ""
        vm.step(h)
        out.append("%d %d%s%s" % (h.frame, vm.state, h.line, "".join(" v%d=%.3f" % (i, v) for i, v in enumerate(vm.vars))))
    return out


def build():
    exe = os.path.join(tempfile.gettempdir(), "hodai_vm_test.exe")
    bat = os.path.join(tempfile.gettempdir(), "hodai_vm_test_build.cmd")
    vcvars = os.path.join(find_vs(), "VC", "Auxiliary", "Build", "vcvars64.bat")
    with open(bat, "w") as f:
        f.write('@echo off\r\ncall "%s" >nul\r\n"%s" -O2 -std=c++20 "%s" -o "%s"\r\n' % (vcvars, CLANG, os.path.join(HERE, "vm_test.cpp"), exe))
    r = subprocess.run(["cmd", "/c", bat], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("build failed:\n" + r.stdout + r.stderr)
    return exe


def main():
    exe = build()
    bad = 0
    for name, src in PROGRAMS.items():
        blob = ai.compile_script(src)[0]
        tmp = os.path.join(tempfile.gettempdir(), "hodai_%s.bin" % name)
        open(tmp, "wb").write(blob)
        frames = 900
        cpp = subprocess.run([exe, tmp, str(frames)], capture_output=True, text=True).stdout.splitlines()
        py = python_trace(blob, frames)
        diff = [(a, b) for a, b in zip(py, cpp) if a != b]
        if diff or len(cpp) != len(py):
            bad += 1
            print("DIFFER %s: first %s" % (name, diff[:1] or (len(py), len(cpp))))
        else:
            acts = sum(1 for l in py if len(l.split()) > 2)
            print("SAME   %s: %d frames, %d with actions" % (name, frames, acts))
    print("%d of %d programs agree" % (len(PROGRAMS) - bad, len(PROGRAMS)))
    return bad


if __name__ == "__main__":
    sys.exit(main())
