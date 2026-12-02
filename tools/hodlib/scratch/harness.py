"""Drive an enemy module the way the exe's stand-in does (docs/research/enemy_contract.json), offline, on our PowerPC
interpreter: the real XEX we wrote, its real guest code, no recompiler and no game.

run(xex, expect) plays a placed enemy's life: export 1 with the exe's allocate/free; s1; the service setters (first
non-null wins, s30 only while -1); the placement value (s4); the init push (s89 spawn number, s146 resistances, the
phase-9 pushes gated by s302), Init (s2), and the pull the exe does after it (each part's resource path through s92,
its animation and mode, the attack descriptor, the boss and sound-bank queries); activation (s82, s3); frames
(parts pushed with s172, s5, the shape iterators and s107, s6, the probe results, s7, the queues drained, s99/s100);
a hit (s31) and the death (s34, s32: its body part is hidden); Release (s10), after which every block the module took
from the exe's allocator must be freed, the object included. Each step's expectations raise HarnessError.

compare_library(xex, reference_image, reference_base, contract) runs every generated accessor next to a reference
library's body for the same slot (random object state and arguments, same results and memory required): a
differential test of the generator against the semantics it was written from.
"""
import random
import struct

from . import guestlib, xexcheck
from .ppcsim import CPU, Heap, Memory, SimError

STACK, STACK_SIZE = 0x70000000, 0x100000
SERVICES = {27: 0x825C0818, 28: 0x825C08C8, 29: 0x825C0958, 108: 0x823C2148, 109: 0x823C2178, 110: 0x8225B080,
            111: 0x8225B0C8, 112: 0x8225B110, 113: 0x8225B150, 291: 0x8225ABA0, 292: 0x8225AE50, 301: 0x8225AEC8}


PART_PADDING = (45, 46, 47, 103, 106, 107, 108, 109, 110, 111)


class HarnessError(AssertionError):
    pass


def _need(cond, what):
    if not cond:
        raise HarnessError(what)


class Module:
    """A loaded XEX on the interpreter: its image mapped at its base, a stack, the exe's heap and services."""

    def __init__(self, xex):
        info = xexcheck.parse(xex)
        self.base, self.size = info["base"], info["image_size"]
        self.mem = Memory()
        self.mem.map(self.base, self.size, info["image"])
        self.mem.map(STACK - STACK_SIZE, STACK_SIZE + 0x1000)
        self.mem.map(0x7F000000, 0x10000)      # (scratch buffers for out-pointer arguments)
        self.heap = Heap(self.mem)
        self.cpu = CPU(self.mem)
        self.cpu.host[guestlib.EXE_ALLOCATE] = self.heap.allocate
        self.cpu.host[guestlib.EXE_FREE] = self.heap.free
        for s, a in SERVICES.items():
            self.cpu.host[a] = self._service_called
        self.export1 = xexcheck.export1(info)
        self.obj = None
        self.calls = {}

    def _service_called(self, cpu):
        raise HarnessError("the module called an exe service at %08X (a static dummy never should)" % cpu.pc)

    def slot_addr(self, s, obj=None):
        vt = self.mem.u32(obj or self.obj)
        return self.mem.u32(vt + 4 * s)

    def call(self, s, *args, fargs=()):
        self.cpu.r[1] = STACK - 0x100
        self.calls[s] = self.calls.get(s, 0) + 1
        return self.cpu.call(self.slot_addr(s), self.obj, *args, fargs=fargs)

    def callf(self, s, *args):
        self.call(s, *args)
        return self.cpu.f[1]

    def u8(self, off): return self.mem.u8(self.obj + off)
    def u16(self, off): return self.mem.u16(self.obj + off)
    def u32(self, off): return self.mem.u32(self.obj + off)
    def f32(self, off): return self.mem.f32(self.obj + off)

    def part(self, lst, i):
        first = self.u32(guestlib.LIST_OFF[lst] + 4)
        return first + guestlib.PART * i


def take_box(m):
    """The exe's pull of the box mailbox (mask 0x20000): +688 pending -> s73 takes it (clears the byte, returns &+668)
    -> the rectangle (l, t, r, b), or None when nothing is pending."""
    if not m.call(74) & 0xFF:
        return None
    p = m.call(73) & 0xFFFFFFFF
    _need(p == m.obj + 668 and m.call(74) & 0xFF == 0, "s73 did not take the box")
    return tuple(struct.unpack(">4i", m.mem.read(p, 16)))


def run(xex, expect, frames=8, log=None, services=None):
    """Play an enemy's life on the module; expect: {"name", "resources": [path], "parts": [(list, anim, mode, res)],
    "body": (list, i) or None, "hide_on_death": bool, "box": (l, t, r, b) (M2: the box Init and s3 ask for),
    "sound_bank": its s103 answer (own sounds; then its s94 / s95 queues are drained after each think into
    report["sounds"])}.
    services: {exe address: host function} for the exe's services a moving enemy calls (M2). -> a report dict."""
    say = log or (lambda *_: None)
    m = Module(xex)
    for a, fn in (services or {}).items():
        m.cpu.host[a] = fn
    rep = {"steps": []}
    sounds_heard = rep.setdefault("sounds", [])   # (own sounds: (s94 cue name | s95 id) drained after each think)
    cpu = m.cpu
    cpu.r[1] = STACK - 0x100
    obj = cpu.call(m.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
    _need(obj and obj in m.heap.live, "export 1 returned no object from the exe's allocator")
    _need(m.heap.live[obj] >= guestlib.BASE_SIZE, "the object is smaller than the base class")
    m.obj = obj
    rep["object"], rep["object_size"] = obj, m.heap.live[obj]
    # base state (contract initial_state)
    _need(m.mem.cstr(m.u32(56)) == expect["name"], "+56 is not the name")
    _need(m.f32(20) == -1.0 and m.f32(564) == 1.0 and m.f32(17388) == 100.0, "base floats wrong")
    for off in (52, 17404, 17452, 17532, 17596):
        _need(m.u32(off) == 0xFFFFFFFF, "+%d is not -1" % off)
    for k in range(6):
        _need(m.u32(17568 + 4 * k) == 0xFFFFFFFF, "sync mask %d is not -1" % k)
    _need(m.u8(484) == 1, "+484 (use descriptors) is not 1")
    _need(m.u32(17380) == obj + 740 and m.u32(17384) == obj + 9060, "sprite-layer pointers wrong")
    ones = sum(m.u8(9060 + t * 1040 + e * 64 + 72) for t in range(8) for e in range(16))
    _need(ones == 128, "the 128 table bytes are not 1 (%d)" % ones)
    for v in guestlib.VECTORS + tuple(guestlib.LIST_OFF.values()):
        _need(m.u32(v + 4) == m.u32(v + 8) == m.u32(v + 12) == 0, "vector +%d not empty" % v)
    _need(m.u8(64) == 0 and m.u8(61) == int(bool(expect.get("boss"))) and m.u8(553) == 0, "dead/boss/gravity wrong")
    rep["steps"].append("factory + base state")
    say("factory: object %08X, %d bytes" % (obj, rep["object_size"]))
    # creation
    m.call(1)
    for s, a in SERVICES.items():
        m.call(s, a)
        m.call(s, 0x12345678)   # (first non-null wins)
    for s, a in SERVICES.items():
        off = {27: 17392, 28: 17396, 29: 17400, 108: 72, 109: 76, 110: 80, 111: 84, 112: 88, 113: 92, 291: 17524,
               292: 17528, 301: 17564}[s]
        _need(m.u32(off) == a, "service setter s%d did not keep the first pointer" % s)
    m.call(30, 0x00010007)
    m.call(30, 0x00020009)
    _need(m.u32(17404) == 0x00010007, "s30 overwrote the random key")
    _need(m.call(12) & 0xFF == int(bool(expect.get("boss"))), "s12's boss answer")
    m.call(4, 0)
    rep["steps"].append("creation: s1, services, s30, s12, s4")
    # init push (phase 9) and Init
    m.call(89, 3)
    _need(m.u16(17420) == 3, "s89 spawn number")
    res = bytes(range(1, 23))
    r4, r5 = struct.unpack(">QQ", res[:16])
    r6 = struct.unpack(">Q", res[16:] + b"\0\0")[0]
    m.call(146, r4, r5, r6)
    _need(m.mem.read(obj + 520, 22) == res and m.u8(542) == 0, "s146 resistances")
    out = 0x7F000000
    m.mem.write(out, bytes(32))
    cpu.r[1] = STACK - 0x100
    cpu.call(m.slot_addr(158), out, obj)
    _need(m.mem.read(out, 22) == res, "s158 resistances back")
    for ph in (9,):
        for bit in (1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x4000, 0x10000, 0x100000):
            _need(m.call(302, ph, bit) & 0xFF == 1, "s302(%d, %#x) should sync" % (ph, bit))
    for ph in (6, 7, 8, 10, 99):
        _need(m.call(302, ph, 2) & 0xFF == 0, "s302(%d) should not sync" % ph)
    xs = 0x7F000100
    m.mem.wf32(xs, 400.0)
    m.mem.wf32(xs + 4, 735.0)
    m.call(122, xs, xs + 4)
    _need(m.f32(164) == 400.0 and m.f32(168) == 735.0, "s122 position")
    for s, v in zip(range(137, 146), (0.0, 80.0, 80.0, 12.0, 5.0, 6.0, 0.0, 0.0, 1.0)):
        m.call(s, fargs=(v,))
    _need(m.f32(488) == 80.0 and m.f32(492) == 80.0, "stats push")
    m.call(41, 2)
    m.call(43, 2)
    m.call(34, 0)
    m.call(2)
    rep["steps"].append("init push + Init")
    # the exe's pull after Init: parts -> sprites
    n1 = m.call(259) & 0xFFFFFFFF
    n2 = m.call(288) & 0xFFFFFFFF
    want1 = [p for p in expect["parts"] if p[0] == 1]
    want2 = [p for p in expect["parts"] if p[0] == 2]
    _need(n1 == len(want1) and n2 == len(want2), "part counts %d/%d, expected %d/%d" % (n1, n2, len(want1), len(want2)))
    for i, (_, anim, mode, resi) in enumerate(want1):
        r = m.call(246, i) & 0xFFFFFFFF
        _need(r == resi, "part %d resource index" % i)
        p = m.call(92, r) & 0xFFFFFFFF
        _need(p, "s92(%d) returned no path" % r)
        _need(m.mem.cstr(p) == expect["resources"][r], "s92 path %r" % m.mem.cstr(p))
        _need(m.call(228, i) & 0xFFFFFFFF == anim, "part %d animation" % i)
        _need(m.call(232, i) & 0xFF == mode, "part %d mode" % i)
        _need(m.call(235, i) & 0xFF == 1, "part %d not visible" % i)
        _need(m.call(252, i) & 0xFF == 1, "part %d +42 (package path) not 1" % i)
        _need(m.call(174, i) & 0xFF == 0, "part %d mirrors hitboxes" % i)
        _need(m.callf(241, i) == 1.0 and m.callf(242, i) == 1.0, "part %d scale" % i)
        _need(m.call(245, i) & 0xFFFFFFFF == 3 and m.call(176, i) & 0xFFFF == 0xFFFF, "part %d defaults" % i)
    _need(m.call(92, len(expect["resources"])) & 0xFFFFFFFF == 0, "s92 past the list must return 0")
    d = m.call(80) & 0xFFFFFFFF
    _need(d == obj + 17452, "s80 descriptor pointer")
    if expect.get("body"):
        lst, i = expect["body"]
        _need(m.mem.u32(d + 4) == i and (m.mem.u8(d + 8) != 0) == (lst == 1) and m.mem.u8(d + 28) == 0,
              "attack descriptor (part, list, enabled)")
        _need(m.mem.f32(d + 20) == 80.0 and m.mem.f32(d + 24) == 80.0, "descriptor HP")
    _need(m.call(40) & 0xFF == 1, "s40 use descriptors")
    _need(m.call(148) & 0xFFFFFFFF == expect.get("attack_flags", 0), "s148 attack flags")
    _need(m.call(78) & 0xFF == 0, "s78 extra descriptors")
    sb = m.call(103) & 0xFFFFFFFF   # (own sounds: its bank's name, expect "sound_bank"; else 0)
    _need((m.mem.cstr(sb) if sb else None) == expect.get("sound_bank"), "s103 sound bank")
    _need(m.call(165) & 0xFF == int(expect.get("gravity", False)), "s165 gravity")
    _need(take_box(m) == (tuple(expect["box"]) if expect.get("box") else None), "the box asked for in Init")
    m.call(15, 1)
    rep["steps"].append("pull after Init: parts, paths, descriptor")
    # activation
    lo, hi = 0x7F000200, 0x7F000208
    m.mem.wf32(lo, 10.0)
    m.mem.wf32(lo + 4, 20.0)
    m.mem.wf32(hi, 30.0)
    m.mem.wf32(hi + 4, 40.0)
    m.call(82, lo, hi)
    _need(m.u8(17504) == 1 and m.f32(17516) == 30.0, "s82 patrol box")
    m.call(3)
    _need(take_box(m) == (tuple(expect["box"]) if expect.get("box") and expect.get("box_on_activate", True) else None),
          "the box asked for in s3")
    rep["steps"].append("activation")
    # frames
    shape = 0x7F000400
    for k in range(frames):
        for i in range(n1):
            m.call(172, i, 0, 1, 0x1000 + k, k % 2, k & 1, k * 5)
            _need(m.u8(41 + 0) == m.u8(41) and m.mem.u8(m.part(1, i) + 41) == 1, "s172 visible")
            _need(m.mem.u32(m.part(1, i) + 12) == k * 5, "s172 frame time")
        m.call(5, fargs=(1 / 60,))
        for s in (104, 105, 106):
            _need(m.call(s, shape) & 0xFF == 0, "s%d popped a shape from an empty list" % s)
        m.call(107)
        m.call(6, fargs=(1 / 60,))
        for s in (47, 48, 49, 50):
            m.mem.w32(0x7F000300, 7)
            m.call(s, 0x7F000300)
        m.call(44, 0)
        _need(m.call(24) & 0xFFFFFFFF == obj + 740, "s24 block")
        _need(m.call(295) & 0xFFFFFFFF == 0xFFFFFFFF, "s295 link handle")
        m.call(299, 0xFFFFFFFF)
        m.call(7, fargs=(1 / 60,))
        for s in (21, 23, 94, 95, 96, 97, 114, 115, 116, 117, 118, 119, 120, 79, 298):
            v = m.call(s) & 0xFFFFFFFF
            if s in (94, 95) and expect.get("sound_bank") is not None:   # (own sounds: drained as the exe does)
                _need(v == obj + {94: 252, 95: 236}[s], "s%d queue address" % s)
                for r in range(m.mem.u32(v + 4), m.mem.u32(v + 8), 12):
                    sounds_heard.append((s, m.mem.cstr(m.mem.u32(r)) if s == 94 else m.mem.u32(r)))
                m.call(99 if s == 94 else 100)
            _need(m.mem.u32(v + 4) == m.mem.u32(v + 8), "queue s%d not empty after think" % s)
        _need(m.call(22) & 0xFFFFFFFF == 0xFFFFFFFF, "s22 voice request")
        _need(m.call(33) & 0xFF == 0, "s33 dead after a frame")
        for s in (66, 68, 70, 72, 74):
            _need(m.call(s) & 0xFF == 0, "mailbox pending s%d" % s)
        m.call(99)
        m.call(100)
        xo, yo = 0x7F000500, 0x7F000504
        m.call(128, xo, yo)
        _need(m.mem.f32(xo) == 400.0, "s128 position")
        m.call(129, xo, yo)
    rep["steps"].append("%d frames" % frames)
    # damage, death
    m.call(31, 0x55)
    m.call(149 + 1)
    m.call(34, 1)
    m.call(32, 0xFFFFFFFF)
    if expect.get("hide_on_death") and expect.get("body"):
        lst, i = expect["body"]
        _need(m.call(235 if lst == 1 else 267, i) & 0xFF == 0, "the body part is still visible after death")
    rep["steps"].append("hit + death")
    # release
    allocs = m.heap.allocs
    m.call(10)
    _need(obj not in m.heap.live, "s10 did not free the object")
    _need(not m.heap.live, "%d blocks left after s10 (leak)" % len(m.heap.live))
    rep["steps"].append("release: %d blocks taken, all freed" % allocs)
    rep["allocs"] = allocs
    rep["instructions"] = m.cpu.steps
    rep["slots_called"] = sorted(m.calls)
    return rep


# ---------------------------------------------------------------------- differential test of the accessors
def compare_library(xex, ref_image, ref_base, ref_funcs, contract, slots=None, rounds=3, seed=1):
    """Run each generic accessor of our module and the reference library's body for the same slot (ref_funcs:
    {slot: address in ref_image}) on identical random state; -> (compared, [(slot, problem)]). The reference is used
    only as a test oracle: nothing of it goes into our module."""
    rnd = random.Random(seed)
    ours = Module(xex)
    mem = ours.mem
    mem.map(ref_base, len(ref_image), ref_image)
    by = {s["slot"]: s for s in contract["slots"]}
    _, how = guestlib.build(guestlib.EnemySpec("DLL_Aaaaa", ["data/enemy/DLL_Aaaaa/p_a.opd"], [(1, 0, 1, 0)]), contract)
    cpu = ours.cpu
    cpu.r[1] = STACK - 0x100
    obj = cpu.call(ours.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
    ours.obj = obj
    our_vt = mem.u32(obj)
    probs, n = [], 0
    for s in sorted(slots if slots is not None else [k for k, v in how.items() if v == "generic"]):
        ref_fn = ref_funcs.get(s)
        if ref_fn is None or not ref_base <= ref_fn < ref_base + len(ref_image):
            continue
        if by[s].get("override_in_dlc") and "dll_fczombi" in by[s]["override_in_dlc"]:
            continue   # (the reference's own override, not its library)
        for k in range(rounds):
            state = bytes(rnd.getrandbits(8) for _ in range(guestlib.BASE_SIZE))
            parts = bytes(rnd.getrandbits(8) for _ in range(4 * guestlib.PART))
            args = [rnd.choice((0, 1, 2, 3)), 0x7F000800, 0x7F000900, rnd.getrandbits(32), rnd.getrandbits(32),
                    rnd.getrandbits(32), rnd.getrandbits(32)]
            fargs = [rnd.uniform(-100, 100)]
            index = rnd.choice((0, 1, 2, 3)) if k else 1
            results = []
            for fn in (mem.u32(our_vt + 4 * s), ref_fn):
                mem.write(obj, state)
                mem.w32(obj, our_vt)
                for lst in (1, 2):   # parts lists pointing at a scratch block of 4 parts
                    mem.write(0x7F002000 + lst * 0x400, parts)
                    mem.w32(obj + guestlib.LIST_OFF[lst] + 4, 0x7F002000 + lst * 0x400)
                    mem.w32(obj + guestlib.LIST_OFF[lst] + 8, 0x7F002000 + lst * 0x400 + 4 * guestlib.PART)
                mem.write(0x7F000800, bytes(range(64)))
                mem.write(0x7F000900, bytes(range(64, 128)))
                cpu.r = [0] * 32
                cpu.r[1] = STACK - 0x100
                this_first = "r4 = this" not in (by[s].get("args") or "")
                a = [obj] + args if this_first else [0x7F000A00, obj] + args[1:]
                if not this_first:
                    a[2] = index
                try:
                    r3 = cpu.call(fn, *a[:8], fargs=fargs, limit=10000)
                except SimError as e:
                    results.append(("error", str(e)))
                    continue
                results.append((r3 & 0xFFFFFFFF, cpu.f[1], mem.read(obj, guestlib.BASE_SIZE),
                                mem.read(0x7F002400, 0x800), mem.read(0x7F000800, 0x300)))
            n += 1
            a, b = results
            ret = by[s].get("ret") or ""
            if a[0] != "error" and b[0] != "error":
                a = (a[0] if "r3" in ret else 0, a[1] if "f1" in ret else 0.0) + a[2:]
                b = (b[0] if "r3" in ret else 0, b[1] if "f1" in ret else 0.0) + b[2:]
            if a != b:
                what = "result" if a[:2] != b[:2] else "memory"
                probs.append((s, "%s differs (round %d)%s" % (what, k, "".join(
                    ": %s %s" % (who, r[1]) for who, r in (("ours", a), ("reference", b)) if r[0] == "error"))))
                break
    return n, probs


def compare_hand(xex, ref_image, ref_base, ref_funcs, contract, ref_globals=None, rounds=4, seed=2):
    """The hand-written routines next to the reference library's, on random but valid state (vectors pointing at
    real buffers, cursors in range): queue clears, shape iterators, resistances, mailbox takes, part counts and
    events, part pushes, ShouldSync, AddPart (compared by the parts it leaves, not by buffer addresses or capacity).
    ref_globals: (allocate, free) addresses of the reference module's stored pointers. -> (compared, [problems])."""
    rnd = random.Random(seed)
    ours = Module(xex)
    mem, cpu = ours.mem, ours.cpu
    mem.map(ref_base, len(ref_image), ref_image)
    if ref_globals:
        mem.w32(ref_globals[0], guestlib.EXE_ALLOCATE)
        mem.w32(ref_globals[1], guestlib.EXE_FREE)
    by = {s["slot"]: s for s in contract["slots"]}
    cpu.r[1] = STACK - 0x100
    obj = cpu.call(ours.export1, guestlib.EXE_ALLOCATE, guestlib.EXE_FREE) & 0xFFFFFFFF
    ours.obj = obj
    our_vt = mem.u32(obj)
    BUF = 0x7F004000
    sizes = {396: 36, 416: 32, 436: 52, 692: 132, 708: 132}
    tests = {98: [], 99: [], 100: [], 101: [], 102: [], 104: ["out"], 105: ["out"], 106: ["out"], 107: [],
             146: ["r64", "r64", "r64"], 158: ["outfirst"], 22: [], 65: [], 67: [], 69: [], 71: [], 73: [],
             259: [], 288: [], 257: ["i", "out", "out2"], 287: ["i", "out", "out2"], 172: ["i", "w", "b", "w", "w", "b", "w"],
             173: ["i", "w", "b", "w"], 204: ["i"], 302: ["phase", "bit"], 226: ["w16", "b", "w16"], 227: ["w16", "w16"],
             0: ["flags0"]}
    n, probs = 0, []
    for s, kinds in sorted(tests.items()):
        ref_fn = ref_funcs.get(s)
        if ref_fn is None or (by[s].get("override_in_dlc") and "dll_fczombi" in by[s]["override_in_dlc"]):
            continue
        for k in range(rounds):
            state = bytearray(rnd.getrandbits(8) for _ in range(guestlib.BASE_SIZE))
            bufs = bytes(rnd.getrandbits(8) for _ in range(0x3000))
            at = BUF
            for v in guestlib.VECTORS + (692, 708):   # every vector: a real buffer, some elements, some room
                es = sizes.get(v, 4 if v == 268 else 12)
                cnt, cap = rnd.randint(0, 3), 4
                struct.pack_into(">III", state, v + 4, at, at + es * cnt, at + es * cap)
                at += es * cap + 16
            for v, (cur) in ((396, 412), (416, 432), (436, 452)):
                struct.pack_into(">I", state, cur, rnd.randint(0, 3))
            for off in (17568, 17572, 17576, 17580, 17584, 17588):
                struct.pack_into(">I", state, off, rnd.getrandbits(32))
            args = []
            for kd in kinds:
                args.append({"out": 0x7F000800, "out2": 0x7F000900, "outfirst": 0x7F000A00, "i": rnd.randint(0, 1),
                             "w": rnd.getrandbits(32), "b": rnd.getrandbits(8), "w16": rnd.getrandbits(15),
                             "r64": rnd.getrandbits(64), "phase": rnd.choice((0, 1, 2, 3, 4, 5, 6, 9, 10)),
                             "bit": 1 << rnd.randint(0, 31), "flags0": 0}[kd])
            results = []
            for fn in (mem.u32(our_vt + 4 * s), ref_fn):
                heap_top, heap_live = ours.heap.top, dict(ours.heap.live)
                mem.write(obj, state)
                mem.w32(obj, our_vt)
                mem.write(BUF, bufs)
                mem.write(0x7F000800, bytes(0x300))
                cpu.r = [0] * 32
                cpu.r[1] = STACK - 0x100
                a = ([0x7F000A00, obj] + args[1:]) if s == 158 else [obj] + args
                try:
                    r3 = cpu.call(fn, *a, limit=100000)
                    if s in (226, 227):   # the parts the list holds (not where, nor the capacity)
                        lst = 692 if s == 226 else 708
                        first, last = mem.u32(obj + lst + 4), mem.u32(obj + lst + 8)
                        parts = bytearray(mem.read(first, last - first))
                        for q in range(0, len(parts), guestlib.PART):   # (padding and the inner vector's unused
                            for o in PART_PADDING:                     # allocator word: never read by anyone)
                                parts[q + o] = 0
                        snap = (bytes(parts), mem.read(obj + 4, lst - 4), mem.read(obj + lst + 16, 2000))
                    else:
                        snap = (mem.read(obj, guestlib.BASE_SIZE), mem.read(BUF, 0x3000), mem.read(0x7F000800, 0x300))
                    results.append((r3 & (0xFF if s in (104, 105, 106, 204, 302, 257, 287) else 0xFFFFFFFF), snap))
                except SimError as e:
                    results.append(("error", str(e)))
                ours.heap.top, ours.heap.live = heap_top, heap_live
            n += 1
            a, b = results
            if "r3" not in (by[s].get("ret") or "") and a[0] != "error" and b[0] != "error":
                a, b = (0,) + a[1:], (0,) + b[1:]
            if a != b:
                probs.append((s, "differs (round %d)%s" % (k, "".join(
                    ": %s %s" % (who, r[1]) for who, r in (("ours", a), ("reference", b)) if r[0] == "error"))))
                break
    return n, probs
