"""A pure-Python ARM7TDMI (ARMv4T: ARM and Thumb) interpreter with the GBA memory map, for running small pieces of a
GBA game's own code (Castlevania: Circle of the Moon, read from the player's own ROM).

It is the GBA counterpart of hodlib/r3000.py (same shape: a Memory with regions and hooks, run(), run_call(), stop
addresses, PC hooks, code ranges, step limits, a bounded decode cache) and is meant for recipes such as
"cotm-summon-trace" in docs/research/NATHAN_PORT.md. Standard library only.

What it is:
  * The full ARMv4T integer core. ARM state: data processing with every barrel-shifter form (immediate rotate with its
    carry-out, LSL/LSR/ASR/ROR by immediate including the LSR/ASR #32 and RRX encodings, shift by register with the
    0 / 32 / >32 rules; a register-specified shift reads PC as +12), MUL/MLA, UMULL/UMLAL/SMULL/SMLAL, LDR/STR/LDRB/
    STRB (immediate and scaled register offsets, pre/post, writeback, user-mode "T" forms treated as normal ones),
    LDRH/STRH/LDRSB/LDRSH, LDM/STM in all four modes with the S bit (user-bank transfer, or CPSR = SPSR with PC),
    SWP/SWPB, B/BL/BX, MRS/MSR (CPSR and SPSR, field masks), SWI, and the undefined-instruction trap (coprocessor
    instructions, ARMv5 encodings; in ARM state only when the condition passes, as on the ARM7TDMI). Thumb state:
    all 19 formats (BL as two separate halves, as the chip runs them).
  * ARM7TDMI details that ARMv4T leaves "unpredictable" or that games rely on:
      - LDR from an unaligned address reads the aligned word rotated right by 8 * (address & 3); STR/STRH/LDM/STM
        ignore the low address bits; LDRH from an odd address gives the halfword rotated right by 8; LDRSH from an odd
        address loads the byte there, sign-extended.
      - LDM/STM: an empty register list transfers PC only and moves the base by 0x40; STM with the base in the list
        and writeback stores the old base if it is the lowest register, else the new one; LDM with the base in the
        list: the loaded value wins over the writeback; STM stores PC as the instruction address + 12 (Thumb: + 6,
        only reachable through the empty-list case of PUSH and STMIA).
      - Thumb BX / format 5 op 3 with H1 set runs as a plain BX (H1 is ignored; BLX is ARMv5).
      - LDR / LDM / POP into PC do not change state (ARMv4T has no load interworking: ARM jumps to value & ~3,
        Thumb POP {pc} to value & ~1 and stays in Thumb). Only BX switches state.
      - MUL/MLA and the long multiplies set N and Z only (C and V are left as they were; the real chip leaves C with
        a meaningless value, ARMv5 leaves it unchanged, so code cannot depend on it).
      - A condition field of 1111 (NV) never executes. Writing the T bit with MSR is ignored.
  * Modes and banked registers: User, FIQ (r8-r14 banked), IRQ, Supervisor, Abort, Undefined, System, with an SPSR
    per privileged mode. Mode changes through MSR, exception entry and exception return (data processing with S into
    PC, LDM ^ with PC). No interrupts are ever raised (no clocks, no IRQ line): code that waits for an interrupt has to
    be stubbed with a PC or SWI hook.
  * SWI: bios="hle" (the default) runs the GBA BIOS functions in Python (see BIOS_HLE below: Div, DivArm, Sqrt, ArcTan,
    ArcTan2, CpuSet, CpuFastSet, GetBiosChecksum, BgAffineSet, ObjAffineSet, BitUnPack, LZ77UnCompWram/Vram, HuffUnComp,
    RLUnCompWram/Vram, Diff8bitUnFilterWram/Vram, Diff16bitUnFilter, RegisterRamReset, MidiKey2Freq, and no-op
    Halt/Stop/IntrWait/VBlankIntrWait/SoundBias; MidiKey2Freq is a floating-point approximation). The SWI number is the
    Thumb comment byte, or bits 16-23 of the ARM comment field (as the GBA BIOS reads it). bios="vector" takes the real
    exception (SVC mode, vector 0x08) for a BIOS image loaded with Memory(bios=...). cpu.swi_hooks[number] = cb(cpu)
    overrides either.
  * Memory (class Memory): BIOS 16 KB at 0 (zeros unless loaded; CPU writes ignored), EWRAM 256 KB at 0x02000000, IWRAM
    32 KB at 0x03000000 (both mirrored across their 16 MB areas), I/O registers 0x04000000-0x040003FF as a plain
    register file (plus the 0x04000800 control word, mirrored every 64 KB; other I/O addresses read 0; KEYINPUT
    0x04000130 starts at 0x03FF, "no key held", and ignores CPU writes: press keys from the host with
    mem.w16h(0x04000130, value), a cleared bit = held; a CPU write to IF 0x04000202 clears the bits written as 1
    (acknowledge), host writes set it as given), palette 1 KB, VRAM 96 KB (the 0x18000-0x1FFFF mirror included),
    OAM 1 KB, ROM at 0x08000000 (read-only, mirrored at 0x0A000000 and 0x0C000000; reads past its end (the last partial
    word included) give the GBA's open-bus pattern, address / 2), SRAM 64 KB at 0x0E000000 (8-bit bus, as GBATEK
    describes it: the low address bits are NOT dropped; a 16/32-bit read returns the byte at that exact address repeated
    (x 0x0101 / x 0x01010101), a 16/32-bit write stores one byte at that exact address, the value rotated right by 8 *
    (address & 1) / 8 * (address & 3)). Byte stores to palette and BG VRAM write the byte to both halves of the
    halfword, byte stores to OBJ VRAM and OAM are ignored, as on the console (BG VRAM is 0x06000000-0x0600FFFF, or up to
    0x06013FFF in the bitmap modes 3-5, read from DISPCNT at the time of the store). Any other address
    (0x00004000-0x01FFFFFF, 0x10000000 and up) raises CpuException(EXC_DABT) (strict=True, the default) or reads 0 and
    drops writes (strict=False). Instructions run from BIOS, EWRAM, IWRAM and ROM only (anything else: EXC_PABT).
  * DMA: a write that sets the enable bit of DMA0-3 CNT_H with start timing "immediately" runs the transfer at once
    (16/32-bit units, increment / decrement / fixed / reload address control, count 0 = maximum) and clears the enable
    bit, through the same hooked bus the CPU uses. Other start timings (VBlank, HBlank, sound FIFO, video capture)
    are stored and never run. mem.dma_log keeps the last Memory.DMA_LOG_LIMIT (4096) transfers (a deque).
  * Hooks: read/write callbacks on address ranges (canonical addresses: mirrors are folded first, so a hook on
    0x03000000-0x03008000 also sees 0x03FFxxxx), PC hooks (stub a function: set r0 and return to lr), code ranges
    (any PC outside them goes to one external handler, as r3000.set_code_ranges), stop addresses, SWI hooks.
  * Deterministic: no clocks, no randomness, no interrupts; the same inputs always give the same run. Timing (wait
    states, cycles) is not modelled.

Speed: each instruction is decoded once per (address, state) into a Python closure, mostly generated from small source
templates per instruction shape (so the hot closures carry no mode tests), and the run loop is a tight loop of
"pc = closure()". EWRAM, IWRAM and ROM accesses take memoryview fast paths while no hook covers them. The cache holds
at most ARM7.CACHE_LIMIT entries (the older half is dropped when it is full); a store or host write over a decoded
word drops it in every CPU attached to that Memory (mirror aliases included). Typical speed is a few million
instructions per second on a desktop CPU (test_arm7.py --bench prints it).

PC handling: cpu.pc is the address of the next instruction and cpu.thumb its state; internally the run loop keeps
"pcx" = address | thumb. regs[15] is NOT the live PC: instructions see PC as the architecture defines it (ARM +8, +12
for register-specified shifts and STR/STM of PC; Thumb +4, word-aligned for PC-relative loads and ADD Rd, PC). After a
run and inside hooks regs[15] holds the address of the instruction at cpu.pc; writing it does nothing (use cpu.pc =,
cpu.set_pc() or cpu.jump()).

Limits (the inputs may come from untrusted recipes): max_steps is at most MAX_STEPS (50 million) per run. The Python
BIOS functions are bounded too: each run gives them a work budget of max(max_steps, BIOS_BUDGET_FLOOR) units (one per
unit or byte they write, per affine set, per Huffman bitstream bit beyond 32 bits per output byte; charged up front
where the size is known), separate
from the instruction count. The floor (0x100000 units, more than any real copy into the GBA's RAM needs) lets ordinary
BIOS calls run in short chunked runs. Garbage input (a huge count or header size, a Huffman tree that never reaches a
leaf) raises StepLimit (even with on_limit="return": a BIOS call cannot stop halfway; its pc is the SWI's address, its
steps the instructions run before it) instead of running for minutes or forever. A BIOS_HLE function called directly
outside a run gets its own budget of BIOS_BUDGET_FLOOR units.

Registers: cpu.regs and cpu.flags must be edited in place (cpu.regs[i] = v), never replaced, and hold 0..0xFFFFFFFF
(flags 0/1): the decoded closures keep the original lists. Both are checked when run() starts and after every PC /
SWI / external hook (CpuError naming the register otherwise). Read/write hooks run in the middle of an instruction
and must not touch registers.

Calling an interrupt handler with run_call: switch to IRQ mode first (cpu.cpsr = (cpu.cpsr & ~0x1F) | MODE_IRQ, with
cpu.spsr set to the interrupted CPSR), as the hardware does on entry: handlers read the SPSR (MRS rX, SPSR), and
User / System mode have none (CpuError).

Steps: RunResult.steps / cpu.steps count every instruction that completed (SWIs included), plus (exceptions="vector")
every faulting instruction that entered its vector, plus one for each PC hook that redirected. An instruction that
raised to the caller, a hook that stopped the run and a stop address are not counted.

Nested runs: a hook may call cpu.run_call(); the inner call saves and restores every register (all banks), the CPSR,
the SPSRs and the PC, so the outer run continues unchanged (memory changes stay).

Usage:
    mem = Memory(rom=rom_bytes)
    cpu = ARM7(mem)
    cpu.add_pc_hook(0x08001234, lambda c: c.return_from_call(0))    # stub a function
    res = cpu.run_call(0x080A0001, (entity,), max_steps=100000)      # bit 0 set: a Thumb function
    print(res.r0, res.steps)

Written from the ARM Architecture Reference Manual (ARMv4T: ARM DDI 0100), the ARM7TDMI data sheet (ARM DDI 0029)
and the public GBA documentation (GBATEK); no emulator code copied. The BIOS functions follow GBATEK's descriptions;
ArcTan/ArcTan2 use GBATEK's polynomial, BgAffineSet/ObjAffineSet a 256-entry sine table of round(sin * 0x4000), so
those two may differ from the real BIOS in the lowest bit.
"""
import math
import operator
import sys
from collections import deque
from itertools import islice

__all__ = ["Memory", "ARM7", "RunResult", "CpuError", "CpuException", "StepLimit", "BIOS_HLE", "MAX_STEPS",
           "BIOS_BUDGET_FLOOR", "RA_TRAP", "MODE_USR", "MODE_FIQ", "MODE_IRQ", "MODE_SVC", "MODE_ABT", "MODE_UND",
           "MODE_SYS",
           "EXC_UND", "EXC_SWI", "EXC_PABT", "EXC_DABT"]

M32 = 0xFFFFFFFF
M64 = 0xFFFFFFFFFFFFFFFF
MAX_STEPS = 50000000            # the most instructions one run() may be asked for
BIOS_BUDGET_FLOOR = 0x100000    # the smallest Python BIOS work budget of a run (or of a direct BIOS_HLE call)
RA_TRAP = 0x00003FF0            # default return-address trap of run_call (inside the BIOS area: never fetched)

MODE_USR, MODE_FIQ, MODE_IRQ, MODE_SVC, MODE_ABT, MODE_UND, MODE_SYS = 0x10, 0x11, 0x12, 0x13, 0x17, 0x1B, 0x1F
MODE_NAMES = {0x10: "User", 0x11: "FIQ", 0x12: "IRQ", 0x13: "Supervisor", 0x17: "Abort", 0x1B: "Undefined",
              0x1F: "System"}
_BANK = {0x10: 0x10, 0x1F: 0x10, 0x11: 0x11, 0x12: 0x12, 0x13: 0x13, 0x17: 0x17, 0x1B: 0x1B}

# exception codes (CpuException.code)
EXC_UND, EXC_SWI, EXC_PABT, EXC_DABT = 1, 2, 3, 4
EXC_NAMES = {1: "undefined instruction", 2: "software interrupt", 3: "prefetch abort (no memory to run from)",
             4: "data abort (unmapped address)"}
_EXC_ENTRY = {EXC_UND: (MODE_UND, 0x04), EXC_SWI: (MODE_SVC, 0x08), EXC_PABT: (MODE_ABT, 0x0C),
              EXC_DABT: (MODE_ABT, 0x10)}

# memory regions
BIOS_SIZE, EWRAM_SIZE, IWRAM_SIZE, IO_SIZE = 0x4000, 0x40000, 0x8000, 0x400
PAL_SIZE, VRAM_SIZE, OAM_SIZE, SRAM_SIZE, ROM_MAX = 0x400, 0x18000, 0x400, 0x10000, 0x2000000
K_NONE, K_BIOS, K_EW, K_IW, K_IO, K_IOX, K_PAL, K_VRAM, K_OAM, K_ROM, K_SRAM, K_OPEN = range(12)
_REGION_SPANS = {K_BIOS: (0, BIOS_SIZE), K_EW: (0x02000000, EWRAM_SIZE), K_IW: (0x03000000, IWRAM_SIZE),
                 K_ROM: (0x08000000, ROM_MAX)}

# run-loop signals returned by an instruction closure (>= 0: the next pcx)
_SIG_HOOK = -3      # a PC hook / external entry
_SIG_STOP = -5      # a stop address (return-address trap)
_SIG_HALT = -6      # a SWI hook called cpu.stop(): cpu._resume holds the next pcx

_SIZE_MASK = {1: 0xFF, 2: 0xFFFF, 4: M32}


class CpuError(Exception):
    """Something the interpreter cannot go on from (base class)."""


class CpuException(CpuError):
    """A guest CPU exception (undefined instruction, unhandled SWI, prefetch / data abort).

    With ARM7(exceptions="raise") (the default) it stops the run and is raised to the caller (pc left at the faulting
    instruction); with exceptions="vector" the CPU enters the exception's mode and vector instead."""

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

    def __init__(self, steps, pc, detail=None):
        self.steps, self.pc = steps, pc
        super().__init__(detail or "step limit (%d instructions) reached at PC=%08X" % (steps, pc))


class RunResult(tuple):
    """(reason, steps, r0, r1, pc): reason is "trap" (a stop address), "hook" (a hook called cpu.stop()) or
    "limit" (max_steps with on_limit="return")."""
    __slots__ = ()

    def __new__(cls, reason, steps, r0, r1, pc):
        return tuple.__new__(cls, (reason, steps, r0, r1, pc))

    reason = property(lambda s: s[0])
    steps = property(lambda s: s[1])
    r0 = property(lambda s: s[2])
    r1 = property(lambda s: s[3])
    pc = property(lambda s: s[4])

    def __repr__(self):
        return "RunResult(reason=%r, steps=%d, r0=%08X, r1=%08X, pc=%08X)" % self


def _as_bytes(data, what):
    """data as bytes. An int (bytes(n) would allocate n zero bytes) or a str is a ValueError."""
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


def _s32(v):
    return ((v & M32) ^ 0x80000000) - 0x80000000


def _s16(v):
    return ((v & 0xFFFF) ^ 0x8000) - 0x8000


def _tdiv(a, b):
    """Integer division truncating toward zero (C semantics)."""
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


# ====================================================================================================== memory

def _compile(src, cache={}):  # noqa: B006 - a module-level cache of compiled templates, on purpose
    mk = cache.get(src)
    if mk is None:
        ns = {}
        exec(src, ns)  # noqa: S102 - our own fixed templates
        mk = cache[src] = ns["mk"]
    return mk


def _reader_src(size, iw, ew, rom):
    sh = {1: 0, 2: 1, 4: 2}[size]
    am = (M32 << sh) & M32
    L = ["def mk(iwv, ewv, romv, romlen, slow):", " def rd(a):", "  t = a >> 24"]
    if iw:
        L += ["  if t == 3:", "   return iwv[(a & %d) >> %d]" % (0x7FFF & am, sh)]
    if ew:
        L += ["  if t == 2:", "   return ewv[(a & %d) >> %d]" % (0x3FFFF & am, sh)]
    if rom:
        L += ["  if 8 <= t < 14:", "   o = a & %d" % (0x1FFFFFF & am), "   if o < romlen:",
              "    return romv[o >> %d]" % sh]
    L += ["  return slow(a, %d)" % size, " return rd"]             # slow aligns (but for SRAM, an 8-bit bus)
    return "\n".join(L) + "\n"


def _writer_src(size, iw, ew):
    sh = {1: 0, 2: 1, 4: 2}[size]
    am = (M32 << sh) & M32
    L = ["def mk(iwv, ewv, iwc, ewc, inval, slow):", " def wr(a, v):", "  t = a >> 24"]
    for on, t, base, msk, view, marks in ((iw, 3, 0x03000000, 0x7FFF, "iwv", "iwc"),
                                          (ew, 2, 0x02000000, 0x3FFFF, "ewv", "ewc")):
        if on:
            L += ["  if t == %d:" % t, "   o = a & %d" % (msk & am), "   %s[o >> %d] = v" % (view, sh),
                  "   if %s[o >> 2]:" % marks, "    inval(%d | (o & %d))" % (base, msk & ~3), "   return"]
    L += ["  slow(a, %d, v)" % size, " return wr"]
    return "\n".join(L) + "\n"


class Memory:
    """The GBA address space as the CPU sees it.

    Hooks are on CANONICAL addresses (mirrors folded: EWRAM 0x02000000+, IWRAM 0x03000000+, ROM 0x08000000+, VRAM
    0x06000000-0x06017FFF...):
      add_read_hook(lo, hi, cb):  cb(addr, size) -> value, or None to read the normal storage
      add_write_hook(lo, hi, cb): cb(addr, size, value) -> True to drop the store, else it is stored as usual
    (lo inclusive, hi exclusive). A hook over EWRAM, IWRAM or ROM turns off that region's fast path while it is set.

    The CPU-side accessors r8/r16/r32/w8/w16/w32 (attributes, rebuilt when hooks change) force alignment (a & ~1,
    a & ~3; not for SRAM, whose 8-bit bus sees the exact address), call hooks and may raise CpuException; w* take
    values already masked to their size. bus_read / bus_write are the hooked slow paths (they align the same way).
    dma_log is a deque of the last DMA_LOG_LIMIT transfers. The host-side accessors (load, read_bytes,
    u8/u16/u32/s8/s16/s32, w8h/w16h/w32h, load_rom) never call hooks, accept any alignment, can write ROM and BIOS, and
    keep the CPUs' decoded-instruction caches in step."""

    DMA_LOG_LIMIT = 4096            # dma_log keeps this many of the latest transfers

    def __init__(self, rom=None, bios=None, strict=True):
        self.strict = bool(strict)
        self.bios = bytearray(BIOS_SIZE)
        if bios:
            bios = _as_bytes(bios, "BIOS image")
            if len(bios) > BIOS_SIZE:
                raise ValueError("BIOS image larger than 16 KB")
            self.bios[:len(bios)] = bios
        self.ewram = bytearray(EWRAM_SIZE)
        self.iwram = bytearray(IWRAM_SIZE)
        self.io = bytearray(IO_SIZE)
        self.io[_KEYINPUT:_KEYINPUT + 2] = _KEYS_UP
        self.ioctl = bytearray(4)
        self.palette = bytearray(PAL_SIZE)
        self.vram = bytearray(VRAM_SIZE)
        self.oam = bytearray(OAM_SIZE)
        self.sram = bytearray(SRAM_SIZE)
        self.little = sys.byteorder == "little"
        # 1 = some attached CPU may hold a decoded instruction for this word (cleared once every CPU dropped it)
        self.code_marks = {K_BIOS: bytearray(BIOS_SIZE >> 2), K_EW: bytearray(EWRAM_SIZE >> 2),
                           K_IW: bytearray(IWRAM_SIZE >> 2), K_ROM: bytearray(0)}
        self.read_hooks = []
        self.write_hooks = []
        # (channel, src, dst, units, unit size) of the latest DMA runs, for tracing
        self.dma_log = deque(maxlen=self.DMA_LOG_LIMIT)
        self._listeners = []         # called when the fast accessors were rebuilt (CPUs flush their caches)
        self._invalidators = []      # f(canonical word address) for a code word that was overwritten
        mv = memoryview(self.iwram)
        self._iw = {1: mv, 2: mv.cast("H"), 4: mv.cast("I")}
        mv = memoryview(self.ewram)
        self._ew = {1: mv, 2: mv.cast("H"), 4: mv.cast("I")}
        self.rom = bytearray()
        self._romv = None
        self.load_rom(rom or b"")

    # ---- ROM
    def load_rom(self, data):
        """Replace the cartridge ROM (at most 32 MB). Every decoded instruction of every attached CPU is dropped."""
        data = _as_bytes(data, "ROM image")
        if len(data) > ROM_MAX:
            raise ValueError("ROM image larger than 32 MB")
        self.rom = bytearray(data) + bytes(-len(data) % 4)
        self.rom_size = len(data)
        mv = memoryview(self.rom)
        self._romv = {1: mv, 2: mv.cast("H"), 4: mv.cast("I")}
        self.code_marks[K_ROM] = bytearray(len(self.rom) >> 2)
        self._rebuild()

    # ---- regions
    def _where(self, a):
        """(kind, buffer, offset, canonical address) for a 32-bit address."""
        t = a >> 24
        if t == 2:
            o = a & 0x3FFFF
            return K_EW, self.ewram, o, 0x02000000 | o
        if t == 3:
            o = a & 0x7FFF
            return K_IW, self.iwram, o, 0x03000000 | o
        if 8 <= t < 14:
            o = a & 0x1FFFFFF
            return K_ROM, self.rom, o, 0x08000000 | o
        if t == 4:
            o = a & 0xFFFFFF
            if o < IO_SIZE:
                return K_IO, self.io, o, 0x04000000 | o
            if (o & 0xFFFC) == 0x800:
                return K_IOX, self.ioctl, o & 3, 0x04000800 | (o & 3)
            return K_OPEN, None, 0, a
        if t == 5:
            o = a & 0x3FF
            return K_PAL, self.palette, o, 0x05000000 | o
        if t == 6:
            o = a & 0x1FFFF
            if o >= 0x18000:
                o -= 0x8000
            return K_VRAM, self.vram, o, 0x06000000 | o
        if t == 7:
            o = a & 0x3FF
            return K_OAM, self.oam, o, 0x07000000 | o
        if t in (14, 15):
            o = a & 0xFFFF
            return K_SRAM, self.sram, o, 0x0E000000 | o
        if t == 0 and a < BIOS_SIZE:
            return K_BIOS, self.bios, a, a
        return K_NONE, None, 0, a

    def canonical(self, a):
        """The canonical address of a (mirrors folded), the one hooks see."""
        return self._where(a & M32)[3]

    # ---- hooks
    def _hooked(self, kind, hooks):
        base, size = _REGION_SPANS[kind]
        return any(lo < base + size and hi > base for lo, hi, _cb in hooks)

    def _rebuild(self):
        """Regenerate the CPU-side accessors (fast paths only for unhooked EWRAM / IWRAM / ROM)."""
        ok = self.little
        riw, rew, rrom = (ok and not self._hooked(k, self.read_hooks) for k in (K_IW, K_EW, K_ROM))
        wiw, wew = (ok and not self._hooked(k, self.write_hooks) for k in (K_IW, K_EW))
        for size in (1, 2, 4):
            # the fast path covers only whole units inside the real ROM: the padding past its end reads open bus
            rd = _compile(_reader_src(size, riw, rew, rrom))(self._iw[size], self._ew[size], self._romv[size],
                                                             self.rom_size & ~(size - 1), self.bus_read)
            wr = _compile(_writer_src(size, wiw, wew))(self._iw[size], self._ew[size], self.code_marks[K_IW],
                                                       self.code_marks[K_EW], self._code_written, self.bus_write)
            setattr(self, "r%d" % (8 * size), rd)
            setattr(self, "w%d" % (8 * size), wr)
        for f in self._listeners:
            f()

    def add_read_hook(self, lo, hi, cb):
        h = (lo & M32, ((hi - 1) & M32) + 1, cb)
        self.read_hooks.append(h)
        self._rebuild()
        return h

    def add_write_hook(self, lo, hi, cb):
        h = (lo & M32, ((hi - 1) & M32) + 1, cb)
        self.write_hooks.append(h)
        self._rebuild()
        return h

    def remove_hook(self, h):
        for lst in (self.read_hooks, self.write_hooks):
            if h in lst:
                lst.remove(h)
        self._rebuild()

    def record_writes(self, lo, hi, out=None):
        """Append (addr, size, value) of every CPU store in [lo, hi) to a list (returned); the store still lands."""
        out = [] if out is None else out
        self.add_write_hook(lo, hi, lambda p, n, v: out.append((p, n, v)))
        return out

    def _rom_open_bus(self, o, can, size):
        """size bytes of ROM at offset o (canonical address can) that run past its end: the bytes past it read the
        open-bus pattern, each halfword its address / 2 (data reads and instruction fetches alike)."""
        buf, end = self.rom, self.rom_size
        v = 0
        for i in range(size):
            b = buf[o + i] if o + i < end else ((((can + i) >> 1) & 0xFFFF) >> (8 * ((can + i) & 1))) & 0xFF
            v |= b << (8 * i)
        return v

    # ---- CPU-side slow paths (aligned by the caller; may raise CpuException)
    def bus_read(self, a, size):
        a &= M32
        if (a >> 25) != 7:                             # SRAM (0x0E / 0x0F) keeps the low bits: an 8-bit bus
            a &= ~(size - 1)
        kind, buf, o, can = self._where(a)
        for lo, hi, cb in self.read_hooks:
            if lo <= can < hi:
                v = cb(can, size)
                if v is not None:
                    return v & _SIZE_MASK[size]
        if kind == K_ROM:
            end = self.rom_size
            if o + size <= end:
                return int.from_bytes(buf[o:o + size], "little")
            return self._rom_open_bus(o, can, size)
        if kind == K_SRAM:
            return buf[o] * (0x01, 0x0101, 0, 0x01010101)[size - 1]
        if buf is not None:
            return int.from_bytes(buf[o:o + size], "little")
        if kind == K_OPEN or not self.strict:
            return 0
        raise CpuException(EXC_DABT, badvaddr=a, detail="read of %d byte(s) from unmapped memory" % size)

    def bus_write(self, a, size, v):
        a &= M32
        if (a >> 25) != 7:
            a &= ~(size - 1)
        v &= _SIZE_MASK[size]
        kind, buf, o, can = self._where(a)
        for lo, hi, cb in self.write_hooks:
            if lo <= can < hi:
                if cb(can, size, v):
                    return
        if kind in (K_EW, K_IW):
            buf[o:o + size] = v.to_bytes(size, "little")
            if self.code_marks[kind][o >> 2]:
                self._code_written(can & ~3)
            return
        if kind == K_IO:
            touched = [ch for ch, cnt in enumerate(_DMA_CNT) if o < cnt + 2 and o + size > cnt]
            old = [self.io[_DMA_CNT[ch] + 1] & 0x80 for ch in touched]
            keys = bytes(buf[_KEYINPUT:_KEYINPUT + 2])
            ack = o < _IF + 2 and o + size > _IF
            if ack:
                old_if = buf[_IF] | (buf[_IF + 1] << 8)
            buf[o:o + size] = v.to_bytes(size, "little")
            if o < _KEYINPUT + 2 and o + size > _KEYINPUT:
                buf[_KEYINPUT:_KEYINPUT + 2] = keys            # KEYINPUT is read-only for the CPU
            if ack:                                            # IF: writing 1 clears the bit (acknowledge), 0 keeps it
                w = 0
                for i in range(max(o, _IF), min(o + size, _IF + 2)):
                    w |= ((v >> (8 * (i - o))) & 0xFF) << (8 * (i - _IF))
                old_if &= ~w
                buf[_IF], buf[_IF + 1] = old_if & 0xFF, old_if >> 8
            for ch, was in zip(touched, old):
                hi = self.io[_DMA_CNT[ch] + 1]
                if hi & 0x80 and not was and (hi >> 4) & 3 == 0:
                    self._dma(ch)
            return
        if kind in (K_PAL, K_VRAM, K_OAM) and size == 1:
            if kind == K_OAM or (kind == K_VRAM and o >= (0x14000 if 3 <= (self.io[0] & 7) <= 5 else 0x10000)):
                return                                # byte stores to OAM / OBJ VRAM are ignored (bitmap modes
                                                      # 3-5: BG VRAM runs to 0x13FFF, OBJ starts at 0x14000)
            buf[o & ~1] = buf[(o & ~1) + 1] = v       # palette / BG VRAM: the byte goes to both halves
            return
        if kind == K_SRAM:
            buf[o] = (v >> (8 * (a & (size - 1)))) & 0xFF   # one byte at the exact address, the value rotated
            return
        if kind in (K_ROM, K_BIOS, K_OPEN):
            return                                    # read-only / nothing there: ignored
        if buf is not None:
            buf[o:o + size] = v.to_bytes(size, "little")
            return
        if self.strict:
            raise CpuException(EXC_DABT, badvaddr=a, detail="write of %d byte(s) to unmapped memory" % size)

    def fetch(self, a, size):
        """(instruction, canonical address) for the CPU's decoder (no hooks). CpuException for memory that cannot hold
        code (only BIOS, EWRAM, IWRAM and the loaded ROM can)."""
        kind, buf, o, can = self._where(a & M32)
        if kind not in (K_BIOS, K_EW, K_IW, K_ROM) or o + size > len(buf):
            raise CpuException(EXC_PABT, badvaddr=a, detail="instructions run only from BIOS, EWRAM, IWRAM and ROM")
        self.code_marks[kind][o >> 2] = 1
        if kind == K_ROM and o + size > self.rom_size:          # the 1-3 padding bytes after the ROM: open bus
            return self._rom_open_bus(o, can, size), can
        return int.from_bytes(buf[o:o + size], "little"), can

    def _code_written(self, can):
        """Canonical word address can was overwritten: every attached CPU drops its decoded word there."""
        kind, _buf, o, _c = self._where(can)
        marks = self.code_marks.get(kind)
        if marks is not None and (o >> 2) < len(marks):
            marks[o >> 2] = 0
        for f in self._invalidators:
            f(can & ~3)

    # ---- DMA
    def _dma(self, ch):
        io = self.io
        base = 0xB0 + 12 * ch
        src = int.from_bytes(io[base:base + 4], "little") & (0x07FFFFFF if ch == 0 else 0x0FFFFFFF)
        dst = int.from_bytes(io[base + 4:base + 8], "little") & (0x0FFFFFFF if ch == 3 else 0x07FFFFFF)
        cnt = int.from_bytes(io[base + 8:base + 10], "little")
        ctl = int.from_bytes(io[base + 10:base + 12], "little")
        if ch < 3:
            cnt &= 0x3FFF
        if cnt == 0:
            cnt = 0x10000 if ch == 3 else 0x4000
        size = 4 if ctl & 0x400 else 2
        src &= ~(size - 1)
        dst &= ~(size - 1)
        step = {0: size, 1: -size, 2: 0, 3: size}
        ds, ss = step[(ctl >> 5) & 3], step[(ctl >> 7) & 3]
        self.dma_log.append((ch, src, dst, cnt, size))
        rd, wr = self.bus_read, self.bus_write
        s, d = src, dst
        for _ in range(cnt):
            wr(d, size, rd(s, size))
            s = (s + ss) & M32
            d = (d + ds) & M32
        io[base + 11] &= 0x7F                               # immediate transfers clear the enable bit

    # ---- host-side access (no hooks)
    def _region(self, a, n):
        kind, buf, o, can = self._where(a & M32)
        if buf is None or kind == K_OPEN or o + n > len(buf):
            raise ValueError("range %08X+%X is not inside one memory region" % (a, n))
        return kind, buf, o, can

    def load(self, a, data):
        """Copy bytes into memory (any region with storage, ROM and BIOS included; a range must not cross a region or
        mirror boundary). Invalidates decoded code in the range."""
        data = _as_bytes(data, "Memory.load data")
        kind, buf, o, can = self._region(a, len(data))
        buf[o:o + len(data)] = data
        marks = self.code_marks.get(kind)
        if marks is not None:
            lo, hi = o >> 2, (o + len(data) + 3) >> 2
            i = marks.find(1, lo, hi)
            while i >= 0:
                self._code_written((can - o) + (i << 2))
                i = marks.find(1, i + 1, hi)

    def read_bytes(self, a, n):
        _k, buf, o, _c = self._region(a, n)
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

    def w8h(self, a, v):
        self.load(a, (v & 0xFF).to_bytes(1, "little"))

    def w16h(self, a, v):
        self.load(a, (v & 0xFFFF).to_bytes(2, "little"))

    def w32h(self, a, v):
        self.load(a, (v & M32).to_bytes(4, "little"))


_DMA_CNT = (0xBA, 0xC6, 0xD2, 0xDE)       # DMA0-3 CNT_H offsets in the I/O block
_KEYINPUT = 0x130                         # KEYINPUT offset in the I/O block (read-only for the CPU)
_IF = 0x202                               # IF offset in the I/O block (a CPU write of 1 clears the bit)
_KEYS_UP = b"\xff\x03"                    # its value with no key held (0x03FF)


# ====================================================================================== instruction templates
# Each template is generated as source once per instruction "shape" and compiled once (cached by its text); the
# per-instruction values (registers, constants, the next pcx) are the factory's arguments.

_COND = {0: "fl[1]", 1: "not fl[1]", 2: "fl[2]", 3: "not fl[2]", 4: "fl[0]", 5: "not fl[0]", 6: "fl[3]",
         7: "not fl[3]", 8: "fl[2] and not fl[1]", 9: "not fl[2] or fl[1]", 10: "fl[0] == fl[3]",
         11: "fl[0] != fl[3]", 12: "not fl[1] and fl[0] == fl[3]", 13: "fl[1] or fl[0] != fl[3]"}
_LOGICAL = (0, 1, 8, 9, 12, 13, 14, 15)
_TESTS = (8, 9, 10, 11)
_DP_NAMES = ("AND", "EOR", "SUB", "RSB", "ADD", "ADC", "SBC", "RSC", "TST", "TEQ", "CMP", "CMN", "ORR", "MOV",
             "BIC", "MVN")
_ARGS = "r, fl, n, d, m, s, k, k2, k3, imm, ic, nx, pv, sv, wpc, rd8, rd16, rd32, wr8, wr16, wr32"


def _head(cond, setpc):
    L = ["def mk(%s):" % _ARGS, " def f():"]
    if cond != 14:
        L += ["  if not (%s):" % _COND[cond], "   return nx"]
    if setpc:
        L.append("  r[15] = pv")
    return L


def _op2(form, need_c):
    """(lines setting b, carry-out expression or None = C unchanged) for an operand-2 form."""
    if form == "imm":
        return ["b = imm"], None
    if form == "immc":
        return ["b = imm"], ("ic" if need_c else None)
    if form == "lsl0":
        return ["b = r[m]"], None
    if not need_c:
        return {
            "lsl": ["b = (r[m] << k) & 0xFFFFFFFF"],
            "lsr": ["b = r[m] >> k"],
            "lsr32": ["b = 0"],
            "asr": ["b = (((r[m] ^ 0x80000000) - 0x80000000) >> k) & 0xFFFFFFFF"],
            "asr32": ["b = 0xFFFFFFFF if r[m] & 0x80000000 else 0"],
            "ror": ["v = r[m]", "b = ((v >> k) | (v << k3)) & 0xFFFFFFFF"],
            "rrx": ["b = (fl[2] << 31) | (r[m] >> 1)"],
            "rlsl": ["b = (r[m] << (r[s] & 255)) & 0xFFFFFFFF"],
            "rlsr": ["b = r[m] >> (r[s] & 255)"],
            "rasr": ["b = (((r[m] ^ 0x80000000) - 0x80000000) >> (r[s] & 255)) & 0xFFFFFFFF"],
            "rror": ["v = r[m]", "t = r[s] & 31", "b = ((v >> t) | (v << (32 - t))) & 0xFFFFFFFF"],
        }[form], None
    return {
        "lsl": (["v = r[m]", "b = (v << k) & 0xFFFFFFFF"], "(v >> k2) & 1"),
        "lsr": (["v = r[m]", "b = v >> k"], "(v >> k2) & 1"),
        "lsr32": (["v = r[m]", "b = 0"], "v >> 31"),
        "asr": (["v = r[m]", "b = (((v ^ 0x80000000) - 0x80000000) >> k) & 0xFFFFFFFF"], "(v >> k2) & 1"),
        "asr32": (["v = r[m]", "b = 0xFFFFFFFF if v & 0x80000000 else 0"], "v >> 31"),
        "ror": (["v = r[m]", "b = ((v >> k) | (v << k3)) & 0xFFFFFFFF"], "(v >> k2) & 1"),
        "rrx": (["v = r[m]", "b = (fl[2] << 31) | (v >> 1)"], "v & 1"),
        "rlsl": (["v = r[m]", "t = r[s] & 255",
                  "if t == 0:", " b = v", " sc = fl[2]",
                  "elif t < 32:", " b = (v << t) & 0xFFFFFFFF", " sc = (v >> (32 - t)) & 1",
                  "elif t == 32:", " b = 0", " sc = v & 1",
                  "else:", " b = 0", " sc = 0"], "sc"),
        "rlsr": (["v = r[m]", "t = r[s] & 255",
                  "if t == 0:", " b = v", " sc = fl[2]",
                  "elif t <= 32:", " b = v >> t", " sc = (v >> (t - 1)) & 1",
                  "else:", " b = 0", " sc = 0"], "sc"),
        "rasr": (["v = r[m]", "t = r[s] & 255",
                  "if t == 0:", " b = v", " sc = fl[2]",
                  "elif t < 32:", " b = (((v ^ 0x80000000) - 0x80000000) >> t) & 0xFFFFFFFF",
                  " sc = (v >> (t - 1)) & 1",
                  "else:", " b = 0xFFFFFFFF if v & 0x80000000 else 0", " sc = v >> 31"], "sc"),
        "rror": (["v = r[m]", "t = r[s] & 255",
                  "if t == 0:", " b = v", " sc = fl[2]",
                  "elif t & 31 == 0:", " b = v", " sc = v >> 31",
                  "else:", " t &= 31", " b = ((v >> t) | (v << (32 - t))) & 0xFFFFFFFF",
                  " sc = (v >> (t - 1)) & 1"], "sc"),
    }[form]


def _dp_src(op, S, form, cond, setpc, pcw):
    """Data processing. pcw: 0 = no PC write, 1 = result to PC (wpc gives the next pcx), 2 = S with PC (wpc is the
    exception return: CPSR = SPSR)."""
    L = _head(cond, setpc)
    flags = S and pcw != 2
    lines, cexpr = _op2(form, flags and op in _LOGICAL)
    L += ["  " + x for x in lines]
    writes = op not in _TESTS
    if op in _LOGICAL:
        expr = {0: "r[n] & b", 1: "r[n] ^ b", 8: "r[n] & b", 9: "r[n] ^ b", 12: "r[n] | b", 13: "b",
                14: "r[n] & (b ^ 0xFFFFFFFF)", 15: "b ^ 0xFFFFFFFF"}[op]
        if not flags:
            if writes:
                L.append("  r[d] = " + expr)
        else:
            L.append("  res = " + expr)
            if writes:
                L.append("  r[d] = res")
            L += ["  fl[0] = res >> 31", "  fl[1] = res == 0"]
            if cexpr:
                L.append("  fl[2] = " + cexpr)
    elif not flags:
        expr = {2: "r[n] - b", 3: "b - r[n]", 4: "r[n] + b", 5: "r[n] + b + fl[2]", 6: "r[n] - b - 1 + fl[2]",
                7: "b - r[n] - 1 + fl[2]"}[op]
        if writes:
            L.append("  r[d] = (%s) & 0xFFFFFFFF" % expr)
    else:
        L.append("  a = r[n]")
        if op in (4, 11, 5):
            L += ["  x = a + b%s" % (" + fl[2]" if op == 5 else ""), "  res = x & 0xFFFFFFFF"]
            c, v = "x >> 32", "((a ^ res) & (b ^ res)) >> 31"
        elif op in (2, 10):
            L.append("  res = (a - b) & 0xFFFFFFFF")
            c, v = "a >= b", "((a ^ b) & (a ^ res)) >> 31"
        elif op == 6:
            L += ["  x = a - b - 1 + fl[2]", "  res = x & 0xFFFFFFFF"]
            c, v = "x >= 0", "((a ^ b) & (a ^ res)) >> 31"
        elif op == 3:
            L.append("  res = (b - a) & 0xFFFFFFFF")
            c, v = "b >= a", "((b ^ a) & (b ^ res)) >> 31"
        else:                                                   # RSC
            L += ["  x = b - a - 1 + fl[2]", "  res = x & 0xFFFFFFFF"]
            c, v = "x >= 0", "((b ^ a) & (b ^ res)) >> 31"
        if writes:
            L.append("  r[d] = res")
        L += ["  fl[0] = res >> 31", "  fl[1] = res == 0", "  fl[2] = " + c, "  fl[3] = " + v]
    if pcw and writes:
        L.append("  return wpc(r[15])")
    else:
        L.append("  return nx")
    L.append(" return f")
    return "\n".join(L) + "\n"


_LOAD_LINES = {
    "ldr": ["v = rd32(addr)", "if addr & 3:", " t = (addr & 3) << 3", " v = ((v >> t) | (v << (32 - t))) & 0xFFFFFFFF"],
    "ldrb": ["v = rd8(addr)"],
    "ldrh": ["v = rd16(addr)", "if addr & 1:", " v = ((v >> 8) | (v << 24)) & 0xFFFFFFFF"],
    "ldrsb": ["v = rd8(addr)", "if v & 0x80:", " v |= 0xFFFFFF00"],
    "ldrsh": ["if addr & 1:", " v = rd8(addr)", " if v & 0x80:", "  v |= 0xFFFFFF00",
              "else:", " v = rd16(addr)", " if v & 0x8000:", "  v |= 0xFFFF0000"],
}
_STORE_LINES = {"str": "wr32(addr, %s)", "strb": "wr8(addr, %s & 255)", "strh": "wr16(addr, %s & 65535)"}


def _ls_src(kind, oform, P, U, wb, cond, setpc, pcw, sval):
    """Single load/store. oform: "imm" or an immediate-shift operand form (no carry). sval: store value from the
    constant sv (STR of PC) instead of r[d]."""
    L = _head(cond, setpc)
    L += ["  " + x for x in _op2(oform, False)[0]]
    sign = "+" if U else "-"
    if P:
        L.append("  addr = (r[n] %s b) & 0xFFFFFFFF" % sign)
        new = "addr"
    else:
        L.append("  addr = r[n]")
        new = "(addr %s b) & 0xFFFFFFFF" % sign
    if kind in _STORE_LINES:
        L.append("  " + _STORE_LINES[kind] % ("sv" if sval else "r[d]"))
        if wb:
            L.append("  r[n] = " + new)
        L.append("  return nx")
    else:
        L += ["  " + x for x in _LOAD_LINES[kind]]
        if wb:
            L.append("  r[n] = " + new)
        L.append("  r[d] = v")
        L.append("  return wpc(v)" if pcw else "  return nx")
    L.append(" return f")
    return "\n".join(L) + "\n"


def _branch_src(cond, link):
    L = ["def mk(r, fl, nx, tgt, lr):", " def f():"]
    ind = "  "
    if cond != 14:
        L.append("  if %s:" % _COND[cond])
        ind = "   "
    if link:
        L.append(ind + "r[14] = lr")
    L.append(ind + "return tgt")
    if cond != 14:
        L.append("  return nx")
    L.append(" return f")
    return "\n".join(L) + "\n"


def _cond_fn_src(cond):
    return "def mk(fl):\n def c():\n  return %s\n return c\n" % _COND[cond]


def _fallthrough(body, nx):
    """A closure running body() and returning the next pcx."""
    def f():
        body()
        return nx
    return f


def _nop_maker(nx):
    def f():
        return nx
    return f


def _check_steps(n):
    try:
        n = operator.index(n)
    except TypeError:
        raise ValueError("max_steps must be a whole number, not %s" % type(n).__name__) from None
    if not 0 <= n <= MAX_STEPS:
        raise ValueError("max_steps must be 0..%d (got %d)" % (MAX_STEPS, n))
    return n


def _arm_pc(v):
    return v & 0xFFFFFFFC


def _thumb_pc(v):
    return (v & 0xFFFFFFFE) | 1


def _sig_stop():
    return _SIG_STOP


def _sig_hook():
    return _SIG_HOOK


def _imm_shift_form(typ, k):
    """(form, k, k2, k3) for an immediate shift type / amount (ARM encoding, also Thumb format 1)."""
    if typ == 0:
        return ("lsl0", 0, 0, 0) if k == 0 else ("lsl", k, 32 - k, 0)
    if typ == 1:
        return ("lsr32", 0, 0, 0) if k == 0 else ("lsr", k, k - 1, 0)
    if typ == 2:
        return ("asr32", 0, 0, 0) if k == 0 else ("asr", k, k - 1, 0)
    return ("rrx", 0, 0, 0) if k == 0 else ("ror", k, k - 1, 32 - k)


# ========================================================================================================== CPU

class ARM7:
    """The CPU. State: regs (list of 16 unsigned ints, the current mode's view), flags ([N, Z, C, V]), mode, the
    I/F bits, banked registers and SPSRs (see the cpsr / spsr properties), pc / thumb.

    The CPU starts as the GBA BIOS leaves it for a cartridge: System mode, ARM state at 0x08000000, sp = 0x03007F00
    (IRQ sp 0x03007FA0, Supervisor sp 0x03007FE0).

    exceptions   "raise": a guest exception stops the run with CpuException (pc left at the faulting instruction).
                 "vector": the CPU takes it (banked lr, SPSR, mode, IRQs off, ARM state, vector address).
    bios         "hle": SWIs run the Python BIOS functions (BIOS_HLE); an SWI without one raises CpuException(EXC_SWI)
                 (or enters the vector with exceptions="vector"). "vector": every SWI enters the real vector 0x08.
    swi_hooks[n] = cb(cpu) takes precedence over both; the hook may call cpu.stop() or cpu.jump()."""

    CACHE_LIMIT = 65536             # decoded entries kept per CPU; when full, the older half is dropped

    def __init__(self, mem=None, exceptions="raise", bios="hle"):
        if exceptions not in ("raise", "vector"):
            raise ValueError("exceptions must be 'raise' or 'vector'")
        if bios not in ("hle", "vector"):
            raise ValueError("bios must be 'hle' or 'vector'")
        self.exceptions = exceptions
        self.bios = bios
        self.mem = mem if mem is not None else Memory()
        self.regs = [0] * 16
        self.flags = [0, 0, 0, 0]
        self.mode = MODE_SYS
        self.ifbits = 0                 # CPSR bits 7 (I) and 6 (F)
        self._banked = {MODE_USR: [0x03007F00, 0], MODE_FIQ: [0, 0], MODE_IRQ: [0x03007FA0, 0],
                        MODE_SVC: [0x03007FE0, 0], MODE_ABT: [0, 0], MODE_UND: [0, 0]}
        self._r8_usr = [0] * 5
        self._r8_fiq = [0] * 5
        self._spsr = {MODE_FIQ: 0, MODE_IRQ: 0, MODE_SVC: 0, MODE_ABT: 0, MODE_UND: 0}
        self.regs[13] = 0x03007F00
        self._pcx = 0x08000000
        self.regs[15] = 0x08000000
        self.steps = 0
        self.swi_hooks = {}
        self.swi_log = None             # a list to append (number, pc) of every SWI to, or None
        self._resume = 0
        self._cache = {}                # pcx -> closure returning the next pcx (or a signal)
        self._orig = {}                 # pcx -> real instruction behind a hook
        self._aliases = {}              # canonical word -> set of pcx decoded through a mirror address
        self.pc_hooks = {}
        self._stops = set()
        self._ranges = None
        self._on_external = None
        self._redirect = None
        self._halt = False
        self._depth = 0
        self._closed = False
        self._bios_left = 0             # the Python BIOS work budget left in the current run (see _charge)
        self._swi_pc = 0
        self._own = (self.regs, self.flags)     # the lists the decoded closures hold
        self._conds = {c: _compile(_cond_fn_src(c))(self.flags) for c in range(14)}
        self.mem._listeners.append(self.flush_cache)
        self.mem._invalidators.append(self._invalidate_word)

    # ---------------------------------------------------------------- set-up
    def flush_cache(self):
        """Drop this CPU's decoded instructions."""
        self._cache.clear()
        self._orig.clear()
        self._aliases.clear()

    def close(self):
        """Detach from the Memory. The CPU cannot run afterwards."""
        mem = self.mem
        for lst, f in ((mem._listeners, self.flush_cache), (mem._invalidators, self._invalidate_word)):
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

    def _invalidate_word(self, can):
        c, o = self._cache, self._orig
        for k in (can, can | 1, (can + 2) | 1):
            c.pop(k, None)
            o.pop(k, None)
        al = self._aliases.pop(can, None)
        if al:
            for k in al:
                c.pop(k, None)
                o.pop(k, None)

    def _forget(self, addr):
        addr &= 0xFFFFFFFE
        self._cache.pop(addr, None)                  # ARM entry (only ever at a word address)
        self._cache.pop(addr | 1, None)              # Thumb entry

    def add_pc_hook(self, pc, cb):
        """cb(cpu) runs when execution reaches address pc (either state), before the instruction there. It may call
        cpu.return_from_call(r0), cpu.jump(addr) or cpu.stop(); otherwise the instruction runs."""
        self.pc_hooks[pc & 0xFFFFFFFE] = cb
        self._forget(pc)

    def remove_pc_hook(self, pc):
        self.pc_hooks.pop(pc & 0xFFFFFFFE, None)
        self._forget(pc)

    def add_stop(self, pc):
        self._stops.add(pc & 0xFFFFFFFE)
        self._forget(pc)

    def remove_stop(self, pc):
        self._stops.discard(pc & 0xFFFFFFFE)
        self._forget(pc)

    def set_code_ranges(self, ranges, on_external):
        """Only PCs inside ranges [(lo, hi), ...] execute; reaching any other PC calls on_external(cpu) (like a PC
        hook). PC hooks and stop addresses take priority. set_code_ranges(None, None) turns it off."""
        self._ranges = None if ranges is None else tuple((lo & M32, hi & M32) for lo, hi in ranges)
        self._on_external = on_external
        self.flush_cache()

    # ---------------------------------------------------------------- PC / status
    @property
    def pc(self):
        return self._pcx & 0xFFFFFFFE

    @pc.setter
    def pc(self, addr):
        t = self._pcx & 1
        self._pcx = (_word(addr, "pc") & (0xFFFFFFFE if t else 0xFFFFFFFC)) | t
        self.regs[15] = self._pcx & 0xFFFFFFFE

    @property
    def thumb(self):
        return bool(self._pcx & 1)

    @thumb.setter
    def thumb(self, on):
        a = self._pcx & 0xFFFFFFFE
        self._pcx = (a | 1) if on else (a & 0xFFFFFFFC)

    def set_pc(self, addr, thumb=None):
        """Continue at addr. thumb None: BX semantics (bit 0 of addr selects Thumb)."""
        addr = _word(addr, "pc")
        if thumb is None:
            thumb = addr & 1
        self._pcx = _thumb_pc(addr) if thumb else _arm_pc(addr)
        self.regs[15] = self._pcx & 0xFFFFFFFE

    def _cpsr_value(self, t):
        f = self.flags
        return ((1 if f[0] else 0) << 31 | (1 if f[1] else 0) << 30 | (1 if f[2] else 0) << 29 |
                (1 if f[3] else 0) << 28 | self.ifbits | (t << 5) | self.mode)

    @property
    def cpsr(self):
        return self._cpsr_value(self._pcx & 1)

    @cpsr.setter
    def cpsr(self, v):
        t = self._set_cpsr(_word(v, "cpsr"))
        a = self._pcx & 0xFFFFFFFE
        self._pcx = (a | 1) if t else (a & 0xFFFFFFFC)

    @property
    def spsr(self):
        if self.mode not in self._spsr:
            raise CpuError("%s mode has no SPSR" % MODE_NAMES[self.mode])
        return self._spsr[self.mode]

    @spsr.setter
    def spsr(self, v):
        if self.mode not in self._spsr:
            raise CpuError("%s mode has no SPSR" % MODE_NAMES[self.mode])
        self._spsr[self.mode] = _word(v, "spsr")

    def _set_mode(self, new):
        old = self.mode
        if new not in _BANK:
            raise CpuError("invalid processor mode %02X" % new)
        ob, nb = _BANK[old], _BANK[new]
        self.mode = new
        if ob == nb:
            return
        r = self.regs
        self._banked[ob][0], self._banked[ob][1] = r[13], r[14]
        if ob == MODE_FIQ:
            self._r8_fiq[:] = r[8:13]
            r[8:13] = self._r8_usr
        if nb == MODE_FIQ:
            self._r8_usr[:] = r[8:13]
            r[8:13] = self._r8_fiq
        r[13], r[14] = self._banked[nb]

    def _set_cpsr(self, v):
        """Write the whole CPSR (flags, I/F, mode); returns the T bit (the caller applies it to the pcx)."""
        mode = v & 0x1F
        if mode not in _BANK:
            raise CpuError("invalid processor mode %02X in CPSR value %08X" % (mode, v))
        f = self.flags
        f[0], f[1], f[2], f[3] = (v >> 31) & 1, (v >> 30) & 1, (v >> 29) & 1, (v >> 28) & 1
        self.ifbits = v & 0xC0
        self._set_mode(mode)
        return (v >> 5) & 1

    def _exc_return(self, v):
        """CPSR = SPSR (data processing with S into PC, LDM ^ with PC); returns the next pcx for target v."""
        if self.mode not in self._spsr:
            raise CpuError("exception return (CPSR = SPSR) in %s mode, which has no SPSR" % MODE_NAMES[self.mode])
        t = self._set_cpsr(self._spsr[self.mode])
        return _thumb_pc(v) if t else _arm_pc(v)

    def _mrs(self, spsr):
        if spsr:
            return self.spsr
        return self._cpsr_value(0)                    # MRS exists in ARM state only

    def _msr(self, spsr, fields, v):
        mask = 0
        for bit, m in ((8, 0xFF000000), (4, 0x00FF0000), (2, 0x0000FF00), (1, 0x000000FF)):
            if fields & bit:
                mask |= m
        if spsr:
            self.spsr = (self.spsr & ~mask) | (v & mask)
            return
        if self.mode == MODE_USR:
            mask &= 0xFF000000                        # User mode may only change the flags
        old = self._cpsr_value(0)
        new = (old & ~mask) | (v & mask)
        new &= ~0x20                                  # the T bit cannot be changed with MSR
        self._set_cpsr(new)

    def _user_get(self, i):
        if i < 8 or i == 15 or _BANK[self.mode] == MODE_USR:
            return self.regs[i]
        if i < 13:
            return self._r8_usr[i - 8] if self.mode == MODE_FIQ else self.regs[i]
        return self._banked[MODE_USR][i - 13]

    def _user_set(self, i, v):
        if i < 8 or i == 15 or _BANK[self.mode] == MODE_USR:
            self.regs[i] = v
        elif i < 13:
            if self.mode == MODE_FIQ:
                self._r8_usr[i - 8] = v
            else:
                self.regs[i] = v
        else:
            self._banked[MODE_USR][i - 13] = v

    def _take_exception(self, code, pcx):
        """Enter an exception's mode and vector for the instruction at pcx; returns the vector's pcx."""
        mode, vector = _EXC_ENTRY[code]
        a = pcx & 0xFFFFFFFE
        if code in (EXC_UND, EXC_SWI):
            lr = a + (2 if pcx & 1 else 4)
        elif code == EXC_PABT:
            lr = a + 4
        else:
            lr = a + 8
        old = self._cpsr_value(pcx & 1)
        self._set_mode(mode)
        self._spsr[mode] = old
        self.ifbits |= 0x80
        self.regs[14] = lr & M32
        return vector

    # ---------------------------------------------------------------- hook helpers
    def arg(self, i):
        """Argument i of the function being entered (AAPCS: r0-r3, then the stack at sp, sp+4...)."""
        if i < 0:
            raise ValueError("argument number must be >= 0")
        if i < 4:
            return self.regs[i]
        a = (self.regs[13] + 4 * (i - 4)) & M32
        try:
            return self.mem.u32(a)
        except ValueError:
            raise CpuError("argument %d: stack address %08X (sp=%08X) is not readable memory"
                           % (i, a, self.regs[13])) from None

    def return_from_call(self, r0=None, r1=None):
        """Stub the current function: set r0 (and r1) and return to lr (BX lr: bit 0 selects Thumb)."""
        if r0 is not None:
            self.regs[0] = r0 & M32
        if r1 is not None:
            self.regs[1] = r1 & M32
        lr = self.regs[14]
        self._redirect = _thumb_pc(lr) if lr & 1 else _arm_pc(lr)

    def jump(self, addr, thumb=None):
        """Continue at addr after the hook. thumb None: bit 0 of addr selects Thumb (BX semantics)."""
        addr = _word(addr, "jump address")
        if thumb is None:
            thumb = addr & 1
        self._redirect = _thumb_pc(addr) if thumb else _arm_pc(addr)

    def stop(self):
        self._halt = True

    def _check_regs(self, who):
        """CpuError unless cpu.regs / cpu.flags are the original lists holding 32-bit values (flags 0/1)."""
        r, fl = self._own
        if self.regs is not r or self.flags is not fl or len(r) != 16 or len(fl) != 4:
            raise CpuError("%s replaced cpu.regs or cpu.flags (or changed their length): edit them in place "
                           "(cpu.regs[i] = value)" % who)
        for i, v in enumerate(r):
            if type(v) is not int or not 0 <= v <= M32:
                raise CpuError("%s left r%d = %r: registers hold integers 0..0xFFFFFFFF (mask with & 0xFFFFFFFF)"
                               % (who, i, v))
        for i, v in enumerate(fl):
            if v not in (0, 1):
                raise CpuError("%s left flag %s = %r: flags hold 0 or 1" % (who, "NZCV"[i], v))

    def _charge(self, units, what):
        """Charge a Python BIOS function's work against the run's BIOS budget (StepLimit when it runs out). The
        StepLimit's pc is the SWI's address; its steps are filled in by the run (or the direct-call wrapper)."""
        left = self._bios_left - units
        if left < 0:
            raise StepLimit(None, self._swi_pc, "BIOS %s at PC=%08X: its work (%d more unit(s)) exceeds the run's "
                            "budget of max(max_steps, BIOS_BUDGET_FLOOR) units (garbage input?)"
                            % (what, self._swi_pc, units))
        self._bios_left = left

    # ---------------------------------------------------------------- SWI
    def _swi(self, num, pcx):
        """An SWI at pcx; returns the next pcx (or _SIG_HALT)."""
        nx = pcx + (2 if pcx & 1 else 4)
        if self.swi_log is not None:
            self.swi_log.append((num, pcx & 0xFFFFFFFE))
        cb = self.swi_hooks.get(num)
        if cb is not None:
            self._pcx = pcx
            self.regs[15] = pcx & 0xFFFFFFFE
            saved = (self._redirect, self._halt)
            self._redirect = None
            self._halt = False
            try:
                cb(self)
                self._check_regs("SWI %02X hook" % num)
                if self._halt:
                    self._resume = self._redirect if self._redirect is not None else nx
                    return _SIG_HALT
                if self._redirect is not None:
                    return self._redirect
                return nx
            finally:
                self._redirect, self._halt = saved
        if self.bios == "vector":
            return self._take_exception(EXC_SWI, pcx)
        fn = BIOS_HLE.get(num)
        if fn is None:
            raise CpuException(EXC_SWI, detail="SWI %02X has no Python BIOS function (add cpu.swi_hooks[0x%02X])"
                               % (num, num))
        self._swi_pc = pcx & 0xFFFFFFFE
        getattr(fn, "__wrapped__", fn)(self)          # the run's budget, not the direct-call wrapper's
        return nx

    # ---------------------------------------------------------------- decoding
    def _evict(self, d):
        drop = max(1, len(d) - self.CACHE_LIMIT // 2)
        for k in list(islice(d, drop)):
            del d[k]

    def _decode(self, pcx):
        if len(self._cache) >= self.CACHE_LIMIT:
            self._evict(self._cache)
        a = pcx & 0xFFFFFFFE
        if a in self._stops:
            f = _sig_stop
        elif a in self.pc_hooks:
            f = _sig_hook
        elif self._ranges is not None and not any(lo <= a < hi for lo, hi in self._ranges):
            f = _sig_hook
        else:
            f = self._build(pcx)
        self._cache[pcx] = f
        return f

    def _original(self, pcx):
        f = self._orig.get(pcx)
        if f is None:
            if len(self._orig) >= self.CACHE_LIMIT:
                self._evict(self._orig)
            f = self._orig[pcx] = self._build(pcx)
        return f

    def _build(self, pcx):
        a = pcx & 0xFFFFFFFE
        if pcx & 1:
            w, can = self.mem.fetch(a, 2)
            f = self._build_thumb(w, a)
        else:
            w, can = self.mem.fetch(a, 4)
            f = self._build_arm(w, a)
        if can != a:
            self._aliases.setdefault(can & ~3, set()).add(pcx)
        return f

    def _params(self, nx):
        mem = self.mem
        return {"r": self.regs, "fl": self.flags, "n": 0, "d": 0, "m": 0, "s": 0, "k": 0, "k2": 0, "k3": 0,
                "imm": 0, "ic": 0, "nx": nx, "pv": 0, "sv": 0, "wpc": _arm_pc, "rd8": mem.r8, "rd16": mem.r16,
                "rd32": mem.r32, "wr8": mem.w8, "wr16": mem.w16, "wr32": mem.w32}

    def _cond_wrap(self, cond, f, nx):
        if cond == 14:
            return f
        if cond == 15:
            return _nop_maker(nx)
        c = self._conds[cond]

        def g():
            if c():
                return f()
            return nx
        return g

    def _undef(self, what):
        def f():
            raise CpuException(EXC_UND, detail=what)
        return f

    def _undef_arm(self, what, cond, nx):
        """An ARM undefined / coprocessor instruction: it traps only when its condition passes (ARM7TDMI)."""
        return self._cond_wrap(cond, self._undef(what), nx)

    def _dp(self, op, S, d, n, form, nx, cond=14, setpc=False, pv=0, thumb=False, **kw):
        if op in _TESTS:
            pcw = 0
        elif d == 15:
            pcw = 2 if S else 1
        else:
            pcw = 0
        P = self._params(nx)
        P.update(kw, n=n, d=d, pv=pv)
        P["wpc"] = self._exc_return if pcw == 2 else (_thumb_pc if thumb else _arm_pc)
        return _compile(_dp_src(op, S, form, cond, setpc, pcw))(**P)

    def _ls(self, kind, d, n, oform, P_, U, wb, nx, cond=14, setpc=False, pv=0, sval=None, thumb=False, **kw):
        pcw = kind in _LOAD_LINES and d == 15
        P = self._params(nx)
        P.update(kw, n=n, d=d, pv=pv, sv=sval or 0)
        P["wpc"] = _thumb_pc if thumb else _arm_pc
        return _compile(_ls_src(kind, oform, P_, U, wb, cond, setpc, pcw, sval is not None))(**P)

    def _block(self, a, nx, n, rlist, load, P_, U, W, S, thumb, pcstore):
        """LDM / STM (and Thumb PUSH / POP / LDMIA / STMIA)."""
        r = self.regs
        mem = self.mem
        rd32, wr32 = mem.r32, mem.w32
        regs = [i for i in range(16) if rlist >> i & 1]
        if not regs:
            regs, size = [15], 0x40                    # ARMv4: PC only, base moves by 0x40
        else:
            size = 4 * len(regs)
        if U:
            start = 4 if P_ else 0
            delta = size
        else:
            start = -size + (0 if P_ else 4)
            delta = -size
        has_pc = 15 in regs
        wpc = _thumb_pc if thumb else _arm_pc
        first = regs[0]
        if load:
            if S and has_pc:
                ret = self._exc_return
            else:
                ret = wpc
            if S and not has_pc:
                uset = self._user_set

                def f():
                    base = r[n]
                    addr = base + start
                    vals = []
                    for _i in regs:
                        vals.append(rd32(addr & 0xFFFFFFFF))
                        addr += 4
                    if W:
                        r[n] = (base + delta) & 0xFFFFFFFF
                    for i, v in zip(regs, vals):
                        uset(i, v)
                    return nx
                return f

            def f():
                base = r[n]
                addr = base + start
                vals = []
                for _i in regs:
                    vals.append(rd32(addr & 0xFFFFFFFF))
                    addr += 4
                if W:
                    r[n] = (base + delta) & 0xFFFFFFFF
                for i, v in zip(regs, vals):
                    r[i] = v
                if has_pc:
                    return ret(r[15])
                return nx
            return f
        uget = self._user_get if S else None

        def f():
            base = r[n]
            new = (base + delta) & 0xFFFFFFFF
            addr = base + start
            for i in regs:
                if i == 15:
                    v = pcstore
                elif W and i == n and i != first:
                    v = new
                elif uget is not None:
                    v = uget(i)
                else:
                    v = r[i]
                wr32(addr & 0xFFFFFFFF, v)
                addr += 4
            if W:
                r[n] = new
            return nx
        return f

    # ---- ARM
    def _build_arm(self, w, a):
        cond = w >> 28
        nx = (a + 4) & M32
        if cond == 15:
            return _nop_maker(nx)                      # NV: never executes on ARMv4
        r = self.regs
        cls = (w >> 25) & 7
        n = (w >> 16) & 15
        d = (w >> 12) & 15
        m = w & 15
        pv8 = (a + 8) & M32
        pv12 = (a + 12) & M32

        if cls == 0:
            if (w & 0xF0) == 0x90:                      # multiply / long multiply / swap
                if (w >> 22) & 0x3F == 0:
                    return self._cond_wrap(cond, self._mul(w, nx), nx)
                if (w >> 23) & 0x1F == 1:
                    return self._cond_wrap(cond, self._mull(w, nx), nx)
                if (w >> 23) & 0x1F == 2 and (w >> 20) & 3 == 0 and (w >> 8) & 15 == 0:
                    return self._cond_wrap(cond, self._swp(w, nx), nx)
                return self._undef_arm("ARM %08X at %08X" % (w, a), cond, nx)
            if (w & 0x90) == 0x90:                      # halfword / signed transfers
                return self._halfword(w, a, cond, nx)
            if (w & 0x0FFFFFF0) == 0x012FFF10:          # BX
                if m == 15:
                    tgt = pv8 & 0xFFFFFFFC

                    def f():
                        return tgt
                else:
                    def f():
                        t = r[m]
                        return t if t & 1 else t & 0xFFFFFFFC
                return self._cond_wrap(cond, f, nx)
            op = (w >> 21) & 15
            S = (w >> 20) & 1
            if 8 <= op <= 11 and not S:
                return self._psr(w, a, cond, nx)
        elif cls == 1:
            op = (w >> 21) & 15
            S = (w >> 20) & 1
            if 8 <= op <= 11 and not S:
                return self._psr(w, a, cond, nx)
        if cls <= 1:                                    # data processing
            if cls == 1:
                rot = (w >> 7) & 0x1E
                v = w & 0xFF
                imm = ((v >> rot) | (v << (32 - rot))) & M32 if rot else v
                return self._dp(op, S, d, n, "immc" if rot else "imm", nx, cond, n == 15, pv8, imm=imm,
                                ic=imm >> 31)
            if w & 0x10:                                # shift by register
                s = (w >> 8) & 15
                form = ("rlsl", "rlsr", "rasr", "rror")[(w >> 5) & 3]
                setpc = 15 in (n, m, s)
                return self._dp(op, S, d, n, form, nx, cond, setpc, pv12, m=m, s=s)
            form, k, k2, k3 = _imm_shift_form((w >> 5) & 3, (w >> 7) & 31)
            return self._dp(op, S, d, n, form, nx, cond, 15 in (n, m), pv8, m=m, k=k, k2=k2, k3=k3)

        if cls in (2, 3):                               # LDR / STR
            if cls == 3 and w & 0x10:
                return self._undef_arm("ARM %08X at %08X (media / undefined space)" % (w, a), cond, nx)
            P_ = (w >> 24) & 1
            U = (w >> 23) & 1
            B = (w >> 22) & 1
            W = (w >> 21) & 1
            L = (w >> 20) & 1
            kind = ("ldrb" if B else "ldr") if L else ("strb" if B else "str")
            wb = (not P_) or W
            sval = pv12 if (not L and d == 15) else None
            if cls == 2:
                return self._ls(kind, d, n, "imm", P_, U, wb, nx, cond, n == 15, pv8, sval, imm=w & 0xFFF)
            form, k, k2, k3 = _imm_shift_form((w >> 5) & 3, (w >> 7) & 31)
            return self._ls(kind, d, n, form, P_, U, wb, nx, cond, 15 in (n, m), pv8, sval, m=m, k=k, k2=k2, k3=k3)

        if cls == 4:                                    # LDM / STM
            f = self._block(a, nx, n, w & 0xFFFF, (w >> 20) & 1, (w >> 24) & 1, (w >> 23) & 1, (w >> 21) & 1,
                            (w >> 22) & 1, False, pv12)
            return self._cond_wrap(cond, f, nx)

        if cls == 5:                                    # B / BL
            off = w & 0xFFFFFF
            if off & 0x800000:
                off -= 0x1000000
            tgt = (a + 8 + (off << 2)) & M32
            link = (w >> 24) & 1
            return _compile(_branch_src(cond, link))(r, self.flags, nx, tgt, nx)

        if cls == 7 and w & 0x01000000:                 # SWI
            num = (w >> 16) & 0xFF
            swi = self._swi
            pcx = a

            def f():
                return swi(num, pcx)
            return self._cond_wrap(cond, f, nx)
        return self._undef_arm("ARM %08X at %08X (coprocessor instruction; the GBA has no coprocessor)" % (w, a),
                               cond, nx)

    def _psr(self, w, a, cond, nx):
        r = self.regs
        spsr = (w >> 22) & 1
        if (w & 0x0FBF0FFF) == 0x010F0000:              # MRS
            d = (w >> 12) & 15
            mrs = self._mrs

            def f():
                r[d] = mrs(spsr)
                return nx
            return self._cond_wrap(cond, f, nx)
        fields = (w >> 16) & 15
        msr = self._msr
        if (w & 0x0FB0FFF0) == 0x0120F000:              # MSR register
            m = w & 15

            def f():
                msr(spsr, fields, r[m])
                return nx
            return self._cond_wrap(cond, f, nx)
        if (w & 0x0FB0F000) == 0x0320F000:              # MSR immediate
            rot = (w >> 7) & 0x1E
            v = w & 0xFF
            imm = ((v >> rot) | (v << (32 - rot))) & M32 if rot else v

            def f():
                msr(spsr, fields, imm)
                return nx
            return self._cond_wrap(cond, f, nx)
        return self._undef_arm("ARM %08X at %08X" % (w, a), cond, nx)

    def _mul(self, w, nx):
        r, fl = self.regs, self.flags
        d, n, s, m = (w >> 16) & 15, (w >> 12) & 15, (w >> 8) & 15, w & 15
        acc = (w >> 21) & 1
        S = (w >> 20) & 1
        if not S:
            if acc:
                def f():
                    r[d] = (r[m] * r[s] + r[n]) & 0xFFFFFFFF
            else:
                def f():
                    r[d] = (r[m] * r[s]) & 0xFFFFFFFF
        else:
            def f():
                res = (r[m] * r[s] + (r[n] if acc else 0)) & 0xFFFFFFFF
                r[d] = res
                fl[0] = res >> 31
                fl[1] = res == 0
        return _fallthrough(f, nx)

    def _mull(self, w, nx):
        r, fl = self.regs, self.flags
        dh, dl, s, m = (w >> 16) & 15, (w >> 12) & 15, (w >> 8) & 15, w & 15
        signed = (w >> 22) & 1
        acc = (w >> 21) & 1
        S = (w >> 20) & 1

        def body():
            if signed:
                p = ((r[m] ^ 0x80000000) - 0x80000000) * ((r[s] ^ 0x80000000) - 0x80000000)
            else:
                p = r[m] * r[s]
            if acc:
                p += (r[dh] << 32) | r[dl]
            p &= 0xFFFFFFFFFFFFFFFF
            r[dl] = p & 0xFFFFFFFF
            r[dh] = p >> 32
            if S:
                fl[0] = p >> 63
                fl[1] = p == 0
        return _fallthrough(body, nx)

    def _swp(self, w, nx):
        r = self.regs
        mem = self.mem
        n, d, m = (w >> 16) & 15, (w >> 12) & 15, w & 15
        if (w >> 22) & 1:
            rd8, wr8 = mem.r8, mem.w8

            def body():
                addr = r[n]
                v = rd8(addr)
                wr8(addr, r[m] & 255)
                r[d] = v
        else:
            rd32, wr32 = mem.r32, mem.w32

            def body():
                addr = r[n]
                v = rd32(addr)
                if addr & 3:
                    t = (addr & 3) << 3
                    v = ((v >> t) | (v << (32 - t))) & 0xFFFFFFFF
                wr32(addr, r[m])
                r[d] = v
        return _fallthrough(body, nx)

    def _halfword(self, w, a, cond, nx):
        P_ = (w >> 24) & 1
        U = (w >> 23) & 1
        I = (w >> 22) & 1
        W = (w >> 21) & 1
        L = (w >> 20) & 1
        sh = (w >> 5) & 3
        n, d, m = (w >> 16) & 15, (w >> 12) & 15, w & 15
        if not L and sh != 1:
            return self._undef_arm("ARM %08X at %08X (LDRD/STRD are ARMv5E)" % (w, a), cond, nx)
        kind = {1: "ldrh", 2: "ldrsb", 3: "ldrsh"}[sh] if L else "strh"
        wb = (not P_) or W
        pv8 = (a + 8) & M32
        sval = (a + 12) & M32 if (not L and d == 15) else None
        if I:
            return self._ls(kind, d, n, "imm", P_, U, wb, nx, cond, n == 15, pv8, sval,
                            imm=((w >> 4) & 0xF0) | (w & 15))
        return self._ls(kind, d, n, "lsl0", P_, U, wb, nx, cond, 15 in (n, m), pv8, sval, m=m)

    # ---- Thumb
    def _build_thumb(self, h, a):
        r = self.regs
        nx = (a + 2) | 1
        pv = (a + 4) & M32
        top5 = h >> 11
        if top5 < 3:                                    # 1: shift by immediate
            form, k, k2, k3 = _imm_shift_form(top5, (h >> 6) & 31)
            return self._dp(13, 1, h & 7, 0, form, nx, m=(h >> 3) & 7, k=k, k2=k2, k3=k3, thumb=True)
        if top5 == 3:                                   # 2: add / subtract
            op = 2 if h & 0x200 else 4
            s, d, x = (h >> 3) & 7, h & 7, (h >> 6) & 7
            if h & 0x400:
                return self._dp(op, 1, d, s, "imm", nx, imm=x, thumb=True)
            return self._dp(op, 1, d, s, "lsl0", nx, m=x, thumb=True)
        if top5 < 8:                                    # 3: MOV / CMP / ADD / SUB immediate
            op = (13, 10, 4, 2)[top5 - 4]
            d = (h >> 8) & 7
            return self._dp(op, 1, d, d, "imm", nx, imm=h & 0xFF, thumb=True)
        if (h >> 10) == 0x10:                           # 4: ALU operations
            op = (h >> 6) & 15
            s, d = (h >> 3) & 7, h & 7
            if op in (2, 3, 4, 7):
                form = {2: "rlsl", 3: "rlsr", 4: "rasr", 7: "rror"}[op]
                return self._dp(13, 1, d, 0, form, nx, m=d, s=s, thumb=True)
            if op == 9:                                 # NEG = RSBS d, s, #0
                return self._dp(3, 1, d, s, "imm", nx, imm=0, thumb=True)
            if op == 13:                                # MUL
                return self._mul(0x00100090 | (d << 16) | (s << 8) | d, nx)
            arm_op = (0, 1, None, None, None, 5, 6, None, 8, None, 10, 11, 12, None, 14, 15)[op]
            return self._dp(arm_op, 1, d, d, "lsl0", nx, m=s, thumb=True)
        if (h >> 10) == 0x11:                           # 5: hi register operations / BX
            op = (h >> 8) & 3
            s = ((h >> 3) & 7) | ((h >> 3) & 8)
            d = (h & 7) | ((h >> 4) & 8)
            if op == 3:
                # H1 (bit 7) is ignored: the ARM7TDMI runs it as a plain BX (BLX is ARMv5)
                if s == 15:
                    tgt = pv & 0xFFFFFFFC

                    def f():
                        return tgt
                    return f

                def f():
                    t = r[s]
                    return t if t & 1 else t & 0xFFFFFFFC
                return f
            arm_op = (4, 10, 13)[op]
            setpc = s == 15 or (d == 15 and op != 2)
            return self._dp(arm_op, 1 if op == 1 else 0, d, d, "lsl0", nx, 14, setpc, pv, m=s, thumb=True)
        if top5 == 9:                                   # 6: PC-relative load
            return self._ls("ldr", (h >> 8) & 7, 15, "imm", 1, 1, 0, nx, 14, True, pv & 0xFFFFFFFC,
                            imm=(h & 0xFF) << 2, thumb=True)
        if (h >> 12) == 5:                              # 7 / 8: register offset
            op = (h >> 10) & 3
            if h & 0x200:
                kind = ("strh", "ldrsb", "ldrh", "ldrsh")[op]
            else:
                kind = ("str", "strb", "ldr", "ldrb")[op]
            return self._ls(kind, h & 7, (h >> 3) & 7, "lsl0", 1, 1, 0, nx, m=(h >> 6) & 7, thumb=True)
        if (h >> 13) == 3:                              # 9: immediate offset
            B, L = (h >> 12) & 1, (h >> 11) & 1
            off = (h >> 6) & 31
            kind = ("ldrb" if B else "ldr") if L else ("strb" if B else "str")
            return self._ls(kind, h & 7, (h >> 3) & 7, "imm", 1, 1, 0, nx, imm=off if B else off << 2, thumb=True)
        if (h >> 12) == 8:                              # 10: halfword immediate offset
            kind = "ldrh" if h & 0x800 else "strh"
            return self._ls(kind, h & 7, (h >> 3) & 7, "imm", 1, 1, 0, nx, imm=((h >> 6) & 31) << 1, thumb=True)
        if (h >> 12) == 9:                              # 11: SP-relative load / store
            kind = "ldr" if h & 0x800 else "str"
            return self._ls(kind, (h >> 8) & 7, 13, "imm", 1, 1, 0, nx, imm=(h & 0xFF) << 2, thumb=True)
        if (h >> 12) == 10:                             # 12: load address
            d = (h >> 8) & 7
            imm = (h & 0xFF) << 2
            if h & 0x800:
                return self._dp(4, 0, d, 13, "imm", nx, imm=imm, thumb=True)
            val = ((pv & 0xFFFFFFFC) + imm) & M32

            def f():
                r[d] = val
                return nx
            return f
        if (h >> 8) == 0xB0:                            # 13: add offset to SP
            imm = (h & 0x7F) << 2
            return self._dp(2 if h & 0x80 else 4, 0, 13, 13, "imm", nx, imm=imm, thumb=True)
        if (h >> 12) == 0xB and (h >> 9) & 3 == 2:      # 14: PUSH / POP
            R = (h >> 8) & 1
            if h & 0x800:
                return self._block(a, nx, 13, (h & 0xFF) | (R << 15), 1, 0, 1, 1, 0, True, 0)
            return self._block(a, nx, 13, (h & 0xFF) | (R << 14), 0, 1, 0, 1, 0, True, (a + 6) & M32)
        if (h >> 12) == 0xC:                            # 15: LDMIA / STMIA
            return self._block(a, nx, (h >> 8) & 7, h & 0xFF, (h >> 11) & 1, 0, 1, 1, 0, True, (a + 6) & M32)
        if (h >> 12) == 0xD:                            # 16 / 17: conditional branch, SWI
            cond = (h >> 8) & 15
            if cond == 15:
                num = h & 0xFF
                swi = self._swi
                pcx = a | 1

                def f():
                    return swi(num, pcx)
                return f
            if cond == 14:
                return self._undef("Thumb %04X at %08X" % (h, a))
            off = h & 0xFF
            if off & 0x80:
                off -= 0x100
            tgt = ((a + 4 + (off << 1)) & M32) | 1
            return _compile(_branch_src(cond, 0))(r, self.flags, nx, tgt, 0)
        if top5 == 28:                                  # 18: unconditional branch
            off = h & 0x7FF
            if off & 0x400:
                off -= 0x800
            tgt = ((a + 4 + (off << 1)) & M32) | 1

            def f():
                return tgt
            return f
        if top5 == 30:                                  # 19: BL, first half
            off = h & 0x7FF
            if off & 0x400:
                off -= 0x800
            val = (a + 4 + (off << 12)) & M32

            def f():
                r[14] = val
                return nx
            return f
        if top5 == 31:                                  # 19: BL, second half
            off = (h & 0x7FF) << 1
            ret = (a + 2) | 1

            def f():
                tgt = (r[14] + off) & 0xFFFFFFFF
                r[14] = ret
                return tgt | 1
            return f
        return self._undef("Thumb %04X at %08X" % (h, a))

    # ---------------------------------------------------------------- running
    def run(self, max_steps=1000000, on_limit="raise"):
        """Run from pc until a stop address, a hook's cpu.stop() or max_steps (at most MAX_STEPS). Returns a
        RunResult."""
        max_steps = _check_steps(max_steps)
        if on_limit not in ("raise", "return"):
            raise ValueError("on_limit must be 'raise' or 'return'")
        if self._closed:
            raise CpuError("this CPU was closed")
        self._check_regs("the caller")
        r = self.regs
        get = self._cache.get
        decode = self._decode
        saved = (self._redirect, self._halt, self._bios_left)
        self._redirect = None
        self._halt = False
        self._bios_left = max(max_steps, BIOS_BUDGET_FLOOR)
        self._depth += 1
        pc = self._pcx
        done = 0
        reason = None
        remaining = max_steps
        try:
            while reason is None and remaining > 0:
                n = 0
                try:
                    for n in range(remaining):
                        f = get(pc)
                        if f is None:
                            f = decode(pc)
                        t = f()
                        if t >= 0:
                            pc = t
                            continue
                        if t == _SIG_STOP:
                            reason = "trap"
                            break
                        if t == _SIG_HALT:
                            pc = self._resume
                            n += 1                         # the SWI completed
                            reason = "hook"
                            break
                        # PC hook / external handler
                        cb = self.pc_hooks.get(pc & 0xFFFFFFFE) or self._on_external
                        if cb is None:
                            raise CpuError("no hook for PC %08X" % pc)
                        self._pcx = pc
                        r[15] = pc & 0xFFFFFFFE
                        self._redirect = None
                        self._halt = False
                        cb(self)
                        self._check_regs("the hook at PC=%08X" % (pc & 0xFFFFFFFE))
                        if self._halt:
                            pc = self._pcx if self._redirect is None else self._redirect
                            reason = "hook"
                            break
                        if self._redirect is not None:
                            pc = self._redirect
                            continue
                        if self._pcx != pc:                # the hook moved the PC with set_pc / pc =
                            pc = self._pcx
                            continue
                        t = self._original(pc)()
                        if t >= 0:
                            pc = t
                        elif t == _SIG_HALT:
                            pc = self._resume
                            n += 1
                            reason = "hook"
                            break
                    else:
                        done += remaining
                        remaining = 0
                        break
                    done += n
                    remaining -= n
                except CpuException as ex:
                    done += n
                    remaining -= n
                    if ex.pc is None:
                        ex.pc = pc & 0xFFFFFFFE
                    if self.exceptions == "raise":
                        raise
                    pc = self._take_exception(ex.code, pc)
                    done += 1
                    remaining -= 1
                except StepLimit as ex:
                    done += n
                    if ex.steps is None:               # a BIOS budget StepLimit: the instructions run so far
                        ex.steps = done
                    raise
                except BaseException:
                    done += n
                    raise
        finally:
            self._pcx = pc
            r[15] = pc & 0xFFFFFFFE
            self.steps += done
            self._depth -= 1
            self._redirect, self._halt, self._bios_left = saved
        if reason is None:
            if on_limit == "raise":
                raise StepLimit(done, pc & 0xFFFFFFFE)
            reason = "limit"
        return RunResult(reason, done, r[0], r[1], pc & 0xFFFFFFFE)

    def _snapshot(self):
        return (self.regs[:], self.flags[:], self.mode, self.ifbits, {k: v[:] for k, v in self._banked.items()},
                self._r8_usr[:], self._r8_fiq[:], dict(self._spsr), self._pcx)

    def _restore(self, s):
        self.regs[:] = s[0]
        self.flags[:] = s[1]
        self.mode, self.ifbits = s[2], s[3]
        for k, v in s[4].items():
            self._banked[k][:] = v
        self._r8_usr[:] = s[5]
        self._r8_fiq[:] = s[6]
        self._spsr.update(s[7])
        self._pcx = s[8]

    def run_call(self, func, args=(), ra_trap=RA_TRAP, max_steps=1000000, sp=None, on_limit="raise", thumb=None):
        """Call the guest function at func (bit 0 set = Thumb, as a GBA function pointer; or give thumb=) with args
        (r0-r3, then the stack at sp, sp+4...), return address ra_trap; run until it returns there (in either state).

        From inside a hook (a nested run) the call saves every register, the CPSR, the SPSRs and the PC, and restores
        them afterwards, so the outer run goes on unchanged (memory writes stay); read the result from the returned
        RunResult. At the top level the CPU keeps the state the function left.

        func, ra_trap, sp (None = the current sp) and each argument must be integers (negative values wrap to 32
        bits); anything else is a ValueError, raised before any state changes."""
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
        new_sp = r[13] if sp is None else _word(sp, "run_call sp")
        extra = args[4:]
        if extra:
            try:
                self.mem._region(new_sp, 4 * len(extra))
            except ValueError:
                raise CpuError("run_call: %d stack argument(s) at %08X do not fit in memory"
                               % (len(extra), new_sp)) from None
        nested = self._depth > 0
        saved = self._snapshot() if nested else None
        added = False
        try:
            r[13] = new_sp
            for i, v in enumerate(extra):
                self.mem.w32h(new_sp + 4 * i, v)
            for i, v in enumerate(args[:4]):
                r[i] = v
            r[14] = ra_trap
            self.set_pc(func, thumb)
            added = (ra_trap & 0xFFFFFFFE) not in self._stops
            if added:
                self.add_stop(ra_trap)
            return self.run(max_steps, on_limit)
        finally:
            if added:
                self.remove_stop(ra_trap)
            if nested:
                self._restore(saved)


# ================================================================================================ BIOS functions
# Each takes the CPU, reads its arguments from r0-r3 and memory, and writes its results as GBATEK describes. Memory
# goes through the CPU-side accessors (hooks apply). Registers the real BIOS clobbers without a documented meaning
# are left alone (but ArcTan / ArcTan2 set r1 / r3 as the BIOS does). Every function that loops over guest-given
# counts or sizes charges that work with cpu._charge first (see "Limits" in the module docstring).

def _bios_div_core(cpu, n, d):
    n, d = _s32(n), _s32(d)
    r = cpu.regs
    if d == 0:
        # The real BIOS's division loop ends at once only for |dividend| <= 1 (r0 = +-1, r1 = the dividend,
        # r3 = 1, as mGBA documents it); any other dividend makes it loop forever (GBATEK: "usually gets caught
        # in an endless loop upon division by zero").
        if -1 <= n <= 1:
            r[0] = M32 if n < 0 else 1
            r[1] = n & M32
            r[3] = 1
            return
        raise CpuError("BIOS Div: %d / 0 at PC=%08X: the real BIOS loops forever on a division by zero with "
                       "|dividend| > 1" % (n, cpu._swi_pc))
    q = _tdiv(n, d)
    r[0] = q & M32
    r[1] = (n - q * d) & M32
    r[3] = abs(q) & M32


def _bios_div(cpu):
    """SWI 06 Div: r0 = r0 / r1 (signed, truncated), r1 = r0 % r1 (sign of the dividend), r3 = |r0 / r1|.
    -2^31 / -1 gives r0 = r3 = 0x80000000, r1 = 0. Division by zero: r0 = +-1 (the dividend's sign; 1 for 0),
    r1 = dividend, r3 = 1 when |dividend| <= 1; otherwise the real BIOS hangs, so CpuError."""
    _bios_div_core(cpu, cpu.regs[0], cpu.regs[1])


def _bios_divarm(cpu):
    """SWI 07 DivArm: Div with r0 / r1 swapped (r1 / r0)."""
    _bios_div_core(cpu, cpu.regs[1], cpu.regs[0])


def _bios_sqrt(cpu):
    """SWI 08 Sqrt: r0 = floor(sqrt(r0)) (unsigned 32-bit in, 16-bit out)."""
    cpu.regs[0] = math.isqrt(cpu.regs[0])


def _arctan(i):
    """GBATEK's ArcTan polynomial on 32-bit signed integers (i: tan in 1.14 fixed point, the whole register).
    Returns (result, a, b): the BIOS leaves a in r1 and b in r3."""
    i = _s32(i)
    a = -(_s32(i * i) >> 14)
    b = (_s32(0xA9 * a) >> 14) + 0x390
    for c in (0x91C, 0xFB6, 0x16AA, 0x2081, 0x3651, 0xA2F9):
        b = (_s32(b * a) >> 14) + c
    return _s32(i * b) >> 16, a, b


def _bios_arctan(cpu):
    """SWI 09 ArcTan: r0 = arctan(r0) (r0: the whole register as a signed tan in 1.14; result -0x4000..0x4000 for
    -pi/2..pi/2 within the valid input range); r1 and r3 get the polynomial's intermediates, as in the BIOS."""
    r = cpu.regs
    res, a, b = _arctan(r[0])
    r[0], r[1], r[3] = res & M32, a & M32, b & M32


def _arctan2(x, y):
    """(angle, intermediate a or None) for the whole 32-bit signed registers x and y (C int arithmetic)."""
    if y == 0:
        return (0 if x >= 0 else 0x8000), None
    if x == 0:
        return (0x4000 if y >= 0 else 0xC000), None

    def at(n, dv):
        res, a, _b = _arctan(_tdiv(_s32(n << 14), dv))
        return res, a
    nx, ny = _s32(-x), _s32(-y)          # RSB in 32 bits: -(-2^31) stays -2^31, as on the console
    if y >= 0:
        if x >= 0:
            if x >= y:
                return at(y, x)
        elif nx >= y:
            res, a = at(y, x)
            return res + 0x8000, a
        res, a = at(x, y)
        return 0x4000 - res, a
    if x <= 0:
        if nx > ny:
            res, a = at(y, x)
            return res + 0x8000, a
    elif x >= ny:
        res, a = at(y, x)
        return res + 0x10000, a
    res, a = at(x, y)
    return 0xC000 - res, a


def _bios_arctan2(cpu):
    """SWI 0A ArcTan2: r0 = angle of the point (x = r0, y = r1, the whole registers, signed), 0..0xFFFF for 0..2pi
    (the BIOS computes coordinate << 14 and -coordinate in 32 bits, so |x|, |y| >= 0x20000 wrap and -(-2^31) stays
    -2^31, here as on the console);
    r1 = the ArcTan intermediate (when the polynomial ran) and r3 = 0x170, as in the BIOS."""
    r = cpu.regs
    res, a = _arctan2(_s32(r[0]), _s32(r[1]))
    r[0] = res & 0xFFFF
    if a is not None:
        r[1] = a & M32
    r[3] = 0x170


def _bios_protected(src, units, size):
    """True when the source start or end of a CpuSet / CpuFastSet (start + count units, fill or not, as the BIOS
    computes it) lies in the BIOS area (0x00000000-0x00003FFF): the BIOS then does nothing (GBATEK)."""
    end = (src + max(units, 1) * size - 1) & M32
    return src < BIOS_SIZE or end < BIOS_SIZE


def _bios_cpuset(cpu):
    """SWI 0B CpuSet: r0 = source, r1 = destination, r2 = count (bits 0-20), bit 24 fill (fixed source),
    bit 26 32-bit units (else 16-bit). Nothing happens when the source starts or ends in the BIOS area."""
    r, mem = cpu.regs, cpu.mem
    src, dst, ctl = r[0], r[1], r[2]
    count = ctl & 0x1FFFFF
    fixed = ctl & 0x01000000
    if ctl & 0x04000000:
        rd, wr, size = mem.r32, mem.w32, 4
    else:
        rd, wr, size = mem.r16, mem.w16, 2
    src &= ~(size - 1)
    dst &= ~(size - 1)
    if _bios_protected(src, count, size):
        return
    cpu._charge(count, "CpuSet")
    if fixed:
        v = rd(src)
        for _ in range(count):
            wr(dst, v)
            dst = (dst + size) & M32
        return
    for _ in range(count):
        wr(dst, rd(src))
        src = (src + size) & M32
        dst = (dst + size) & M32


def _bios_cpufastset(cpu):
    """SWI 0C CpuFastSet: like CpuSet with 32-bit units, the count rounded up to a multiple of 8 words (nothing
    happens when the source starts or ends in the BIOS area)."""
    r, mem = cpu.regs, cpu.mem
    src, dst, ctl = r[0] & ~3, r[1] & ~3, r[2]
    count = ((ctl & 0x1FFFFF) + 7) & ~7
    if _bios_protected(src, count, 4):
        return
    cpu._charge(count, "CpuFastSet")
    rd, wr = mem.r32, mem.w32
    if ctl & 0x01000000:
        v = rd(src)
        for _ in range(count):
            wr(dst, v)
            dst = (dst + 4) & M32
        return
    for _ in range(count):
        wr(dst, rd(src))
        src = (src + 4) & M32
        dst = (dst + 4) & M32


def _bios_checksum(cpu):
    """SWI 0D GetBiosChecksum: r0 = 0xBAAE187F (the GBA BIOS)."""
    cpu.regs[0] = 0xBAAE187F


_SIN = [round(math.sin(2 * math.pi * i / 256) * 0x4000) for i in range(256)]


def _bios_bgaffineset(cpu):
    """SWI 0E BgAffineSet: r0 = source (20 bytes each: s32 ox, oy (24.8), s16 cx, cy, s16 sx, sy (8.8), u16 angle),
    r1 = destination (16 bytes each: s16 pa, pb, pc, pd, s32 x, y), r2 = count."""
    r, mem = cpu.regs, cpu.mem
    src, dst = r[0], r[1]
    cpu._charge(r[2], "BgAffineSet")
    for _ in range(r[2]):
        ox, oy = _s32(mem.r32(src)), _s32(mem.r32(src + 4))
        cx, cy = _s16(mem.r16(src + 8)), _s16(mem.r16(src + 10))
        sx, sy = _s16(mem.r16(src + 12)), _s16(mem.r16(src + 14))
        th = mem.r16(src + 16) >> 8
        sn, cs = _SIN[th], _SIN[(th + 64) & 255]
        pa, pb = (sx * cs) >> 14, -((sx * sn) >> 14)
        pc, pd = (sy * sn) >> 14, (sy * cs) >> 14
        for i, v in enumerate((pa, pb, pc, pd)):
            mem.w16((dst + 2 * i) & M32, v & 0xFFFF)
        mem.w32((dst + 8) & M32, (ox - (pa * cx + pb * cy)) & M32)
        mem.w32((dst + 12) & M32, (oy - (pc * cx + pd * cy)) & M32)
        src = (src + 20) & M32
        dst = (dst + 16) & M32


def _bios_objaffineset(cpu):
    """SWI 0F ObjAffineSet: r0 = source (8 bytes each: s16 sx, sy (8.8), u16 angle, pad), r1 = destination,
    r2 = count, r3 = destination stride (2 = packed, 8 = into OAM): pa, pb, pc, pd one stride apart."""
    r, mem = cpu.regs, cpu.mem
    src, dst, stride = r[0], r[1], r[3]
    cpu._charge(r[2], "ObjAffineSet")
    for _ in range(r[2]):
        sx, sy = _s16(mem.r16(src)), _s16(mem.r16(src + 2))
        th = mem.r16(src + 4) >> 8
        sn, cs = _SIN[th], _SIN[(th + 64) & 255]
        for i, v in enumerate(((sx * cs) >> 14, -((sx * sn) >> 14), (sy * sn) >> 14, (sy * cs) >> 14)):
            mem.w16((dst + i * stride) & M32, v & 0xFFFF)
        src = (src + 8) & M32
        dst = (dst + 4 * stride) & M32


def _bios_bitunpack(cpu):
    """SWI 10 BitUnPack: r0 = source, r1 = destination (written in 32-bit words), r2 = info (u16 source length in
    bytes, u8 source unit width 1/2/4/8, u8 destination width 1/2/4/8/16/32, u32 offset; bit 31 = add the offset to
    zero units too)."""
    r, mem = cpu.regs, cpu.mem
    src, dst, info = r[0], r[1] & ~3, r[2]
    length = mem.r16(info)
    sw, dw = mem.r8(info + 2), mem.r8(info + 3)
    off = mem.r32(info + 4)
    zero = off >> 31
    off &= 0x7FFFFFFF
    if sw not in (1, 2, 4, 8) or dw not in (1, 2, 4, 8, 16, 32):
        raise CpuError("BIOS BitUnPack: unit widths %d -> %d are not supported" % (sw, dw))
    smask, dmask = (1 << sw) - 1, (1 << dw) - 1 if dw < 32 else M32
    units = length * (8 // sw)
    cpu._charge(max(units, units * dw // 8), "BitUnPack")      # source units or bytes written, the larger
    out, bits = 0, 0
    for i in range(length):
        byte = mem.r8((src + i) & M32)
        for sh in range(0, 8, sw):
            u = (byte >> sh) & smask
            if u or zero:
                u += off
            out |= (u & dmask) << bits
            bits += dw
            if bits >= 32:
                mem.w32(dst, out & M32)
                dst = (dst + 4) & M32
                out, bits = 0, 0


def _src_reader(cpu, src):
    rd8 = cpu.mem.r8
    pos = [src]

    def nxt():
        v = rd8(pos[0] & M32)
        pos[0] += 1
        return v
    return nxt


def _write_out(cpu, dst, data, vram):
    """Write decompressed bytes: WRAM functions in bytes, VRAM functions in halfwords (an odd last byte is not
    written, as the VRAM functions only store whole halfwords)."""
    mem = cpu.mem
    if vram:
        w16 = mem.w16
        for i in range(0, len(data) - 1, 2):
            w16((dst + i) & M32, data[i] | (data[i + 1] << 8))
    else:
        w8 = mem.w8
        for i, b in enumerate(data):
            w8((dst + i) & M32, b)


def lz77_decompress(nxt, size, back=None):
    """GBA LZ77 (type 1) body: nxt() gives the next source byte (after the header). back(i) reads output byte i
    before the start (a distance past the beginning), or None to refuse that."""
    out = bytearray()
    while len(out) < size:
        flags = nxt()
        for bit in range(7, -1, -1):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                b0 = nxt()
                b1 = nxt()
                disp = (((b0 & 15) << 8) | b1) + 1
                for _ in range((b0 >> 4) + 3):
                    j = len(out) - disp
                    if j < 0:
                        if back is None:
                            raise CpuError("LZ77 data refers %d byte(s) before the start of the output" % -j)
                        out.append(back(j))
                    else:
                        out.append(out[j])
            else:
                out.append(nxt())
    return bytes(out[:size])


def _bios_lz77(cpu, vram):
    r = cpu.regs
    nxt = _src_reader(cpu, r[0])
    hdr = nxt() | (nxt() << 8) | (nxt() << 16) | (nxt() << 24)
    if (hdr >> 4) & 15 != 1:
        raise CpuError("BIOS LZ77UnComp: source %08X has header %08X, not LZ77 (type 1)" % (r[0], hdr))
    dst = r[1]
    cpu._charge(hdr >> 8, "LZ77UnComp")
    rd8 = cpu.mem.r8
    data = lz77_decompress(nxt, hdr >> 8, lambda j: rd8((dst + j) & M32))
    _write_out(cpu, dst, data, vram)


def _bios_lz77w(cpu):
    """SWI 11 LZ77UnCompWram: r0 = source (header: type 0x10, size << 8), r1 = destination (byte writes)."""
    _bios_lz77(cpu, False)


def _bios_lz77v(cpu):
    """SWI 12 LZ77UnCompVram: as 11, written in halfwords."""
    _bios_lz77(cpu, True)


HUFF_FREE_BITS = 128            # HuffUnComp: bitstream bits each 32-bit output word pays for (see _bios_huff)


def _bios_huff(cpu):
    """SWI 13 HuffUnComp: r0 = source (header: data width 1-8 in bits 0-3, type 0x20, size << 8; tree size byte;
    tree; 32-bit bitstream, MSB first), r1 = destination (32-bit words, units packed from bit 0)."""
    r, mem = cpu.regs, cpu.mem
    src, dst = r[0], r[1] & ~3
    hdr = mem.r8(src) | (mem.r8(src + 1) << 8) | (mem.r8(src + 2) << 16) | (mem.r8(src + 3) << 24)
    width = hdr & 15
    if (hdr >> 4) & 15 != 2 or width not in (1, 2, 4, 8):
        raise CpuError("BIOS HuffUnComp: source %08X has header %08X, not Huffman (type 2, width 1/2/4/8)" % (src, hdr))
    size = hdr >> 8
    cpu._charge(size, "HuffUnComp")
    charge = cpu._charge
    tree = (src + 4) & M32
    stream = (tree + (mem.r8(tree) + 1) * 2) & M32
    root = tree + 1
    rd8, rd32, wr32 = mem.r8, mem.r32, mem.w32
    umask = (1 << width) - 1
    out, bits, written = 0, 0, 0
    free = 0                                     # bitstream bits already paid for by the output written
    node_addr = root
    node = rd8(node_addr)
    while written < size:
        # The output is charged above; each output word written also pays for HUFF_FREE_BITS bitstream bits (32 bits
        # per output byte: valid data needs at most about 12). Bits beyond that cost one unit each, so a tree with no
        # leaf (no output, no credit) runs out of budget fast while valid data up to 256 KB fits the floor.
        if free >= 32:
            free -= 32
        else:
            charge(32 - free, "HuffUnComp")
            free = 0
        word = rd32(stream)
        stream = (stream + 4) & M32
        for bit in range(31, -1, -1):
            b = (word >> bit) & 1
            child = (node_addr & ~1) + (node & 0x3F) * 2 + 2 + b
            if node & (0x40 if b else 0x80):
                out |= (rd8(child & M32) & umask) << bits
                bits += width
                if bits == 32:
                    wr32(dst, out)
                    dst = (dst + 4) & M32
                    written += 4
                    free += HUFF_FREE_BITS
                    out, bits = 0, 0
                    if written >= size:
                        break
                node_addr = root
            else:
                node_addr = child
            node = rd8(node_addr & M32)


def _bios_rl(cpu, vram):
    r = cpu.regs
    nxt = _src_reader(cpu, r[0])
    hdr = nxt() | (nxt() << 8) | (nxt() << 16) | (nxt() << 24)
    if (hdr >> 4) & 15 != 3:
        raise CpuError("BIOS RLUnComp: source %08X has header %08X, not run-length (type 3)" % (r[0], hdr))
    size = hdr >> 8
    cpu._charge(size, "RLUnComp")
    out = bytearray()
    while len(out) < size:
        flag = nxt()
        if flag & 0x80:
            out += bytes([nxt()]) * ((flag & 0x7F) + 3)
        else:
            for _ in range((flag & 0x7F) + 1):
                out.append(nxt())
    _write_out(cpu, r[1], bytes(out[:size]), vram)


def _bios_rlw(cpu):
    """SWI 14 RLUnCompWram: r0 = source (header: type 0x30, size << 8), r1 = destination (byte writes)."""
    _bios_rl(cpu, False)


def _bios_rlv(cpu):
    """SWI 15 RLUnCompVram: as 14, written in halfwords."""
    _bios_rl(cpu, True)


def _bios_diff8(cpu, vram):
    r = cpu.regs
    nxt = _src_reader(cpu, r[0])
    hdr = nxt() | (nxt() << 8) | (nxt() << 16) | (nxt() << 24)
    if hdr & 0xFF != 0x81:
        raise CpuError("BIOS Diff8bitUnFilter: source %08X has header %08X, not 0x81" % (r[0], hdr))
    cpu._charge(hdr >> 8, "Diff8bitUnFilter")
    out = bytearray()
    acc = 0
    for _ in range(hdr >> 8):
        acc = (acc + nxt()) & 0xFF
        out.append(acc)
    _write_out(cpu, r[1], bytes(out), vram)


def _bios_diff8w(cpu):
    """SWI 16 Diff8bitUnFilterWram: r0 = source (header 0x81, size << 8), r1 = destination (bytes)."""
    _bios_diff8(cpu, False)


def _bios_diff8v(cpu):
    """SWI 17 Diff8bitUnFilterVram: as 16, written in halfwords."""
    _bios_diff8(cpu, True)


def _bios_diff16(cpu):
    """SWI 18 Diff16bitUnFilter: r0 = source (header 0x82, size << 8, then halfwords), r1 = destination."""
    r, mem = cpu.regs, cpu.mem
    src, dst = r[0], r[1] & ~1
    hdr = mem.r8(src) | (mem.r8(src + 1) << 8) | (mem.r8(src + 2) << 16) | (mem.r8(src + 3) << 24)
    if hdr & 0xFF != 0x82:
        raise CpuError("BIOS Diff16bitUnFilter: source %08X has header %08X, not 0x82" % (src, hdr))
    cpu._charge((hdr >> 8) // 2, "Diff16bitUnFilter")
    acc = 0
    p = src + 4
    for i in range((hdr >> 8) // 2):
        acc = (acc + (mem.r8(p) | (mem.r8(p + 1) << 8))) & 0xFFFF
        mem.w16((dst + 2 * i) & M32, acc)
        p += 2


def _bios_ramreset(cpu):
    """SWI 01 RegisterRamReset: r0 bit 0 EWRAM, 1 IWRAM (but its last 0x200 bytes), 2 palette, 3 VRAM, 4 OAM set to
    zero; I/O registers in the plain register file: bit 5 the serial ones (0x120-0x12F, 0x134-0x15F), bit 6 the sound
    ones (0x60-0xAF), bit 7 all the others (KEYCNT 0x132 included). KEYINPUT (0x130) reflects the keys, not a
    register: it keeps its value whatever r0 is. As GBATEK describes it, DISPCNT is always set to 0x0080 (forced
    blank), whatever r0 is, and bit 5 leaves RCNT (0x134) = 0x8000 (general-purpose mode)."""
    mem, flags = cpu.mem, cpu.regs[0]
    io = mem.io
    for bit, a, n in ((0, 0x02000000, EWRAM_SIZE), (1, 0x03000000, IWRAM_SIZE - 0x200), (2, 0x05000000, PAL_SIZE),
                      (3, 0x06000000, VRAM_SIZE), (4, 0x07000000, OAM_SIZE)):
        if flags >> bit & 1:
            mem.load(a, bytes(n))
    keys = bytes(io[_KEYINPUT:_KEYINPUT + 2])
    keycnt = bytes(io[_KEYINPUT + 2:_KEYINPUT + 4])
    if flags & 0x80:
        keep = bytes(io[0x60:0xB0]), bytes(io[0x120:0x130]), bytes(io[0x134:0x160])
        io[:] = bytes(IO_SIZE)
        io[0x60:0xB0], io[0x120:0x130], io[0x134:0x160] = keep
        keycnt = bytes(2)                                   # KEYCNT is one of "the other registers"
    if flags & 0x20:
        io[0x120:0x130] = bytes(0x10)                       # serial (SIOCNT / SIODATA...)
        io[0x134:0x160] = bytes(0x2C)                       # serial (RCNT, JOY_*)
        io[0x134:0x136] = b"\x00\x80"                       # RCNT = 0x8000: general-purpose mode
    if flags & 0x40:
        io[0x60:0xB0] = bytes(0x50)                         # sound
    io[0:2] = b"\x80\x00"                                   # DISPCNT = 0x0080 (forced blank) whatever r0 is
    io[_KEYINPUT:_KEYINPUT + 2] = keys
    io[_KEYINPUT + 2:_KEYINPUT + 4] = keycnt


def _bios_midikey2freq(cpu):
    """SWI 1F MidiKey2Freq: r0 = WaveData pointer (frequency at +4), r1 = MIDI key, r2 = fine adjust (1/256);
    r0 = frequency / 2^((180 - key - fine / 256) / 12), computed in floating point (truncated): an approximation
    of the BIOS's fixed-point table lookup, which may differ from it in the lowest bits."""
    r = cpu.regs
    base = cpu.mem.r32((r[0] + 4) & M32)
    r[0] = int(base / 2 ** ((180 - (r[1] & 0xFF) - (r[2] & 0xFF) / 256) / 12)) & M32


def _bios_nop(cpu):
    """Halt / Stop / IntrWait / VBlankIntrWait / SoundBias: nothing to wait for (no interrupts are modelled), so they
    return at once. A trace that needs what the interrupt handler would have done adds a swi_hook."""


def _bios_entry(fn):
    """BIOS_HLE's public form of a BIOS function: called directly (outside a run, e.g. BIOS_HLE[0x0B](cpu)) it gets
    its own budget of BIOS_BUDGET_FLOOR units; from inside a hook it uses what is left of the run's budget. Either
    way a StepLimit names cpu.pc. SWIs run fn itself (__wrapped__) with the run's budget and the SWI's address."""
    def call(cpu):
        top = cpu._depth == 0
        saved = cpu._swi_pc, cpu._bios_left
        cpu._swi_pc = cpu.pc
        if top:
            cpu._bios_left = BIOS_BUDGET_FLOOR
        try:
            fn(cpu)
        except StepLimit as ex:
            if top and ex.steps is None:
                ex.steps = 0
            raise
        finally:
            cpu._swi_pc = saved[0]
            if top:
                cpu._bios_left = saved[1]
    call.__name__, call.__qualname__, call.__doc__, call.__wrapped__ = fn.__name__, fn.__qualname__, fn.__doc__, fn
    return call


BIOS_HLE = {
    0x01: _bios_ramreset, 0x02: _bios_nop, 0x03: _bios_nop, 0x04: _bios_nop, 0x05: _bios_nop,
    0x06: _bios_div, 0x07: _bios_divarm, 0x08: _bios_sqrt, 0x09: _bios_arctan, 0x0A: _bios_arctan2,
    0x0B: _bios_cpuset, 0x0C: _bios_cpufastset, 0x0D: _bios_checksum, 0x0E: _bios_bgaffineset,
    0x0F: _bios_objaffineset, 0x10: _bios_bitunpack, 0x11: _bios_lz77w, 0x12: _bios_lz77v, 0x13: _bios_huff,
    0x14: _bios_rlw, 0x15: _bios_rlv, 0x16: _bios_diff8w, 0x17: _bios_diff8v, 0x18: _bios_diff16,
    0x19: _bios_nop, 0x1F: _bios_midikey2freq,
}
BIOS_HLE = {_n: _bios_entry(_f) for _n, _f in BIOS_HLE.items()}
"""The Python BIOS (SWI number -> function(cpu); each may also be called directly, see _bios_entry). Not provided:
00 SoftReset, 1A-1E and 28-2A (the sound driver), 20-27 (multiboot, hang, custom halt, sound channel clear...); those
raise CpuException(EXC_SWI) unless hooked."""
