"""A pure-Python MIPS R3000A (PlayStation 1 CPU) interpreter, for running small pieces of a game's own code.

The Mod Loader never runs native helpers, so recipes that need to trace a PS1 game's code (the "ps1-mips-trace" recipe
in docs/research/SHIELD_ROD_PORT.md) run it here instead of in a native emulator. Standard library only.

What it is:
  * R3000A integer core: every ALU, shift, mult/div, branch, jump, load and store instruction, including LWL/LWR/
    SWL/SWR; branch delay slots; load delay slots (on by default, as on the real chip); integer overflow traps
    (ADD/ADDI/SUB); address errors; SYSCALL/BREAK; reserved-instruction traps.
  * COP0: MFC0/MTC0/RFE, SR/Cause/EPC/BadVaddr/PRId, cache isolation (SR.IsC drops stores, as the BIOS uses it).
  * GTE (COP2), LWC2/SWC2: NOT implemented. Using one raises GteUnsupported (Dana's traces stub the SDK's GTE helper
    functions at the function level instead, so they never execute a COP2 instruction).
  * Memory: 2 MB main RAM (kuseg 0x00000000, kseg0 0x80000000, kseg1 0xA0000000), 1 KB scratchpad (0x1F800000,
    not via kseg1), 8 KB I/O ports (0x1F801000-0x1F802FFF, plain storage unless hooked), expansion 1 (reads all ones),
    BIOS 512 KB (0x1FC00000, read-only, empty unless loaded) and the cache-control register (0xFFFE0130). Anything
    else is a bus error. RAM mirrors (0x00200000-0x007FFFFF) are not mapped, like Dana's Unicorn set-up.
  * Hooks: read/write callbacks on physical address ranges (I/O such as the SPU at 0x1F801C00-0x1F801DFF, the
    scratchpad, or RAM), PC hooks (stub a function: set v0 and return to ra), "code ranges" (any PC outside them goes
    to one external handler, the way Dana's Unicorn code hook stubs every call that leaves the traced overlay), and
    stop addresses (a return-address trap).
  * Deterministic: no clocks, no randomness, no interrupts; the same inputs always give the same run.

Speed: each instruction is decoded once per address into a Python closure (cached; invalidated when a store or a host
write lands on a decoded word), and the run loop keeps its state in local variables. RAM loads and stores take a
memoryview fast path while no RAM hook is set. The cache holds at most R3000.CACHE_LIMIT entries; when it is full the
older half is dropped (oldest decoded first), so code spread over many addresses keeps its recent entries. Closures
capture load_delay and div_by_zero when they are built; setting either attribute flushes the cache.

Delay slots: cpu.in_delay_slot says whether the instruction at pc is a branch delay slot. It is kept across runs, so a
run that stops right after a branch and is resumed with run() still gives a fault in the slot EPC = the branch and
Cause.BD. It is cleared once the slot instruction completes (a branch whose target is its own delay slot runs that
word twice: only the first time is a delay slot).

Several CPUs may share one Memory: a store or host write over decoded code invalidates it in every CPU attached to
that Memory. cpu.close() (or a with block) detaches a CPU; a closed CPU refuses to run.

Limits (the inputs may come from untrusted recipes): max_steps is at most MAX_STEPS (50 million) per run.

Steps: RunResult.steps / cpu.steps count every instruction that completed, plus (exceptions="vector") every faulting
instruction that entered the exception vector, plus one for each PC hook that redirected (it stands in for the code it
skipped). An instruction that raised to the caller, a hook that stopped the run and a stop address are not counted.

PC hooks and delayed loads: when a load's delay slot is a hooked PC, the hook sees the loaded value in regs. A hook that
redirects (return_from_call / jump) or stops keeps it there (the load is complete). A pass-through hook leaves the load
pending: the register gets its old value back and the hooked instruction runs exactly as it would without the hook
(unless the hook wrote another value to that register, which then wins, as a write in the delay slot would).

Nested runs: a hook may call cpu.run_call(); the inner call saves and restores the registers, HI/LO, pc/npc and the
pending load, so the outer run continues unchanged (memory changes stay; a nested call with more than 4 arguments
writes the extra ones to the stack at the current sp + 16, over whatever the interrupted code keeps there, unless
run_call is given its own sp). run() clears the hook redirect and stop
requests on entry and restores them on exit, so they never leak between nested runs.

Compatibility with Dana's Unicorn traces: Unicorn emulates a MIPS32 core, which has no load delay slot and (in QEMU's
helper, as far as is known here) divides by 1 when the divisor is 0. R3000(compat="unicorn") switches to that
behaviour (load_delay=False, div_by_zero="qemu") for byte-for-byte reproduction; the default is the real R3000.

Usage:
    mem = Memory()
    mem.load(0x800A0000, dra_bin)
    cpu = R3000(mem)
    cpu.add_pc_hook(0x800160E4, lambda c: c.return_from_call(4))      # stub rand()
    res = cpu.run_call(0x8002B13C, (60, 0, 72, 0), max_steps=10000)
    print(res.v0, res.steps)

Written from the public PS1 hardware documentation (psx-spx) and the MIPS R3000 architecture; no emulator code copied.
"""
import operator
import struct
import sys
from itertools import islice

__all__ = ["Memory", "R3000", "RunResult", "CpuError", "CpuException", "StepLimit", "GteUnsupported",
           "load_psx_exe", "REG_NAMES", "MAX_STEPS"]

M32 = 0xFFFFFFFF
MAX_STEPS = 50000000            # the most instructions one run() may be asked for
SB = 0x80000000

REG_NAMES = ("zero", "at", "v0", "v1", "a0", "a1", "a2", "a3", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7",
             "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "t8", "t9", "k0", "k1", "gp", "sp", "fp", "ra")

# exception codes (COP0 Cause.ExcCode)
EXC_INT, EXC_ADEL, EXC_ADES, EXC_IBE, EXC_DBE, EXC_SYS, EXC_BP, EXC_RI, EXC_CPU, EXC_OV = 0, 4, 5, 6, 7, 8, 9, 10, 11, 12
EXC_NAMES = {0: "interrupt", 4: "address error (load/fetch)", 5: "address error (store)", 6: "bus error (fetch)",
             7: "bus error (data)", 8: "syscall", 9: "break", 10: "reserved instruction",
             11: "coprocessor unusable", 12: "arithmetic overflow"}

RAM_SIZE = 0x200000
SCRATCH_BASE, SCRATCH_SIZE = 0x1F800000, 0x400
IO_BASE, IO_SIZE = 0x1F801000, 0x2000
EXP1_BASE, EXP1_END = 0x1F000000, 0x1F800000
BIOS_BASE, BIOS_SIZE = 0x1FC00000, 0x80000

# run-loop signals returned by an instruction closure (None = fall through, >= 0 = the address after the delay slot:
# every branch and jump returns one, taken or not, so the run loop knows the next instruction is a delay slot)
_SIG_LOAD = -1      # a delayed load: ld[0] = register, ld[1] = value
_SIG_HOOK = -3      # a PC hook / external entry
_SIG_LWLR = -4      # LWL/LWR: ld = [register, aligned word, address, 0 = LWL / 1 = LWR]
_SIG_STOP = -5      # a stop address (return-address trap)


class CpuError(Exception):
    """Something the interpreter cannot go on from (base class)."""


class CpuException(CpuError):
    """A guest CPU exception (overflow, address error, bus error, syscall, break, reserved instruction...).

    With R3000(exceptions="raise") (the default) it stops the run and is raised to the caller; with
    exceptions="vector" the CPU enters its exception vector instead, as the real chip does."""

    def __init__(self, code, badvaddr=None, pc=None, detail=""):
        self.code, self.badvaddr, self.pc, self.detail = code, badvaddr, pc, detail
        super().__init__()

    def __str__(self):
        s = EXC_NAMES.get(self.code, "exception %d" % self.code)
        if self.pc is not None:
            s += " at PC=%08X" % self.pc
        if self.badvaddr is not None:
            s += " (address %08X)" % self.badvaddr
        if self.detail:
            s += ": " + self.detail
        return s


class StepLimit(CpuError):
    """The run reached max_steps before a stop address."""

    def __init__(self, steps, pc):
        self.steps, self.pc = steps, pc
        super().__init__("step limit (%d instructions) reached at PC=%08X" % (steps, pc))


class GteUnsupported(CpuError):
    """A GTE (COP2) instruction, LWC2 or SWC2 was reached; the GTE is not implemented."""

    def __init__(self, pc, word):
        self.pc, self.word = pc, word
        super().__init__("GTE (COP2) instruction %08X at PC=%08X: the GTE is not implemented. Stub the function that "
                         "uses it with a PC hook (Dana's traces replace the SDK GTE helpers in Python)." % (word, pc))


class RunResult(tuple):
    """(reason, steps, v0, v1, pc): reason is "trap" (a stop address), "hook" (a hook called cpu.stop()) or
    "limit" (max_steps with on_limit="return")."""
    __slots__ = ()

    def __new__(cls, reason, steps, v0, v1, pc):
        return tuple.__new__(cls, (reason, steps, v0, v1, pc))

    reason = property(lambda s: s[0])
    steps = property(lambda s: s[1])
    v0 = property(lambda s: s[2])
    v1 = property(lambda s: s[3])
    pc = property(lambda s: s[4])

    def __repr__(self):
        return "RunResult(reason=%r, steps=%d, v0=%08X, v1=%08X, pc=%08X)" % self


def _virt_to_phys(a):
    """(physical address, via kseg1) for a 32-bit virtual address; raises KeyError for an unmapped segment."""
    if a < 0x20000000:
        return a, False
    if 0x80000000 <= a < 0xA0000000:
        return a - 0x80000000, False
    if 0xA0000000 <= a < 0xC0000000:
        return a - 0xA0000000, True
    raise KeyError(a)


def _as_bytes(data, what):
    """data as bytes. An int (bytes(n) would allocate n zero bytes) or a str is a ValueError, as is anything else
    bytes() cannot take."""
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    if isinstance(data, str) or hasattr(type(data), "__index__"):
        raise ValueError("%s must be bytes, not %s" % (what, type(data).__name__))
    try:
        return bytes(data)
    except (TypeError, ValueError) as e:
        raise ValueError("%s must be bytes (%s)" % (what, e)) from None


def _word(x, what):
    """x as a 32-bit word: any int (operator.index; negative values wrap), else ValueError."""
    try:
        return operator.index(x) & M32
    except TypeError:
        raise ValueError("%s must be an integer, not %s" % (what, type(x).__name__)) from None


# ====================================================================================================== memory

class Memory:
    """The PS1 address space as the CPU sees it.

    Hooks are on PHYSICAL addresses (virtual & 0x1FFFFFFF), so kuseg, kseg0 and kseg1 accesses all reach them:
      add_read_hook(lo, hi, cb):  cb(phys, size) -> value, or None to read the normal storage
      add_write_hook(lo, hi, cb): cb(phys, size, value) -> True to drop the store, else it is stored as usual
    (lo inclusive, hi exclusive). A hook that overlaps main RAM turns off the CPU's RAM fast path while it is set.

    The host-side accessors (load, read_bytes, u8/u16/u32/s8/s16/s32, w8/w16/w32) never call hooks and accept any
    alignment; they keep the CPU's decoded-instruction cache in step."""

    def __init__(self, bios=None):
        self.ram = bytearray(RAM_SIZE)
        self.scratch = bytearray(SCRATCH_SIZE)
        self.io = bytearray(IO_SIZE)
        self.bios = bytearray(BIOS_SIZE)
        if bios:
            if len(bios) > BIOS_SIZE:
                raise ValueError("BIOS image larger than 512 KB")
            self.bios[:len(bios)] = bios
        self.cache_control = 0
        self.little = sys.byteorder == "little"
        mv = memoryview(self.ram)
        self.m8, self.m8s = mv, mv.cast("b")
        self.m16, self.m16s, self.m32 = mv.cast("H"), mv.cast("h"), mv.cast("I")
        # 1 = some attached CPU may hold a decoded instruction for this word (RAM / BIOS). Set on fetch, cleared only
        # after every CPU dropped the word (_code_written); a CPU's flush_cache never clears it, since other CPUs may
        # still hold that word. A stale 1 only costs one extra invalidation call.
        self.code_words = bytearray(RAM_SIZE >> 2)
        self.bios_code_words = bytearray(BIOS_SIZE >> 2)
        self.read_hooks = []
        self.write_hooks = []
        self.isolated = False                        # COP0 SR.IsC: stores go to the (not modelled) cache
        self._listeners = []                         # called when fast_ok may have changed
        self._invalidators = []                      # f(phys) for a code word that was overwritten

    # ---- hooks
    def _changed(self):
        for f in self._listeners:
            f()

    def add_read_hook(self, lo, hi, cb):
        h = (lo & 0x1FFFFFFF, ((hi - 1) & 0x1FFFFFFF) + 1, cb)
        self.read_hooks.append(h)
        self._changed()
        return h

    def add_write_hook(self, lo, hi, cb):
        h = (lo & 0x1FFFFFFF, ((hi - 1) & 0x1FFFFFFF) + 1, cb)
        self.write_hooks.append(h)
        self._changed()
        return h

    def remove_hook(self, h):
        for lst in (self.read_hooks, self.write_hooks):
            if h in lst:
                lst.remove(h)
        self._changed()

    def record_writes(self, lo, hi, out=None):
        """Append (phys, size, value) of every CPU store in [lo, hi) to a list (returned); the store still lands."""
        out = [] if out is None else out
        self.add_write_hook(lo, hi, lambda p, n, v: out.append((p, n, v)))
        return out

    @property
    def fast_ok(self):
        """True while RAM loads and stores may skip the hook lists."""
        if not self.little or self.isolated:
            return False
        return not any(lo < RAM_SIZE for lo, _hi, _cb in self.read_hooks + self.write_hooks)

    def set_isolated(self, on):
        on = bool(on)
        if on != self.isolated:
            self.isolated = on
            self._changed()

    # ---- CPU-side access (aligned; may raise CpuException)
    def _cc_read(self, a, size):
        """The cache-control register (0xFFFE0130): a byte or halfword read gets its part of the word."""
        return (self.cache_control >> (8 * (a & 3))) & (0xFF, 0xFFFF, 0, M32)[size - 1]

    def _cc_write(self, a, size, v):
        """A byte or halfword store merges into the cache-control register; a word store replaces it."""
        sh = 8 * (a & 3)
        mask = ((0xFF, 0xFFFF, 0, M32)[size - 1] << sh) & M32
        self.cache_control = (self.cache_control & ~mask & M32) | ((v << sh) & mask)

    def read(self, a, size):
        try:
            p, k1 = _virt_to_phys(a)
        except KeyError:
            if (a & ~3) == 0xFFFE0130:
                return self._cc_read(a, size)
            raise CpuException(EXC_DBE, badvaddr=a)
        for lo, hi, cb in self.read_hooks:
            if lo <= p < hi:
                v = cb(p, size)
                if v is not None:
                    return v & (0xFF, 0xFFFF, 0, 0xFFFFFFFF)[size - 1]
        return self._raw_read(p, size, k1, a)

    def read_raw(self, a, size):
        """Like read, without read hooks (SWL/SWR use it for the old word, so a store never triggers a read)."""
        try:
            p, k1 = _virt_to_phys(a)
        except KeyError:
            if (a & ~3) == 0xFFFE0130:
                return self._cc_read(a, size)
            raise CpuException(EXC_DBE, badvaddr=a)
        return self._raw_read(p, size, k1, a)

    def _raw_read(self, p, size, k1, a):
        if p < RAM_SIZE:
            return int.from_bytes(self.ram[p:p + size], "little")
        if SCRATCH_BASE <= p < SCRATCH_BASE + SCRATCH_SIZE and not k1:
            o = p - SCRATCH_BASE
            return int.from_bytes(self.scratch[o:o + size], "little")
        if IO_BASE <= p < IO_BASE + IO_SIZE:
            o = p - IO_BASE
            return int.from_bytes(self.io[o:o + size], "little")
        if BIOS_BASE <= p < BIOS_BASE + BIOS_SIZE:
            o = p - BIOS_BASE
            return int.from_bytes(self.bios[o:o + size], "little")
        if EXP1_BASE <= p < EXP1_END:
            return (0xFF, 0xFFFF, 0, 0xFFFFFFFF)[size - 1]
        raise CpuException(EXC_DBE, badvaddr=a)

    def write(self, a, size, v):
        if self.isolated:
            return
        try:
            p, k1 = _virt_to_phys(a)
        except KeyError:
            if (a & ~3) == 0xFFFE0130:
                self._cc_write(a, size, v)
                return
            raise CpuException(EXC_DBE, badvaddr=a)
        for lo, hi, cb in self.write_hooks:
            if lo <= p < hi:
                if cb(p, size, v):
                    return
        if p < RAM_SIZE:
            self.ram[p:p + size] = v.to_bytes(size, "little")
            if self.code_words[p >> 2]:
                self._code_written(p)
            return
        if SCRATCH_BASE <= p < SCRATCH_BASE + SCRATCH_SIZE and not k1:
            o = p - SCRATCH_BASE
            self.scratch[o:o + size] = v.to_bytes(size, "little")
            return
        if IO_BASE <= p < IO_BASE + IO_SIZE:
            o = p - IO_BASE
            self.io[o:o + size] = v.to_bytes(size, "little")
            return
        if BIOS_BASE <= p < BIOS_BASE + BIOS_SIZE or EXP1_BASE <= p < EXP1_END:
            return                                    # read-only / no device: ignored
        raise CpuException(EXC_DBE, badvaddr=a)

    def fetch(self, a):
        """An instruction word (no hooks). Raises CpuException for a misaligned or non-executable address."""
        if a & 3:
            raise CpuException(EXC_ADEL, badvaddr=a)
        try:
            p, _k1 = _virt_to_phys(a)
        except KeyError:
            raise CpuException(EXC_IBE, badvaddr=a)
        if p < RAM_SIZE:
            self.code_words[p >> 2] = 1
            return int.from_bytes(self.ram[p:p + 4], "little")
        if BIOS_BASE <= p < BIOS_BASE + BIOS_SIZE:
            o = p - BIOS_BASE
            self.bios_code_words[o >> 2] = 1
            return int.from_bytes(self.bios[o:o + 4], "little")
        raise CpuException(EXC_IBE, badvaddr=a)

    def _code_written(self, p):
        """Physical address p (RAM or BIOS) was overwritten: every attached CPU drops its decoded word there."""
        p &= 0x1FFFFFFC
        if p < RAM_SIZE:
            self.code_words[p >> 2] = 0
        elif BIOS_BASE <= p < BIOS_BASE + BIOS_SIZE:
            self.bios_code_words[(p - BIOS_BASE) >> 2] = 0
        for f in self._invalidators:
            f(p)

    # ---- host-side access (no hooks)
    def _region(self, a, n):
        try:
            p, k1 = _virt_to_phys(a & M32)
        except KeyError:
            raise ValueError("address %08X is not RAM, scratchpad, I/O or BIOS" % a) from None
        for base, buf, ok in ((0, self.ram, True), (SCRATCH_BASE, self.scratch, not k1), (IO_BASE, self.io, True),
                              (BIOS_BASE, self.bios, True)):
            if ok and base <= p and p + n <= base + len(buf):
                return buf, p - base, base
        raise ValueError("range %08X+%X is not inside one memory region" % (a, n))

    def load(self, a, data):
        """Copy bytes into memory (any region but expansion). Invalidates decoded code in the range (RAM and BIOS).
        data: a bytes-like object (or an iterable of byte values); an int is refused (bytes(n) would allocate n)."""
        data = _as_bytes(data, "Memory.load data")
        buf, o, base = self._region(a, len(data))
        buf[o:o + len(data)] = data
        cw = self.code_words if base == 0 else (self.bios_code_words if base == BIOS_BASE else None)
        if cw is not None:
            lo, hi = o >> 2, (o + len(data) + 3) >> 2
            i = cw.find(1, lo, hi)
            while i >= 0:
                self._code_written(base + (i << 2))
                i = cw.find(1, i + 1, hi)

    def read_bytes(self, a, n):
        buf, o, _ = self._region(a, n)
        return bytes(buf[o:o + n])

    def u8(self, a):
        return self.read_bytes(a, 1)[0]

    def u16(self, a):
        return int.from_bytes(self.read_bytes(a, 2), "little")

    def u32(self, a):
        return int.from_bytes(self.read_bytes(a, 4), "little")

    def s8(self, a):
        return int.from_bytes(self.read_bytes(a, 1), "little", signed=True)

    def s16(self, a):
        return int.from_bytes(self.read_bytes(a, 2), "little", signed=True)

    def s32(self, a):
        return int.from_bytes(self.read_bytes(a, 4), "little", signed=True)

    def w8(self, a, v):
        self.load(a, (v & 0xFF).to_bytes(1, "little"))

    def w16(self, a, v):
        self.load(a, (v & 0xFFFF).to_bytes(2, "little"))

    def w32(self, a, v):
        self.load(a, (v & M32).to_bytes(4, "little"))


def load_psx_exe(mem, exe):
    """Copy a PS-X EXE's text into memory. Returns dict(pc, gp, addr, size, sp)."""
    if exe[:8] != b"PS-X EXE" or len(exe) < 0x800:
        raise ValueError("not a PS-X EXE")
    pc, gp, addr, size = struct.unpack_from("<4I", exe, 0x10)
    sp_base, sp_size = struct.unpack_from("<2I", exe, 0x30)
    if size > len(exe) - 0x800:
        raise ValueError("PS-X EXE text size %X is larger than the file" % size)
    mem.load(addr, exe[0x800:0x800 + size])
    return {"pc": pc, "gp": gp, "addr": addr, "size": size, "sp": (sp_base + sp_size) & M32}


# ====================================================================================== load/store closure makers
# Generated once at import from small templates (fast RAM path + slow path, delayed or immediate write), so the
# hot closures carry no mode tests.

_LOADS = {  # op: (name, size, fast view attribute, signed, fast mask)
    0x20: ("lb", 1, "m8s", True, 0x7FE00000), 0x24: ("lbu", 1, "m8", False, 0x7FE00000),
    0x21: ("lh", 2, "m16s", True, 0x7FE00001), 0x25: ("lhu", 2, "m16", False, 0x7FE00001),
    0x23: ("lw", 4, "m32", False, 0x7FE00003),
}
_STORES = {0x28: ("sb", 1, "m8", 0xFF, 0x7FE00000), 0x29: ("sh", 2, "m16", 0xFFFF, 0x7FE00001),
           0x2B: ("sw", 4, "m32", M32, 0x7FE00003)}
_SHIFT = {1: 0, 2: 1, 4: 2}
_SEXT = {1: "v = ((v ^ 0x80) - 0x80) & 0xFFFFFFFF\n", 2: "v = ((v ^ 0x8000) - 0x8000) & 0xFFFFFFFF\n", 4: ""}


def _make_load_factory(size, signed, fmask, fast, delay):
    sh = _SHIFT[size]
    src = ["def mk(r, ld, s, t, imm, m, slow):\n", " def f():\n", "  a = (r[s] + imm) & 0xFFFFFFFF\n"]
    if fast:
        src.append("  if a & %d:\n   v = slow(a)\n" % fmask)
        if signed:
            src.append("   " + _SEXT[size])
        src.append("  else:\n   v = m[(a & 0x1FFFFF) >> %d]%s\n" % (sh, " & 0xFFFFFFFF" if signed else ""))
    else:
        src.append("  v = slow(a)\n")
        if signed:
            src.append("  " + _SEXT[size])
    if delay:
        src.append("  ld[0] = t\n  ld[1] = v\n  return -1\n")
    else:
        src.append("  if t:\n   r[t] = v\n")
    src.append(" return f\n")
    ns = {}
    exec("".join(src), ns)    # noqa: S102 - our own fixed template
    return ns["mk"]


def _make_store_factory(size, vmask, fmask, fast):
    sh = _SHIFT[size]
    val = "r[t]" if size == 4 else "r[t] & %d" % vmask
    src = ["def mk(r, s, t, imm, m, slow, cw, inval):\n", " def f():\n", "  a = (r[s] + imm) & 0xFFFFFFFF\n"]
    if fast:
        src.append("  if a & %d:\n   slow(a, %s)\n  else:\n   p = a & 0x1FFFFF\n   m[p >> %d] = %s\n"
                   "   if cw[p >> 2]:\n    inval(p)\n" % (fmask, val, sh, val))
    else:
        src.append("  slow(a, %s)\n" % val)
    src.append(" return f\n")
    ns = {}
    exec("".join(src), ns)    # noqa: S102 - our own fixed template
    return ns["mk"]


_LOAD_MK = {(op, fast, delay): _make_load_factory(size, signed, fmask, fast, delay)
            for op, (_n, size, _v, signed, fmask) in _LOADS.items() for fast in (0, 1) for delay in (0, 1)}
_STORE_MK = {(op, fast): _make_store_factory(size, vmask, fmask, fast)
             for op, (_n, size, _v, vmask, fmask) in _STORES.items() for fast in (0, 1)}


def _merge_lwlr(kind, k, w, cur):
    """LWL (kind 0) / LWR (kind 1) merge of aligned word w into register value cur, byte offset k (little-endian)."""
    if kind == 0:
        return ((cur & (0x00FFFFFF, 0x0000FFFF, 0x000000FF, 0)[k]) | (w << (24 - 8 * k))) & M32
    return ((cur & (0, 0xFF000000, 0xFFFF0000, 0xFFFFFF00)[k]) | (w >> (8 * k))) & M32


def _nop():
    return None


def _check_steps(n):
    try:
        n = operator.index(n)
    except TypeError:
        raise ValueError("max_steps must be a whole number, not %s" % type(n).__name__) from None
    if not 0 <= n <= MAX_STEPS:
        raise ValueError("max_steps must be 0..%d (got %d)" % (MAX_STEPS, n))
    return n


# ========================================================================================================== CPU

class R3000:
    """The CPU. State: regs (list of 32 unsigned ints; regs[0] stays 0), hilo ([hi, lo]), cop0 (list of 32),
    pc / npc (the next two instruction addresses: npc differs from pc + 4 right after a taken branch).

    load_delay   True: a loaded value reaches its register one instruction late (R3000). False: at once (MIPS32,
                 as Unicorn does).
    exceptions   "raise": a guest exception stops the run with CpuException (pc left at the faulting instruction).
                 "vector": the CPU takes it (EPC, Cause, BadVaddr, SR stack) and jumps to 0x80000080 (0xBFC00180
                 with SR.BEV).
    div_by_zero  "r3000": lo = -1 (or +1 for a negative dividend; DIVU: 0xFFFFFFFF), hi = dividend.
                 "qemu": divide by 1 instead (lo = dividend, hi = 0), what Unicorn's MIPS32 core is believed to do.
    compat       "unicorn" sets load_delay=False and div_by_zero="qemu" (unless they are given).
    load_delay and div_by_zero may be changed later; that flushes the decoded-instruction cache."""

    CACHE_LIMIT = 65536             # decoded entries kept per CPU; when full, the older half is dropped

    def __init__(self, mem=None, load_delay=None, exceptions="raise", div_by_zero=None, compat=None):
        if compat not in (None, "r3000", "unicorn"):
            raise ValueError("compat must be None, 'r3000' or 'unicorn'")
        uni = compat == "unicorn"
        self._load_delay = (not uni) if load_delay is None else bool(load_delay)
        self._div_by_zero = div_by_zero or ("qemu" if uni else "r3000")
        if self._div_by_zero not in ("r3000", "qemu"):
            raise ValueError("div_by_zero must be 'r3000' or 'qemu'")
        if exceptions not in ("raise", "vector"):
            raise ValueError("exceptions must be 'raise' or 'vector'")
        self.exceptions = exceptions
        self.mem = mem if mem is not None else Memory()
        self.regs = [0] * 32
        self.hilo = [0, 0]
        self.cop0 = [0] * 32
        self.cop0[12] = 0x00400000      # SR: BEV set at reset
        self.cop0[15] = 0x00000002      # PRId: R3000A
        self.pc, self.npc = 0xBFC00000, 0xBFC00004
        self.steps = 0                  # total instructions run by this CPU
        self._pr = self._pv = 0         # pending delayed load (register, value)
        self.in_delay_slot = False      # the instruction at pc is a branch delay slot (kept across runs)
        self._ld = [0, 0, 0, 0]
        self._cache = {}                # pc -> (closure, destination register or -1 for special entries)
        self._orig = {}                 # pc -> real instruction entry behind a hook
        self.pc_hooks = {}
        self._stops = set()
        self._ranges = None
        self._on_external = None
        self._redirect = None
        self._halt = False
        self._depth = 0                 # run() nesting (a hook calling run_call)
        self._closed = False
        self._fast = self.mem.fast_ok
        self._slowfns = None
        self.mem._listeners.append(self._mem_mode_changed)
        self.mem._invalidators.append(self._invalidate_word)

    # ---------------------------------------------------------------- set-up
    @property
    def load_delay(self):
        return self._load_delay

    @load_delay.setter
    def load_delay(self, on):
        on = bool(on)
        if on != self._load_delay:
            self._load_delay = on
            self.flush_cache()

    @property
    def div_by_zero(self):
        return self._div_by_zero

    @div_by_zero.setter
    def div_by_zero(self, mode):
        if mode not in ("r3000", "qemu"):
            raise ValueError("div_by_zero must be 'r3000' or 'qemu'")
        if mode != self._div_by_zero:
            self._div_by_zero = mode
            self.flush_cache()

    def flush_cache(self):
        """Drop this CPU's decoded instructions (the Memory's shared code-word map is left alone)."""
        self._cache.clear()
        self._orig.clear()

    def close(self):
        """Detach from the Memory (no more invalidation or mode callbacks). The CPU cannot run afterwards."""
        mem = self.mem
        for lst, f in ((mem._listeners, self._mem_mode_changed), (mem._invalidators, self._invalidate_word)):
            try:
                lst.remove(f)
            except ValueError:
                pass
        self.flush_cache()
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _mem_mode_changed(self):
        fast = self.mem.fast_ok
        if fast != self._fast:
            self._fast = fast
            self.flush_cache()

    def _invalidate_word(self, p):
        p &= 0x1FFFFFFC
        for base in (0, 0x80000000, 0xA0000000):
            self._cache.pop(base | p, None)
            self._orig.pop(base | p, None)

    def _forget(self, pc):
        self._cache.pop(pc & M32, None)

    def add_pc_hook(self, pc, cb):
        """cb(cpu) runs when execution reaches pc, before the instruction there. It may call
        cpu.return_from_call(v0) (a function stub), cpu.jump(addr) or cpu.stop(); otherwise the instruction runs."""
        self.pc_hooks[pc & M32] = cb
        self._forget(pc)

    def remove_pc_hook(self, pc):
        self.pc_hooks.pop(pc & M32, None)
        self._forget(pc)

    def add_stop(self, pc):
        self._stops.add(pc & M32)
        self._forget(pc)

    def remove_stop(self, pc):
        self._stops.discard(pc & M32)
        self._forget(pc)

    def set_code_ranges(self, ranges, on_external):
        """Only PCs inside ranges [(lo, hi), ...] execute; reaching any other PC calls on_external(cpu) (like a PC
        hook). PC hooks and stop addresses take priority. set_code_ranges(None, None) turns it off."""
        self._ranges = None if ranges is None else tuple((lo & M32, hi & M32) for lo, hi in ranges)
        self._on_external = on_external
        self._cache.clear()
        self._orig.clear()

    # ---------------------------------------------------------------- hook helpers
    def arg(self, i):
        """Argument i of the function being entered (o32: a0-a3, then the stack at sp+16). CpuError when the stack
        slot is not readable memory."""
        if i < 0:
            raise ValueError("argument number must be >= 0")
        if i < 4:
            return self.regs[4 + i]
        a = (self.regs[29] + 16 + 4 * (i - 4)) & M32
        try:
            return self.mem.u32(a)
        except ValueError:
            raise CpuError("argument %d: stack address %08X (sp=%08X) is not readable memory"
                           % (i, a, self.regs[29])) from None

    def return_from_call(self, v0=None, v1=None):
        if v0 is not None:
            self.regs[2] = v0 & M32
        if v1 is not None:
            self.regs[3] = v1 & M32
        self._redirect = self.regs[31]

    def jump(self, addr):
        self._redirect = addr & M32

    def stop(self):
        self._halt = True

    # ---------------------------------------------------------------- COP0
    def _mtc0(self, d, v):
        c0 = self.cop0
        if d == 13:
            c0[13] = (c0[13] & ~0x300) | (v & 0x300)
        elif d in (8, 14, 15):
            return                       # BadVaddr, EPC, PRId: read-only
        else:
            c0[d] = v & M32
            if d == 12:
                self.mem.set_isolated(v & 0x10000)

    def _rfe(self):
        sr = self.cop0[12]
        self.cop0[12] = (sr & ~0x0F) | ((sr >> 2) & 0x0F)

    def _take_exception(self, e, pc, bd):
        """Enter the exception vector. bd: the faulting instruction ran in a branch delay slot (the run loop knows)."""
        c0 = self.cop0
        c0[14] = (pc - 4) & M32 if bd else pc
        c0[13] = (c0[13] & 0x300) | (e.code << 2) | (0x80000000 if bd else 0)
        if e.code == EXC_CPU and e.detail.startswith("cop"):
            c0[13] |= int(e.detail[3]) << 28
        if e.code in (EXC_ADEL, EXC_ADES) and e.badvaddr is not None:
            c0[8] = e.badvaddr
        sr = c0[12]
        c0[12] = (sr & ~0x3F) | ((sr << 2) & 0x3F)
        return 0xBFC00180 if sr & 0x400000 else 0x80000080

    # ---------------------------------------------------------------- decoding
    def _evict(self, d):
        """d (the decode cache or _orig) is full: drop its older half (dicts keep insertion order)."""
        drop = max(1, len(d) - self.CACHE_LIMIT // 2)
        for k in list(islice(d, drop)):
            del d[k]

    def _decode(self, pc):
        """Cache entry for pc (made on first execution)."""
        if len(self._cache) >= self.CACHE_LIMIT:
            self._evict(self._cache)
        if pc in self._stops:
            e = (_sig_stop, -1)
        elif pc in self.pc_hooks:
            e = (_sig_hook, -1)
        elif self._ranges is not None and not any(lo <= pc < hi for lo, hi in self._ranges):
            e = (_sig_hook, -1)
        else:
            e = self._build(self.mem.fetch(pc), pc)
        self._cache[pc] = e
        return e

    def _original(self, pc):
        e = self._orig.get(pc)
        if e is None:
            if len(self._orig) >= self.CACHE_LIMIT:
                self._evict(self._orig)
            e = self._orig[pc] = self._build(self.mem.fetch(pc), pc)
        return e

    def _slow_fns(self):
        if self._slowfns is not None:
            return self._slowfns
        mem = self.mem
        rd, wr = mem.read, mem.write

        def r8(a):
            return rd(a, 1)

        def r16(a):
            if a & 1:
                raise CpuException(EXC_ADEL, badvaddr=a)
            return rd(a, 2)

        def r32(a):
            if a & 3:
                raise CpuException(EXC_ADEL, badvaddr=a)
            return rd(a, 4)

        def w8(a, v):
            wr(a, 1, v)

        def w16(a, v):
            if a & 1:
                raise CpuException(EXC_ADES, badvaddr=a)
            wr(a, 2, v)

        def w32(a, v):
            if a & 3:
                raise CpuException(EXC_ADES, badvaddr=a)
            wr(a, 4, v)
        self._slowfns = ({1: r8, 2: r16, 4: r32}, {1: w8, 2: w16, 4: w32})
        return self._slowfns

    def _build(self, w, pc):
        r = self.regs
        hl = self.hilo
        ld = self._ld
        op = w >> 26
        s = (w >> 21) & 31
        t = (w >> 16) & 31
        d = (w >> 11) & 31
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        uimm = simm & M32
        NOP = (_nop, 0)

        def raiser(code, detail=""):
            def f():
                raise CpuException(code, detail=detail)
            return (f, 0)

        if op == 0:
            fn = w & 63
            sa = (w >> 6) & 31
            if fn in (0, 2, 3, 4, 6, 7, 0x10, 0x12, 0x21, 0x23, 0x24, 0x25, 0x26, 0x27, 0x2A, 0x2B) and d == 0:
                return NOP
            if fn == 0x00:
                def f():
                    r[d] = (r[t] << sa) & 0xFFFFFFFF
            elif fn == 0x02:
                def f():
                    r[d] = r[t] >> sa
            elif fn == 0x03:
                def f():
                    r[d] = (((r[t] ^ 0x80000000) - 0x80000000) >> sa) & 0xFFFFFFFF
            elif fn == 0x04:
                def f():
                    r[d] = (r[t] << (r[s] & 31)) & 0xFFFFFFFF
            elif fn == 0x06:
                def f():
                    r[d] = r[t] >> (r[s] & 31)
            elif fn == 0x07:
                def f():
                    r[d] = (((r[t] ^ 0x80000000) - 0x80000000) >> (r[s] & 31)) & 0xFFFFFFFF
            elif fn == 0x08:
                def f():
                    return r[s]
                return (f, 0)
            elif fn == 0x09:
                link = (pc + 8) & M32
                if d == 0:
                    def f():
                        return r[s]
                else:
                    def f():
                        x = r[s]
                        r[d] = link
                        return x
                return (f, d)
            elif fn == 0x0C:
                return raiser(EXC_SYS)
            elif fn == 0x0D:
                return raiser(EXC_BP, "code %X" % ((w >> 6) & 0xFFFFF))
            elif fn == 0x10:
                def f():
                    r[d] = hl[0]
            elif fn == 0x11:
                def f():
                    hl[0] = r[s]
                return (f, 0)
            elif fn == 0x12:
                def f():
                    r[d] = hl[1]
            elif fn == 0x13:
                def f():
                    hl[1] = r[s]
                return (f, 0)
            elif fn == 0x18:
                def f():
                    p = ((r[s] ^ 0x80000000) - 0x80000000) * ((r[t] ^ 0x80000000) - 0x80000000)
                    hl[0] = (p >> 32) & 0xFFFFFFFF
                    hl[1] = p & 0xFFFFFFFF
                return (f, 0)
            elif fn == 0x19:
                def f():
                    p = r[s] * r[t]
                    hl[0] = p >> 32
                    hl[1] = p & 0xFFFFFFFF
                return (f, 0)
            elif fn == 0x1A:
                qemu = self.div_by_zero == "qemu"

                def f():
                    n = r[s]
                    m = r[t]
                    if m == 0:
                        if qemu:
                            hl[0] = 0
                            hl[1] = n
                        else:
                            hl[0] = n
                            hl[1] = 1 if n & 0x80000000 else 0xFFFFFFFF
                        return
                    if n == 0x80000000 and m == 0xFFFFFFFF:
                        hl[0] = 0
                        hl[1] = 0x80000000
                        return
                    ns = (n ^ 0x80000000) - 0x80000000
                    ms = (m ^ 0x80000000) - 0x80000000
                    q = abs(ns) // abs(ms)
                    if (ns < 0) != (ms < 0):
                        q = -q
                    hl[1] = q & 0xFFFFFFFF
                    hl[0] = (ns - q * ms) & 0xFFFFFFFF
                return (f, 0)
            elif fn == 0x1B:
                qemu = self.div_by_zero == "qemu"

                def f():
                    n = r[s]
                    m = r[t]
                    if m == 0:
                        if qemu:
                            hl[0] = 0
                            hl[1] = n
                        else:
                            hl[0] = n
                            hl[1] = 0xFFFFFFFF
                        return
                    hl[1] = n // m
                    hl[0] = n % m
                return (f, 0)
            elif fn == 0x20:
                def f():
                    a = r[s]
                    b = r[t]
                    x = (a + b) & 0xFFFFFFFF
                    if (a ^ x) & (b ^ x) & 0x80000000:
                        raise CpuException(EXC_OV)
                    if d:
                        r[d] = x
                return (f, d)
            elif fn == 0x21:
                if t == 0:
                    def f():
                        r[d] = r[s]
                elif s == 0:
                    def f():
                        r[d] = r[t]
                else:
                    def f():
                        r[d] = (r[s] + r[t]) & 0xFFFFFFFF
            elif fn == 0x22:
                def f():
                    a = r[s]
                    b = r[t]
                    x = (a - b) & 0xFFFFFFFF
                    if (a ^ b) & (a ^ x) & 0x80000000:
                        raise CpuException(EXC_OV)
                    if d:
                        r[d] = x
                return (f, d)
            elif fn == 0x23:
                def f():
                    r[d] = (r[s] - r[t]) & 0xFFFFFFFF
            elif fn == 0x24:
                def f():
                    r[d] = r[s] & r[t]
            elif fn == 0x25:
                if t == 0:
                    def f():
                        r[d] = r[s]
                elif s == 0:
                    def f():
                        r[d] = r[t]
                else:
                    def f():
                        r[d] = r[s] | r[t]
            elif fn == 0x26:
                def f():
                    r[d] = r[s] ^ r[t]
            elif fn == 0x27:
                def f():
                    r[d] = (r[s] | r[t]) ^ 0xFFFFFFFF
            elif fn == 0x2A:
                def f():
                    r[d] = 1 if (r[s] ^ 0x80000000) < (r[t] ^ 0x80000000) else 0
            elif fn == 0x2B:
                def f():
                    r[d] = 1 if r[s] < r[t] else 0
            else:
                return raiser(EXC_RI, "SPECIAL function %02X" % fn)
            return (f, d)

        if op == 1:                                        # BLTZ / BGEZ / BLTZAL / BGEZAL
            target = (pc + 4 + (simm << 2)) & M32
            link = (t & 0x1E) == 0x10
            ge = t & 1
            la = (pc + 8) & M32
            if link:
                if ge:
                    def f():
                        x = r[s]
                        r[31] = la
                        if not x & 0x80000000:
                            return target
                        return la
                else:
                    def f():
                        x = r[s]
                        r[31] = la
                        if x & 0x80000000:
                            return target
                        return la
                return (f, 31)
            if ge:
                def f():
                    if not r[s] & 0x80000000:
                        return target
                    return la
            else:
                def f():
                    if r[s] & 0x80000000:
                        return target
                    return la
            return (f, 0)

        if op in (2, 3):                                   # J / JAL
            target = ((pc + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
            if op == 2:
                def f():
                    return target
                return (f, 0)
            la = (pc + 8) & M32

            def f():
                r[31] = la
                return target
            return (f, 31)

        if 4 <= op <= 7:
            target = (pc + 4 + (simm << 2)) & M32
            fall = (pc + 8) & M32
            if op == 4:
                if s == t:
                    def f():
                        return target
                else:
                    def f():
                        if r[s] == r[t]:
                            return target
                        return fall
            elif op == 5:
                def f():
                    if r[s] != r[t]:
                        return target
                    return fall
            elif op == 6:
                def f():
                    x = r[s]
                    if x == 0 or x & 0x80000000:
                        return target
                    return fall
            else:
                def f():
                    x = r[s]
                    if x and not x & 0x80000000:
                        return target
                    return fall
            return (f, 0)

        if op == 8:                                        # ADDI (traps)
            def f():
                a = r[s]
                x = (a + uimm) & 0xFFFFFFFF
                if (a ^ x) & (uimm ^ x) & 0x80000000:
                    raise CpuException(EXC_OV)
                if t:
                    r[t] = x
            return (f, t)

        if 9 <= op <= 15:
            if t == 0:
                return NOP
            if op == 9:
                if s == 0:
                    def f():
                        r[t] = uimm
                else:
                    def f():
                        r[t] = (r[s] + simm) & 0xFFFFFFFF
            elif op == 10:
                bi = uimm ^ 0x80000000

                def f():
                    r[t] = 1 if (r[s] ^ 0x80000000) < bi else 0
            elif op == 11:
                def f():
                    r[t] = 1 if r[s] < uimm else 0
            elif op == 12:
                def f():
                    r[t] = r[s] & imm
            elif op == 13:
                if s == 0:
                    def f():
                        r[t] = imm
                else:
                    def f():
                        r[t] = r[s] | imm
            elif op == 14:
                def f():
                    r[t] = r[s] ^ imm
            else:
                c = imm << 16

                def f():
                    r[t] = c
            return (f, t)

        if op == 0x10:                                     # COP0
            c0 = self.cop0
            if s == 0:                                     # MFC0 (delayed like a load)
                if self.load_delay:
                    def f():
                        ld[0] = t
                        ld[1] = c0[d]
                        return -1
                else:
                    def f():
                        if t:
                            r[t] = c0[d]
                return (f, t)
            if s == 4:                                     # MTC0
                mtc0 = self._mtc0

                def f():
                    mtc0(d, r[t])
                return (f, 0)
            if s & 0x10 and (w & 63) == 0x10:              # RFE
                rfe = self._rfe

                def f():
                    rfe()
                return (f, 0)
            return raiser(EXC_RI, "COP0 %08X" % w)

        if op == 0x12 or op in (0x32, 0x3A):
            raise GteUnsupported(pc, w)
        if op in (0x11, 0x13):
            return raiser(EXC_CPU, "cop%d" % (op - 0x10))
        if op in (0x30, 0x31, 0x33, 0x38, 0x39, 0x3B):
            return raiser(EXC_CPU, "cop%d" % (op & 3))

        mem = self.mem
        fast = 1 if self._fast else 0
        if op in _LOADS:
            name, size, view, _sg, _fm = _LOADS[op]
            rds, _wrs = self._slow_fns()
            delay = 1 if self.load_delay else 0
            f = _LOAD_MK[(op, fast, delay)](r, ld, s, t, simm, getattr(mem, view), rds[size])
            return (f, t)
        if op in _STORES:
            name, size, view, _vm, _fm = _STORES[op]
            _rds, wrs = self._slow_fns()
            f = _STORE_MK[(op, fast)](r, s, t, simm, getattr(mem, view), wrs[size], mem.code_words,
                                      mem._code_written)     # through the Memory: every attached CPU drops it
            return (f, 0)
        if op in (0x22, 0x26):                             # LWL / LWR
            kind = 0 if op == 0x22 else 1
            rd = mem.read
            if self.load_delay:
                def f():
                    a = (r[s] + simm) & 0xFFFFFFFF
                    ld[0] = t
                    ld[1] = rd(a & 0xFFFFFFFC, 4)
                    ld[2] = a
                    ld[3] = kind
                    return -4
            else:
                def f():
                    a = (r[s] + simm) & 0xFFFFFFFF
                    v = _merge_lwlr(kind, a & 3, rd(a & 0xFFFFFFFC, 4), r[t])
                    if t:
                        r[t] = v
            return (f, t)
        if op in (0x2A, 0x2E):                             # SWL / SWR
            rd, wr = mem.read_raw, mem.write               # the old word: no read hooks (a store reads nothing)
            if op == 0x2A:
                def f():
                    a = (r[s] + simm) & 0xFFFFFFFF
                    k = a & 3
                    al = a & 0xFFFFFFFC
                    if k == 3:
                        wr(al, 4, r[t])
                    else:
                        old = rd(al, 4)
                        wr(al, 4, (old & (0xFFFFFF00, 0xFFFF0000, 0xFF000000)[k]) | (r[t] >> (24 - 8 * k)))
            else:
                def f():
                    a = (r[s] + simm) & 0xFFFFFFFF
                    k = a & 3
                    al = a & 0xFFFFFFFC
                    if k == 0:
                        wr(al, 4, r[t])
                    else:
                        old = rd(al, 4)
                        wr(al, 4, ((old & (0, 0xFF, 0xFFFF, 0xFFFFFF)[k]) | (r[t] << (8 * k))) & 0xFFFFFFFF)
            return (f, 0)
        return raiser(EXC_RI, "opcode %02X" % op)

    # ---------------------------------------------------------------- running
    def run(self, max_steps=1000000, on_limit="raise"):
        """Run from (pc, npc) until a stop address, a hook's cpu.stop() or max_steps (at most MAX_STEPS).
        Returns a RunResult."""
        max_steps = _check_steps(max_steps)
        if on_limit not in ("raise", "return"):
            raise ValueError("on_limit must be 'raise' or 'return'")
        if self._closed:
            raise CpuError("this CPU was closed")
        r = self.regs
        get = self._cache.get
        decode = self._decode
        ld = self._ld
        saved = (self._redirect, self._halt, ld[:])
        self._redirect = None
        self._halt = False
        self._depth += 1
        pc, npc, pr, pv = self.pc, self.npc, self._pr, self._pv
        self._pr = self._pv = 0                            # the pending load lives in pr/pv until the run ends
        # bdn: the loop index (n) of the instruction that is a delay slot (set by a branch / jump to its n + 1, so a
        # branch whose target is its own slot does not mark the second execution); nxt: the index of the next
        # instruction not run when the loop is left, so in_delay_slot = (bdn == nxt) on the way out
        bdn = 0 if self.in_delay_slot else -1
        nxt = 0
        done = 0
        reason = None
        remaining = max_steps
        try:
            while reason is None and remaining > 0:
                n = 0
                try:
                    for n in range(remaining):
                        e = get(pc)
                        if e is None:
                            e = decode(pc)
                        f, dst = e
                        t = f()
                        if t is None:
                            if pr:
                                if dst != pr:
                                    r[pr] = pv
                                pr = 0
                            pc = npc
                            npc = pc + 4
                        elif t >= 0:
                            if pr:
                                if dst != pr:
                                    r[pr] = pv
                                pr = 0
                            pc = npc
                            npc = t
                            bdn = n + 1
                        elif t == -1:
                            if pr and dst != pr:
                                r[pr] = pv
                            pr = ld[0]
                            pv = ld[1]
                            pc = npc
                            npc = pc + 4
                        elif t == -4:
                            rt = ld[0]
                            cur = pv if (pr and pr == rt) else r[rt]
                            if pr and pr != rt:
                                r[pr] = pv
                            pr = rt
                            pv = _merge_lwlr(ld[3], ld[2] & 3, ld[1], cur)
                            pc = npc
                            npc = pc + 4
                        elif t == -5:
                            if pr:
                                r[pr] = pv
                                pr = 0
                            reason = "trap"
                            break
                        else:
                            # PC hook / external handler: it sees a pending load's value in regs
                            cb = self.pc_hooks.get(pc) or self._on_external
                            if cb is None:
                                raise CpuError("no hook for PC %08X" % pc)
                            self.pc, self.npc = pc, npc
                            old = 0
                            if pr:
                                old = r[pr]
                                r[pr] = pv
                            self._pr = self._pv = 0
                            self._redirect = None
                            self._halt = False
                            cb(self)
                            if self._halt:
                                pr = 0                     # the load is complete
                                reason = "hook"
                                break
                            if self._redirect is not None:
                                pr = 0
                                pc = self._redirect & M32
                                npc = pc + 4
                                bdn = -1
                                continue
                            if pr:
                                if r[pr] == pv:
                                    r[pr] = old            # pass-through: the load stays pending
                                else:
                                    pr = 0                 # the hook wrote that register: its value wins
                            f, dst = self._original(pc)
                            t = f()
                            if t is None:
                                if pr:
                                    if dst != pr:
                                        r[pr] = pv
                                    pr = 0
                                pc = npc
                                npc = pc + 4
                            elif t >= 0:
                                if pr:
                                    if dst != pr:
                                        r[pr] = pv
                                    pr = 0
                                pc = npc
                                npc = t
                                bdn = n + 1
                            elif t == -1:
                                if pr and dst != pr:
                                    r[pr] = pv
                                pr = ld[0]
                                pv = ld[1]
                                pc = npc
                                npc = pc + 4
                            else:                          # -4
                                rt = ld[0]
                                cur = pv if (pr and pr == rt) else r[rt]
                                if pr and pr != rt:
                                    r[pr] = pv
                                pr = rt
                                pv = _merge_lwlr(ld[3], ld[2] & 3, ld[1], cur)
                                pc = npc
                                npc = pc + 4
                    else:
                        done += remaining
                        nxt = remaining
                        remaining = 0
                        break
                    done += n
                    remaining -= n
                    nxt = n
                except CpuException as ex:
                    done += n
                    remaining -= n
                    nxt = n
                    if ex.pc is None:
                        ex.pc = pc
                    if pr:
                        r[pr] = pv
                        pr = 0
                    if self.exceptions == "raise":
                        raise
                    pc = self._take_exception(ex, pc, n == bdn)
                    npc = pc + 4
                    bdn = -1
                    nxt = 0
                    done += 1                              # the faulting instruction took the exception
                    remaining -= 1
                except BaseException:
                    done += n                              # GteUnsupported, a missing hook, a hook's own error...
                    nxt = n
                    raise
            r[0] = 0
        finally:
            self.pc, self.npc, self._pr, self._pv = pc, npc, pr, pv
            self.in_delay_slot = bdn == nxt
            self.steps += done
            self._depth -= 1
            self._redirect, self._halt = saved[0], saved[1]
            ld[:] = saved[2]
        if reason is None:
            if on_limit == "raise":
                raise StepLimit(done, pc)
            reason = "limit"
        return RunResult(reason, done, r[2], r[3], pc)

    def run_call(self, func, args=(), ra_trap=0x801F0000, max_steps=1000000, sp=None, on_limit="raise"):
        """Call the guest function at func with args (a0-a3, then the stack at sp+16...), return address ra_trap;
        run until it returns there. 0x801F0000 is the trap address Dana's Unicorn traces use.

        From inside a hook (a nested run) the call saves the registers, HI/LO, pc/npc and the pending load, and
        restores them afterwards, so the outer run goes on unchanged (memory writes stay); read the result from the
        returned RunResult. At the top level the CPU keeps the state the function left.

        func, ra_trap, sp (None = the current sp) and each argument must be integers (negative values wrap to 32
        bits); anything else is a ValueError, raised before any state changes. Arguments past the fourth are written
        to the stack at sp + 16; in a nested call without its own sp that is the interrupted code's stack.
        A load still pending from an earlier run (on_limit="return") is completed first, so it cannot land on the
        new arguments or ra."""
        max_steps = _check_steps(max_steps)
        if on_limit not in ("raise", "return"):
            raise ValueError("on_limit must be 'raise' or 'return'")
        if self._closed:
            raise CpuError("this CPU was closed")
        func = _word(func, "run_call func")
        ra_trap = _word(ra_trap, "run_call ra_trap")
        if isinstance(args, (str, bytes, bytearray)):
            raise ValueError("run_call args must be a sequence of integers, not %s" % type(args).__name__)
        try:
            args = list(args)
        except TypeError:
            raise ValueError("run_call args must be a sequence of integers, not %s" % type(args).__name__) from None
        args = [_word(v, "run_call argument %d" % i) for i, v in enumerate(args)]
        r = self.regs
        new_sp = r[29] if sp is None else _word(sp, "run_call sp")
        extra = args[4:]
        if extra:
            at = (new_sp + 16) & M32
            try:
                self.mem._region(at, 4 * len(extra))
            except ValueError:
                raise CpuError("run_call: %d stack argument(s) at %08X (sp=%08X) do not fit in memory"
                               % (len(extra), at, new_sp)) from None
        nested = self._depth > 0
        saved = None
        if nested:
            saved = (r[:], self.hilo[:], self.pc, self.npc, self._pr, self._pv, self.in_delay_slot)
        added = False
        try:
            if self._pr:                                   # complete a load left pending by an earlier run
                r[self._pr] = self._pv
            self._pr = self._pv = 0
            r[29] = new_sp
            for i, v in enumerate(extra):
                self.mem.w32(new_sp + 16 + 4 * i, v)
            for i, v in enumerate(args[:4]):
                r[4 + i] = v
            r[31] = ra_trap
            r[0] = 0
            self.pc = func
            self.npc = (func + 4) & M32
            self.in_delay_slot = False
            added = ra_trap not in self._stops
            if added:
                self.add_stop(ra_trap)
            return self.run(max_steps, on_limit)
        finally:
            if added:
                self.remove_stop(ra_trap)
            if nested:
                r[:] = saved[0]
                self.hilo[:] = saved[1]
                self.pc, self.npc, self._pr, self._pv, self.in_delay_slot = saved[2:]


def _sig_stop():
    return _SIG_STOP


def _sig_hook():
    return _SIG_HOOK
