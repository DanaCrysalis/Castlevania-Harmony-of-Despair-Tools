"""Uranus summon traces: Circle of the Moon's own summon controllers, run tick by tick on hodlib/arm7.py, recording
what they draw.

This is the "cotm-summon-trace" step of docs/research/NATHAN_PORT.md: a clean port of DanaCrysalis's Unicorn script
mods/nathan/tools/trace_cotm_summons.py (CVHDmods, ported with permission), read from its source and never run. The
output has the same shape and the same bytes as Dana's JSON files (build/cotm_summon_trace/<attribute>.json, compact
json.dumps, Dana's key order), so nathan_uranus_assets.prepare() takes it as it takes Dana's.

Dana's set-up, kept exactly (Unicorn, Thumb mode):
  * a flat memory map as Dana maps it with Unicorn: 2 MB at 0x02000000, 64 KB each at 0x03000000, 0x04000000,
    0x05000000, 0x07000000, 128 KB at 0x06000000, 32 MB at 0x08000000 (the ROM, then zeros); no mirrors, no I/O side
    effects (DMA), no BIOS; every region readable, writable and runnable. FlatMemory below gives arm7.ARM7 that map
    (the GBA one in arm7.Memory mirrors EWRAM every 256 KB, and Dana's heap starts at 0x02040000, just past it).
  * the ROM at 0x08000000; ROM 0xC39A8-0xC41D0 (the game's IWRAM code) copied to 0x03000000.
  * the DSS attribute byte at 0x02025368+0x304, 100 at +0x2E2 (u16); a player actor (0xBC bytes) with a sprite (0x80
    bytes) at (68, 148) (16.16), its pointer at 0x02025FF0+0x186C; a bump allocator from 0x02040000 (16-byte steps,
    zeroed).
  * the summon's root actor 0x64 + 2 * attribute (Black Dog: 0x76): an actor is 0xBC bytes, id at +0, 0xFFFF at
    +0x22, the player at +0x7C, its update function from the actor table at ROM 0x66C1B8.
  * stubs (the function returns at once, r0 = the value): 0x0800168C graphics allocation (a block of r2 bytes, its
    pointer stored at r0 + 0x3C + 16 * r3), 0x0800355C sprite allocation (0x80 bytes, scale 256/256 at +4/+6, 0xC0
    at +0x2A), 0x08016190 (0x80 bytes), 0x0806D2D0 / 0x0808449C actor deletion (r0 marked dead), 0x0806D2A0 /
    0x08001480 actor spawn (actor r1, parent r0 at +0x28), 0x08005E80 / 0x080161F0 / 0x0806D7B4 (sound, collision:
    return 0).
  * each tick, every live actor (in spawn order, the ones spawned this tick from the next tick on) is called with
    r0 = actor, sp = 0x03007C00, lr = 0x03007E01 (a stop), at most 100,000 instructions; the other registers and the
    flags carry over from call to call, as in Unicorn. After the tick each live actor with a sprite bank records
    id, instance, bank, frame, x, y, flags, sx, sy, angle.
  * 384 ticks per summon, the ten attributes 0-9.

Dana's Unicorn emulates an ARMv7 core; arm7.py is the ARMv4T the GBA has. The run refuses (TraceError) what the two
are known to do differently and this code could plausibly meet: an unaligned LDR/LDRH/STR/STRH/LDM/STM (ARMv7 does a
real unaligned access, the ARM7TDMI rotates or ignores the low bits; FlatMemory), an LDRSH from an odd address (the
ARM7TDMI loads a sign-extended byte, ARMv7 an unaligned halfword; _TraceCPU) and any SWI (Dana's set-up has no BIOS).
Other ARMv4T-vs-ARMv7 differences are not guarded: loads and ALU writes to PC that switch state on ARMv7, Thumb
BX with H1 set (BLX on ARMv7), STM writeback with the base in the list, the stored PC offset of STR PC, and a Thumb
BL counting as two instructions toward the 100,000 limit (one in Unicorn). An instrumented run showed the ten real
traces reach none of them.

The byte match with Dana's files was checked against a transcription of Dana's script (test_cotm_trace.py) running
on arm7 under a Unicorn-like shim, not against real Unicorn output (Unicorn is not installed here and Dana's script is
never run).

Standard library only. The ten traces (about 5 million instructions, 3.3 MB of JSON) take about 1.5 s in pure
Python.
"""
import hashlib
import json
import struct

from . import arm7
from .cotm_nathan import CotmNathanError, check_rom

__all__ = ["TraceError", "FlatMemory", "Trace", "summon_trace", "all_traces", "trace_json", "trace_set_sha256",
           "TRACE_SET_SHA256", "ATTRIBUTES", "NAMES", "TICKS", "MAX_TICKS"]

ATTRIBUTES = tuple(range(10))
NAMES = ('Salamander', 'Serpent', 'Mandragora', 'Golem', 'Cockatrice', 'Manticore', 'Griffin', 'Thunderbird',
         'Unicorn', 'Black Dog')
TICKS = 384                                   # Dana's run(n=384)
MAX_TICKS = 4096
STEPS = 100000                                # Dana's emu_start count
ROM_BASE, ROM_AREA = 0x08000000, 0x2000000    # the 32 MB Dana maps for the ROM (zeros past its end)
ACTOR_TABLE = 0x66C1B8
IWRAM_CODE = (0xC39A8, 0xC41D0)
HEAP = 0x02040000
SP, RA = 0x03007C00, 0x03007E01
STOP = RA & ~1
DSS = 0x02025368
PLAYER_SLOT = 0x02025FF0 + 0x186C

# Dana's Unicorn map (base, size)
REGIONS = ((0x02000000, 0x200000), (0x03000000, 0x10000), (0x04000000, 0x10000), (0x05000000, 0x10000),
           (0x06000000, 0x20000), (0x07000000, 0x10000), (ROM_BASE, ROM_AREA))
EWRAM_END = 0x02200000

S_GFX, S_SPRITE, S_BLOCK = 0x0800168C, 0x0800355C, 0x08016190
S_DELETE = (0x0806D2D0, 0x0808449C)
S_SPAWN = (0x0806D2A0, 0x08001480)
S_NOP = (0x08005E80, 0x080161F0, 0x0806D7B4)


class TraceError(RuntimeError):
    pass


# ================================================================================================ memory

def _by_top_byte(regions, make):
    """{address >> 24: make(base, buf)} for every 16 MB block a region covers (the ROM area spans 0x08 and 0x09)."""
    out = {}
    for b, buf in regions:
        v = make(b, buf)
        for top in range(b >> 24, ((b + len(buf) - 1) >> 24) + 1):
            out[top] = v
    return out


def _view(buf, size):
    return memoryview(buf).cast("BHxI"[size - 1]) if size > 1 else memoryview(buf)


def _flat_reader(size, regions, unaligned):
    """r8/r16/r32 over the flat regions: (address >> 24) -> (base, length, typed view)."""
    views = _by_top_byte(regions, lambda b, buf: (b, len(buf), _view(buf, size)))
    sh = size >> 1

    def rd(a):
        r = views.get(a >> 24)
        if r is not None:
            o = a - r[0]
            if 0 <= o < r[1]:
                if o & (size - 1):
                    unaligned(a, size, "load")
                return r[2][o >> sh]
        raise arm7.CpuException(arm7.EXC_DABT, badvaddr=a, detail="read of %d byte(s) from unmapped memory" % size)
    return rd


def _flat_writer(size, regions, marks, inval, unaligned):
    views = _by_top_byte(regions, lambda b, buf: (b, len(buf), _view(buf, size), marks[b]))
    sh = size >> 1

    def wr(a, v):
        r = views.get(a >> 24)
        if r is not None:
            o = a - r[0]
            if 0 <= o < r[1]:
                if o & (size - 1):
                    unaligned(a, size, "store")
                r[2][o >> sh] = v
                if r[3][o >> 2]:
                    inval(r[0] + (o & ~3))
                return
        raise arm7.CpuException(arm7.EXC_DABT, badvaddr=a, detail="write of %d byte(s) to unmapped memory" % size)
    return wr


class FlatMemory:
    """Dana's Unicorn memory map for arm7.ARM7 (duck-typed: the accessors, fetch and the host-side helpers the CPU
    uses). Plain storage everywhere (no mirrors, no I/O registers, no DMA); anything outside the regions is a data
    abort; an unaligned CPU access raises TraceError (Unicorn's ARMv7 and the ARM7TDMI differ there)."""

    def __init__(self, regions=REGIONS):
        self.buffers = [(b, bytearray(n)) for b, n in regions]
        self.code_marks = {b: bytearray((len(buf) + 3) >> 2) for b, buf in self.buffers}
        self._listeners = []
        self._invalidators = []
        for size in (1, 2, 4):
            setattr(self, "r%d" % (8 * size), _flat_reader(size, self.buffers, self._unaligned))
            setattr(self, "w%d" % (8 * size), _flat_writer(size, self.buffers, self.code_marks, self._code_written,
                                                            self._unaligned))

    @staticmethod
    def _unaligned(a, size, what):
        raise TraceError("unaligned %d-byte %s at %08X (Unicorn's ARMv7 and the ARM7TDMI give different results)"
                         % (size, what, a))

    def _region(self, a, n):
        a &= arm7.M32
        for b, buf in self.buffers:
            if b <= a and a + n <= b + len(buf):
                return b, buf, a - b
        raise ValueError("range %08X+%X is not inside one memory region" % (a, n))

    def _code_written(self, word):
        b, _buf, o = self._region(word, 4)
        self.code_marks[b][o >> 2] = 0
        for f in self._invalidators:
            f(word)

    def fetch(self, a, size):
        try:
            b, buf, o = self._region(a, size)
        except ValueError:
            raise arm7.CpuException(arm7.EXC_PABT, badvaddr=a, detail="no memory to run from") from None
        self.code_marks[b][o >> 2] = 1
        return int.from_bytes(buf[o:o + size], "little"), a

    def load(self, a, data):
        data = bytes(data)
        b, buf, o = self._region(a, len(data))
        buf[o:o + len(data)] = data
        marks = self.code_marks[b]
        lo, hi = o >> 2, (o + len(data) + 3) >> 2
        i = marks.find(1, lo, hi)
        while i >= 0:
            self._code_written(b + (i << 2))
            i = marks.find(1, i + 1, hi)

    def read_bytes(self, a, n):
        _b, buf, o = self._region(a, n)
        return bytes(buf[o:o + n])

    def get(self, a, n=4, signed=False):
        return int.from_bytes(self.read_bytes(a, n), "little", signed=signed)

    def put(self, a, v, n=4):
        self.load(a, (v & ((1 << (n * 8)) - 1)).to_bytes(n, "little"))

    def u32(self, a):
        return self.get(a, 4)

    def w32h(self, a, v):
        self.put(a, v, 4)


class _TraceCPU(arm7.ARM7):
    """arm7.ARM7 that refuses an LDRSH from an odd address. arm7 runs it as the ARM7TDMI does (a sign-extended byte,
    read through rd8, so FlatMemory's alignment check never sees it); Unicorn's ARMv7 loads the unaligned halfword.
    Only LDRSH's compiled code gets the guard: its byte read happens only for an odd address."""

    def _ls(self, kind, *args, **kw):
        if kind == "ldrsh":
            kw["rd8"] = self._odd_ldrsh
        return super()._ls(kind, *args, **kw)

    @staticmethod
    def _odd_ldrsh(a):
        raise TraceError("LDRSH from the odd address %08X (the ARM7TDMI loads a byte, Unicorn's ARMv7 a halfword)" % a)


# ================================================================================================ the trace

def _positive_int(v, what, top=None):
    if type(v) is not int or v <= 0 or (top is not None and v > top):
        raise TraceError("%s must be an integer 1-%s, not %r" % (what, top if top is not None else "...", v))
    return v


class Trace:
    """One summon scene (Dana's Trace(attribute)). rom: the checked ROM bytes (bytes or bytearray, at most the 32 MB
    Dana maps for it; Trace itself does not check that it is CotM USA: summon_trace and all_traces do)."""

    def __init__(self, rom, attribute, steps=STEPS):
        if type(attribute) is not int or attribute not in ATTRIBUTES:
            raise TraceError("attribute %r is not 0-9" % (attribute,))
        if not isinstance(rom, (bytes, bytearray)):
            raise TraceError("rom must be bytes, not %s" % type(rom).__name__)
        if not IWRAM_CODE[1] <= len(rom) <= ROM_AREA:
            raise TraceError("a ROM of %d bytes (0x%X to 32 MB expected)" % (len(rom), IWRAM_CODE[1]))
        _positive_int(steps, "steps")
        rom = bytes(rom)
        self.rom = rom
        self.steps = steps
        self.mem = mem = FlatMemory()
        mem.load(0x08000000, rom)
        mem.load(0x03000000, rom[IWRAM_CODE[0]:IWRAM_CODE[1]])
        self.heap = HEAP
        self.actors = []
        self.dead = set()
        self.tick = 0
        self.spawn = []
        self.attribute = attribute
        mem.put(DSS + 0x304, attribute, 1)
        mem.put(DSS + 0x2E2, 100, 2)
        self.player = self.alloc(0xBC)
        sp = self.alloc(0x80)
        mem.put(self.player + 0x38, sp)
        mem.put(sp + 0x14, 68 << 16)
        mem.put(sp + 0x18, 148 << 16)
        mem.put(PLAYER_SLOT, self.player)
        self.root = self.actor(0x64 + attribute * 2 if attribute < 9 else 0x76)
        self.cpu = cpu = _TraceCPU(mem)
        cpu.add_pc_hook(S_GFX, self._gfx)
        cpu.add_pc_hook(S_SPRITE, self._sprite)
        cpu.add_pc_hook(S_BLOCK, lambda c: c.return_from_call(self.alloc(0x80)))
        for a in S_DELETE:
            cpu.add_pc_hook(a, self._delete)
        for a in S_SPAWN:
            cpu.add_pc_hook(a, self._spawn)
        for a in S_NOP:
            cpu.add_pc_hook(a, lambda c: c.return_from_call(0))
        for n in range(256):        # (Dana's Unicorn has no interrupt hook: an SWI would end his run with an error)
            cpu.swi_hooks[n] = self._swi

    def _swi(self, c):
        raise TraceError("SWI at %08X: Dana's Unicorn set-up has no BIOS" % c.pc)

    def alloc(self, n):
        p = self.heap
        if n > EWRAM_END - p:           # (checked before bytes(n): r2 of the graphics stub can be any 32-bit value)
            raise TraceError("the summon allocator ran out of its 2 MB (%08X + %X)" % (p, n))
        self.heap += (n + 15) & ~15
        self.mem.load(p, bytes(n))
        return p

    def actor(self, ident):
        mem = self.mem
        p = self.alloc(0xBC)
        mem.put(p, ident, 2)
        mem.put(p + 0x22, 0xFFFF, 2)
        mem.put(p + 0x7C, self.player)
        at = ACTOR_TABLE + ident * 4
        if at + 4 > len(self.rom):
            raise TraceError("actor id %#x is past the actor table" % ident)
        fn = struct.unpack_from("<I", self.rom, at)[0]
        self.actors.append((p, fn))
        self.spawn.append([self.tick, ident, hex(fn)])
        return p

    # ---------------------------------------------------------------- stubs (Dana's hook)
    def _gfx(self, c):
        r = c.regs
        p = self.alloc(r[2])
        self.mem.put((r[0] + 0x3C + r[3] * 16) & arm7.M32, p)
        c.return_from_call(p)

    def _sprite(self, c):
        p = self.alloc(0x80)
        mem = self.mem
        mem.put(p + 4, 256, 2)
        mem.put(p + 6, 256, 2)
        mem.put(p + 0x2A, 0xC0, 1)
        c.return_from_call(p)

    def _delete(self, c):
        self.dead.add(c.regs[0])
        c.return_from_call(0)

    def _spawn(self, c):
        r0, r1 = c.regs[0], c.regs[1]
        p = self.actor(r1)
        self.mem.put(p + 0x28, r0)
        c.return_from_call(p)

    # ---------------------------------------------------------------- running
    def _call(self, p, fn):
        cpu = self.cpu
        try:
            res = cpu.run_call(fn | 1, (p,), ra_trap=RA, max_steps=self.steps, sp=SP)
        except arm7.StepLimit:
            raise TraceError("attr=%d tick=%d actor=%x fn=%x: instruction limit at %x"
                             % (self.attribute, self.tick, p, fn, cpu.pc)) from None
        except (arm7.CpuError, ValueError, CotmNathanError, TraceError) as e:
            # (TraceErrors from the memory, the CPU guard and the stubs: unaligned, LDRSH, SWI, allocator, actor table)
            raise TraceError("attr=%d tick=%d actor=%x fn=%x pc=%x %s"
                             % (self.attribute, self.tick, p, fn, cpu.pc, e)) from e
        if res.reason != "trap":
            raise TraceError("attr=%d tick=%d actor=%x fn=%x: stopped at %x (%s)"
                             % (self.attribute, self.tick, p, fn, cpu.pc, res.reason))

    def run(self, n=TICKS):
        """Dana's run(): {attribute, rom_sha1, spawn, frames}; n: ticks, 1-MAX_TICKS."""
        _positive_int(n, "ticks", MAX_TICKS)
        mem = self.mem
        get = mem.get
        frames = []
        for self.tick in range(n):
            for p, fn in list(self.actors):
                if p in self.dead:
                    continue
                self._call(p, fn)
            draws = []
            for p, fn in self.actors:
                sp = get(p + 0x38)
                if p in self.dead or not sp:
                    continue
                try:
                    bank = get(sp + 0x24)
                    frame = get(sp + 0x28, 2)           # (read even when bank is 0, as Dana reads it)
                    if bank:
                        draws.append(dict(id=get(p, 2), instance=p, bank=bank, frame=frame,
                                          x=get(sp + 0x14, 4, True), y=get(sp + 0x18, 4, True), flags=get(sp + 0x1C),
                                          sx=get(sp + 4, 2), sy=get(sp + 6, 2), angle=get(sp + 8, 2)))
                except ValueError:
                    raise TraceError("attr=%d tick=%d actor=%x: sprite pointer %08X is not in memory"
                                     % (self.attribute, self.tick, p, sp)) from None
            frames.append(draws)
        return dict(attribute=self.attribute, rom_sha1=hashlib.sha1(self.rom).hexdigest(), spawn=self.spawn,
                    frames=frames)


def _rom(rom):
    try:
        return check_rom(rom)
    except CotmNathanError as e:
        raise TraceError(str(e)) from None


def summon_trace(rom, attribute, ticks=TICKS):
    """One summon's trace (Dana's Trace(attribute).run(ticks)) as a dict; ticks at most MAX_TICKS."""
    _positive_int(ticks, "ticks", MAX_TICKS)
    return Trace(_rom(rom), attribute).run(ticks)


def trace_json(trace):
    """A trace as Dana writes it: json.dumps(trace, separators=(',', ':')), ASCII bytes (his <attribute>.json)."""
    return json.dumps(trace, separators=(",", ":")).encode("ascii")


def trace_set_sha256(traces):
    """sha256 of a whole set {attribute: trace}: each trace's name and its file bytes (trace_json), by attribute."""
    h = hashlib.sha256()
    for a in sorted(traces):
        h.update(("%d.json\n" % a).encode("ascii"))
        h.update(trace_json(traces[a]) + b"\n")
    return h.hexdigest()


# The ten traces (ATTRIBUTES, TICKS) from the Circle of the Moon USA ROM, recorded 2026-11-23. A change in arm7.py or
# here that alters any trace shows.
TRACE_SET_SHA256 = "c7e6d854cffa2703c861efa12a7fcf37b1a4b19fbccfe68885bde0e60a537ae4"


def all_traces(rom, attributes=ATTRIBUTES, progress=None):
    """{attribute: trace} for the given attributes (any iterable), in their order; when they are the ten 0-9 in any
    order, the set is checked against TRACE_SET_SHA256 (hashed in 0-9 order)."""
    try:
        attributes = list(attributes)
    except TypeError:
        raise TraceError("attributes must be an iterable of 0-9, not %s" % type(attributes).__name__) from None
    rom = _rom(rom)
    out = {}
    for a in attributes:
        out[a] = Trace(rom, a).run()
        if progress:
            progress("summon %d %s" % (a, NAMES[a]))
    if sorted(attributes) == list(ATTRIBUTES) and TRACE_SET_SHA256 and trace_set_sha256(out) != TRACE_SET_SHA256:
        raise TraceError("the summon traces differ from the ones recorded for Circle of the Moon USA (hodlib/arm7.py "
                         "or hodlib/cotm_trace.py changed how the code runs)")
    return out
