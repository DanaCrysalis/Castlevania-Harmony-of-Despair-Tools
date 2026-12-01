"""Selftest of the pure-Python R3000 interpreter (hodlib/r3000.py).

  .venv/Scripts/python.exe -I tools/hodlib/test_r3000.py [--bench]

Hand-assembled snippets for every instruction class, delay slots, overflow traps and hooks. If the player's own
"Castlevania - Symphony of the Night (USA).chd" is in the repository root, a smoke test also loads SLUS_000.67 and
DRA.BIN (where Dana's traces load them) and runs SotN code from them: the SDK's _spu_note2pitch and a few ticks of a
weapon spell routine with Dana's stubs. Without the disc that part is skipped. Nothing is written anywhere.
"""
import os
import struct
import sys
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import r3000  # noqa: E402
from hodlib.r3000 import (CpuException, GteUnsupported, Memory, R3000, StepLimit,  # noqa: E402
                          EXC_ADEL, EXC_ADES, EXC_BP, EXC_DBE, EXC_OV, EXC_RI, EXC_SYS)

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def raises(fn, exc, what, attr=None):
    try:
        fn()
    except exc as e:
        if attr:
            k, v = attr
            check(getattr(e, k) == v, "%s (%s)" % (what, e))
        else:
            check(True, "%s (%s)" % (what, e))
        return None
    except Exception as e:  # noqa: BLE001
        check(False, "%s: raised %s: %s" % (what, type(e).__name__, e))
        return None
    check(False, what + ": did not raise")


# ------------------------------------------------------------------------------------------- tiny assembler
ZERO, AT, V0, V1, A0, A1, A2, A3 = range(8)
T0, T1, T2, T3, T4, T5, T6, T7 = range(8, 16)
S0, S1, S2, S3 = 16, 17, 18, 19
T9, K0, SP, RA = 25, 26, 29, 31


def R(fn, rd=0, rs=0, rt=0, sa=0):
    return (rs << 21) | (rt << 16) | (rd << 11) | (sa << 6) | fn


def I(op, rt, rs, imm):
    return (op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def sll(d, t, sa): return R(0x00, d, 0, t, sa)
def srl(d, t, sa): return R(0x02, d, 0, t, sa)
def sra(d, t, sa): return R(0x03, d, 0, t, sa)
def sllv(d, t, s): return R(0x04, d, s, t)
def srlv(d, t, s): return R(0x06, d, s, t)
def srav(d, t, s): return R(0x07, d, s, t)
def jr(s): return R(0x08, 0, s)
def jalr(d, s): return R(0x09, d, s)
def syscall(): return 0x0000000C
def brk(code=0): return (code << 6) | 0x0D
def mfhi(d): return R(0x10, d)
def mthi(s): return R(0x11, 0, s)
def mflo(d): return R(0x12, d)
def mtlo(s): return R(0x13, 0, s)
def mult(s, t): return R(0x18, 0, s, t)
def multu(s, t): return R(0x19, 0, s, t)
def div(s, t): return R(0x1A, 0, s, t)
def divu(s, t): return R(0x1B, 0, s, t)
def add(d, s, t): return R(0x20, d, s, t)
def addu(d, s, t): return R(0x21, d, s, t)
def sub(d, s, t): return R(0x22, d, s, t)
def subu(d, s, t): return R(0x23, d, s, t)
def and_(d, s, t): return R(0x24, d, s, t)
def or_(d, s, t): return R(0x25, d, s, t)
def xor(d, s, t): return R(0x26, d, s, t)
def nor(d, s, t): return R(0x27, d, s, t)
def slt(d, s, t): return R(0x2A, d, s, t)
def sltu(d, s, t): return R(0x2B, d, s, t)
def bltz(s, off): return I(1, 0x00, s, off)
def bgez(s, off): return I(1, 0x01, s, off)
def bltzal(s, off): return I(1, 0x10, s, off)
def bgezal(s, off): return I(1, 0x11, s, off)
def j(target): return (2 << 26) | ((target >> 2) & 0x3FFFFFF)
def jal(target): return (3 << 26) | ((target >> 2) & 0x3FFFFFF)
def beq(s, t, off): return I(4, t, s, off)
def bne(s, t, off): return I(5, t, s, off)
def blez(s, off): return I(6, 0, s, off)
def bgtz(s, off): return I(7, 0, s, off)
def addi(t, s, imm): return I(8, t, s, imm)
def addiu(t, s, imm): return I(9, t, s, imm)
def slti(t, s, imm): return I(10, t, s, imm)
def sltiu(t, s, imm): return I(11, t, s, imm)
def andi(t, s, imm): return I(12, t, s, imm)
def ori(t, s, imm): return I(13, t, s, imm)
def xori(t, s, imm): return I(14, t, s, imm)
def lui(t, imm): return I(15, t, 0, imm)
def mfc0(t, d): return (0x10 << 26) | (0 << 21) | (t << 16) | (d << 11)
def mtc0(t, d): return (0x10 << 26) | (4 << 21) | (t << 16) | (d << 11)
def rfe(): return 0x42000010
def lb(t, off, s): return I(0x20, t, s, off)
def lh(t, off, s): return I(0x21, t, s, off)
def lwl(t, off, s): return I(0x22, t, s, off)
def lw(t, off, s): return I(0x23, t, s, off)
def lbu(t, off, s): return I(0x24, t, s, off)
def lhu(t, off, s): return I(0x25, t, s, off)
def lwr(t, off, s): return I(0x26, t, s, off)
def sb(t, off, s): return I(0x28, t, s, off)
def sh(t, off, s): return I(0x29, t, s, off)
def swl(t, off, s): return I(0x2A, t, s, off)
def sw(t, off, s): return I(0x2B, t, s, off)
def swr(t, off, s): return I(0x2E, t, s, off)


NOP = 0
BASE = 0x80010000
DATA = 0x80020000


def li(reg, v):
    v &= 0xFFFFFFFF
    return [lui(reg, v >> 16), ori(reg, reg, v & 0xFFFF)]


def flat(items):
    out = []
    for x in items:
        out.extend(x if isinstance(x, list) else [x])
    return out


def make(code, mem=None, **kw):
    mem = mem or Memory()
    words = flat(code) + [jr(RA), NOP]
    mem.load(BASE, struct.pack("<%dI" % len(words), *words))
    cpu = R3000(mem, **kw)
    cpu.regs[SP] = 0x801FF000
    return cpu


def run(code, regs=None, mem=None, max_steps=10000, **kw):
    cpu = make(code, mem, **kw)
    for k, v in (regs or {}).items():
        cpu.regs[k] = v & 0xFFFFFFFF
    cpu.run_call(BASE, max_steps=max_steps)
    return cpu


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


# ------------------------------------------------------------------------------------------------- tests
def test_alu():
    c = run([li(T0, 0x7FFFFFFF), li(T1, 0xFFFFFFFE),
             addu(S0, T0, T1), subu(S1, T1, T0), and_(S2, T0, T1), or_(S3, T0, T1),
             xor(T2, T0, T1), nor(T3, T0, T1), slt(T4, T1, T0), sltu(T5, T1, T0),
             addiu(T6, ZERO, -5), slti(T7, T1, -1), sltiu(A0, T0, -1), andi(A1, T1, 0xF0F0),
             ori(A2, ZERO, 0x8001), xori(A3, T1, 0xFFFF), lui(V1, 0x8000)])
    r = c.regs
    check(r[S0] == 0x7FFFFFFD, "addu wraps")
    check(r[S1] == 0x7FFFFFFF, "subu wraps")
    check(r[S2] == 0x7FFFFFFE and r[S3] == 0xFFFFFFFF, "and / or")
    check(r[T2] == 0x80000001 and r[T3] == 0x00000000, "xor / nor")
    check(r[T4] == 1 and r[T5] == 0, "slt signed / sltu unsigned")
    check(r[T6] == 0xFFFFFFFB, "addiu sign-extends")
    check(r[T7] == 1, "slti signed (-2 < -1)")
    check(r[A0] == 1, "sltiu: immediate sign-extended then compared unsigned")
    check(r[A1] == 0xF0F0 and r[A2] == 0x8001 and r[A3] == 0xFFFF0001, "andi / ori / xori zero-extend")
    check(r[V1] == 0x80000000, "lui")
    c = run([addiu(ZERO, ZERO, 5), addu(ZERO, T0, T0), lui(ZERO, 1)], {T0: 9})
    check(c.regs[0] == 0, "r0 stays zero")


def test_shifts():
    c = run([li(T0, 0x80000010), sll(S0, T0, 4), srl(S1, T0, 4), sra(S2, T0, 4),
             addiu(T1, ZERO, 36), sllv(S3, T0, T1), srlv(T2, T0, T1), srav(T3, T0, T1)])
    r = c.regs
    check(r[S0] == 0x00000100, "sll")
    check(r[S1] == 0x08000001, "srl")
    check(r[S2] == 0xF8000001, "sra keeps the sign")
    check(r[S3] == 0x00000100 and r[T2] == 0x08000001 and r[T3] == 0xF8000001, "variable shifts use rs & 31")


def test_muldiv():
    c = run([mult(T0, T1), mfhi(S0), mflo(S1), multu(T0, T1), mfhi(S2), mflo(S3)],
            {T0: -3, T1: 0x40000000})
    r = c.regs
    check((r[S0], r[S1]) == (0xFFFFFFFF, 0x40000000), "mult signed 64-bit")
    check((r[S2], r[S3]) == (0x3FFFFFFF, 0x40000000), "multu unsigned 64-bit")
    c = run([div(T0, T1), mflo(S0), mfhi(S1), divu(T0, T1), mflo(S2), mfhi(S3)], {T0: -7, T1: 2})
    r = c.regs
    check((s32(r[S0]), s32(r[S1])) == (-3, -1), "div truncates toward zero, remainder takes the dividend's sign")
    check((r[S2], r[S3]) == (0xFFFFFFF9 // 2, 0xFFFFFFF9 % 2), "divu")
    c = run([div(T0, ZERO), mflo(S0), mfhi(S1), div(T1, ZERO), mflo(S2), mfhi(S3),
             divu(T0, ZERO), mflo(T2), mfhi(T3)], {T0: 5, T1: -5})
    r = c.regs
    check((r[S0], r[S1]) == (0xFFFFFFFF, 5), "div by zero, positive: lo=-1, hi=n (R3000)")
    check((r[S2], s32(r[S3])) == (1, -5), "div by zero, negative: lo=1, hi=n")
    check((r[T2], r[T3]) == (0xFFFFFFFF, 5), "divu by zero: lo=0xFFFFFFFF, hi=n")
    c = run([div(T0, T0)], {T0: 5}, compat="unicorn")
    c = run([div(T0, ZERO), mflo(S0), mfhi(S1)], {T0: 5}, compat="unicorn")
    check((c.regs[S0], c.regs[S1]) == (5, 0), "compat='unicorn' divides by 1 on zero")
    c = run([div(T0, T1), mflo(S0), mfhi(S1)], {T0: 0x80000000, T1: -1})
    check((c.regs[S0], c.regs[S1]) == (0x80000000, 0), "div 0x80000000 / -1")
    c = run([mthi(T0), mtlo(T1), mfhi(S0), mflo(S1)], {T0: 0x1234, T1: 0x5678})
    check((c.regs[S0], c.regs[S1]) == (0x1234, 0x5678), "mthi / mtlo")


def test_branches():
    # beq taken: the delay slot runs, the skipped instruction does not
    c = run([beq(T0, T0, 2), addiu(S0, ZERO, 1), addiu(S1, ZERO, 1), addiu(S2, ZERO, 1)])
    check((c.regs[S0], c.regs[S1], c.regs[S2]) == (1, 0, 1), "beq taken: delay slot runs, target reached")
    c = run([bne(T0, T0, 2), addiu(S0, ZERO, 1), addiu(S1, ZERO, 1), addiu(S2, ZERO, 1)])
    check((c.regs[S0], c.regs[S1], c.regs[S2]) == (1, 1, 1), "bne not taken: delay slot and fall-through run")
    tests = [(bltz, -1, True), (bltz, 0, False), (bgez, 0, True), (bgez, -1, False),
             (blez, 0, True), (blez, 1, False), (bgtz, 1, True), (bgtz, 0, False)]
    for op, v, taken in tests:
        c = run([op(T0, 2), NOP, addiu(S0, ZERO, 1), NOP], {T0: v})
        check((c.regs[S0] == 0) == taken, "%s with %d: %s" % (op.__name__, v, "taken" if taken else "not taken"))
    # jal links pc+8 and runs its delay slot
    fn = BASE + 0x100
    mem = Memory()
    mem.load(fn, struct.pack("<3I", addiu(V0, ZERO, 42), jr(RA), NOP))
    c = run([addu(S1, RA, ZERO), jal(fn), addiu(S0, ZERO, 7), addu(S2, RA, ZERO), addu(RA, S1, ZERO)], mem=mem)
    check(c.regs[V0] == 42 and c.regs[S0] == 7, "jal reaches the function, delay slot runs")
    check(c.regs[S2] == BASE + 12, "jal links pc+8")
    mem = Memory()
    mem.load(fn, struct.pack("<3I", addiu(V0, ZERO, 43), jr(T9), NOP))
    c = run([li(T0, fn), jalr(T9, T0), NOP], mem=mem)
    check(c.regs[V0] == 43 and c.regs[T9] == BASE + 16, "jalr links rd = pc+8")
    # j
    c = run([j(BASE + 16), addiu(S0, ZERO, 1), addiu(S1, ZERO, 1), addiu(S1, ZERO, 2), addiu(S2, ZERO, 3)])
    check((c.regs[S0], c.regs[S1], c.regs[S2]) == (1, 0, 3), "j with delay slot")
    # bltzal / bgezal link even when not taken
    c = run([addu(S1, RA, ZERO), bltzal(T0, 3), NOP, addu(S0, RA, ZERO), addu(RA, S1, ZERO)], {T0: 1})
    check(c.regs[S0] == BASE + 12, "bltzal not taken still links ra")
    c = run([addu(S1, RA, ZERO), bgezal(T0, 2), NOP, addiu(S2, ZERO, 1), addu(S0, RA, ZERO),
             addu(RA, S1, ZERO)], {T0: 0})
    check(c.regs[S2] == 0 and c.regs[S0] == BASE + 12, "bgezal taken, links ra")


def test_load_delay():
    mem = Memory()
    mem.w32(DATA, 0x11111111)
    code = [li(S0, DATA), lw(T0, 0, S0), addu(S1, T0, ZERO), addu(S2, T0, ZERO)]
    c = run(code, {T0: 5}, mem=mem)
    check(c.regs[S1] == 5 and c.regs[S2] == 0x11111111, "load delay: the next instruction sees the old value")
    c = run(code, {T0: 5}, mem=mem, load_delay=False)
    check(c.regs[S1] == 0x11111111, "load_delay=False: the value is there at once")
    c = run([li(S0, DATA), lw(T0, 0, S0), addiu(T0, ZERO, 9), addu(S1, T0, ZERO)], mem=mem)
    check(c.regs[S1] == 9, "a write in the load delay slot cancels the load")
    mem.w32(DATA + 4, 0x22222222)
    c = run([li(S0, DATA), lw(T0, 0, S0), lw(T0, 4, S0), NOP, addu(S1, T0, ZERO)], mem=mem)
    check(c.regs[S1] == 0x22222222, "two loads to one register: the second wins")
    c = run([li(S0, DATA), lw(T0, 0, S0), beq(T0, ZERO, 2), NOP, addiu(S1, ZERO, 1), NOP], {T0: 0}, mem=mem)
    check(c.regs[S1] == 0, "a branch in the load delay slot compares the old value")
    # load in a jr delay slot reaches the register for the caller
    mem.load(BASE + 0x200, struct.pack("<2I", jr(RA), lw(V0, 0, S0)))
    c = run([addu(S3, RA, ZERO), li(S0, DATA), jal(BASE + 0x200), NOP, addu(S1, V0, ZERO), addu(S2, V0, ZERO),
             addu(RA, S3, ZERO)], mem=mem)
    check(c.regs[S1] == 0 and c.regs[S2] == 0x11111111,
          "load in a jr delay slot: the instruction at the return address is its load delay slot")
    c = run([li(S0, DATA), jr(RA), lw(V0, 4, S0)], mem=mem)
    check(c.regs[V0] == 0x22222222, "a pending load is committed when the return trap is reached")
    # mfc0 is delayed too
    c = run([mfc0(T0, 15), addu(S1, T0, ZERO), addu(S2, T0, ZERO)], {T0: 7})
    check(c.regs[S1] == 7 and c.regs[S2] == 2, "mfc0 has a load delay; PRId = 2")


def test_loads_stores():
    mem = Memory()
    mem.load(DATA, bytes([0x81, 0x82, 0x83, 0x84, 0x05, 0x06, 0x07, 0x08]))
    c = run([li(S0, DATA), lb(T0, 0, S0), lbu(T1, 0, S0), lh(T2, 2, S0), lhu(T3, 2, S0), lw(T4, 4, S0), NOP],
            mem=mem)
    r = c.regs
    check(r[T0] == 0xFFFFFF81 and r[T1] == 0x81, "lb sign-extends, lbu zero-extends")
    check(r[T2] == 0xFFFF8483 and r[T3] == 0x8483, "lh / lhu")
    check(r[T4] == 0x08070605, "lw little-endian")
    c = run([li(S0, DATA + 0x10), li(T0, 0xAABBCCDD), sw(T0, 0, S0), sh(T0, 4, S0), sb(T0, 7, S0)], mem=mem)
    check(mem.read_bytes(DATA + 0x10, 8) == bytes.fromhex("ddccbbaaddcc00dd"), "sw / sh / sb")
    c = run([li(S0, 0xA0020000), lw(T0, 4, S0), NOP], mem=mem)
    check(c.regs[T0] == 0x08070605, "kseg1 reaches the same RAM")
    c = run([li(S0, 0x00020000), lw(T0, 4, S0), NOP], mem=mem)
    check(c.regs[T0] == 0x08070605, "kuseg reaches the same RAM")
    # unaligned lwl / lwr / swl / swr, every offset
    mem.load(DATA + 0x20, bytes(range(0x10, 0x18)))
    for k in range(4):
        c = run([li(S0, DATA + 0x20 + k), li(T0, 0xEEEEEEEE), lwl(T0, 3, S0), lwr(T0, 0, S0), NOP], mem=mem)
        want = int.from_bytes(bytes(range(0x10 + k, 0x14 + k)), "little")
        check(c.regs[T0] == want, "lwl/lwr pair reads an unaligned word at +%d (pending load merged)" % k)
        c = run([li(S0, DATA + 0x20 + k), li(T0, 0xEEEEEEEE), lwl(T0, 3, S0), lwr(T0, 0, S0)], mem=mem,
                load_delay=False)
        check(c.regs[T0] == want, "lwl/lwr pair, load_delay=False, +%d" % k)
    for k in range(4):
        mem.load(DATA + 0x40, bytes(8))
        c = run([li(S0, DATA + 0x40 + k), li(T0, 0x44332211), swl(T0, 3, S0), swr(T0, 0, S0)], mem=mem)
        check(mem.read_bytes(DATA + 0x40 + k, 4) == bytes.fromhex("11223344") and
              mem.read_bytes(DATA + 0x40, 8).count(0) == 4, "swl/swr pair writes an unaligned word at +%d" % k)
    # scratchpad
    c = run([li(S0, 0x1F800000), li(T0, 0x12345678), sw(T0, 0x10, S0), lhu(T1, 0x12, S0), NOP])
    check(c.regs[T1] == 0x1234 and c.mem.u32(0x1F800010) == 0x12345678, "scratchpad load/store")


def test_exceptions():
    e = raises(lambda: run([li(T0, 0x7FFFFFFF), addiu(T1, ZERO, 1), add(S0, T0, T1)]), CpuException,
               "add overflow traps", ("code", EXC_OV))
    cpu = make([li(T0, 0x7FFFFFFF), addiu(T1, ZERO, 1), add(S0, T0, T1)])
    cpu.regs[S0] = 0x55
    try:
        cpu.run_call(BASE)
    except CpuException as ex:
        check(cpu.regs[S0] == 0x55 and ex.pc == BASE + 12 and cpu.pc == BASE + 12,
              "overflow leaves rd unchanged, pc at the faulting add")
    c = run([li(T0, 0x7FFFFFFF), addiu(T1, ZERO, 1), addu(S0, T0, T1)])
    check(c.regs[S0] == 0x80000000, "addu does not trap")
    raises(lambda: run([li(T0, 0x7FFFFFFF), addi(S0, T0, 1)]), CpuException, "addi overflow traps", ("code", EXC_OV))
    c = run([li(T0, 0x7FFFFFFF), addiu(S0, T0, 1)])
    check(c.regs[S0] == 0x80000000, "addiu does not trap")
    raises(lambda: run([li(T0, 0x80000000), addiu(T1, ZERO, 1), sub(S0, T0, T1)]), CpuException,
           "sub overflow traps", ("code", EXC_OV))
    c = run([li(T0, 0x80000000), addiu(T1, ZERO, 1), subu(S0, T0, T1)])
    check(c.regs[S0] == 0x7FFFFFFF, "subu does not trap")
    c = run([li(T0, -1), li(T1, -2), add(S0, T0, T1)])
    check(c.regs[S0] == 0xFFFFFFFD, "add without overflow")
    raises(lambda: run([li(S0, DATA + 2), lw(T0, 0, S0)]), CpuException, "unaligned lw: address error",
           ("code", EXC_ADEL))
    raises(lambda: run([li(S0, DATA + 1), sh(T0, 0, S0)]), CpuException, "unaligned sh: address error",
           ("code", EXC_ADES))
    raises(lambda: run([li(S0, 0x1F900000), lw(T0, 0, S0)]), CpuException, "unmapped read: bus error",
           ("code", EXC_DBE))
    raises(lambda: run([li(S0, 0xA0000000 | 0x1F800000), lw(T0, 0, S0)]), CpuException,
           "scratchpad through kseg1: bus error", ("code", EXC_DBE))
    raises(lambda: run([syscall()]), CpuException, "syscall", ("code", EXC_SYS))
    raises(lambda: run([brk(7)]), CpuException, "break", ("code", EXC_BP))
    raises(lambda: run([R(0x3F)]), CpuException, "reserved SPECIAL function", ("code", EXC_RI))
    raises(lambda: run([0x4A000000 | 0x0001]), GteUnsupported, "GTE command raises GteUnsupported")
    raises(lambda: run([I(0x32, 0, S0, 0)]), GteUnsupported, "LWC2 raises GteUnsupported")
    raises(lambda: run([li(T0, BASE + 2), jr(T0), NOP]), CpuException, "jump to a misaligned PC: address error",
           ("code", EXC_ADEL))
    raises(lambda: run([beq(ZERO, ZERO, -1), NOP], max_steps=500), StepLimit, "endless loop hits the step limit")
    cpu = make([beq(ZERO, ZERO, -1), NOP])
    res = cpu.run_call(BASE, max_steps=500, on_limit="return")
    check(res.reason == "limit" and res.steps == 500, "on_limit='return' (%r)" % (res,))

    # vector mode: syscall in a branch delay slot -> EPC at the branch, BD set; handler returns with rfe
    mem = Memory()
    handler = [mfc0(K0, 14), NOP, addiu(K0, K0, 8), addiu(S3, S3, 1), jr(K0), rfe()]
    mem.load(0x80000080, struct.pack("<%dI" % len(handler), *handler))
    cpu = make([beq(ZERO, ZERO, 2), syscall(), NOP, addiu(S0, ZERO, 5)], mem, exceptions="vector")
    cpu.cop0[12] = 0x0000000D                         # BEV clear, IEc/KUp bits set
    cpu.run_call(BASE)
    check(cpu.regs[S3] == 1 and cpu.regs[S0] == 5, "vector mode: handler ran, execution resumed")
    check(cpu.cop0[14] == BASE and cpu.cop0[13] & 0x80000000 and (cpu.cop0[13] >> 2) & 31 == EXC_SYS,
          "vector mode: EPC = branch, Cause.BD, ExcCode = syscall")
    check(cpu.cop0[12] & 0x0F == 0x0D, "rfe restores the SR mode bits")


def test_hooks():
    stub = 0x80030000
    mem = Memory()
    calls = []

    def rand(cpu):
        calls.append((cpu.arg(0), cpu.arg(1), cpu.arg(4)))
        cpu.return_from_call(1234)
    cpu = make([addu(S1, RA, ZERO), li(T0, 77), sw(T0, 16, SP), addiu(A0, ZERO, 5), jal(stub), addiu(A1, ZERO, 6),
                addu(S0, V0, ZERO), addu(RA, S1, ZERO)], mem)
    cpu.add_pc_hook(stub, rand)
    cpu.run_call(BASE)
    check(calls == [(5, 6, 77)] and cpu.regs[S0] == 1234, "PC hook stubs a function (args incl. stack, v0)")

    # a load in the jal delay slot is visible to the hook
    calls.clear()
    mem.w32(DATA, 99)
    cpu = make([addu(S1, RA, ZERO), li(S2, DATA), jal(stub), lw(A0, 0, S2), addu(RA, S1, ZERO)], mem)
    cpu.add_pc_hook(stub, rand)
    cpu.run_call(BASE)
    check(calls and calls[0][0] == 99, "a load in the jal delay slot reaches the hook's a0")

    # a hook that does not redirect lets the instruction run
    seen = []
    cpu = make([addiu(S0, ZERO, 1), addiu(S1, ZERO, 2)])
    cpu.add_pc_hook(BASE + 4, lambda c: seen.append(c.regs[S0]))
    cpu.run_call(BASE)
    check(seen == [1] and cpu.regs[S1] == 2, "pass-through PC hook")
    cpu = make([addiu(S0, ZERO, 1), addiu(S1, ZERO, 2)])
    cpu.add_pc_hook(BASE + 4, lambda c: c.stop())
    res = cpu.run_call(BASE)
    check(res.reason == "hook" and cpu.regs[S1] == 0, "hook stop()")

    # I/O hooks: SPU registers
    mem = Memory()
    spu = mem.record_writes(0x1F801C00, 0x1F801E00)
    mem.add_read_hook(0x1F801DAE, 0x1F801DB0, lambda p, n: 0x0400)
    cpu = make([li(S0, 0x1F801C00), addiu(T0, ZERO, 0x3FFF), sh(T0, 0, S0), sh(T0, 2, S0), li(S1, 0xBF801D88),
                addiu(T1, ZERO, 1), sw(T1, 0, S1), lhu(V0, 0x1DAE - 0x1C00, S0), NOP], mem)
    cpu.run_call(BASE)
    check(spu == [(0x1F801C00, 2, 0x3FFF), (0x1F801C02, 2, 0x3FFF), (0x1F801D88, 4, 1)],
          "SPU write hook records (phys, size, value), kseg1 included")
    check(cpu.regs[V0] == 0x0400, "I/O read hook supplies a value")
    check(mem.u16(0x1F801C02) == 0x3FFF, "I/O writes land in the port storage")

    # RAM hooks turn off the fast path (and are seen through kseg0)
    mem = Memory()
    cpu = make([li(S0, DATA), addiu(T0, ZERO, 3), sw(T0, 0, S0), lw(T1, 0, S0), NOP, sw(T0, 8, S0)], mem)
    cpu.run_call(BASE)
    check(cpu._fast, "fast path on without RAM hooks")
    log = []
    mem.add_write_hook(0x00020000, 0x00020004, lambda p, n, v: log.append((p, v)))
    mem.add_read_hook(0x00020000, 0x00020004, lambda p, n: 0x55)
    cpu.run_call(BASE)
    check(not cpu._fast and log == [(0x00020000, 3)] and cpu.regs[T1] == 0x55,
          "RAM hooks: slow path, only the hooked word reported")
    mem.add_write_hook(0x00020008, 0x0002000C, lambda p, n, v: True)
    mem.w32(DATA + 8, 0)
    cpu.run_call(BASE)
    check(mem.u32(DATA + 8) == 0, "a write hook returning True drops the store")

    # Dana-style code ranges: leaving the overlay goes to the external handler
    ext = []

    def external(c):
        ext.append(c.pc)
        c.return_from_call(c.arg(0) + 1)
    mem = Memory()
    lib = 0x80040000
    mem.load(lib, struct.pack("<3I", addiu(V0, A0, 100), jr(RA), NOP))
    cpu = make([addu(S1, RA, ZERO), addiu(A0, ZERO, 1), jal(0x80050000), NOP, addu(S0, V0, ZERO),
                addu(A0, ZERO, ZERO), jal(lib), NOP, addu(S2, V0, ZERO), addu(RA, S1, ZERO)], mem)
    cpu.set_code_ranges([(BASE, BASE + 0x1000), (lib, lib + 0x10)], external)
    cpu.run_call(BASE)
    check(ext == [0x80050000] and cpu.regs[S0] == 2 and cpu.regs[S2] == 100,
          "code ranges: outside PCs go to the external handler, listed ranges run")


def test_smc_and_determinism():
    mem = Memory()
    cpu = make([addiu(S0, ZERO, 1)], mem)
    cpu.run_call(BASE)
    mem.w32(BASE, addiu(S0, ZERO, 2))
    cpu.run_call(BASE)
    check(cpu.regs[S0] == 2, "host write over decoded code invalidates it")
    # the guest overwrites its own next-call code
    code = [li(T0, addiu(S0, ZERO, 3)), li(S1, BASE + 0x40), sw(T0, 0, S1), jal(BASE + 0x40), NOP,
            jr(S3), NOP]
    mem = Memory()
    mem.load(BASE + 0x40, struct.pack("<3I", addiu(S0, ZERO, 1), jr(RA), NOP))
    cpu = make([addu(S3, RA, ZERO)] + code, mem)
    cpu.run_call(BASE + 0x40)                         # decode the old body first
    cpu.run_call(BASE)
    check(cpu.regs[S0] == 3, "a guest store over decoded code invalidates it")

    def once():
        c = run([li(T0, 0x12345), li(T1, 0x6789), mult(T0, T1), mflo(S0), mfhi(S1), xor(S2, S0, T0)])
        return tuple(c.regs), tuple(c.hilo), c.steps
    check(once() == once(), "two runs give identical state")


def test_review_fixes():
    """Fixes from the 2026-11-23 review (one block per finding)."""
    # 6. the decode cache is bounded
    cpu = make([addiu(S0, S0, 1)] * 20)
    cpu.CACHE_LIMIT = 8
    cpu.run_call(BASE)
    check(cpu.regs[S0] == 20 and len(cpu._cache) <= 8, "decode cache bounded by CACHE_LIMIT (%d entries)"
          % len(cpu._cache))

    # 7. several CPUs on one Memory
    mem = Memory()
    a = make([addiu(S0, ZERO, 1)], mem)
    b = R3000(mem)
    b.regs[SP] = 0x801FF000
    words = li(T0, addiu(S0, ZERO, 2)) + li(S1, BASE) + [sw(T0, 0, S1), jr(RA), NOP]
    mem.load(BASE + 0x100, struct.pack("<%dI" % len(words), *words))
    a.run_call(BASE)
    b.run_call(BASE + 0x100)                          # B's fast-path store over A's decoded word
    a.run_call(BASE)
    check(b._fast and a.regs[S0] == 2, "a RAM fast-path store by one CPU invalidates another CPU's decoded word")
    b.flush_cache()
    mem.w32(BASE, addiu(S0, ZERO, 3))
    a.run_call(BASE)
    check(a.regs[S0] == 3, "flush_cache on one CPU keeps the shared code-word map (the other CPU still invalidates)")
    b.close()
    check(b._invalidate_word not in mem._invalidators and b._mem_mode_changed not in mem._listeners,
          "close() detaches the CPU from its Memory")
    raises(lambda: b.run_call(BASE), r3000.CpuError, "a closed CPU refuses to run")
    with R3000(mem) as c:
        check(c._invalidate_word in mem._invalidators, "a with block attaches")
    check(c._invalidate_word not in mem._invalidators, "... and detaches on exit")

    # 8. Memory.load over BIOS invalidates decoded BIOS words
    mem = Memory()
    mem.load(0xBFC00000, struct.pack("<3I", addiu(S0, ZERO, 1), jr(RA), NOP))
    cpu = R3000(mem)
    cpu.run_call(0xBFC00000)
    mem.load(0xBFC00000, struct.pack("<I", addiu(S0, ZERO, 2)))
    cpu.run_call(0xBFC00000)
    check(cpu.regs[S0] == 2, "Memory.load over decoded BIOS code invalidates it")

    # 9. stack arguments at an invalid address raise CpuError
    cpu = make([NOP])
    cpu.regs[SP] = 0xC0000000
    raises(lambda: cpu.arg(4), r3000.CpuError, "arg(4) with an unmapped stack: CpuError")
    raises(lambda: cpu.run_call(BASE, (1, 2, 3, 4, 5), sp=0xC0000000), r3000.CpuError,
           "run_call with a 5th argument and an unmapped stack: CpuError")
    raises(lambda: cpu.run_call(BASE, (1, 2, 3, 4, 5), sp=0x801FFFF0), r3000.CpuError,
           "run_call stack arguments running past the end of RAM: CpuError")

    # 10. a hook that calls run_call leaks nothing into the outer run
    stub, lib, lib2 = 0x80030000, 0x80040000, 0x80044000
    mem = Memory()
    mem.load(stub, struct.pack("<3I", addiu(V0, ZERO, 7), jr(RA), NOP))
    mem.load(lib, struct.pack("<3I", NOP, jr(RA), NOP))
    mem.load(lib2, struct.pack("<3I", NOP, jr(RA), NOP))
    inner = []

    def outer_hook(c):
        inner.append(c.run_call(lib, (9,)))           # lib's hook redirects (return_from_call)
        inner.append(c.run_call(lib2))                # lib2's hook stops its run
    cpu = make([addu(S1, RA, ZERO), addiu(A0, ZERO, 3), jal(stub), NOP, addu(S0, V0, ZERO), addu(S2, A0, ZERO),
                addu(RA, S1, ZERO)], mem)
    cpu.add_pc_hook(stub, outer_hook)
    cpu.add_pc_hook(lib, lambda c: c.return_from_call(c.arg(0) + 46))
    cpu.add_pc_hook(lib2, lambda c: c.stop())
    res = cpu.run_call(BASE)
    check(res.reason == "trap" and cpu.regs[S0] == 7 and cpu.regs[S2] == 3,
          "nested run_call: the outer run goes on (no leaked redirect or stop; a0/ra restored)")
    check([x.reason for x in inner] == ["trap", "hook"] and inner[0].v0 == 55, "nested results: %r" % (inner,))

    # 11. the step count stays exact on every exit path
    cpu = make([addiu(S0, ZERO, 1), addiu(S0, ZERO, 2), addiu(S0, ZERO, 3), 0x4A000001])
    raises(lambda: cpu.run_call(BASE), GteUnsupported, "GTE after 3 instructions")
    check(cpu.steps == 3 and cpu.pc == BASE + 12, "steps after GteUnsupported (%d)" % cpu.steps)
    cpu = make([addiu(S0, ZERO, 1), addiu(S0, ZERO, 2), addiu(S0, ZERO, 3)])
    cpu.set_code_ranges([(BASE, BASE + 8)], None)
    raises(lambda: cpu.run_call(BASE), r3000.CpuError, "a PC outside the code ranges with no handler")
    check(cpu.steps == 2, "steps after a missing hook (%d)" % cpu.steps)

    def bad(c):
        raise KeyError("hook bug")
    cpu = make([addiu(S0, ZERO, 1), addiu(S0, ZERO, 2), addiu(S0, ZERO, 3)])
    cpu.add_pc_hook(BASE + 8, bad)
    raises(lambda: cpu.run_call(BASE), KeyError, "a hook's own exception reaches the caller")
    check(cpu.steps == 2, "steps after a hook raised (%d)" % cpu.steps)
    handler = [mfc0(K0, 14), NOP, addiu(K0, K0, 8), addiu(S3, S3, 1), jr(K0), rfe()]
    mem = Memory()
    mem.load(0x80000080, struct.pack("<%dI" % len(handler), *handler))
    cpu = make([beq(ZERO, ZERO, 2), syscall(), NOP, addiu(S0, ZERO, 5)], mem, exceptions="vector")
    cpu.cop0[12] = 0
    res = cpu.run_call(BASE, max_steps=2, on_limit="return")
    check(res.steps == 2 and cpu.steps == 2 and cpu.pc == 0x80000080,
          "vector mode: a fault that enters the vector counts as a step (%r)" % (res,))

    # 12. Cause.BD comes from the control flow
    def vector_stop(code, start=BASE):
        mem = Memory()
        cpu = make(code, mem, exceptions="vector")
        cpu.cop0[12] = 0
        cpu.add_stop(0x80000080)
        cpu.run_call(start)
        return cpu.cop0[13] >> 31, cpu.cop0[14]
    bd, epc = vector_stop([bne(ZERO, ZERO, 2), syscall(), NOP])
    check(bd == 1 and epc == BASE, "fault in a NOT-taken branch's delay slot: BD set, EPC = branch")
    bd, epc = vector_stop([j(BASE + 12), NOP, bne(ZERO, ZERO, 1), syscall(), NOP])
    check(bd == 0 and epc == BASE + 12, "jump straight to a word after a branch: BD clear, EPC = the word itself")
    bd, epc = vector_stop([beq(ZERO, ZERO, 2), syscall(), NOP])
    check(bd == 1 and epc == BASE, "taken branch: BD set")

    # 13. SWL/SWR read the old word without read hooks
    mem = Memory()
    reads = []
    mem.add_read_hook(0x1F801C00, 0x1F801C04, lambda p, n: reads.append(p) or 0xDEADBEEF)
    mem.w32(0x1F801C00, 0x11223344)
    cpu = make([li(S0, 0x1F801C00), li(T0, 0xAABBCCDD), swl(T0, 1, S0), swr(T0, 2, S0)], mem)
    cpu.run_call(BASE)
    check(reads == [] and mem.u32(0x1F801C00) == 0xCCDDAABB,
          "SWL/SWR fire no read hook and merge with the stored word (%08X)" % mem.u32(0x1F801C00))

    # 14. a pass-through hook leaves a pending load pending
    mem = Memory()
    mem.w32(DATA, 0x1111)
    code = [li(S0, DATA), lw(T0, 0, S0), addu(S1, T0, ZERO), addu(S2, T0, ZERO)]
    plain = run(code, {T0: 5}, mem=mem)
    seen = []
    cpu = make(code, mem)
    cpu.regs[T0] = 5
    cpu.add_pc_hook(BASE + 12, lambda c: seen.append(c.regs[T0]))
    cpu.run_call(BASE)
    check(seen == [0x1111] and (cpu.regs[S1], cpu.regs[S2]) == (plain.regs[S1], plain.regs[S2]) == (5, 0x1111),
          "logging hook in a load delay slot: sees the loaded value, the trace is unchanged")
    cpu = make(code, mem)
    cpu.regs[T0] = 5
    cpu.add_pc_hook(BASE + 12, lambda c: c.regs.__setitem__(T0, 77))
    cpu.run_call(BASE)
    check((cpu.regs[S1], cpu.regs[S2]) == (77, 77), "a hook's write to the pending register wins over the load")

    # 15. max_steps is capped
    cpu = make([NOP])
    raises(lambda: cpu.run_call(BASE, max_steps=r3000.MAX_STEPS + 1), ValueError, "max_steps above MAX_STEPS")
    raises(lambda: cpu.run(1.5), ValueError, "max_steps must be a whole number")
    raises(lambda: cpu.run(-1), ValueError, "negative max_steps")

    # 16. changing load_delay / div_by_zero flushes the cached closures
    mem = Memory()
    mem.w32(DATA, 0x1111)
    cpu = make([li(S0, DATA), lw(T0, 0, S0), addu(S1, T0, ZERO), NOP], mem)
    cpu.regs[T0] = 5
    cpu.run_call(BASE)
    first = cpu.regs[S1]
    cpu.load_delay = False
    cpu.regs[T0] = 5
    cpu.run_call(BASE)
    check(first == 5 and cpu.regs[S1] == 0x1111, "load_delay changed after a run takes effect")
    cpu = make([div(T0, ZERO), mflo(S0), mfhi(S1)])
    cpu.regs[T0] = 5
    cpu.run_call(BASE)
    r1 = (cpu.regs[S0], cpu.regs[S1])
    cpu.div_by_zero = "qemu"
    cpu.run_call(BASE)
    check(r1 == (0xFFFFFFFF, 5) and (cpu.regs[S0], cpu.regs[S1]) == (5, 0), "div_by_zero changed after a run")

    def set_bad():
        cpu.div_by_zero = "x86"
    raises(set_bad, ValueError, "div_by_zero refuses unknown modes")


def test_review_fixes_round2():
    """Fixes from the second 2026-11-23 review round (one block per finding)."""
    # R2-1. a load left pending by run(on_limit="return") is completed before run_call writes args / ra
    mem = Memory()
    mem.w32(DATA, 0x1111)
    fn = BASE + 0x100
    mem.load(fn, struct.pack("<3I", addu(V0, A0, ZERO), jr(RA), NOP))
    cpu = make([li(S0, DATA), lw(A0, 0, S0), NOP, NOP], mem)
    res = cpu.run_call(BASE, max_steps=3, on_limit="return")
    check(res.reason == "limit" and cpu._pr == A0, "a run stopped with a load to a0 still pending")
    res = cpu.run_call(fn, (5,))
    check(res.reason == "trap" and res.v0 == 5, "run_call after it: the new a0 wins over the old pending load (%r)"
          % (res,))
    cpu = make([li(S0, DATA), lw(RA, 0, S0), NOP, NOP], mem)
    cpu.run_call(BASE, max_steps=3, on_limit="return")
    try:
        res = cpu.run_call(fn, (6,), max_steps=1000)
        check(res.reason == "trap" and res.v0 == 6, "run_call after a pending load to ra returns to its trap")
    except Exception as e:  # noqa: BLE001
        check(False, "run_call after a pending load to ra: %s: %s" % (type(e).__name__, e))

    # R2-2. run() takes the pending load into its own state: a memory hook calling run_call sees no stale load
    mem = Memory()
    mem.w32(DATA, 0x2222)
    mem.load(fn, struct.pack("<3I", addu(V0, S2, ZERO), jr(RA), NOP))
    seen = []
    cpu = make([li(S0, DATA), lw(S2, 0, S0), NOP, NOP], mem)
    mem.add_read_hook(0x1F801C00, 0x1F801C04, lambda p, n: seen.append(cpu.run_call(fn).v0) or 0)
    cpu.run_call(BASE, max_steps=3, on_limit="return")                     # S2 load pending
    body = BASE + 0x200
    mem.load(body, struct.pack("<4I", NOP, addiu(S2, ZERO, 7), lw(T0, 0, S3), NOP))
    cpu.regs[S3] = 0x1F801C00
    cpu.pc, cpu.npc = body, body + 4
    cpu.add_stop(body + 16)
    cpu.run(100)
    check(seen == [7] and cpu.regs[S2] == 7,
          "a read hook calling run_call during a run sees s2 = 7, not the old pending load (%s)" % seen)

    # R2-3. delay slot state: kept across runs, cleared after the slot, self-target branch
    def vec(code, regs=None):
        mem = Memory()
        cpu = make(code, mem, exceptions="vector")
        cpu.cop0[12] = 0
        for k, v in (regs or {}).items():
            cpu.regs[k] = v
        return cpu
    cpu = vec([beq(ZERO, ZERO, 2), syscall(), NOP, NOP])
    cpu.run_call(BASE, max_steps=1, on_limit="return")
    check(cpu.pc == BASE + 4 and cpu.in_delay_slot, "a run that stops after a branch: in_delay_slot is set")
    cpu.add_stop(0x80000080)
    cpu.run(10)
    check(cpu.cop0[14] == BASE and cpu.cop0[13] >> 31 == 1,
          "resumed run faulting in the slot: EPC = branch, BD set (EPC %08X)" % cpu.cop0[14])
    check(not cpu.in_delay_slot, "in_delay_slot clear at the vector")
    cpu = make([beq(ZERO, ZERO, 2), syscall(), NOP, NOP])
    cpu.run_call(BASE, max_steps=1, on_limit="return")
    try:
        cpu.run(10)
        check(False, "raise mode: syscall in a resumed delay slot did not raise")
    except CpuException as ex:
        check(ex.pc == BASE + 4 and cpu.in_delay_slot, "raise mode: the faulting slot keeps in_delay_slot")
    cpu = vec([beq(ZERO, ZERO, 0), addi(T0, T0, 0x4000), NOP], {T0: 0x7FFFA000})
    cpu.add_stop(0x80000080)
    cpu.run_call(BASE)
    check(cpu.cop0[14] == BASE + 4 and cpu.cop0[13] >> 31 == 0 and (cpu.cop0[13] >> 2) & 31 == EXC_OV,
          "branch to its own delay slot, fault on the second run of that word: BD clear, EPC = the word (%08X)"
          % cpu.cop0[14])
    cpu = vec([beq(ZERO, ZERO, 0), syscall(), NOP])
    cpu.add_stop(0x80000080)
    cpu.run_call(BASE)
    check(cpu.cop0[14] == BASE and cpu.cop0[13] >> 31 == 1, "... a fault on its first run (the slot): BD set")
    cpu = make([beq(ZERO, ZERO, 1), NOP, addiu(S0, ZERO, 1)])
    cpu.run_call(BASE, max_steps=2, on_limit="return")
    check(not cpu.in_delay_slot, "in_delay_slot is cleared once the slot instruction completed")

    # R2-4. decode cache: 65536 entries, the older half is dropped (not the whole cache); same for _orig
    check(R3000.CACHE_LIMIT == 65536, "CACHE_LIMIT is 65536")
    cpu = make([addiu(S0, S0, 1)] * 40)
    cpu.CACHE_LIMIT = 8
    cpu.run_call(BASE)
    keys = list(cpu._cache)
    check(cpu.regs[S0] == 40 and 4 <= len(keys) <= 8 and BASE + 4 * 40 in keys,
          "cache overflow keeps the newest entries (%d kept)" % len(keys))
    cpu = make([addiu(S0, S0, 1)] * 40)
    cpu.CACHE_LIMIT = 6
    hits = []
    for k in range(40):
        cpu.add_pc_hook(BASE + 4 * k, lambda c: hits.append(1))   # pass-through: runs the _orig entry
    cpu.run_call(BASE)
    check(cpu.regs[S0] == 40 and len(hits) == 40 and 3 <= len(cpu._orig) <= 6 and BASE + 4 * 39 in cpu._orig,
          "_orig overflow keeps the newest entries too (%d kept)" % len(cpu._orig))

    # R2-5. run_call validates its inputs before touching any state
    cpu = make([addu(V0, A0, ZERO)])
    cpu.regs[A0], cpu.regs[RA] = 11, 22
    before = (cpu.regs[:], cpu.pc, cpu.npc, set(cpu._stops))
    for kw, what in ((dict(func=1.5), "float func"), (dict(func=BASE, args=("a",)), "a string argument"),
                     (dict(func=BASE, args=5), "args not a sequence"), (dict(func=BASE, args="ab"), "args a str"),
                     (dict(func=BASE, sp="x"), "a string sp"), (dict(func=BASE, ra_trap=None), "ra_trap None"),
                     (dict(func=BASE, args=(1, 2, 3, 4, 2.0)), "a float 5th argument"),
                     (dict(func=BASE, on_limit="x"), "a bad on_limit")):
        raises(lambda: cpu.run_call(**kw), ValueError, "run_call refuses %s" % what)
    check((cpu.regs[:], cpu.pc, cpu.npc, set(cpu._stops)) == before, "... and nothing changed")
    res = cpu.run_call(BASE, (-1,))
    check(res.v0 == 0xFFFFFFFF, "negative arguments wrap to 32 bits")
    mem = Memory()
    mem.load(fn, struct.pack("<3I", syscall(), jr(RA), NOP))
    errs = []

    def failing(c):
        try:
            c.run_call(fn, (1, 2, 3, 4))
        except CpuException as e:
            errs.append(e.code)
    cpu = make([addu(S1, RA, ZERO), addiu(A0, ZERO, 3), jal(0x80030000), NOP, addu(S0, A0, ZERO),
                addu(RA, S1, ZERO)], mem)
    mem.load(0x80030000, struct.pack("<2I", jr(RA), NOP))
    cpu.add_pc_hook(0x80030000, failing)
    res = cpu.run_call(BASE)
    check(errs == [EXC_SYS] and res.reason == "trap" and cpu.regs[S0] == 3,
          "a nested run_call that raises restores a0-a3, ra and pc for the outer run")

    # R2-6. cache-control register: byte / halfword access
    cpu = make([li(S0, 0xFFFE0130), li(T0, 0x12345678), sw(T0, 0, S0), lbu(S1, 1, S0), lhu(S2, 2, S0),
                addiu(T1, ZERO, 0xAB), sb(T1, 2, S0), lw(S3, 0, S0), NOP, ori(T2, ZERO, 0xCDEF), sh(T2, 0, S0),
                lw(T3, 0, S0), lbu(T4, 3, S0), NOP])
    cpu.run_call(BASE)
    r = cpu.regs
    check((r[S1], r[S2]) == (0x56, 0x1234), "cache control: byte / halfword reads (%X, %X)" % (r[S1], r[S2]))
    check((r[S3], r[T3], r[T4]) == (0x12AB5678, 0x12ABCDEF, 0x12),
          "cache control: byte / halfword writes merge (%08X, %08X)" % (r[S3], r[T3]))

    # R2-10 (r3000 part). Memory.load refuses an int (bytes(n) would allocate) and a str
    raises(lambda: Memory().load(DATA, 5), ValueError, "Memory.load refuses an int")
    raises(lambda: Memory().load(DATA, "ab"), ValueError, "Memory.load refuses a str")
    m = Memory()
    m.load(DATA, [1, 2, 3])
    check(m.read_bytes(DATA, 3) == b"\x01\x02\x03", "Memory.load still takes a list of byte values")


def bench(n_iter=200000):
    """A load/ALU/store/branch loop; returns instructions per second."""
    mem = Memory()
    loop = [li(S0, DATA), li(T0, n_iter), addu(T3, ZERO, ZERO),
            lw(T1, 0, S0),                 # loop:
            addiu(T0, T0, -1),
            addu(T2, T1, T0),
            sll(T4, T2, 2),
            xor(T3, T3, T4),
            sw(T3, 4, S0),
            bne(T0, ZERO, -7),
            andi(T5, T3, 0xFF)]
    cpu = make(loop, mem)
    t = time.perf_counter()
    res = cpu.run_call(BASE, max_steps=r3000.MAX_STEPS)
    dt = time.perf_counter() - t
    return res.steps / dt, res.steps, dt


# ------------------------------------------------------------------------------------- SotN smoke test
DISC = os.path.join(REPO, "Castlevania - Symphony of the Night (USA).chd")
V = 0x8017A000                                        # SotN weapon overlay address (Dana: shield_rod.V)


def sotn_smoke():
    if not os.path.isfile(DISC):
        print("skip SotN smoke test: %s not found" % os.path.basename(DISC))
        return
    from hodlib import dumps
    disc = dumps.Ps1Disc(DISC)
    try:
        exe = disc.read_file("SLUS_000.67")
        dra = disc.read_file("DRA.BIN")
        weapon0 = disc.read_file("BIN/WEAPON0.BIN")
    finally:
        disc.close()

    def fresh():
        mem = Memory()
        info = r3000.load_psx_exe(mem, exe)
        mem.load(0x800A0000, dra)                     # as Dana's Trace.__init__
        return mem, info
    mem, info = fresh()
    check(info["addr"] == 0x80010000, "SLUS_000.67 text at 0x80010000 (size %X)" % info["size"])

    # 1. the SDK's _spu_note2pitch (Dana's build_shield_audio.OriginalPitch: a0=center, a1=fine, a2=note, a3=0)
    cpu = R3000(mem)
    cpu.regs[29] = 0x801FF000
    out = {}
    for note in (48, 60, 61, 72):
        res = cpu.run_call(0x8002B13C, (60, 0, note, 0), max_steps=10000)
        out[note] = res.v0
    check(res.reason == "trap", "_spu_note2pitch returns (%d steps)" % res.steps)
    check(out[60] == 0x1000 and out[72] == 0x2000 and out[48] == 0x800 and 0x1000 < out[61] < 0x1100,
          "_spu_note2pitch: center note = 0x1000, octaves double (%s)" % {k: hex(v) for k, v in out.items()})
    uni = R3000(mem, compat="unicorn")
    uni.regs[29] = 0x801FF000
    check(all(uni.run_call(0x8002B13C, (60, 0, n, 0), max_steps=10000).v0 == out[n] for n in out),
          "_spu_note2pitch: same results with compat='unicorn'")

    # 2. a few ticks of weapon slot 8's spell routine with Dana's stubs (trace_sotn_shields.Trace)
    mem, info = fresh()
    slot = 8
    code = weapon0[slot * 0x7000 + 0x4000:(slot + 1) * 0x7000]
    mem.load(V, code)
    entity, player = 0x801E0000, 0x800733D8
    mem.w32(entity, 160 << 16)
    mem.w32(entity + 4, 160 << 16)
    mem.w32(player, 160 << 16)
    mem.w32(player + 4, 160 << 16)
    mem.w16(player + 0x24, 0x100)
    mem.w16(entity + 0x26, 1)
    mem.w32(0x8006C3B8, entity)
    mem.w32(0x8003C788, 0x801D1000)
    for a in range(0x8003C7B0, 0x8003C8A0, 4):
        mem.w32(a, 0x801D0000 + (a & 0xFFF))
    state = {"prim_used": 0, "frame": 0, "rand": 1}
    events = []

    def external(c):
        pc = c.pc
        a0, a1 = c.regs[4], c.regs[5]
        v = 0
        if pc == 0x801D07B8:                          # primitive allocator
            v = state["prim_used"]
            state["prim_used"] += a1
            for i in range(a1):
                at = 0x80086FEC + (v + i) * 52
                mem.load(at, bytes(52))
                mem.w32(at, at + 52 if i + 1 < a1 else 0)
                mem.w8(at + 7, a0)
            mem.w8(at + 7, a0 & 0xEF)
        elif pc == 0x801D07D0:
            mem.load(a1, bytes(32))
        elif pc == 0x800160E4:                        # rand
            state["rand"] = (state["rand"] * 1103515245 + 12345) & 0xFFFFFFFF
            v = (state["rand"] >> 16) & 0x7FFF
        elif pc == 0x801D07F4:
            events.append(("factory", state["frame"], a1))
            v = 0x801E1000
        elif pc == 0x801D07DC:
            events.append(("sound", state["frame"], a0))
        elif pc in (0x801D07B4, 0x80012B24) or 0x801D07B0 <= pc < 0x801D08A0:
            events.append(("api", state["frame"], pc))
        else:
            raise AssertionError("unhandled external %08X ra=%08X" % (pc, c.regs[31]))
        c.return_from_call(v)
    cpu = R3000(mem, compat="unicorn")                # Dana ran these in Unicorn
    cpu.set_code_ranges([(V, V + len(code)), (0x80016C9C, 0x80017000)], external)
    entry = mem.u32(V + 0x20)
    steps = []
    t = time.perf_counter()
    for tick in range(20):
        mem.w32(0x8003C998, tick)
        state["frame"] = tick
        res = cpu.run_call(entry, (entity,), sp=0x801FF000, max_steps=100000)
        steps.append(res.steps)
    dt = time.perf_counter() - t
    check(all(s > 0 for s in steps), "weapon slot 8 spell routine: 20 ticks returned (steps per tick %s)" % steps)
    print("     %d instructions in %.3f s (%.0f instr/s, including hooks); events %s; primitives %d" % (
        sum(steps), dt, sum(steps) / dt if dt else 0, events[:6], state["prim_used"]))


def main():
    test_alu()
    test_shifts()
    test_muldiv()
    test_branches()
    test_load_delay()
    test_loads_stores()
    test_exceptions()
    test_hooks()
    test_smc_and_determinism()
    test_review_fixes()
    test_review_fixes_round2()
    ips, steps, dt = bench(200000 if "--bench" in sys.argv else 50000)
    print("speed: %d instructions in %.2f s = %.2f M instructions/s" % (steps, dt, ips / 1e6))
    sotn_smoke()
    print()
    if FAILS:
        print("%d FAILED:" % len(FAILS))
        for f in FAILS:
            print("  " + f)
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
