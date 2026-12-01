"""M3 differential testing: the AI compiled to PowerPC (aicomp) against the reference VM (hodlib/enemyai.Vm, the
specification hodai_vm.h follows), frame by frame.

Both run the same bytecode. The compiled side is the real XEX on our PowerPC interpreter (harness.Module), its
compiled ai_step called each frame the way the think calls it; the library's sensor and action routines (ailib: our
engine, tested on their own in selftest_m3) are replaced there by recorders, so this compares the compiler exactly:
control flow, expressions, variables, waits, every, goto, the stack, the frame's start and stop points. Sensor values
come from one oracle for both sides (the n-th sensor read of a frame gets the same value on both: any difference in
what runs shows up at once), random01 from one sequence, and time_in_state from each side's own clock. `%` runs the
library's real ai_fmod (pure: compared exactly with Python's %).

Compared after every frame: the actions in order with their arguments (bit for bit: NaN equals NaN), the state, the pc,
the frame count, time, entered, wait_until, every variable and every `every` timer.

  run(prog, frames, seed) -> (frames compared, problem or None, "budget" when the VM hit its 2000-instruction frame
                             budget mid-loop: the documented place where the two may differ, not compared further)
  run_budget(prog, frames, counters) the same past the frame budget (loops with no wait): loop counters compared by
                          bounds (the documented difference), everything else exactly; BUDGET_SCRIPT is its scenario
  gen_script(rnd)         a random HoD Script over the whole language minus projectiles
  presets()               the editor's presets that don't shoot (aicomp.compile refuses the others)
"""
import math
import random
import struct

from .. import enemyai as EA
from . import aicomp, ailib, guestlib, harness, xexwrite

BOX = (-9, -35, 9, 1)
BASE = 0x87B00000              # (tests only: never installed)
RESOURCE = "data/enemy/DLL_Aitst/p_aitst.opd"


def build(prog, name="DLL_Aitst", base=BASE):
    sp = guestlib.EnemySpec(name, [RESOURCE], [(1, 0, 1, 0)], body=(1, 0), gravity=True, think="ai", box=BOX, ai=prog)
    m, how = guestlib.build(sp)
    return xexwrite.write(m, base, name + ".dll")


def _same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        a, b = float(a), float(b)
        if a != a and b != b:
            return True
        return a == b and math.copysign(1.0, a) == math.copysign(1.0, b)
    return a == b


def _norm(a):
    return tuple(float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else x for x in a)


class Oracle:
    VALUES = (0.0, 1.0, -1.0, 2.0, 0.5, 100.0, 1e6, -0.0, 37.25, 250.0)

    def __init__(self, seed):
        self.seed = seed

    def sensor(self, frame, k, sid):
        r = random.Random("%d/%d/%d/%d" % (self.seed, frame, k, sid))
        c = r.random()
        if c < 0.35:
            return r.choice(self.VALUES)
        if c < 0.6:
            return float(r.randint(0, 400))
        if c < 0.995:
            return r.uniform(-500, 500)
        return math.nan

    def random01(self, frame, k):
        return random.Random("r%d/%d/%d" % (self.seed, frame, k)).randrange(65536) / 65536.0


class RefHost:
    def __init__(self, oracle, strings):
        self.o, self.strings = oracle, strings
        self.frame, self.k, self.kr, self.log = 0, 0, 0, []
        self.time_in_state = 0.0

    def begin(self, frame):
        self.frame, self.k, self.kr, self.log = frame, 0, 0, []

    def sensor(self, i):
        self.k += 1
        if i == 12:
            return self.time_in_state
        return self.o.sensor(self.frame, self.k, i)

    def random01(self):
        self.kr += 1
        return self.o.random01(self.frame, self.kr)

    def move(self, mode, speed): self.log.append(("move", mode, speed))
    def gravity(self, on): self.log.append(("gravity", 1 if on else 0))
    def walls(self, on): self.log.append(("walls", 1 if on else 0))
    def leash(self, r): self.log.append(("leash", r))
    def face(self, to): self.log.append(("face", to))
    def turn(self): self.log.append(("turn",))
    def jump(self, h): self.log.append(("jump", h))
    def anim(self, n): self.log.append(("anim", n))
    def attack(self, n): self.log.append(("attack", n))
    def say(self, text): self.log.append(("say", text))
    def shoot(self, *a): self.log.append(("shoot",) + a)
    def spawn(self, *a): self.log.append(("spawn",) + a)


def _to_index(v):
    return int(v) if 0 <= v < 1e6 else -1


class Compiled:
    """The compiled AI on the interpreter, its library's sensors and actions recorded."""

    def __init__(self, xex, info, prog, oracle):
        self.prog, self.o = prog, oracle
        self.sym = sym = info["symbols"]
        m = self.m = harness.Module(xex)
        cpu = self.cpu = m.cpu
        cpu.r[1] = harness.STACK - 0x100
        obj = cpu.call(m.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
        m.obj = self.obj = obj
        m.call(1)
        for s, a in harness.SERVICES.items():
            m.call(s, a)
        m.call(30, 0x00010007)
        m.call(2)
        self.frame, self.k, self.kr, self.log = 0, 0, 0, []
        for i in range(ailib.SENSORS):
            cpu.host[sym["ai_s%d" % i]] = self._sensor(i)
        cpu.host[sym["ai_random01"]] = self._random
        f1 = lambda c: c.f[1]   # noqa: E731
        r4 = lambda c: c.r[4] & 0xFFFFFFFF   # noqa: E731
        rec = {"ai_move": lambda c: ("move", r4(c), f1(c)), "ai_gravity": lambda c: ("gravity", 1 if r4(c) else 0),
               "ai_walls": lambda c: ("walls", 1 if r4(c) else 0), "ai_leash": lambda c: ("leash", f1(c)),
               "ai_face": lambda c: ("face", r4(c)), "ai_turn": lambda c: ("turn",),
               "ai_jump": lambda c: ("jump", f1(c)), "ai_anim": lambda c: ("anim", _to_index(f1(c))),
               "ai_attack": lambda c: ("attack", _to_index(f1(c))),
               "ai_say": lambda c: ("say", prog.strings[r4(c)])}
        for name, fn in rec.items():
            cpu.host[sym[name]] = (lambda fn: lambda c: self.log.append(fn(c)))(fn)
        self._call("ai_start")

    def _call(self, name):
        self.cpu.r[1] = harness.STACK - 0x100
        self.cpu.call(self.sym[name], self.obj, limit=5_000_000)

    def _sensor(self, i):
        def fn(cpu):
            self.k += 1
            if i == 12:
                v = self.f64(ailib.AI_TIME) - self.f64(ailib.AI_ENTERED)
            else:
                v = self.o.sensor(self.frame, self.k, i)
            cpu.f[1] = float(v)
        return fn

    def _random(self, cpu):
        self.kr += 1
        cpu.f[1] = self.o.random01(self.frame, self.kr)

    def f64(self, off):
        return struct.unpack(">d", self.m.mem.read(self.obj + off, 8))[0]

    def u32(self, off):
        return self.m.mem.u32(self.obj + off)

    def step(self, frame):
        self.frame, self.k, self.kr, self.log = frame, 0, 0, []
        self._call("ai_step")
        return self.log

    def state(self):
        p = self.prog
        return {"state": self.u32(ailib.AI_STATE), "pc": self.u32(ailib.AI_PC), "frame": self.u32(ailib.AI_FRAME),
                "time": self.f64(ailib.AI_TIME), "entered": self.f64(ailib.AI_ENTERED),
                "wait_until": self.f64(ailib.AI_WAIT),
                "vars": [self.f64(ailib.AI_VARS + 8 * i) for i in range(p.nvars)],
                "last": [self.f64(ailib.AI_VARS + 8 * (p.nvars + i)) for i in range(p.neverys)]}


def _vm_state(vm):
    return {"state": vm.state, "pc": vm.pc, "frame": vm.frame, "time": vm.time, "entered": vm.entered,
            "wait_until": vm.wait_until, "vars": list(vm.vars), "last": list(vm.last)}


def run(prog, frames=600, seed=1, xex=None):
    """-> (frames compared, problem or None, note)."""
    if xex is None:
        xex, info = build(prog)
    else:
        xex, info = xex
    o = Oracle(seed)
    ours = Compiled(xex, info, prog, o)
    vm = EA.Vm(prog.blob)
    host = RefHost(o, prog.strings)
    resume = set(prog.resume)
    for fr in range(1, frames + 1):
        host.begin(fr)
        vm.step(host)
        got = ours.step(fr)
        if vm.pc not in resume:
            return fr, None, "budget"
        a = [_norm(x) for x in host.log]
        b = [_norm(x) for x in got]
        if len(a) != len(b) or not all(len(x) == len(y) and all(_same(p, q) for p, q in zip(x, y)) for x, y in zip(a, b)):
            return fr, "frame %d actions: VM %r, compiled %r" % (fr, a[:8], b[:8]), None
        sv, so = _vm_state(vm), ours.state()
        for k in sv:
            x, y = sv[k], so[k]
            ok = (len(x) == len(y) and all(_same(p, q) for p, q in zip(x, y))) if isinstance(x, list) else _same(x, y)
            if not ok:
                return fr, "frame %d %s: VM %r, compiled %r" % (fr, k, x, y), None
    return frames, None, None


BUDGET_SCRIPT = """state a:
    n = n + 1
    i = 0
    while i < 1000:
        i = i + 1
    say "done"
    wait 0.5
    goto b
state b:
    m = m + 1
    while 1:
        k = k + 1
"""


def run_budget(prog, frames, counters, seed=1, xex=None):
    """The frame budget compared: prog's loops have no wait, so the VM stops them after 2000 instructions, mid-iteration,
    and the compiled code at its loop head once 2000 are counted (the documented difference). Both run the same
    instruction stream (the loops read no sensors), the compiled one a longer prefix of it each frame. Checked after
    every frame: actions, state, frame, time, entered, wait_until, every timers and the variables not in `counters`
    exactly; the pc when the VM is at a resume point; each counter (variable index) never behind the VM and ahead by at
    most one per frame so far (under one iteration a frame). -> (frames compared, problem or None, final VM state,
    final compiled state)."""
    if xex is None:
        xex, info = build(prog)
    else:
        xex, info = xex
    o = Oracle(seed)
    ours = Compiled(xex, info, prog, o)
    vm = EA.Vm(prog.blob)
    host = RefHost(o, prog.strings)
    resume = set(prog.resume)
    sv = so = None
    for fr in range(1, frames + 1):
        host.begin(fr)
        vm.step(host)
        got = ours.step(fr)
        a = [_norm(x) for x in host.log]
        b = [_norm(x) for x in got]
        if len(a) != len(b) or not all(len(x) == len(y) and all(_same(p, q) for p, q in zip(x, y)) for x, y in zip(a, b)):
            return fr, "frame %d actions: VM %r, compiled %r" % (fr, a[:8], b[:8]), sv, so
        sv, so = _vm_state(vm), ours.state()
        keys = [k for k in sv if k not in ("pc", "vars")] + (["pc"] if vm.pc in resume else [])
        for k in keys:
            x, y = sv[k], so[k]
            ok = (len(x) == len(y) and all(_same(p, q) for p, q in zip(x, y))) if isinstance(x, list) else _same(x, y)
            if not ok:
                return fr, "frame %d %s: VM %r, compiled %r" % (fr, k, x, y), sv, so
        for i, (x, y) in enumerate(zip(sv["vars"], so["vars"])):
            if i in counters:
                if not 0 <= y - x <= fr:
                    return fr, "frame %d counter v%d: VM %r, compiled %r (allowed 0..%d ahead)" % (fr, i, x, y, fr), sv, so
            elif not _same(x, y):
                return fr, "frame %d v%d: VM %r, compiled %r" % (fr, i, x, y), sv, so
    return frames, None, sv, so


# ---------------------------------------------------------------------- inputs
def presets():
    """[(id, Program)] of the presets an own enemy can run (no projectiles), and [(id, why)] of the refused ones."""
    ok, refused = [], []
    for pid, (_, ai, _) in EA.PRESETS.items():
        try:
            ok.append((pid, aicomp.compile(dict(ai, mode="replace"))))
        except EA.ScriptError as e:
            refused.append((pid, str(e)))
    return ok, refused


SENS = ["distance(player)", "distance(home)", "dx(player)", "dx(home)", "dy(player)", "dy(home)", "facing_player",
        "on_ground", "wall_ahead", "ledge_ahead", "hp", "hp_percent", "time_in_state", "anim_done", "players"]


def gen_script(rnd, states=None):
    """A random HoD Script: 1-5 states, every statement kind but projectiles; loops are bounded (a counter) so no
    frame reaches the VM's budget."""
    ns = states or rnd.randint(1, 5)
    names = ["s%d" % i for i in range(ns)]
    vars_ = ["v%d" % i for i in range(rnd.randint(1, 5))]
    loopc = [0]

    def num():
        c = rnd.random()
        if c < 0.5:
            return "%d" % rnd.randint(0, 300)
        if c < 0.8:
            return ("%.3f" % rnd.uniform(0, 50)).rstrip("0").rstrip(".") or "0"
        return rnd.choice(["0", "1", "0.5", "2", "100", "0.25"])

    def expr(d=0):
        c = rnd.random()
        if d >= 3 or c < 0.25:
            return rnd.choice([num, lambda: rnd.choice(vars_), lambda: rnd.choice(SENS)])()
        if c < 0.55:
            op = rnd.choice(["+", "-", "*", "/", "%", "<", "<=", ">", ">=", "==", "!=", "and", "or"])
            return "(%s %s %s)" % (expr(d + 1), op, expr(d + 1))
        if c < 0.65:
            return "(not %s)" % expr(d + 1)
        if c < 0.72:
            return "-%s" % expr(d + 1)
        f = rnd.choice(["chance", "random", "abs", "min", "max"])
        if f in ("chance", "abs"):
            return "%s(%s)" % (f, expr(d + 1))
        return "%s(%s, %s)" % (f, expr(d + 1), expr(d + 1))

    def action():
        a = rnd.choice(["move", "move", "gravity", "walls", "leash", "face", "turn", "jump", "anim", "attack", "say"])
        if a == "move":
            mode = rnd.choice(["stop", "toward player", "away player", "forward", "home", "patrol", "fly toward player",
                               "hover"])
            return "move stop" if mode == "stop" else "move %s %s" % (mode, expr(2))
        if a in ("gravity", "walls"):
            return "%s %s" % (a, rnd.choice(["on", "off"]))
        if a == "face":
            return "face %s" % rnd.choice(["player", "left", "right", "away"])
        if a == "turn":
            return "turn"
        if a == "say":
            return 'say "%s"' % rnd.choice(["hi", "chase", "home", "x y"])
        return "%s %s" % (a, expr(2))

    def block(ind, depth, budget):
        out = []
        for _ in range(rnd.randint(1, 4)):
            c = rnd.random()
            sp = " " * ind
            if depth < 2 and c < 0.15:
                out.append(sp + "if %s:" % expr())
                out += block(ind + 4, depth + 1, budget)
                for _ in range(rnd.randint(0, 2)):
                    out.append(sp + "elif %s:" % expr())
                    out += block(ind + 4, depth + 1, budget)
                if rnd.random() < 0.5:
                    out.append(sp + "else:")
                    out += block(ind + 4, depth + 1, budget)
            elif depth < 2 and c < 0.22:
                out.append(sp + "every %s:" % rnd.choice(["0", "0.5", "1", "2.5", expr(2)]))
                out += block(ind + 4, depth + 1, budget)
            elif depth < 1 and c < 0.28 and budget:
                loopc[0] += 1
                v = "i%d" % loopc[0]
                out.append(sp + "%s = 0" % v)
                out.append(sp + "while %s < %d:" % (v, rnd.randint(0, 6)))
                out += block(ind + 4, depth + 1, False)
                out.append(sp + "    %s = %s + 1" % (v, v))
            elif c < 0.45:
                out.append(sp + "%s = %s" % (rnd.choice(vars_), expr()))
            elif c < 0.55:
                out.append(sp + "wait %s" % rnd.choice(["0", "0.1", "0.25", "0.5", expr(2)]))
            elif c < 0.6:
                out.append(sp + "goto %s" % rnd.choice(names))
            elif c < 0.62:
                out.append(sp + "stop")
            else:
                out.append(sp + action())
        return out
    lines = []
    for n in names:
        lines.append("state %s:" % n)
        lines += block(4, 0, True)
    return "\n".join(lines) + "\n"
