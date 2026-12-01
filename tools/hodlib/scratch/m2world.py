"""M2 offline world: a moving from-scratch enemy's real XEX driven the way the exe's stand-in drives it
(docs/research/enemy_contract.json), in a room run with the game's own rules (hodlib/aiscenarios.py: the exe's cell,
floor and wall queries on a 16 px grid, sub_82243B90's points from a box, sub_82243EA8's grounded step; the gravity and
step cap of sub_82243EA8 / sub_82241F10 as hodai_game.h has them). No recompiler, no game.

One frame, in the exe's order (contract meta "per_frame"): the base update integrates (pos += vel * dt, the step at
most 8 * dt * 59.94 px); the think wrapper pushes the state (s122 position, s123 velocity, s163 gravity, s160 airborne,
s132 facing; gated by s302), calls s7(dt) and pulls it back (s128 position, s129 velocity, s165 gravity, s33 dead, the
box mailbox s74 / s73, the parts: animation restarts +28, flip +48); then, while the enemy has a box, sub_82243EA8:
the wall push, the feet and slopes, and gravity in the air (vy += k*600*dt + k*0.4*t^2, landing zeroes vy).

The exe's services the module calls are host functions over the room: CellCodeAt 0x823C2178, the wall tests 0x8225B080
(left) / 0x8225B0C8 (right), the floor test 0x8225B150, RandInt 0x825C08C8 (a seeded generator); any other service is
an error (a moving enemy needs no more).

  World(xex, room, x, y, face).run(frames) -> [Frame state]           (see Frame)
  probes_vs_model(xex, rooms)                                         the module's own wall / ledge routines against
                                                                     aiscenarios.wall_ahead / ledge_ahead
"""
import math
import random
import struct

from .. import aiscenarios as A
from . import harness, walker
from .harness import HarnessError, Module, _need
from .ppcsim import MASK64, s32

STEP_CAP = 8 * 59.94          # px/s: sub_82241F10
GRAVITY, GRAVITY_T2 = 600.0, 0.5 * 0.8
SCRATCH = 0x7F000600          # (the push / pull pointers' buffers)
DT = 1.0 / 60


class Frame:
    __slots__ = ("n", "x", "y", "vx", "vy", "air", "dir", "state", "anim", "flip", "turns", "pauses", "grounded")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))

    def __repr__(self):
        return "f%d x=%.1f y=%.1f vx=%.1f vy=%.1f dir=%s st=%s anim=%s flip=%s air=%s" % (
            self.n, self.x, self.y, self.vx, self.vy, self.dir, self.state, self.anim, self.flip, self.air)


class World:
    def __init__(self, xex, room, x, y, face=-1, seed=7, k=1.0):
        self.g = room if isinstance(room, A.Grid) else A.grid_of(room)
        self.m = m = Module(xex)
        self.rng = random.Random(seed)
        self.k = k
        cpu = m.cpu
        cpu.host[0x823C2178] = self._cell
        cpu.host[0x8225B080] = lambda c: self._wall(c, False)
        cpu.host[0x8225B0C8] = lambda c: self._wall(c, True)
        cpu.host[0x8225B150] = self._floor
        cpu.host[0x825C08C8] = self._randint
        self.calls = {"cell": 0, "wall": 0, "floor": 0, "rand": 0}
        self.x, self.y, self.vx, self.vy = float(x), float(y), 0.0, 0.0
        self.face = float(face)
        self.grav = 0              # exe +285
        self.points = None         # (walls, feet) once the box was registered (+293)
        self.airtime = 0.0
        self.anim, self.flip, self.restarts = None, 0, 0
        self.n = 0
        self.dead = False
        self._create()

    # ------------------------------------------------------------------ the exe's services over the room
    def _cell(self, cpu):
        self.calls["cell"] += 1
        cpu.r[3] = self.g.cell(s32(cpu.r[3]), s32(cpu.r[4])) & MASK64

    def _wall(self, cpu, right):
        self.calls["wall"] += 1
        _need(s32(cpu.r[5]) == 0, "a wall test with r5 != 0")
        cpu.r[3] = self.g.wall(s32(cpu.r[3]), s32(cpu.r[4]), right) & MASK64

    def _floor(self, cpu):
        self.calls["floor"] += 1
        cpu.r[3] = self.g.floor_q(s32(cpu.r[3]), s32(cpu.r[4])) & MASK64

    def _randint(self, cpu):
        self.calls["rand"] += 1
        lo, hi = s32(cpu.r[3]), s32(cpu.r[4])
        _need(s32(cpu.r[5]) == 0x00010007, "RandInt without the object's channel (+17404)")
        cpu.r[3] = (self.rng.randrange(lo, hi) if hi > lo else lo) & MASK64

    # ------------------------------------------------------------------ the stand-in
    def _f2(self, a, b):
        self.m.mem.wf32(SCRATCH, a)
        self.m.mem.wf32(SCRATCH + 4, b)
        return SCRATCH, SCRATCH + 4

    def _r2(self):
        return self.m.mem.f32(SCRATCH), self.m.mem.f32(SCRATCH + 4)

    def _create(self):
        m = self.m
        m.cpu.r[1] = harness.STACK - 0x100
        obj = m.cpu.call(m.export1, 0x82441500, 0x8245BE70) & 0xFFFFFFFF
        _need(obj in m.heap.live, "export 1 returned no object")
        m.obj = obj
        m.call(1)
        for s, a in harness.SERVICES.items():
            m.call(s, a)
        m.call(30, 0x00010007)
        m.call(4, 0)
        m.call(89, 0)
        self._push()
        for s, v in zip(range(137, 146), (0.0, 30.0, 30.0, 12.0, 12.0, 0.0, 0.0, 0.0, 1.0)):
            m.call(s, fargs=(v,))
        m.call(2)
        self._pull()
        lo, hi = self._f2(self.x - 64, self.y - 64)
        m.mem.wf32(SCRATCH + 8, self.x + 64)
        m.mem.wf32(SCRATCH + 12, self.y + 64)
        m.call(82, lo, SCRATCH + 8)
        self._push()
        m.call(3)
        self._pull()

    def on_ground(self):
        if not self.points:
            return self.g.floor_q(int(self.x), int(self.y) + 1) < 0
        return A.on_ground(self.g, self.x, self.y, self.points[1])

    def _push(self):
        m = self.m
        m.call(122, *self._f2(self.x, self.y))
        m.call(123, *self._f2(self.vx, self.vy))
        m.call(125, *self._f2(0.0, 0.0))
        m.call(132, *self._f2(self.face, 0.0))
        m.call(163, self.grav)
        m.call(160, 0 if self.on_ground() else 1)
        m.call(34, 1 if self.dead else 0)

    def _pull(self):
        m = self.m
        m.call(128, *self._f2(0, 0))
        self.x, self.y = self._r2()
        m.call(129, *self._f2(0, 0))
        self.vx, self.vy = self._r2()
        self.grav = m.call(165) & 0xFF
        box = harness.take_box(m)
        if box is not None:
            l, t, r, b = box
            _, walls, feet = A.box_points(l, t, r, b)
            _need((list(walls), list(feet)) == tuple(map(list, walker.box_points(l, t, r, b))),
                  "walker.box_points differs from the game's (aiscenarios)")
            self.points = (walls, feet)
            self.box = box
        if m.call(76) & 0xFF:      # +689: all collision off
            m.call(75, 0)
            self.points = None
        # the parts pull: animation restarts and the flip of the body part
        p = m.part(1, 0)
        if m.mem.u8(p + 28):
            self.anim = m.mem.u32(p)
            self.restarts += 1
            m.mem.w8(p + 28, 0)
        elif self.anim is None:
            self.anim = m.mem.u32(p)
        self.flip = m.mem.u32(p + 48)

    def frame(self, dt=DT):
        m = self.m
        # the base update: pos += vel * dt, the step capped (sub_82241F10)
        sx, sy = self.vx * dt, self.vy * dt
        L = math.hypot(sx, sy)
        lim = STEP_CAP * dt
        if L > lim:
            sx, sy = sx / L * lim, sy / L * lim
        self.x += sx
        self.y += sy
        # the think wrapper
        self._push()
        m.call(7, fargs=(dt,))
        self._pull()
        # sub_82243EA8 while it has a box: walls, feet, slopes; gravity in the air
        grounded = None
        if self.points:
            walls, feet = self.points
            self.x, self.y, grounded, _ = A.ground_step(self.g, self.x, self.y, sx, self.vy, feet, walls)
            if grounded and self.vy >= 0:
                self.vy, self.airtime = 0.0, 0.0
            elif not grounded and self.grav:
                self.airtime += dt
                self.vy += self.k * GRAVITY * dt + self.k * GRAVITY_T2 * self.airtime ** 2
        self.n += 1
        return Frame(n=self.n, x=self.x, y=self.y, vx=self.vx, vy=self.vy, air=not self.on_ground(),
                     dir=s32(m.u32(walker.F_DIR)), state=m.u32(walker.F_STATE), anim=self.anim, flip=self.flip,
                     turns=m.u32(walker.F_TURNS), pauses=m.u32(walker.F_PAUSES), grounded=grounded)

    def run(self, frames):
        return [self.frame() for _ in range(frames)]

    def die(self):
        """The exe's kill: s34 dying, s32 OnDied, the pull."""
        self.dead = True
        self._push()
        self.m.call(32, 0xFFFFFFFF)
        self._pull()

    def release(self):
        self.m.call(10)
        _need(not self.m.heap.live, "%d blocks left after s10" % len(self.m.heap.live))


def no_stage_services():
    """The exe's map services and RandInt as they answer with no stage loaded (everything free, 0; RandInt its
    minimum), for harness.run's life cycle of a moving enemy."""
    def zero(cpu):
        cpu.r[3] = 0

    def lo(cpu):
        cpu.r[3] = cpu.r[3] & MASK64
    return {0x823C2178: zero, 0x8225B080: zero, 0x8225B0C8: zero, 0x8225B150: zero, 0x825C08C8: lo}


# ---------------------------------------------------------------------- the module's probes against the model
def probes_vs_model(xex, symbols, rooms, samples=400, seed=5):
    """Call the module's m2_wall_ahead / m2_ledge_ahead directly (object state set as the exe pushes it) at random
    positions on and near the floors of each room, both ways, and compare with aiscenarios.wall_ahead / ledge_ahead
    (the Python port of hodai_game.h the AI preview uses). -> (compared, [mismatch])."""
    rnd = random.Random(seed)
    out, n = [], 0
    for name, room in rooms:
        w = World(xex, room, room["enemy"]["x"], room["enemy"]["floor"] - 1)
        m, g = w.m, w.g
        walls, feet = w.points
        for _ in range(samples):
            x = rnd.uniform(24, g.w * 16 - 24)
            top = g.surface(int(x), rnd.choice((0, g.surface(int(x)) - 64)))
            y = top - 1 + rnd.choice((0, 0, 0, -rnd.uniform(0, 12), rnd.uniform(0, 6)))
            vy = rnd.choice((0.0, 0.0, -50.0, 80.0))
            standing = A.on_ground(g, x, y, feet)
            m.mem.wf32(m.obj + 164, x)
            m.mem.wf32(m.obj + 168, y)
            m.mem.wf32(m.obj + 176, vy)
            m.mem.w8(m.obj + 67, 0 if standing else 1)
            for d in (-1, 1):
                m.cpu.r[1] = harness.STACK - 0x100
                got_w = m.cpu.call(symbols["m2_wall_ahead"], m.obj, d & MASK64) & 0xFF
                m.cpu.r[1] = harness.STACK - 0x100
                got_l = m.cpu.call(symbols["m2_ledge_ahead"], m.obj, d & MASK64) & 0xFF
                want_w = A.wall_ahead(g, x, y, d, walls, feet)
                want_l = A.ledge_ahead(g, x, y, d, feet, standing, rising=not standing and vy < 0)
                n += 1
                if bool(got_w) != want_w or bool(got_l) != want_l:
                    out.append("%s x=%.2f y=%.2f d=%d vy=%g stand=%s: wall %d/%d ledge %d/%d" % (
                        name, x, y, d, vy, standing, got_w, want_w, got_l, want_l))
    return n, out
