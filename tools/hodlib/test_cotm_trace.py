"""The Uranus summon traces (hodlib/cotm_trace.py) against Dana's own tracer logic.

Dana's tracer is never run (CVHDmods rule: read, never execute), Unicorn is not installed here, and no Nathan installer
or repository holds Dana's trace files (build/cotm_summon_trace/<n>.json are made on the player's machine). DANA below
is a line-for-line transcription of mods/nathan/tools/trace_cotm_summons.py (work/cvhdmods_dl/x/CVHDmods-main): the
same class, the same hook (one callback on every instruction, dispatching on the address, as UC_HOOK_CODE does), the
same allocator and draw record. Only Unicorn is replaced, by UC below: a small Unicorn-like shim (mem_map, mem_write,
mem_read, reg_read/reg_write, hook_add(UC_HOOK_CODE), emu_start(begin, until, count), emu_stop) over hodlib/arm7.py's
CPU and its own naive flat memory (not cotm_trace.FlatMemory), so the port's memory map, stubs, call order and record
are checked against Dana's code as he wrote it.

  .venv/Scripts/python.exe -I tools/hodlib/test_cotm_trace.py
Synthetic checks always; with the player's "Castlevania - Circle of the Moon (USA).zip" in the checkout's root, the
ten real traces: byte for byte equal to DANA's, the pinned set sha256, and the checks Dana's consumer
(nathan_uranus_assets.prepare) makes on a trace. Nothing is written; the ROM is only read (in memory).
"""
import hashlib
import json
import os
import struct
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import arm7, cotm_nathan as cn, cotm_trace as ct  # noqa: E402

COTM_ZIP = os.path.join(REPO, "Castlevania - Circle of the Moon (USA).zip")
FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def raises(fn, what, part="", exc=Exception):
    try:
        fn()
    except exc as e:
        check(part in str(e), "%s (%s)" % (what, e))
        return
    except Exception as e:  # noqa: BLE001
        check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        return
    check(False, what + " (no error)")


# =========================================================================== a Unicorn-like shim over arm7

UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE = "arm", "thumb", "code"
UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3 = 0, 1, 2, 3
UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC = 13, 14, 15


class _UcMem:
    """Unicorn's mapped memory: flat regions, plain storage. An unaligned store writes the bytes there, as Unicorn's
    does. An unaligned 16/32-bit read raises: arm7 would rotate what it reads (ARM7TDMI), which is not what Unicorn's
    ARMv7 gives, so the shim cannot stand in for Unicorn there (the port refuses those accesses, and an odd-address
    LDRSH, so the real traces never reach this)."""

    def __init__(self):
        self.maps = []
        self._listeners = []
        self._invalidators = []
        for size in (1, 2, 4):
            setattr(self, "r%d" % (8 * size), self._reader(size))
            setattr(self, "w%d" % (8 * size), self._writer(size))

    def find(self, a, n):
        for base, buf in self.maps:
            if base <= a and a + n <= base + len(buf):
                return buf, a - base
        raise arm7.CpuException(arm7.EXC_DABT, badvaddr=a, detail="UC_ERR_READ_UNMAPPED / WRITE_UNMAPPED")

    def _reader(self, size):
        def rd(a):
            if a & (size - 1):
                raise RuntimeError("UC shim: unaligned %d-byte read at %08X (not modelled)" % (size, a))
            buf, o = self.find(a, size)
            return int.from_bytes(buf[o:o + size], "little")
        return rd

    def _writer(self, size):
        def wr(a, v):
            buf, o = self.find(a, size)
            buf[o:o + size] = v.to_bytes(size, "little")
            for f in self._invalidators:
                f(a & ~3)
        return wr

    def fetch(self, a, size):
        buf, o = self.find(a, size)
        return int.from_bytes(buf[o:o + size], "little"), a

    def u32(self, a):
        return self.r32(a)

    def w32h(self, a, v):
        self.w32(a, v)

    def _region(self, a, n):
        return self.find(a, n)


class Uc:
    def __init__(self, arch, mode):
        assert (arch, mode) == (UC_ARCH_ARM, UC_MODE_THUMB)
        self.m = _UcMem()
        self.cpu = arm7.ARM7(self.m)
        self.cpu.regs[13] = 0
        self.hooks = []
        self.cpu.set_code_ranges((), self._code)      # every instruction reaches the code hook first

    def mem_map(self, a, n):
        self.m.maps.append((a, bytearray(n)))

    def mem_write(self, a, data):
        buf, o = self.m.find(a, len(data))
        buf[o:o + len(data)] = data
        self.cpu.flush_cache()

    def mem_read(self, a, n):
        buf, o = self.m.find(a, n)
        return bytearray(buf[o:o + n])

    def hook_add(self, kind, cb):
        assert kind == UC_HOOK_CODE
        self.hooks.append(cb)

    def reg_read(self, r):
        return self.cpu.pc if r == UC_ARM_REG_PC else self.cpu.regs[r]

    def reg_write(self, r, v):
        if r == UC_ARM_REG_PC:
            self.cpu.jump(v)                          # (from a hook: bit 0 selects Thumb, as Unicorn's PC write)
        else:
            self.cpu.regs[r] = v & 0xFFFFFFFF

    def _code(self, cpu):
        for cb in self.hooks:
            cb(self, cpu.pc, 2 if cpu.thumb else 4, None)

    def emu_stop(self):
        self.cpu.stop()

    def emu_start(self, begin, until, count=0):
        self.cpu.set_pc(begin)
        self.cpu.add_stop(until)
        try:
            self.cpu.run(count or arm7.MAX_STEPS, on_limit="return")
        finally:
            self.cpu.remove_stop(until)


# =========================================================================== DANA: trace_cotm_summons.py, line for line
# (ROM is a parameter instead of nathan_paths.cotm_rom(); the hodpaths bootstrap and the __main__ writer left out)

class DANA:
    REG = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)

    def __init__(self, ROM, attribute):
        self.ROM = ROM
        self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); u = self.u
        for a, n in ((0x02000000, 0x200000), (0x03000000, 0x10000), (0x04000000, 0x10000), (0x05000000, 0x10000),
                     (0x06000000, 0x20000), (0x07000000, 0x10000), (0x08000000, 0x2000000)):
            u.mem_map(a, n)
        u.mem_write(0x08000000, ROM); u.mem_write(0x03000000, ROM[0xc39a8:0xc41d0])
        self.heap = 0x02040000; self.actors = []; self.dead = set(); self.tick = 0; self.calls = {}; self.spawn = []
        self.attribute = attribute
        self.put(0x02025368 + 0x304, attribute, 1); self.put(0x02025368 + 0x2e2, 100, 2)
        self.player = self.alloc(0xbc); sp = self.alloc(0x80); self.put(self.player + 0x38, sp)
        self.put(sp + 0x14, 68 << 16); self.put(sp + 0x18, 148 << 16)
        self.put(0x02025ff0 + 0x186c, self.player)
        self.root = self.actor(0x64 + attribute * 2 if attribute < 9 else 0x76)
        u.hook_add(UC_HOOK_CODE, self.hook)

    def get(self, a, n=4, signed=False): return int.from_bytes(self.u.mem_read(a, n), 'little', signed=signed)

    def put(self, a, v, n=4): self.u.mem_write(a, int(v & ((1 << (n * 8)) - 1)).to_bytes(n, 'little'))

    def alloc(self, n):
        p = self.heap; self.heap += (n + 15) & ~15; self.u.mem_write(p, bytes(n)); return p

    def actor(self, id):
        p = self.alloc(0xbc); self.put(p, id, 2); self.put(p + 0x22, 0xffff, 2); self.put(p + 0x7c, self.player)
        fn = struct.unpack_from('<I', self.ROM, 0x66c1b8 + id * 4)[0]
        self.actors.append((p, fn)); self.spawn.append((self.tick, id, hex(fn))); return p

    def ret(self, v=0): self.u.reg_write(UC_ARM_REG_R0, v); self.u.reg_write(UC_ARM_REG_PC, self.u.reg_read(UC_ARM_REG_LR))

    def hook(self, u, a, size, data):
        if a == 0x03007e00: u.emu_stop(); return
        if a not in (0x0800168c, 0x0800355c, 0x08016190, 0x0806d2d0, 0x0808449c, 0x0806d2a0, 0x08001480, 0x08005e80,
                     0x080161f0, 0x0806d7b4): return
        r = [u.reg_read(k) for k in self.REG]
        if a == 0x0800168c:
            p = self.alloc(r[2]); self.put(r[0] + 0x3c + r[3] * 16, p); self.ret(p)
        elif a == 0x0800355c:
            p = self.alloc(0x80); self.put(p + 4, 256, 2); self.put(p + 6, 256, 2); self.put(p + 0x2a, 0xc0, 1); self.ret(p)
        elif a == 0x08016190: self.ret(self.alloc(0x80))
        elif a in (0x0806d2d0, 0x0808449c): self.dead.add(r[0]); self.ret()
        elif a in (0x0806d2a0, 0x08001480):
            p = self.actor(r[1]); self.put(p + 0x28, r[0]); self.ret(p)
        elif a in (0x08005e80, 0x080161f0, 0x0806d7b4): self.ret()
        if a == 0x03007e00: u.emu_stop()

    def run(self, n=384):
        frames = []
        for self.tick in range(n):
            for p, fn in list(self.actors):
                if p in self.dead: continue
                u = self.u; u.reg_write(UC_ARM_REG_SP, 0x03007c00); u.reg_write(UC_ARM_REG_LR, 0x03007e01)
                u.reg_write(UC_ARM_REG_R0, p)
                try: u.emu_start(fn | 1, 0x03007e00, count=100000)
                except Exception as e: raise RuntimeError(f'attr={self.attribute} tick={self.tick} actor={p:x} fn={fn:x} pc={u.reg_read(UC_ARM_REG_PC):x} {e}') from e
                if u.reg_read(UC_ARM_REG_PC) != 0x03007e00: raise RuntimeError(f'instruction limit {u.reg_read(UC_ARM_REG_PC):x}')
            draws = []
            for p, fn in self.actors:
                sp = self.get(p + 0x38)
                if p in self.dead or not sp: continue
                bank = self.get(sp + 0x24); frame = self.get(sp + 0x28, 2)
                if bank:
                    draws.append(dict(id=self.get(p, 2), instance=p, bank=bank, frame=frame, x=self.get(sp + 0x14, 4, True), y=self.get(sp + 0x18, 4, True), flags=self.get(sp + 0x1c), sx=self.get(sp + 4, 2), sy=self.get(sp + 6, 2), angle=self.get(sp + 8, 2)))
            frames.append(draws)
        return dict(attribute=self.attribute, rom_sha1=hashlib.sha1(self.ROM).hexdigest(), spawn=self.spawn, frames=frames)


def dana_file(rom, attribute, ticks=384):
    """What Dana's __main__ writes for an attribute: json.dumps(r, separators=(',', ':'))."""
    return json.dumps(DANA(rom, attribute).run(ticks), separators=(',', ':')).encode()


# =========================================================================== synthetic

def bl(src, dst):
    off = dst - (src + 4)
    return struct.pack("<HH", 0xF000 | ((off >> 12) & 0x7FF), 0xF800 | ((off >> 1) & 0x7FF))


def synthetic_rom():
    """A ROM-shaped image (zeros, 6.8 MB) with three Thumb actors in the actor table:
    0x64 (the Salamander root): on its first call allocates a sprite, graphics (r2 = 0x20, slot r3 = 1), spawns actor
         0x65 and plays a sound; every call sets its bank to 0x08000040, frame to the tick count and moves x by 1.0;
    0x65: on its first call a sprite with bank 0x08000080; on its second it deletes itself (0x0806D2D0);
    0x66 (the Serpent root): loops forever (the instruction limit)."""
    rom = bytearray(0x66C1B8 + 0x80 * 4)
    a = 0x08000100
    code = bytearray()

    def h(*ws):
        code.extend(struct.pack("<%dH" % len(ws), *ws))

    def call(t):
        code.extend(bl(a + len(code), t))
    h(0xB510, 0x1C04)                       # push {r4, lr}; mov r4, r0
    h(0x6BA1, 0x2900)                       # ldr r1, [r4, #0x38]; cmp r1, #0
    bne = len(code)
    h(0xD100)                               # bne skip (patched)
    call(ct.S_SPRITE)
    h(0x63A0)                               # str r0, [r4, #0x38]
    h(0x1C20, 0x2220, 0x2301)               # mov r0, r4; mov r2, #0x20; mov r3, #1
    call(ct.S_GFX)
    h(0x1C20, 0x2165)                       # mov r0, r4; mov r1, #0x65
    call(ct.S_SPAWN[0])
    call(ct.S_NOP[0])
    skip = len(code)
    code[bne:bne + 2] = struct.pack("<H", 0xD100 | (((skip - (bne + 4)) >> 1) & 0xFF))
    h(0x6BA1)                               # ldr r1, [r4, #0x38]
    h(0x2001, 0x06C0, 0x3040, 0x6248)       # r0 = 0x08000040; str r0, [r1, #0x24]
    h(0x6948, 0x2201, 0x0412, 0x1880, 0x6148)   # x += 1 << 16
    h(0x8D08, 0x3001, 0x8508)               # ldrh r0, [r1, #0x28]; add r0, #1; strh r0, [r1, #0x28]
    h(0xBD10)                               # pop {r4, pc}
    rom[0x100:0x100 + len(code)] = code
    # actor 0x65 at 0x200: first call: a sprite with bank 0x08000080; second call: delete itself
    a = 0x08000200
    code = bytearray()
    h(0xB510, 0x1C04, 0x6BA1, 0x2900)
    bne = len(code)
    h(0xD100)
    call(ct.S_SPRITE)
    h(0x63A0, 0x1C01)                       # str r0, [r4, #0x38]; mov r1, r0
    h(0x2001, 0x06C0, 0x3080, 0x6248, 0xBD10)   # r0 = 0x08000080; str r0, [r1, #0x24]; pop {r4, pc}
    skip = len(code)
    code[bne:bne + 2] = struct.pack("<H", 0xD100 | (((skip - (bne + 4)) >> 1) & 0xFF))
    h(0x1C20)
    call(ct.S_DELETE[0])
    h(0xBD10)
    rom[0x200:0x200 + len(code)] = code
    rom[0x300:0x302] = struct.pack("<H", 0xE7FE)        # b .
    for ident, at in ((0x64, 0x08000101), (0x65, 0x08000201), (0x66, 0x08000301)):
        struct.pack_into("<I", rom, 0x66C1B8 + ident * 4, at)
    return bytes(rom)


def synthetic():
    rom = synthetic_rom()
    t = ct.Trace(rom, 0)
    r = t.run(4)
    check(r["spawn"] == [[0, 0x64, "0x8000101"], [0, 0x65, "0x8000201"]], "spawns: root at tick 0, child from its call")
    check([len(f) for f in r["frames"]] == [1, 2, 1, 1], "the child runs from the next tick, draws once, is deleted")
    c1 = r["frames"][1][1]
    check(c1["id"] == 0x65 and c1["bank"] == 0x08000080 and c1["x"] == 0, "the child's draw: %r" % c1)
    d0 = r["frames"][0][0]
    check(d0["id"] == 0x64 and d0["bank"] == 0x08000040 and d0["frame"] == 1 and d0["x"] == 1 << 16
          and d0["y"] == 0 and (d0["sx"], d0["sy"], d0["angle"]) == (256, 256, 0), "the draw record: %r" % d0)
    check([f[0]["frame"] for f in r["frames"]] == [1, 2, 3, 4], "frame counter per tick")
    root = r["frames"][0][0]["instance"]
    check(root == 0x02040000 + 0xC0 + 0x80, "heap: player 0xC0, its sprite 0x80, then the root actor")
    gfx = t.mem.get(root + 0x3C + 16)
    check(gfx and t.mem.get(gfx - 0x10) == 0 and gfx > root, "graphics block pointer at actor + 0x3C + 16 * r3")
    check(len(t.dead) == 1, "the child deleted itself on its second call")
    check(t.mem.get(0x02025368 + 0x304, 1) == 0 and t.mem.get(0x02025368 + 0x2E2, 2) == 100, "DSS state bytes")
    check(json.dumps(r, separators=(",", ":")).encode() == dana_file(rom, 0, 4), "synthetic trace == DANA's file bytes")
    raises(lambda: ct.Trace(rom, 1).run(2), "an endless controller hits the instruction limit", "instruction limit",
           ct.TraceError)
    raises(lambda: dana_file(rom, 1, 2), "DANA: the same limit", "instruction limit", RuntimeError)
    raises(lambda: ct.Trace(rom, 10), "attribute 10 refused", "0-9", ct.TraceError)
    raises(lambda: ct.Trace(rom, True), "attribute True refused", "0-9", ct.TraceError)
    full = rom + bytes(cn.ROM_SIZE - len(rom))
    raises(lambda: ct.summon_trace(full, 0), "an 8 MB ROM that is not CotM USA is refused",
           "not Circle of the Moon USA (game code", ct.TraceError)
    coded = bytearray(full)
    coded[0xAC:0xB0] = cn.GAME_CODE.encode()
    raises(lambda: ct.summon_trace(bytes(coded), 0), "CotM's game code but another SHA-1 is refused",
           "not the unmodified USA", ct.TraceError)
    raises(lambda: ct.all_traces(b"x" * 100), "a short ROM is refused", "8 MB", ct.TraceError)

    # FlatMemory: Dana's map, no mirrors, no DMA, unaligned refused
    m = ct.FlatMemory()
    m.w32(0x02040000, 0x11223344)
    check(m.r32(0x02000000) == 0 and m.r32(0x02040000) == 0x11223344, "EWRAM is flat 2 MB (0x02040000 is not 0x02000000)")
    m.w32(0x021FFFFC, 5)
    check(m.r32(0x021FFFFC) == 5, "the last EWRAM word")
    raises(lambda: m.r32(0x02200000), "past the 2 MB: data abort", "unmapped", arm7.CpuException)
    raises(lambda: m.r8(0x00000000), "no BIOS mapped (Dana maps none)", "unmapped", arm7.CpuException)
    m.w16(0x040000DE, 0x8000)
    check(m.r16(0x040000DE) == 0x8000, "I/O is plain storage (a DMA enable bit does nothing)")
    m.w8(0x07000001, 0x7F)
    check(m.r8(0x07000001) == 0x7F, "byte stores to OAM land (Unicorn)")
    m.w32(0x08000000, 0xDEADBEEF)
    check(m.r32(0x08000000) == 0xDEADBEEF, "the ROM region is writable (Unicorn maps it RW)")
    raises(lambda: m.r32(0x02000002), "unaligned load refused", "unaligned", ct.TraceError)
    raises(lambda: m.w16(0x02000001, 1), "unaligned store refused", "unaligned", ct.TraceError)
    # self-modifying code in EWRAM: the decoded instruction is dropped
    cpu = arm7.ARM7(m)
    m.load(0x02100000, struct.pack("<HH", 0x2005, 0x4770))           # mov r0, #5; bx lr
    check(cpu.run_call(0x02100001, ()).r0 == 5, "code runs from flat EWRAM")
    m.w16(0x02100000, 0x2009)                                         # mov r0, #9 (a CPU-side store)
    check(cpu.run_call(0x02100001, ()).r0 == 9, "a store over decoded code drops it")
    m.load(0x02100000, struct.pack("<H", 0x2007))
    check(cpu.run_call(0x02100001, ()).r0 == 7, "a host load over decoded code drops it")
    # the ROM area: all 32 MB mapped as Dana maps it (zeros past the ROM), nothing above
    check(m.r32(0x09000000) == 0 and m.r32(0x09FFFFFC) == 0, "0x09xxxxxx is mapped (Dana's 32 MB ROM area)")
    m.w32(0x09FFFFFC, 0x12345678)
    check(m.r32(0x09FFFFFC) == 0x12345678 and m.read_bytes(0x09FFFFFC, 4) == struct.pack("<I", 0x12345678),
          "the last word of the ROM area")
    raises(lambda: m.r32(0x0A000000), "past the ROM area: data abort", "unmapped", arm7.CpuException)
    tr = ct.Trace(rom, 0)
    tr.mem.load(0x02100010, struct.pack("<HH", 0xDF06, 0x4770))
    raises(lambda: tr.cpu.run_call(0x02100011, ()), "an SWI is refused (Dana's Unicorn has no BIOS)", "SWI",
           ct.TraceError)
    raises(lambda: ct.summon_trace(rom, 0, 0), "0 ticks refused", "ticks", ct.TraceError)
    raises(lambda: ct.summon_trace(rom, 0, ct.MAX_TICKS + 1), "too many ticks refused", "ticks", ct.TraceError)
    check(tr.mem.r32(0x08000000 + len(rom)) == 0 and tr.mem.r32(0x09FFFFFC) == 0, "a Trace reads zeros past the ROM")

    # CPU level: an unaligned LDR and an odd-address LDRSH run through arm7 are refused
    tr.mem.load(0x02100020, struct.pack("<HH", 0x6800, 0x4770))      # ldr r0, [r0]; bx lr
    raises(lambda: tr.cpu.run_call(0x02100021, (0x02000002,)), "an unaligned LDR run by the CPU is refused",
           "unaligned 4-byte load", ct.TraceError)
    tr.mem.load(0x02100030, struct.pack("<HHH", 0x2101, 0x5E40, 0x4770))   # mov r1, #1; ldrsh r0, [r0, r1]; bx lr
    raises(lambda: tr.cpu.run_call(0x02100031, (0x02000000,)), "an odd-address LDRSH run by the CPU is refused",
           "LDRSH from the odd address 02000001", ct.TraceError)
    tr.mem.put(0x02000004, 0x8000, 2)
    check(tr.cpu.run_call(0x02100031, (0x02000003,)).r0 == 0xFFFF8000, "an even-address LDRSH runs (sign-extended)")
    tr.mem.load(0x02100040, struct.pack("<HH", 0x7800, 0x4770))      # ldrb r0, [r0]; bx lr
    tr.mem.put(0x02000005, 0x9A, 1)
    check(tr.cpu.run_call(0x02100041, (0x02000005,)).r0 == 0x9A, "an odd-address LDRB is not affected")
    # ... and inside a tick they carry the attr/tick/actor/fn context
    raises(lambda: tr._call(tr.root, 0x02100030), "a TraceError inside a call carries the context",
           "attr=0 tick=0 actor=%x fn=2100030 pc=" % tr.root, ct.TraceError)
    raises(lambda: tr._call(tr.root, 0x02100010), "an SWI inside a call carries the context too", "attr=0 tick=0",
           ct.TraceError)

    # Trace's own argument checks
    raises(lambda: ct.Trace("x" * 0x700000, 0), "Trace refuses a str ROM", "must be bytes", ct.TraceError)
    raises(lambda: ct.Trace(b"x" * 100, 0), "Trace refuses a short ROM", "a ROM of 100 bytes", ct.TraceError)
    raises(lambda: ct.Trace(bytes(ct.ROM_AREA + 1), 0), "Trace refuses a ROM over 32 MB", "32 MB", ct.TraceError)
    raises(lambda: ct.Trace(rom, 0, steps=0), "Trace refuses 0 steps", "steps", ct.TraceError)
    raises(lambda: ct.Trace(rom, 0, steps=True), "Trace refuses steps=True", "steps", ct.TraceError)
    raises(lambda: ct.Trace(rom, 0).run(0), "Trace.run refuses 0 ticks", "ticks", ct.TraceError)
    raises(lambda: ct.Trace(rom, 0).run(ct.MAX_TICKS + 1), "Trace.run refuses too many ticks", "ticks", ct.TraceError)
    raises(lambda: ct.Trace(rom, 0).run(2.0), "Trace.run refuses a float", "ticks", ct.TraceError)
    check(ct.Trace(bytearray(rom), 0).run(2) == ct.Trace(rom, 0).run(2), "a bytearray ROM traces as bytes")
    # the allocator refuses what cannot fit before it builds the block
    tr = ct.Trace(rom, 0)
    raises(lambda: tr.alloc(0xFFFFFFF0), "a 4 GB graphics block is refused (not MemoryError)", "ran out",
           ct.TraceError)
    heap = tr.heap
    raises(lambda: tr.alloc(ct.EWRAM_END - heap + 1), "one byte past EWRAM is refused", "ran out", ct.TraceError)
    check(tr.heap == heap and tr.alloc(ct.EWRAM_END - heap) == heap, "a block ending at EWRAM's end fits")
    # Dana reads the frame even when the bank is 0: a sprite whose +0x28 is unmapped fails as his does
    tr = ct.Trace(rom, 0)
    tr.mem.load(0x02100050, struct.pack("<H", 0x4770))                # bx lr
    tr.actors = [(tr.root, 0x02100050)]
    tr.mem.put(tr.root + 0x38, 0x021FFFD8)                             # bank (+0x24) the last EWRAM word, 0
    raises(lambda: tr.run(1), "bank 0 with an unmapped frame halfword fails (as Dana's)", "sprite pointer 021FFFD8",
           ct.TraceError)

    # all_traces: any iterable of attributes; the pinned hash for the ten in any order
    saved = ct.check_rom, ct.Trace, ct.TRACE_SET_SHA256

    class FakeTrace:
        def __init__(self, _rom, a):
            self.a = a

        def run(self):
            return {"attribute": self.a}
    try:
        ct.check_rom, ct.Trace = (lambda r: r), FakeTrace
        good = ct.trace_set_sha256({a: {"attribute": a} for a in range(10)})
        ct.TRACE_SET_SHA256 = good
        out = ct.all_traces(b"", (a for a in reversed(range(10))))
        check(list(out) == list(reversed(range(10))), "all_traces takes a generator and keeps the given order")
        ct.TRACE_SET_SHA256 = "0" * 64
        raises(lambda: ct.all_traces(b"", range(10)), "all_traces refuses a set that differs from the pinned one",
               "differ from the ones recorded", ct.TraceError)
        raises(lambda: ct.all_traces(b"", (a for a in (9, 3, 0, 1, 2, 4, 5, 6, 7, 8))),
               "... in any order, from a generator", "differ from the ones recorded", ct.TraceError)
        check(len(ct.all_traces(b"", [0, 1, 2])) == 3, "a partial set is not checked against the pinned hash")
        raises(lambda: ct.all_traces(b"", 5), "a non-iterable attributes is refused", "iterable", ct.TraceError)
    finally:
        ct.check_rom, ct.Trace, ct.TRACE_SET_SHA256 = saved
    check(ct.trace_set_sha256({0: r}) == ct.trace_set_sha256({0: json.loads(ct.trace_json(r))}),
          "the set sha256 depends on the file bytes only")


# =========================================================================== the ROM

def load_rom():
    if not os.path.isfile(COTM_ZIP):
        return None
    with zipfile.ZipFile(COTM_ZIP) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".gba")]
        return z.read(names[0]) if names else None


def real_rom():
    rom = load_rom()
    if rom is None:
        print("\nSKIPPED real-ROM checks (no CotM zip): %s is not here" % COTM_ZIP)
        return
    t0 = time.time()
    traces = ct.all_traces(rom)           # (checks TRACE_SET_SHA256 itself)
    t1 = time.time()
    print("     all ten traces: %.2f s" % (t1 - t0))
    check(ct.trace_set_sha256(traces) == ct.TRACE_SET_SHA256, "the trace set sha256 is the pinned one")
    again = ct.all_traces(rom, (a for a in reversed(ct.ATTRIBUTES)))
    check(ct.trace_set_sha256(again) == ct.TRACE_SET_SHA256 and list(again) == list(reversed(ct.ATTRIBUTES)),
          "deterministic: a second run (9..0, from a generator) gives the same set")
    lib = cn.Library(rom)
    for i in ct.ATTRIBUTES:
        tr = traces[i]
        t2 = time.time()
        dana = dana_file(rom, i)
        mine = ct.trace_json(tr)
        check(mine == dana, "%d %s: our file == DANA's (%d bytes, sha256 %s..., DANA %.1f s)"
              % (i, ct.NAMES[i], len(mine), hashlib.sha256(mine).hexdigest()[:16], time.time() - t2))
        # what nathan_uranus_assets.prepare asserts on a trace
        res = lib.resource("effects", 80 + i)
        bank = res.parts_offset + 0x08000000
        draws = [a for f in tr["frames"] for a in f]
        check(tr["rom_sha1"] == cn.COTM_SHA1 and len(tr["frames"]) == ct.TICKS, "%d: rom_sha1, 384 ticks" % i)
        check(tr["frames"][1][0]["bank"] == bank and all(a["bank"] == bank for a in draws),
              "%d: every draw uses effect resource %d's parts (0x%X)" % (i, 80 + i, bank))
        check(all(a["angle"] == 0 for a in draws), "%d: no rotation" % i)
        check(all(a["frame"] in res.frames for a in draws), "%d: every frame number is one of the resource's" % i)
        check(any(a["id"] % 2 == 0 for a in draws), "%d: the core (even id) draws" % i)


def main():
    synthetic()
    real_rom()
    print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
