"""Selftest of the pure-Python ARM7TDMI interpreter (hodlib/arm7.py).

  .venv/Scripts/python.exe -I tools/hodlib/test_arm7.py [--bench]

Hand-assembled snippets for every ARM instruction class and every Thumb format, flag known-answer vectors, a
differential test of every data-processing opcode and shifter form against a reference model written here from the
ARM ARM pseudocode, LDM/STM and unaligned-access edge cases, interworking, modes, hooks, DMA and the Python BIOS
(LZ77 / RL / Huffman / Diff / BitUnPack against encoders and decoders written here).

Sources of the expected values: ARM Architecture Reference Manual (ARM DDI 0100E/I), sections A2 (modes, banked
registers, exceptions), A3/A4 (instruction semantics; CarryFrom / BorrowFrom / OverflowFrom), A5.1 (addressing mode 1:
the shifter operand and its carry-out, including LSR/ASR #32, RRX and register shifts of 0, 32 and more), A5.2-A5.4
(load/store addressing, LDM/STM address ranges); the ARM7TDMI data sheet (ARM DDI 0029, unaligned LDR rotation);
GBATEK (GBA memory map, mirrors, DMA registers, BIOS function arguments and the LZ77 / Huffman / RL / Diff /
BitUnPack formats, the ARMv4 LDM/STM edge cases: empty list, base in list).

If the player's own "Castlevania - Circle of the Moon (USA).zip" is in the repository root, a smoke test reads the ROM
from it in memory (nothing is extracted or written) and runs the game's own code: the cartridge start-up code into
AgbMain, then a stretch of AgbMain, and the game's Thumb BIOS wrappers. Without the zip that part is skipped.
"""
import heapq
import math
import os
import random
import re
import struct
import sys
import time
import zipfile

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib import arm7  # noqa: E402
from hodlib.arm7 import (ARM7, CpuError, CpuException, Memory, StepLimit,  # noqa: E402
                         EXC_DABT, EXC_PABT, EXC_SWI, EXC_UND, MODE_FIQ, MODE_IRQ, MODE_SVC, MODE_SYS, MODE_UND,
                         MODE_USR)

FAILS = []
M = 0xFFFFFFFF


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


# ------------------------------------------------------------------------------------------- tiny assemblers
AL = 14
AND, EOR, SUB, RSB, ADD, ADC, SBC, RSC, TST, TEQ, CMP, CMN, ORR, MOV, BIC, MVN = range(16)
LSL, LSR, ASR, ROR = range(4)
SP, LR, PC = 13, 14, 15


def I(v):
    """ARM rotated immediate (with the I bit)."""
    for rot in range(16):
        x = ((v << (2 * rot)) | (v >> (32 - 2 * rot))) & M if rot else v
        if x < 256:
            return (1 << 25) | (rot << 8) | x
    raise ValueError("not an ARM immediate: %08X" % v)


def Rg(rm, typ=LSL, amt=0):
    return (amt << 7) | (typ << 5) | rm


def Rs(rm, typ, rs):
    return (rs << 8) | (typ << 5) | 0x10 | rm


def dp(op, rd, rn, op2, s=0, cond=AL):
    return (cond << 28) | (op << 21) | (s << 20) | (rn << 16) | (rd << 12) | op2


def ldst(L, rd, rn, off=0, B=0, P=1, U=1, W=0, reg=False, cond=AL):
    return ((cond << 28) | (1 << 26) | (int(reg) << 25) | (P << 24) | (U << 23) | (B << 22) | (W << 21) | (L << 20) |
            (rn << 16) | (rd << 12) | off)


def hw(L, sh, rd, rn, off=0, P=1, U=1, W=0, imm=True):
    lo = ((off & 0xF0) << 4) | (off & 15) if imm else off
    return ((AL << 28) | (P << 24) | (U << 23) | (int(imm) << 22) | (W << 21) | (L << 20) | (rn << 16) | (rd << 12) |
            0x90 | (sh << 5) | lo)


def blk(L, rn, rlist, P=0, U=1, W=0, S=0):
    return (AL << 28) | (4 << 25) | (P << 24) | (U << 23) | (S << 22) | (W << 21) | (L << 20) | (rn << 16) | rlist


def b_(off_words, link=0, cond=AL):
    return (cond << 28) | (5 << 25) | (link << 24) | (off_words & 0xFFFFFF)


def bx(rm):
    return 0xE12FFF10 | rm


def mul(rd, rm, rs, rn=0, acc=0, s=0):
    return (AL << 28) | (acc << 21) | (s << 20) | (rd << 16) | (rn << 12) | (rs << 8) | 0x90 | rm


def mull(hi, lo, rm, rs, signed=0, acc=0, s=0):
    return ((AL << 28) | (1 << 23) | (signed << 22) | (acc << 21) | (s << 20) | (hi << 16) | (lo << 12) | (rs << 8) |
            0x90 | rm)


def swp(rd, rm, rn, b=0):
    return (AL << 28) | (1 << 24) | (b << 22) | (rn << 16) | (rd << 12) | 0x90 | rm


def mrs(rd, spsr=0):
    return 0xE10F0000 | (spsr << 22) | (rd << 12)


def msr_i(fields, v, spsr=0):
    return 0xE120F000 | (spsr << 22) | (fields << 16) | I(v)


def msr_r(fields, rm, spsr=0):
    return 0xE120F000 | (spsr << 22) | (fields << 16) | rm


def swi(n):
    return 0xEF000000 | (n << 16)


NOP = dp(MOV, 0, 0, Rg(0))


# Thumb
def t_sh(op, rd, rs, k):
    return (op << 11) | (k << 6) | (rs << 3) | rd


def t_as(rd, rs, x, sub=0, imm=0):
    return 0x1800 | (imm << 10) | (sub << 9) | (x << 6) | (rs << 3) | rd


def t_i(op, rd, v):
    return 0x2000 | (op << 11) | (rd << 8) | v


def t_alu(op, rd, rs):
    return 0x4000 | (op << 6) | (rs << 3) | rd


def t_hi(op, rd, rs):
    return 0x4400 | (op << 8) | ((rd & 8) << 4) | ((rs & 15) << 3) | (rd & 7)


def t_bx(rs):
    return 0x4700 | (rs << 3)


def t_ldrpc(rd, words):
    return 0x4800 | (rd << 8) | words


def t_ro(op, ro, rb, rd):
    return 0x5000 | (op << 10) | (ro << 6) | (rb << 3) | rd


def t_sro(op, ro, rb, rd):
    return 0x5200 | (op << 10) | (ro << 6) | (rb << 3) | rd


def t_io(B, L, off, rb, rd):
    return 0x6000 | (B << 12) | (L << 11) | (off << 6) | (rb << 3) | rd


def t_ho(L, off, rb, rd):
    return 0x8000 | (L << 11) | (off << 6) | (rb << 3) | rd


def t_sp(L, rd, words):
    return 0x9000 | (L << 11) | (rd << 8) | words


def t_addr(sp, rd, words):
    return 0xA000 | (sp << 11) | (rd << 8) | words


def t_addsp(words, neg=0):
    return 0xB000 | (neg << 7) | words


def t_push(rl, lr=0):
    return 0xB400 | (lr << 8) | rl


def t_pop(rl, pc=0):
    return 0xBC00 | (pc << 8) | rl


def t_stmia(rb, rl):
    return 0xC000 | (rb << 8) | rl


def t_ldmia(rb, rl):
    return 0xC800 | (rb << 8) | rl


def t_bc(cond, off):
    return 0xD000 | (cond << 8) | (off & 0xFF)


def t_swi(n):
    return 0xDF00 | n


def t_b(off):
    return 0xE000 | (off & 0x7FF)


def t_bl(off):
    """BL pair, off in halfwords from (address of the first half + 4)."""
    return [0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF)]


T_NOP = 0x46C0      # MOV r8, r8

CODE = 0x03000000   # IWRAM
DATA = 0x02000000   # EWRAM


def pack(words, thumb):
    flat = []
    for w in words:
        flat.extend(w if isinstance(w, list) else [w])
    return b"".join(struct.pack("<H" if thumb else "<I", w) for w in flat), len(flat) * (2 if thumb else 4)


def run_code(words, thumb=False, regs=None, setup=None, steps=10000, cpu=None, at=CODE, **kw):
    """Run code placed at `at` until its end (a stop address right after it). Returns (cpu, result)."""
    if cpu is None:
        cpu = ARM7(Memory(**kw))
    blob, n = pack(words, thumb)
    cpu.mem.load(at, blob)
    if regs:
        for i, v in regs.items():
            cpu.regs[i] = v & M
    if setup:
        setup(cpu)
    cpu.add_stop(at + n)
    cpu.set_pc(at, thumb)
    try:
        res = cpu.run(steps)
    finally:
        cpu.remove_stop(at + n)
    return cpu, res


def nzcv(cpu):
    return cpu.cpsr >> 28


def set_nzcv(cpu, v):
    cpu.cpsr = (cpu.cpsr & 0x0FFFFFFF) | (v << 28)


# ------------------------------------------------------------------------------------------- reference model
# Written from the ARM ARM pseudocode (A5.1 shifter operand, A4 instruction pages), on purpose differently from the
# interpreter: signed/unsigned Python integers instead of bit tricks.

def sx(v):
    return v - (1 << 32) if v & 0x80000000 else v


def ref_shift_imm(v, typ, amt, c):
    """(shifter_operand, shifter_carry_out) for <Rm>, <shift> #<amt> (A5.1.5-A5.1.13)."""
    if typ == LSL:
        if amt == 0:
            return v, c
        return (v << amt) & M, (v >> (32 - amt)) & 1
    if typ == LSR:
        if amt == 0:                      # LSR #32
            return 0, v >> 31
        return v >> amt, (v >> (amt - 1)) & 1
    if typ == ASR:
        if amt == 0:                      # ASR #32
            return (M if v >> 31 else 0), v >> 31
        return (sx(v) >> amt) & M, (v >> (amt - 1)) & 1
    if amt == 0:                          # RRX
        return (c << 31) | (v >> 1), v & 1
    return ((v >> amt) | (v << (32 - amt))) & M, (v >> (amt - 1)) & 1


def ref_shift_reg(v, typ, rs, c):
    s = rs & 0xFF
    if typ == LSL:
        if s == 0:
            return v, c
        if s < 32:
            return (v << s) & M, (v >> (32 - s)) & 1
        if s == 32:
            return 0, v & 1
        return 0, 0
    if typ == LSR:
        if s == 0:
            return v, c
        if s < 32:
            return v >> s, (v >> (s - 1)) & 1
        if s == 32:
            return 0, v >> 31
        return 0, 0
    if typ == ASR:
        if s == 0:
            return v, c
        if s < 32:
            return (sx(v) >> s) & M, (v >> (s - 1)) & 1
        return (M if v >> 31 else 0), v >> 31
    if s == 0:
        return v, c
    if s & 31 == 0:
        return v, v >> 31
    s &= 31
    return ((v >> s) | (v << (32 - s))) & M, (v >> (s - 1)) & 1


def ref_dp(op, a, b, sc, flags):
    """(result or None, new NZCV) for a data-processing op with S=1 (A4: CarryFrom, BorrowFrom, OverflowFrom)."""
    n, z, c, v = (flags >> 3) & 1, (flags >> 2) & 1, (flags >> 1) & 1, flags & 1
    logical = {AND: a & b, EOR: a ^ b, TST: a & b, TEQ: a ^ b, ORR: a | b, MOV: b, BIC: a & ~b & M, MVN: ~b & M}
    if op in logical:
        res = logical[op]
        c = sc
    else:
        x, y = (b, a) if op in (RSB, RSC) else (a, b)
        if op in (ADD, CMN, ADC):
            cin = c if op == ADC else 0
            u = x + y + cin
            s = sx(x) + sx(y) + cin
            c = 1 if u > M else 0
        else:
            borrow = (1 - c) if op in (SBC, RSC) else 0
            u = x - y - borrow
            s = sx(x) - sx(y) - borrow
            c = 1 if u >= 0 else 0
        v = 0 if -(1 << 31) <= s < (1 << 31) else 1
        res = u & M
    n, z = res >> 31, 1 if res == 0 else 0
    return (None if op in (TST, TEQ, CMP, CMN) else res), (n << 3) | (z << 2) | (c << 1) | v


# ================================================================================================== tests

def test_flags_known_answers():
    print("-- data processing: flag known answers")
    cases = [  # (op, a, b, carry in, expected result, expected NZCV, what)
        (ADD, 0xFFFFFFFF, 1, 0, 0, 0b0110, "ADDS FFFFFFFF+1: Z C"),
        (ADD, 0x7FFFFFFF, 1, 0, 0x80000000, 0b1001, "ADDS 7FFFFFFF+1: N V"),
        (ADD, 0x80000000, 0x80000000, 0, 0, 0b0111, "ADDS 80000000+80000000: Z C V"),
        (SUB, 0, 1, 1, 0xFFFFFFFF, 0b1000, "SUBS 0-1: N, C clear (borrow)"),
        (SUB, 0x80000000, 1, 0, 0x7FFFFFFF, 0b0011, "SUBS 80000000-1: C V"),
        (SUB, 5, 5, 0, 0, 0b0110, "SUBS 5-5: Z C (no borrow)"),
        (ADC, 0xFFFFFFFF, 0, 1, 0, 0b0110, "ADCS FFFFFFFF+0+1: Z C"),
        (ADC, 0x7FFFFFFF, 0, 1, 0x80000000, 0b1001, "ADCS 7FFFFFFF+0+1: N V"),
        (SBC, 0, 0, 0, 0xFFFFFFFF, 0b1000, "SBCS 0-0-1: N, borrow"),
        (SBC, 5, 3, 1, 2, 0b0010, "SBCS 5-3-0: C"),
        (RSB, 0x80000000, 0, 0, 0x80000000, 0b1001, "RSBS r=0-80000000: N V, borrow"),
        (RSC, 1, 1, 0, 0xFFFFFFFF, 0b1000, "RSCS 1-1-1: N"),
    ]
    cpu = ARM7(Memory())
    for op, a, b, cin, res, fl, what in cases:
        set_nzcv(cpu, cin << 1)
        run_code([dp(op, 2, 0, Rg(1), s=1)], regs={0: a, 1: b}, cpu=cpu)
        check(cpu.regs[2] == res and nzcv(cpu) == fl, "%s -> %08X %s" % (what, cpu.regs[2], format(nzcv(cpu), "04b")))
    # comparisons do not write
    cpu.regs[2] = 0x1234
    run_code([dp(CMP, 0, 0, Rg(1), s=1)], regs={0: 5, 1: 5}, cpu=cpu)
    check(cpu.regs[2] == 0x1234 and nzcv(cpu) == 0b0110, "CMP 5,5: Z C, no write")
    run_code([dp(CMN, 0, 0, Rg(1), s=1)], regs={0: 1, 1: 0xFFFFFFFF}, cpu=cpu)
    check(nzcv(cpu) == 0b0110, "CMN 1,-1: Z C")
    set_nzcv(cpu, 0b0011)
    run_code([dp(TST, 0, 0, I(0x80000000), s=1)], regs={0: 0x80000000}, cpu=cpu)
    check(nzcv(cpu) == 0b1011, "TST #80000000 (rotated imm): N, C = imm bit 31, V kept")
    set_nzcv(cpu, 0b0010)
    run_code([dp(MOV, 0, 0, I(1), s=1)], cpu=cpu)
    check(nzcv(cpu) == 0b0010, "MOVS #1 (no rotation): C unchanged")
    set_nzcv(cpu, 0)
    run_code([dp(MOV, 0, 0, I(0x80000000), s=1)], cpu=cpu)
    check(nzcv(cpu) == 0b1010, "MOVS #80000000 (rotated): N C")
    # non-S ops leave flags
    set_nzcv(cpu, 0b0101)
    run_code([dp(ADD, 2, 0, Rg(1))], regs={0: 0xFFFFFFFF, 1: 1}, cpu=cpu)
    check(cpu.regs[2] == 0 and nzcv(cpu) == 0b0101, "ADD without S keeps the flags")


def test_shifter_known_answers():
    print("-- barrel shifter: known answers (A5.1)")
    cpu = ARM7(Memory())

    def mov(op2, r1, r2=0, cin=0):
        set_nzcv(cpu, cin << 1)
        run_code([dp(MOV, 0, 0, op2, s=1)], regs={1: r1, 2: r2}, cpu=cpu)
        return cpu.regs[0], (nzcv(cpu) >> 1) & 1

    check(mov(Rg(1, LSL, 0), 0x80000001, cin=1) == (0x80000001, 1), "LSL #0 keeps C (=1)")
    check(mov(Rg(1, LSL, 0), 0x80000001, cin=0) == (0x80000001, 0), "LSL #0 keeps C (=0)")
    check(mov(Rg(1, LSL, 1), 0x80000001) == (2, 1), "LSL #1: carry = bit 31")
    check(mov(Rg(1, LSR, 0), 0x80000000) == (0, 1), "LSR #0 encodes LSR #32: 0, C = bit 31")
    check(mov(Rg(1, LSR, 4), 0x18) == (1, 1), "LSR #4: carry = bit 3")
    check(mov(Rg(1, ASR, 0), 0x80000000) == (0xFFFFFFFF, 1), "ASR #0 encodes ASR #32: sign, C = bit 31")
    check(mov(Rg(1, ASR, 0), 0x7FFFFFFF) == (0, 0), "ASR #32 of a positive value: 0, C = 0")
    check(mov(Rg(1, ASR, 4), 0x80000010) == (0xF8000001, 0), "ASR #4")
    check(mov(Rg(1, ROR, 0), 1, cin=1) == (0x80000000, 1), "ROR #0 encodes RRX: C in, bit 0 out")
    check(mov(Rg(1, ROR, 0), 2, cin=0) == (1, 0), "RRX with C clear")
    check(mov(Rg(1, ROR, 8), 0x000000F1) == (0xF1000000, 1), "ROR #8: carry = bit 31 of the result")
    check(mov(Rs(1, LSL, 2), 0x80000001, 0, cin=1) == (0x80000001, 1), "LSL by register 0: unchanged, C kept")
    check(mov(Rs(1, LSL, 2), 0x80000001, 256, cin=1) == (0x80000001, 1), "LSL by 256 (low byte 0): C kept")
    check(mov(Rs(1, LSL, 2), 3, 32) == (0, 1), "LSL by 32: 0, C = bit 0")
    check(mov(Rs(1, LSL, 2), 3, 33, cin=1) == (0, 0), "LSL by 33: 0, C = 0")
    check(mov(Rs(1, LSR, 2), 0x80000000, 32) == (0, 1), "LSR by 32: 0, C = bit 31")
    check(mov(Rs(1, LSR, 2), 0x80000000, 33, cin=1) == (0, 0), "LSR by 33: 0, C = 0")
    check(mov(Rs(1, ASR, 2), 0x80000000, 200) == (0xFFFFFFFF, 1), "ASR by 200: sign fill, C = bit 31")
    check(mov(Rs(1, ROR, 2), 0x80000001, 32) == (0x80000001, 1), "ROR by 32: unchanged, C = bit 31")
    check(mov(Rs(1, ROR, 2), 0x80000001, 33) == (0xC0000000, 1), "ROR by 33 = ROR by 1")
    # PC as an operand: +8, and +12 with a register-specified shift
    cpu2, _ = run_code([dp(MOV, 0, 0, Rg(PC)), dp(MOV, 1, 0, Rs(PC, LSL, 2))], regs={2: 0})
    check(cpu2.regs[0] == CODE + 8 and cpu2.regs[1] == CODE + 4 + 12, "PC reads +8 (imm shift) / +12 (reg shift)")
    cpu2, _ = run_code([dp(ADD, 0, PC, I(4))])
    check(cpu2.regs[0] == CODE + 12, "ADD r0, pc, #4 = address + 12")


def test_dp_differential():
    print("-- data processing: differential test against the reference model")
    rnd = random.Random(1234)
    special = [0, 1, 2, 0x7FFFFFFF, 0x80000000, 0x80000001, 0xFFFFFFFF, 0xFFFFFFFE, 0x55555555, 0xAAAAAAAA]
    cpu = ARM7(Memory())
    mem = cpu.mem
    addr = CODE
    cpu.add_stop(addr + 4)
    bad = 0
    total = 0
    for _ in range(3000):
        op = rnd.randrange(16)
        a = rnd.choice(special) if rnd.random() < 0.5 else rnd.getrandbits(32)
        v = rnd.choice(special) if rnd.random() < 0.5 else rnd.getrandbits(32)
        flags = rnd.randrange(16)
        form = rnd.randrange(3)
        typ = rnd.randrange(4)
        if form == 0:                                  # immediate
            imm8, rot = rnd.randrange(256), rnd.randrange(16)
            b = ((imm8 >> (2 * rot)) | (imm8 << (32 - 2 * rot))) & M if rot else imm8
            sc = (b >> 31) if rot else (flags >> 1) & 1
            op2 = (1 << 25) | (rot << 8) | imm8
        elif form == 1:                                # register, shift by immediate
            amt = rnd.randrange(32)
            b, sc = ref_shift_imm(v, typ, amt, (flags >> 1) & 1)
            op2 = Rg(1, typ, amt)
        else:                                          # register, shift by register
            rsv = rnd.choice([0, 1, 31, 32, 33, 255, 256, rnd.randrange(64), rnd.getrandbits(32)])
            b, sc = ref_shift_reg(v, typ, rsv, (flags >> 1) & 1)
            op2 = Rs(1, typ, 3)
        w = dp(op, 2, 0, op2, s=1)
        mem.w32h(addr, w)
        cpu.regs[0], cpu.regs[1], cpu.regs[2] = a, v, 0xDEADBEEF
        if form == 2:
            cpu.regs[3] = rsv
        set_nzcv(cpu, flags)
        cpu.set_pc(addr, False)
        cpu.run(10)
        res, fl = ref_dp(op, a, b, sc, flags)
        want_r2 = 0xDEADBEEF if res is None else res
        total += 1
        if cpu.regs[2] != want_r2 or nzcv(cpu) != fl:
            bad += 1
            if bad <= 5:
                print("   mismatch: %s w=%08X a=%08X v=%08X flags=%s: got %08X %s want %08X %s"
                      % (arm7._DP_NAMES[op], w, a, v, format(flags, "04b"), cpu.regs[2], format(nzcv(cpu), "04b"),
                         want_r2, format(fl, "04b")))
    check(bad == 0, "%d random data-processing instructions (all opcodes, all shifter forms, S=1) match" % total)
    # the same with S=0: flags unchanged, results equal
    bad = 0
    for _ in range(500):
        op = rnd.choice([AND, EOR, SUB, RSB, ADD, ADC, SBC, RSC, ORR, MOV, BIC, MVN])
        a, v, flags = rnd.getrandbits(32), rnd.getrandbits(32), rnd.randrange(16)
        amt, typ = rnd.randrange(32), rnd.randrange(4)
        b, sc = ref_shift_imm(v, typ, amt, (flags >> 1) & 1)
        mem.w32h(addr, dp(op, 2, 0, Rg(1, typ, amt)))
        cpu.regs[0], cpu.regs[1] = a, v
        set_nzcv(cpu, flags)
        cpu.set_pc(addr, False)
        cpu.run(10)
        res, _fl = ref_dp(op, a, b, sc, flags)
        if cpu.regs[2] != res or nzcv(cpu) != flags:
            bad += 1
    check(bad == 0, "500 random S=0 data-processing instructions: results match, flags kept")


def test_conditions():
    print("-- condition codes")
    cpu = ARM7(Memory())
    # (cond, NZCV values for which it passes) from the ARM ARM condition table
    table = {0: lambda n, z, c, v: z, 1: lambda n, z, c, v: not z, 2: lambda n, z, c, v: c,
             3: lambda n, z, c, v: not c, 4: lambda n, z, c, v: n, 5: lambda n, z, c, v: not n,
             6: lambda n, z, c, v: v, 7: lambda n, z, c, v: not v, 8: lambda n, z, c, v: c and not z,
             9: lambda n, z, c, v: (not c) or z, 10: lambda n, z, c, v: n == v, 11: lambda n, z, c, v: n != v,
             12: lambda n, z, c, v: (not z) and n == v, 13: lambda n, z, c, v: z or n != v,
             14: lambda n, z, c, v: True, 15: lambda n, z, c, v: False}
    bad = 0
    for cond in range(16):
        for fl in range(16):
            n, z, c, v = (fl >> 3) & 1, (fl >> 2) & 1, (fl >> 1) & 1, fl & 1
            set_nzcv(cpu, fl)
            run_code([dp(MOV, 0, 0, I(1), cond=cond)], regs={0: 0}, cpu=cpu)
            if (cpu.regs[0] == 1) != bool(table[cond](n, z, c, v)):
                bad += 1
    check(bad == 0, "all 16 conditions x 16 flag values (NV never executes)")
    # conditional branch and conditional load
    set_nzcv(cpu, 0b0100)
    run_code([b_(0, cond=0), dp(MOV, 0, 0, I(7)), dp(MOV, 1, 0, I(9))], regs={0: 0}, cpu=cpu)
    check(cpu.regs[0] == 0 and cpu.regs[1] == 9, "BEQ taken skips one instruction")


def test_multiply():
    print("-- multiply / long multiply")
    cpu = ARM7(Memory())

    def go(w, regs, flags=0):
        set_nzcv(cpu, flags)
        run_code([w], regs=regs, cpu=cpu)
        return cpu.regs

    r = go(mul(0, 1, 2), {1: 0x10000, 2: 0x10001})
    check(r[0] == 0x10000, "MUL wraps to 32 bits")
    r = go(mul(0, 1, 2, 3, acc=1), {1: 3, 2: 4, 3: 5})
    check(r[0] == 17, "MLA 3*4+5")
    go(mul(0, 1, 2, s=1), {1: 0, 2: 5}, flags=0b0011)
    check(nzcv(cpu) == 0b0111, "MULS 0: Z set, C and V kept")
    go(mul(0, 1, 2, s=1), {1: 0xFFFFFFFF, 2: 1}, flags=0)
    check(nzcv(cpu) == 0b1000, "MULS -1: N")
    r = go(mull(1, 0, 2, 3), {2: 0xFFFFFFFF, 3: 0xFFFFFFFF})
    check((r[1], r[0]) == (0xFFFFFFFE, 0x00000001), "UMULL FFFFFFFF^2 = FFFFFFFE_00000001")
    r = go(mull(1, 0, 2, 3, signed=1), {2: 0xFFFFFFFF, 3: 0xFFFFFFFF})
    check((r[1], r[0]) == (0, 1), "SMULL -1*-1 = 1")
    r = go(mull(1, 0, 2, 3, signed=1), {2: 0x80000000, 3: 0x80000000})
    check((r[1], r[0]) == (0x40000000, 0), "SMULL 80000000^2 = 2^62")
    r = go(mull(1, 0, 2, 3, signed=1), {2: 0x80000000, 3: 1})
    check((r[1], r[0]) == (0xFFFFFFFF, 0x80000000), "SMULL -2^31*1 sign-extends")
    r = go(mull(1, 0, 2, 3, acc=1), {0: 0xFFFFFFFF, 1: 0, 2: 1, 3: 1})
    check((r[1], r[0]) == (1, 0), "UMLAL carries from the low word into the high word")
    r = go(mull(1, 0, 2, 3, signed=1, acc=1), {0: 0xFFFFFFFF, 1: 0xFFFFFFFF, 2: 0xFFFFFFFF, 3: 1})
    check((r[1], r[0]) == (0xFFFFFFFF, 0xFFFFFFFE), "SMLAL -1 + -1*1 = -2")
    go(mull(1, 0, 2, 3, s=1), {2: 0, 3: 7}, flags=0b0011)
    check(nzcv(cpu) == 0b0111, "UMULLS 0: Z (64-bit), C V kept")
    go(mull(1, 0, 2, 3, signed=1, s=1), {2: 0xFFFFFFFF, 3: 1}, flags=0)
    check(nzcv(cpu) == 0b1000, "SMULLS -1: N from bit 63")


def test_load_store():
    print("-- single loads / stores")
    cpu = ARM7(Memory())
    mem = cpu.mem
    mem.w32h(DATA + 0x100, 0x11223344)
    mem.w32h(DATA + 0x104, 0x8899AABB)
    for k, want in ((0, 0x11223344), (1, 0x44112233), (2, 0x33441122), (3, 0x22334411)):
        run_code([ldst(1, 0, 1)], regs={1: DATA + 0x100 + k}, cpu=cpu)
        check(cpu.regs[0] == want, "LDR from address +%d: rotated %08X" % (k, cpu.regs[0]))
    run_code([hw(1, 1, 0, 1)], regs={1: DATA + 0x101}, cpu=cpu)
    check(cpu.regs[0] == 0x44000033, "LDRH from an odd address: halfword rotated right by 8 (%08X)" % cpu.regs[0])
    run_code([hw(1, 3, 0, 1)], regs={1: DATA + 0x105}, cpu=cpu)
    check(cpu.regs[0] == 0xFFFFFFAA, "LDRSH from an odd address: the byte, sign-extended (%08X)" % cpu.regs[0])
    run_code([hw(1, 3, 0, 1)], regs={1: DATA + 0x106}, cpu=cpu)
    check(cpu.regs[0] == 0xFFFF8899, "LDRSH aligned")
    run_code([hw(1, 2, 0, 1)], regs={1: DATA + 0x104}, cpu=cpu)
    check(cpu.regs[0] == 0xFFFFFFBB, "LDRSB")
    run_code([ldst(1, 0, 1, 1, B=1)], regs={1: DATA + 0x100}, cpu=cpu)
    check(cpu.regs[0] == 0x33, "LDRB +1")
    run_code([ldst(0, 0, 1)], regs={0: 0xCAFEF00D, 1: DATA + 0x202}, cpu=cpu)
    check(mem.u32(DATA + 0x200) == 0xCAFEF00D, "STR to an unaligned address stores at the aligned word")
    run_code([hw(0, 1, 0, 1)], regs={0: 0x12345678, 1: DATA + 0x301}, cpu=cpu)
    check(mem.u16(DATA + 0x300) == 0x5678, "STRH to an odd address stores at the aligned halfword")
    run_code([ldst(0, 0, 1, 3, B=1)], regs={0: 0x1FF, 1: DATA + 0x300}, cpu=cpu)
    check(mem.u8(DATA + 0x303) == 0xFF, "STRB stores the low byte")
    # addressing modes
    run_code([ldst(1, 0, 1, 4, W=1)], regs={1: DATA + 0x100}, cpu=cpu)
    check(cpu.regs[0] == 0x8899AABB and cpu.regs[1] == DATA + 0x104, "LDR pre-index with writeback")
    run_code([ldst(1, 0, 1, 4, P=0)], regs={1: DATA + 0x100}, cpu=cpu)
    check(cpu.regs[0] == 0x11223344 and cpu.regs[1] == DATA + 0x104, "LDR post-index (always writes back)")
    run_code([ldst(1, 0, 1, 4, U=0)], regs={1: DATA + 0x104}, cpu=cpu)
    check(cpu.regs[0] == 0x11223344 and cpu.regs[1] == DATA + 0x104, "LDR negative offset, no writeback")
    run_code([ldst(1, 0, 1, Rg(2, LSL, 2), reg=True)], regs={1: DATA + 0xFC, 2: 2}, cpu=cpu)
    check(cpu.regs[0] == 0x8899AABB, "LDR register offset LSL #2")
    run_code([ldst(1, 0, 1, Rg(2, ASR, 1), reg=True, U=0)], regs={1: DATA + 0x100, 2: 0xFFFFFFF8}, cpu=cpu)
    check(cpu.regs[0] == 0x8899AABB, "LDR minus a negative ASR-shifted register")
    run_code([ldst(1, 1, 1, 4, W=1)], regs={1: DATA + 0x100}, cpu=cpu)
    check(cpu.regs[1] == 0x8899AABB, "LDR Rd = Rn with writeback: the loaded value wins")
    run_code([ldst(0, 1, 1, 4, W=1)], regs={1: DATA + 0x400}, cpu=cpu)
    check(mem.u32(DATA + 0x404) == DATA + 0x400 and cpu.regs[1] == DATA + 0x404,
          "STR Rd = Rn with writeback stores the old base")
    run_code([hw(1, 1, 0, 1, 4, P=0)], regs={1: DATA + 0x100}, cpu=cpu)
    check(cpu.regs[0] == 0x3344 and cpu.regs[1] == DATA + 0x104, "LDRH post-index immediate")
    run_code([hw(1, 1, 0, 1, 2, imm=False, W=1)], regs={1: DATA + 0x100, 2: 4}, cpu=cpu)
    check(cpu.regs[0] == 0xAABB and cpu.regs[1] == DATA + 0x104, "LDRH register offset with writeback")
    # PC relative and STR of PC
    cpu2, _ = run_code([ldst(1, 0, PC, 0), b_(0), 0x5EED5EED])
    check(cpu2.regs[0] == 0x5EED5EED, "LDR r0, [pc] reads address + 8")
    cpu2, _ = run_code([ldst(0, PC, 1)], regs={1: DATA})
    check(cpu2.mem.u32(DATA) == CODE + 12, "STR pc stores address + 12")
    # LDR into PC: no interworking on ARMv4T
    c3 = ARM7(Memory())
    c3.mem.w32h(DATA, CODE + 0x41)
    c3.mem.load(CODE, struct.pack("<I", ldst(1, PC, 1)))
    c3.regs[1] = DATA
    c3.add_stop(CODE + 0x40)
    c3.set_pc(CODE, False)
    res = c3.run(10)
    check(res.reason == "trap" and res.pc == CODE + 0x40 and not c3.thumb,
          "LDR pc with bit 0 set stays in ARM at value & ~3")
    # SWP / SWPB
    mem.w32h(DATA + 0x500, 0x12345678)
    run_code([swp(0, 1, 2)], regs={1: 0xAABBCCDD, 2: DATA + 0x500}, cpu=cpu)
    check(cpu.regs[0] == 0x12345678 and mem.u32(DATA + 0x500) == 0xAABBCCDD, "SWP")
    run_code([swp(0, 1, 2, b=1)], regs={1: 0x11, 2: DATA + 0x501}, cpu=cpu)
    check(cpu.regs[0] == 0xCC and mem.u32(DATA + 0x500) == 0xAABB11DD, "SWPB")
    run_code([swp(0, 0, 2)], regs={0: 0x77, 2: DATA + 0x500}, cpu=cpu)
    check(cpu.regs[0] == 0xAABB11DD and mem.u32(DATA + 0x500) == 0x77, "SWP with Rd = Rm")


def test_ldm_stm():
    print("-- LDM / STM")
    cpu = ARM7(Memory())
    mem = cpu.mem
    regs = {1: 0x11, 2: 0x22, 3: 0x33}
    base = DATA + 0x100
    for P, U, name, first, wb in ((0, 1, "IA", base, base + 12), (1, 1, "IB", base + 4, base + 12),
                                  (0, 0, "DA", base - 8, base - 12), (1, 0, "DB", base - 12, base - 12)):
        mem.load(DATA, bytes(0x400))
        run_code([blk(0, 0, 0b1110, P=P, U=U, W=1)], regs={**regs, 0: base}, cpu=cpu)
        got = [mem.u32(first + 4 * i) for i in range(3)]
        check(got == [0x11, 0x22, 0x33] and cpu.regs[0] == wb, "STM%s: lowest register at the lowest address, "
              "writeback %08X" % (name, cpu.regs[0]))
        cpu.regs[1] = cpu.regs[2] = cpu.regs[3] = 0
        run_code([blk(1, 0, 0b1110, P=P, U=U, W=0)], regs={0: base}, cpu=cpu)
        check(cpu.regs[1:4] == [0x11, 0x22, 0x33] and cpu.regs[0] == base, "LDM%s without writeback" % name)
    # base in the list with writeback (ARMv4, GBATEK)
    mem.load(DATA, bytes(0x400))
    run_code([blk(0, 1, 0b0110, W=1)], regs={1: base, 2: 0x22}, cpu=cpu)
    check(mem.u32(base) == base and cpu.regs[1] == base + 8, "STMIA r1!, {r1, r2}: base first -> old base stored")
    run_code([blk(0, 2, 0b0110, W=1)], regs={1: 0x11, 2: base}, cpu=cpu)
    check(mem.u32(base + 4) == base + 8, "STMIA r2!, {r1, r2}: base not first -> new base stored")
    mem.w32h(base, 0xAAAA)
    mem.w32h(base + 4, 0xBBBB)
    run_code([blk(1, 1, 0b0011, W=1)], regs={1: base}, cpu=cpu)
    check(cpu.regs[0] == 0xAAAA and cpu.regs[1] == 0xBBBB, "LDMIA r1!, {r0, r1}: the loaded base wins")
    # empty list: PC only, base +/- 0x40
    mem.load(DATA, bytes(0x400))
    run_code([blk(0, 0, 0, W=1)], regs={0: base}, cpu=cpu)
    check(mem.u32(base) == CODE + 12 and cpu.regs[0] == base + 0x40, "STMIA r0!, {}: stores PC (+12), base += 0x40")
    c2 = ARM7(Memory())
    c2.mem.w32h(base, CODE + 0x80)
    c2.mem.load(CODE, struct.pack("<I", blk(1, 0, 0, W=1)))
    c2.regs[0] = base
    c2.add_stop(CODE + 0x80)
    c2.set_pc(CODE, False)
    res = c2.run(5)
    check(res.reason == "trap" and c2.regs[0] == base + 0x40, "LDMIA r0!, {}: loads PC, base += 0x40")
    # STM with PC, LDM with PC
    run_code([blk(0, 0, 1 << 15)], regs={0: base}, cpu=cpu)
    check(mem.u32(base) == CODE + 12, "STM {pc} stores address + 12")
    # S bit: user-bank transfer and exception return
    c3 = ARM7(Memory())
    c3.regs[13], c3.regs[14] = 0x5A5A, 0x6B6B                  # System = User bank
    c3.cpsr = (c3.cpsr & ~0x1F) | MODE_IRQ
    check(c3.regs[13] == 0x03007FA0, "switching to IRQ mode banks sp (IRQ sp = 0x03007FA0)")
    run_code([blk(0, 0, 0x6000, S=1)], regs={0: base, 13: 0x1111, 14: 0x2222}, cpu=c3)
    check(c3.mem.u32(base) == 0x5A5A and c3.mem.u32(base + 4) == 0x6B6B, "STM ^ in IRQ mode stores the User r13/r14")
    c3.mem.w32h(base, 0x7777)
    run_code([blk(1, 0, 0x2000, S=1)], regs={0: base}, cpu=c3)
    check(c3.regs[13] == 0x1111 and c3._banked[MODE_USR][0] == 0x7777, "LDM ^ without PC loads the User r13")
    # LDM ^ with PC: CPSR = SPSR (here: back to System mode, Thumb, flags)
    c3.spsr = 0xA000003F                                          # N C, T, System
    c3.mem.w32h(base, CODE + 0x200)
    c3.mem.load(CODE, struct.pack("<I", blk(1, 0, 1 << 15, S=1)))
    c3.add_stop(CODE + 0x200)
    c3.regs[0] = base
    c3.set_pc(CODE, False)
    res = c3.run(5)
    check(res.reason == "trap" and c3.mode == MODE_SYS and c3.thumb and nzcv(c3) == 0b1010
          and c3.regs[13] == 0x7777, "LDM ^ with PC: CPSR = SPSR (mode, T, flags) and the bank switches back")


def test_branches_interworking():
    print("-- branches and ARM/Thumb interworking")
    # ARM -> Thumb -> ARM with BX
    code_arm = [dp(ADD, 0, PC, I(8 + 1)),        # r0 = CODE + 16 + 1 (the Thumb part)
                bx(0), NOP, NOP]
    thumb_part = [t_i(0, 1, 5), t_bx(PC), T_NOP]  # MOV r1, #5; BX PC (-> ARM at CODE + 16 + 4 + 4)
    cpu = ARM7(Memory())
    cpu.mem.load(CODE, pack(code_arm, False)[0])
    cpu.mem.load(CODE + 16, pack(thumb_part, True)[0])
    cpu.mem.load(CODE + 24, struct.pack("<II", dp(MOV, 2, 0, I(7)), NOP))
    cpu.add_stop(CODE + 28)
    cpu.set_pc(CODE, False)
    res = cpu.run(20)
    check(res.reason == "trap" and cpu.regs[1] == 5 and cpu.regs[2] == 7 and not cpu.thumb,
          "ARM BX -> Thumb, Thumb BX PC -> ARM")
    check(cpu.cpsr & 0x20 == 0, "CPSR.T clear in ARM state")
    # BL / return with BX LR (ARM)
    cpu, _ = run_code([b_(1, link=1), b_(2), NOP, dp(MOV, 0, 0, I(3)), bx(LR)], regs={0: 0})
    check(cpu.regs[0] == 3 and cpu.regs[LR] == CODE + 4, "ARM BL sets lr = next instruction")
    # Thumb BL pair and return to Thumb
    # 0-1: BL func (0 + 4 + 2*2 = 8); 2: MOV r1, #1; 3: B end (6 + 4 + 2 = 12); 4: func: MOV r0, #9; 5: BX lr
    code = t_bl(2) + [t_i(0, 1, 1), t_b(1), t_i(0, 0, 9), t_bx(LR)]
    cpu, res = run_code(code, thumb=True, regs={0: 0})
    check(cpu.regs[0] == 9 and cpu.regs[1] == 1 and cpu.thumb, "Thumb BL pair + BX lr returns to Thumb")
    check(cpu.regs[LR] == (CODE + 4) | 1, "BL second half sets lr = next instruction | 1 (%08X)" % cpu.regs[LR])
    # POP {pc} stays in Thumb (no interworking on ARMv4T)
    cpu = ARM7(Memory())
    cpu.mem.load(CODE, pack([t_push(1), t_pop(0, pc=1)], True)[0])
    cpu.mem.load(CODE + 0x20, pack([t_i(0, 2, 0x42)], True)[0])
    cpu.regs[0] = CODE + 0x20                     # bit 0 clear
    cpu.add_stop(CODE + 0x22)
    cpu.set_pc(CODE, True)
    res = cpu.run(10)
    check(res.reason == "trap" and cpu.thumb and cpu.regs[2] == 0x42, "Thumb POP {pc} with bit 0 clear stays Thumb")
    # Thumb MOV pc, r1 stays Thumb; Thumb ADD r0, pc
    cpu = ARM7(Memory())
    cpu.mem.load(CODE, pack([t_hi(2, PC, 1)], True)[0])
    cpu.mem.load(CODE + 0x10, pack([t_hi(0, 0, PC)], True)[0])
    cpu.regs[1] = CODE + 0x10
    cpu.regs[0] = 0
    cpu.add_stop(CODE + 0x12)
    cpu.set_pc(CODE, True)
    res = cpu.run(10)
    check(res.reason == "trap" and cpu.thumb and cpu.regs[0] == CODE + 0x14, "Thumb MOV pc, r1 / ADD r0, pc (+4)")
    # conditional Thumb branches
    cpu, _ = run_code([t_i(1, 0, 5), t_bc(0, 0), t_i(0, 1, 1), t_i(0, 2, 2)], thumb=True,
                      regs={0: 5, 1: 0, 2: 0})
    check(cpu.regs[1] == 0 and cpu.regs[2] == 2, "Thumb CMP + BEQ taken")
    cpu, _ = run_code([t_i(1, 0, 4), t_bc(0, 0), t_i(0, 1, 1), t_i(0, 2, 2)], thumb=True,
                      regs={0: 5, 1: 0, 2: 0})
    check(cpu.regs[1] == 1 and cpu.regs[2] == 2, "Thumb CMP + BEQ not taken")
    # Thumb B backwards loop: count down
    cpu, _ = run_code([t_i(0, 0, 10), t_i(3, 0, 1), t_bc(1, -3 & 0xFF)], thumb=True)
    check(cpu.regs[0] == 0, "Thumb SUB + BNE loop")


def test_thumb_formats():
    print("-- Thumb formats")

    def T(code, **regs):
        cpu, _ = run_code(code, thumb=True, regs={int(k[1:]): v for k, v in regs.items()})
        return cpu

    c = T([t_sh(0, 0, 1, 4)], r1=0x1000000F)
    check(c.regs[0] == 0xF0 and (nzcv(c) >> 1) & 1 == 1, "1: LSL #4 (carry out bit 28)")
    c = T([t_sh(1, 0, 1, 0)], r1=0x80000000)
    check(c.regs[0] == 0 and nzcv(c) & 0b0110 == 0b0110, "1: LSR #0 = #32 (Z, C)")
    c = T([t_sh(2, 0, 1, 1)], r1=0x80000001)
    check(c.regs[0] == 0xC0000000 and nzcv(c) == 0b1010, "1: ASR #1 (N, C)")
    c = T([t_as(0, 1, 2)], r1=0xFFFFFFFF, r2=1)
    check(c.regs[0] == 0 and nzcv(c) == 0b0110, "2: ADD register (Z C)")
    c = T([t_as(0, 1, 3, sub=1, imm=1)], r1=2)
    check(c.regs[0] == 0xFFFFFFFF and nzcv(c) == 0b1000, "2: SUB #3 (N, borrow)")
    c = T([t_i(0, 3, 200), t_i(2, 3, 100), t_i(3, 3, 50), t_i(1, 3, 250)])
    check(c.regs[3] == 250 and nzcv(c) == 0b0110, "3: MOV / ADD / SUB / CMP immediate")
    # format 4: every ALU op, against the ARM equivalents
    vals = (0x80000003, 0x00000005)
    want = {0: 1, 1: 0x80000006, 14: 0x80000002, 15: 0xFFFFFFFA, 12: 0x80000007, 13: 0x8000000F}
    for op, w in want.items():
        c = T([t_alu(op, 0, 1)], r0=vals[0], r1=vals[1])
        check(c.regs[0] == w, "4: ALU op %d -> %08X" % (op, c.regs[0]))
    c = T([t_alu(2, 0, 1)], r0=1, r1=33)
    check(c.regs[0] == 0 and nzcv(c) & 0b0010 == 0, "4: LSL by 33 -> 0, C = 0")
    c = T([t_alu(3, 0, 1)], r0=0x80000000, r1=32)
    check(c.regs[0] == 0 and nzcv(c) & 0b0110 == 0b0110, "4: LSR by 32 -> 0, C = bit 31")
    c = T([t_alu(4, 0, 1)], r0=0x80000000, r1=40)
    check(c.regs[0] == 0xFFFFFFFF and nzcv(c) & 0b1010 == 0b1010, "4: ASR by 40")
    c = T([t_alu(7, 0, 1)], r0=0x12345678, r1=8)
    check(c.regs[0] == 0x78123456, "4: ROR by 8")
    c = T([t_alu(9, 0, 1)], r1=5)
    check(c.regs[0] == 0xFFFFFFFB and nzcv(c) == 0b1000, "4: NEG 5")
    c = T([t_alu(9, 0, 1)], r1=0)
    check(c.regs[0] == 0 and nzcv(c) == 0b0110, "4: NEG 0 sets C (0 - 0, no borrow)")
    c = T([t_i(1, 0, 0), t_alu(5, 1, 2)], r0=0, r1=1, r2=2)
    check(c.regs[1] == 4, "4: ADC with C set by CMP")
    c = T([t_i(1, 0, 1), t_alu(6, 1, 2)], r0=0, r1=5, r2=2)
    check(c.regs[1] == 2, "4: SBC with C clear (borrow)")
    c = T([t_alu(8, 0, 1)], r0=0xF0, r1=0x0F)
    check(nzcv(c) & 0b0100, "4: TST")
    c = T([t_alu(10, 0, 1)], r0=1, r1=2)
    check(nzcv(c) == 0b1000, "4: CMP 1, 2")
    c = T([t_alu(11, 0, 1)], r0=1, r1=0xFFFFFFFF)
    check(nzcv(c) == 0b0110, "4: CMN")
    # format 5
    c = T([t_hi(0, 8, 0), t_hi(2, 1, 8), t_hi(1, 8, 1)], r0=7, r8=3)
    check(c.regs[8] == 10 and c.regs[1] == 10 and nzcv(c) == 0b0110, "5: ADD r8, r0; MOV r1, r8; CMP r8, r1")
    # format 6: PC-relative load, word aligned
    c = T([T_NOP, t_ldrpc(0, 1), t_b(2), T_NOP, 0x5678, 0x1234])
    check(c.regs[0] == 0x12345678, "6: LDR r0, [pc, #4] from an address = 2 mod 4 (pc aligned down)")
    # formats 7-11
    cpu = ARM7(Memory())
    cpu.mem.w32h(DATA + 0x10, 0x80FF7F01)
    run_code([t_ro(2, 1, 0, 2), t_ro(3, 3, 0, 4), t_sro(1, 3, 0, 5), t_sro(3, 6, 0, 7)], thumb=True,
             regs={0: DATA, 1: 0x10, 3: 0x13, 6: 0x12}, cpu=cpu)
    check(cpu.regs[2] == 0x80FF7F01 and cpu.regs[4] == 0x80 and cpu.regs[5] == 0xFFFFFF80
          and cpu.regs[7] == 0xFFFF80FF, "7/8: LDR / LDRB / LDSB / LDSH register offset")
    run_code([t_ro(0, 1, 0, 2), t_ro(1, 3, 0, 2), t_sro(0, 6, 0, 2)], thumb=True,
             regs={0: DATA + 0x40, 1: 0, 2: 0xAABBCCDD, 3: 7, 6: 4}, cpu=cpu)
    check(cpu.mem.u32(DATA + 0x40) == 0xAABBCCDD and cpu.mem.u8(DATA + 0x47) == 0xDD
          and cpu.mem.u16(DATA + 0x44) == 0xCCDD, "7/8: STR / STRB / STRH register offset")
    run_code([t_io(0, 1, 4, 0, 1), t_io(1, 1, 17, 0, 2), t_ho(1, 8, 0, 3), t_io(0, 0, 5, 0, 1)], thumb=True,
             regs={0: DATA}, cpu=cpu)
    check(cpu.regs[1] == 0x80FF7F01 and cpu.regs[2] == 0x7F and cpu.regs[3] == 0x7F01
          and cpu.mem.u32(DATA + 0x14) == 0x80FF7F01, "9/10: immediate offsets (word *4, byte *1, half *2)")
    run_code([t_sp(0, 1, 2), t_sp(1, 4, 2)], thumb=True, regs={13: DATA + 0x80, 1: 0x99}, cpu=cpu)
    check(cpu.mem.u32(DATA + 0x88) == 0x99 and cpu.regs[4] == 0x99, "11: SP-relative STR / LDR")
    c = T([T_NOP, t_addr(0, 0, 2), t_addr(1, 1, 3), t_addsp(4, neg=1)], r13=0x03007F00)
    check(c.regs[0] == CODE + 4 + 8 and c.regs[1] == 0x03007F0C and c.regs[13] == 0x03007EF0,
          "12/13: ADD r0, pc, #8 (aligned) / ADD r1, sp, #12 / ADD sp, #-16")
    # 14: PUSH / POP
    cpu, _ = run_code([t_push(0b11, lr=1), t_pop(0b1100)], thumb=True,
                      regs={0: 1, 1: 2, 14: 3, 13: 0x03007F00})
    check(cpu.regs[2:4] == [1, 2] and cpu.regs[13] == 0x03007EFC and cpu.mem.u32(0x03007EFC) == 3,
          "14: PUSH {r0, r1, lr} / POP {r2, r3}")
    # 15: STMIA / LDMIA
    cpu, _ = run_code([t_stmia(0, 0b1110), t_ldmia(4, 0b11100000)], thumb=True,
                      regs={0: DATA + 0x200, 1: 5, 2: 6, 3: 7, 4: DATA + 0x200})
    check(cpu.regs[0] == DATA + 0x20C and cpu.regs[5:8] == [5, 6, 7] and cpu.regs[4] == DATA + 0x20C,
          "15: STMIA r0!, {r1-r3} / LDMIA r4!, {r5-r7}")
    cpu, _ = run_code([t_ldmia(0, 0b11)], thumb=True, regs={0: DATA + 0x200})
    check(cpu.regs[0] == 0, "15: LDMIA r0!, {r0, r1}: loaded value wins (memory 0)")


def test_modes_psr():
    print("-- MRS / MSR, modes, banked registers")
    cpu, _ = run_code([mrs(0)])
    check(cpu.regs[0] == 0x1F, "MRS cpsr in System mode, flags clear: 0x1F")
    cpu, _ = run_code([msr_i(8, 0xF0000000), mrs(0)])
    check(cpu.regs[0] == 0xF000001F and nzcv(cpu) == 15, "MSR cpsr_f, #F0000000")
    cpu, _ = run_code([dp(MOV, 0, 0, I(0x12)), msr_r(1, 0), dp(MOV, 13, 0, I(0x100)), dp(MOV, 14, 0, I(0x200)),
                       dp(MOV, 0, 0, I(0x1F)), msr_r(1, 0)], regs={13: 0x1234, 14: 0x5678})
    check(cpu.mode == MODE_SYS and cpu.regs[13] == 0x1234 and cpu.regs[14] == 0x5678
          and cpu._banked[MODE_IRQ] == [0x100, 0x200], "IRQ mode r13/r14 are banked; back in System they return")
    cpu, _ = run_code([msr_i(1, 0x11), dp(MOV, 8, 0, I(0xAA)), dp(MOV, 13, 0, I(0xBB)), msr_i(1, 0x1F)],
                      regs={8: 0x88})
    check(cpu.regs[8] == 0x88 and cpu._r8_fiq[0] == 0xAA, "FIQ mode banks r8-r12")
    cpu, _ = run_code([msr_i(1, 0x13), msr_i(8, 0x40000000, spsr=1), mrs(0, spsr=1), mrs(1)])
    check(cpu.regs[0] == 0x40000000 and cpu.regs[1] == 0x13, "MSR / MRS spsr in Supervisor mode")
    cpu, _ = run_code([msr_i(1, 0x10), msr_i(9, 0x8000001F), mrs(0)])
    check(cpu.mode == MODE_USR and cpu.regs[0] == 0x80000010, "User mode: MSR changes only the flags")
    cpu, _ = run_code([msr_i(1, 0x3F), mrs(0)])
    check(not cpu.thumb and cpu.regs[0] == 0x1F, "MSR cannot set the T bit")
    raises(lambda: run_code([msr_i(1, 0x15)]), CpuError, "MSR with an invalid mode is an error")
    raises(lambda: run_code([mrs(0, spsr=1)]), CpuError, "MRS spsr in System mode is an error")
    # data processing with S into PC: exception return
    cpu = ARM7(Memory())
    cpu.cpsr = 0x00000013
    cpu.spsr = 0x6000003F
    cpu.mem.load(CODE, struct.pack("<I", dp(MOV, PC, 0, Rg(14), s=1)))
    cpu.mem.load(CODE + 0x40, struct.pack("<H", t_i(0, 0, 1)))
    cpu.regs[14] = CODE + 0x40
    cpu.add_stop(CODE + 0x42)
    cpu.set_pc(CODE, False)
    res = cpu.run(5)
    check(res.reason == "trap" and cpu.mode == MODE_SYS and cpu.thumb and cpu.regs[0] == 1,
          "MOVS pc, lr: CPSR = SPSR, back to System mode in Thumb")


def test_exceptions():
    print("-- undefined instructions, aborts, exception entry")
    raises(lambda: run_code([0xEE000000]), CpuException, "a coprocessor instruction is undefined",
           ("code", EXC_UND))
    raises(lambda: run_code([0xE7F000F0]), CpuException, "ARM undefined space", ("code", EXC_UND))
    raises(lambda: run_code([0xE1C000D0]), CpuException, "LDRD (ARMv5E) is undefined", ("code", EXC_UND))
    raises(lambda: run_code([0xE800, T_NOP], thumb=True), CpuException, "Thumb BLX suffix is undefined",
           ("code", EXC_UND))
    raises(lambda: run_code([ldst(1, 0, 1)], regs={1: 0x01000000}), CpuException, "load from unmapped memory",
           ("code", EXC_DABT))
    cpu, _ = run_code([ldst(1, 0, 1)], regs={1: 0x01000000, 0: 5}, strict=False)
    check(cpu.regs[0] == 0, "strict=False: unmapped memory reads 0")
    raises(lambda: run_code([bx(1)], regs={1: 0x06000000}), CpuException, "running from VRAM: prefetch abort",
           ("code", EXC_PABT))
    # vector mode
    cpu = ARM7(Memory(), exceptions="vector")
    cpu.mem.load(CODE, struct.pack("<II", NOP, 0xEE000000))
    cpu.add_stop(0x04)
    cpu.set_pc(CODE, False)
    set_nzcv(cpu, 0b1000)
    res = cpu.run(10)
    check(res.reason == "trap" and cpu.mode == MODE_UND and cpu.regs[14] == CODE + 8
          and cpu.spsr == 0x8000001F and cpu.cpsr & 0x80, "exceptions='vector': UND entry (lr, SPSR, I set)")
    check(res.steps == 2, "the faulting instruction counts as a step (%d)" % res.steps)
    cpu = ARM7(Memory(), bios="vector")
    cpu.mem.load(CODE, struct.pack("<H", t_swi(5)))
    cpu.add_stop(0x08)
    cpu.set_pc(CODE, True)
    res = cpu.run(10)
    check(res.reason == "trap" and cpu.mode == MODE_SVC and cpu.regs[14] == CODE + 2 and cpu.spsr & 0x20
          and not cpu.thumb, "bios='vector': Thumb SWI enters SVC at 0x08, lr = next, SPSR.T set")


def test_hooks_and_cache():
    print("-- hooks, stops, code ranges, step limits, decode cache")
    mem = Memory()
    cpu = ARM7(mem)
    # function at CODE+0x100 (Thumb) returns r0 * 2; stubbed by a hook
    mem.load(CODE + 0x100, pack([t_sh(0, 0, 0, 1), t_bx(LR)], True)[0])
    res = cpu.run_call(CODE + 0x101, (21,))
    check(res.reason == "trap" and res.r0 == 42, "run_call of a Thumb function (bit 0)")
    cpu.add_pc_hook(CODE + 0x100, lambda c: c.return_from_call(7))
    res = cpu.run_call(CODE + 0x101, (21,))
    check(res.r0 == 7 and res.steps == 1, "PC hook stubs the function (counts as one step)")
    cpu.remove_pc_hook(CODE + 0x100)
    seen = []
    cpu.add_pc_hook(CODE + 0x102, lambda c: seen.append(c.regs[0]))
    res = cpu.run_call(CODE + 0x101, (5,))
    check(res.r0 == 10 and seen == [10], "pass-through hook sees the registers, the instruction still runs")
    cpu.remove_pc_hook(CODE + 0x102)
    cpu.add_pc_hook(CODE + 0x102, lambda c: c.stop())
    res = cpu.run_call(CODE + 0x101, (5,))
    check(res.reason == "hook" and res.pc == CODE + 0x102 and cpu.thumb, "hook stop()")
    cpu.remove_pc_hook(CODE + 0x102)
    # nested run_call from a hook keeps the outer state
    mem.load(CODE + 0x200, pack([t_i(0, 1, 1), t_i(0, 2, 2), t_hi(0, 0, 1), t_bx(LR)], True)[0])

    def nested(c):
        inner = c.run_call(CODE + 0x101, (100,))
        c.regs[3] = inner.r0
    cpu.add_pc_hook(CODE + 0x202, nested)
    res = cpu.run_call(CODE + 0x201, (10,))
    check(res.r0 == 11 and cpu.regs[3] == 200 and cpu.regs[2] == 2, "nested run_call inside a hook")
    cpu.remove_pc_hook(CODE + 0x202)
    # stack arguments
    mem.load(CODE + 0x300, pack([t_sp(1, 0, 1), t_bx(LR)], True)[0])
    res = cpu.run_call(CODE + 0x301, (1, 2, 3, 4, 55, 66), sp=0x03007E00)
    check(res.r0 == 66, "run_call passes arguments 5+ on the stack (AAPCS)")
    check(cpu.arg(4) == 55, "cpu.arg(4)")
    raises(lambda: cpu.run_call("x"), ValueError, "run_call with a non-integer function")
    raises(lambda: cpu.run_call(CODE, max_steps=-1), ValueError, "negative max_steps")
    # step limit
    mem.load(CODE + 0x400, pack([t_b(-2 & 0x7FF)], True)[0])
    raises(lambda: cpu.run_call(CODE + 0x401, max_steps=1000), StepLimit, "an endless loop hits the step limit")
    res = cpu.run_call(CODE + 0x401, max_steps=1000, on_limit="return")
    check(res.reason == "limit" and res.steps == 1000, "on_limit='return'")
    # code ranges: calls leaving the range go to the external handler
    mem.load(CODE + 0x500, pack([t_push(0, lr=1)] + t_bl(0x1000) + [t_pop(0, pc=1)], True)[0])
    ext = []

    def external(c):
        ext.append(c.pc)
        c.return_from_call(0x99)
    cpu.set_code_ranges([(CODE + 0x500, CODE + 0x600)], external)
    res = cpu.run_call(CODE + 0x501, (1,))
    check(res.r0 == 0x99 and ext == [CODE + 0x506 + 0x2000], "code ranges: a call out of range is stubbed")
    cpu.set_code_ranges(None, None)
    # self-modifying code (IWRAM): a store over a decoded instruction drops it
    mem.load(CODE + 0x600, pack([t_i(0, 0, 1), t_bx(LR)], True)[0])
    check(cpu.run_call(CODE + 0x601).r0 == 1, "code runs once (decoded)")
    mem2 = [t_i(0, 0, 2) | (t_i(0, 0, 2) << 16)]
    cpu.regs[4] = mem2[0] & 0xFFFF
    run_code([t_ho(0, 0, 5, 4)], thumb=True, regs={5: CODE + 0x600, 4: t_i(0, 0, 2)}, cpu=cpu, at=CODE + 0x700)
    check(cpu.run_call(CODE + 0x601).r0 == 2, "a CPU store over decoded code invalidates it")
    mem.w16h(CODE + 0x600, t_i(0, 0, 3))
    check(cpu.run_call(CODE + 0x601).r0 == 3, "a host write over decoded code invalidates it")
    # code run through a mirror is invalidated by a write to the canonical address
    check(cpu.run_call(CODE + 0x8000 + 0x601).r0 == 3, "code runs through the IWRAM mirror")
    run_code([t_ho(0, 0, 5, 4)], thumb=True, regs={5: CODE + 0x600, 4: t_i(0, 0, 4)}, cpu=cpu, at=CODE + 0x700)
    check(cpu.run_call(CODE + 0x8000 + 0x601).r0 == 4, "a store invalidates code decoded through a mirror")
    # two CPUs on one Memory
    cpu2 = ARM7(mem)
    check(cpu2.run_call(CODE + 0x601).r0 == 4, "second CPU on the same memory")
    mem.w16h(CODE + 0x600, t_i(0, 0, 5))
    check(cpu.run_call(CODE + 0x601).r0 == 5 and cpu2.run_call(CODE + 0x601).r0 == 5,
          "a write invalidates both CPUs")
    cpu2.close()
    raises(lambda: cpu2.run(1), CpuError, "a closed CPU refuses to run")
    # cache limit
    c3 = ARM7(Memory())
    c3.CACHE_LIMIT = 64
    c3.mem.load(CODE, pack([T_NOP] * 500, True)[0])
    c3.add_stop(CODE + 1000)
    c3.set_pc(CODE, True)
    res = c3.run(1000)
    check(res.reason == "trap" and len(c3._cache) <= 64, "decode cache stays within CACHE_LIMIT (%d)" % len(c3._cache))


def test_memory_map():
    print("-- memory map, mirrors, hooks")
    mem = Memory(rom=bytes(range(256)) * 16)
    cpu = ARM7(mem)
    run_code([ldst(0, 0, 1)], regs={0: 0xABCD1234, 1: 0x02040010}, cpu=cpu)
    check(mem.u32(0x02000010) == 0xABCD1234, "EWRAM mirrors every 256 KB")
    run_code([ldst(0, 0, 1)], regs={0: 0x55667788, 1: 0x03FFFFFC}, cpu=cpu)
    check(mem.u32(0x03007FFC) == 0x55667788, "0x03FFFFFC is the IWRAM mirror of 0x03007FFC")
    run_code([ldst(1, 0, 1)], regs={1: 0x0A000004}, cpu=cpu)
    check(cpu.regs[0] == 0x07060504, "ROM mirror at 0x0A000000")
    run_code([ldst(1, 0, 1)], regs={1: 0x08100000}, cpu=cpu)
    check(cpu.regs[0] == ((0x08100002 >> 1) & 0xFFFF) << 16 | ((0x08100000 >> 1) & 0xFFFF),
          "reads past the ROM end give the open-bus pattern (%08X)" % cpu.regs[0])
    run_code([ldst(0, 0, 1)], regs={0: 0, 1: 0x08000000}, cpu=cpu)
    check(mem.u32(0x08000000) == 0x03020100, "CPU writes to ROM are ignored")
    run_code([ldst(0, 0, 1, B=1)], regs={0: 0x7C, 1: 0x05000011}, cpu=cpu)
    check(mem.u16(0x05000010) == 0x7C7C, "byte store to palette writes both halves of the halfword")
    run_code([ldst(0, 0, 1, B=1)], regs={0: 0x7C, 1: 0x07000011}, cpu=cpu)
    check(mem.u16(0x07000010) == 0, "byte store to OAM is ignored")
    run_code([ldst(0, 0, 1, B=1)], regs={0: 0x7C, 1: 0x06010001}, cpu=cpu)
    check(mem.u16(0x06010000) == 0, "byte store to OBJ VRAM is ignored")
    run_code([ldst(0, 0, 1)], regs={0: 0x12345678, 1: 0x06018000}, cpu=cpu)
    check(mem.u32(0x06010000) == 0x12345678, "VRAM 0x06018000 mirrors 0x06010000")
    run_code([ldst(0, 0, 1, B=1), hw(1, 1, 2, 1)], regs={0: 0xA5, 1: 0x0E000000}, cpu=cpu)
    check(cpu.regs[2] == 0xA5A5, "SRAM: 8-bit bus, a halfword read repeats the byte")
    # hooks
    log = []
    h = mem.add_read_hook(0x04000130, 0x04000132, lambda a, n: (log.append((a, n)), 0x3FE)[1])
    run_code([hw(1, 1, 0, 1)], regs={1: 0x04000130}, cpu=cpu)
    check(cpu.regs[0] == 0x3FE and log == [(0x04000130, 2)], "I/O read hook (KEYINPUT)")
    mem.remove_hook(h)
    wl = mem.record_writes(0x02000000, 0x02040000)
    run_code([ldst(0, 0, 1)], regs={0: 9, 1: 0x02040020}, cpu=cpu)
    check(wl == [(0x02000020, 4, 9)] and mem.u32(0x02000020) == 9, "write hook on EWRAM sees the canonical address")
    drop = mem.add_write_hook(0x02000100, 0x02000104, lambda a, n, v: True)
    run_code([ldst(0, 0, 1)], regs={0: 9, 1: 0x02000100}, cpu=cpu)
    check(mem.u32(0x02000100) == 0, "a write hook returning True drops the store")
    mem.remove_hook(drop)
    raises(lambda: mem.load(0x02000000, 5), ValueError, "Memory.load refuses an int")
    raises(lambda: mem.read_bytes(0x0203FFFE, 4), ValueError, "a host range must not cross a region end")


def test_dma():
    print("-- DMA")
    cpu = ARM7(Memory())
    mem = cpu.mem
    mem.load(DATA, bytes(range(64)))
    code = [ldst(0, 0, 3, 0xD4), ldst(0, 1, 3, 0xD8), ldst(0, 2, 3, 0xDC)]
    run_code(code, regs={0: DATA, 1: 0x03001000, 2: 0x84000000 | 8, 3: 0x04000000}, cpu=cpu)
    check(mem.read_bytes(0x03001000, 32) == bytes(range(32)) and not mem.u16(0x040000DE) & 0x8000,
          "DMA3 immediate, 32-bit x 8, enable bit cleared")
    run_code(code, regs={0: DATA + 2, 1: 0x03001100, 2: 0x81000000 | 4, 3: 0x04000000}, cpu=cpu)
    check(mem.read_bytes(0x03001100, 8) == bytes([2, 3]) * 4, "DMA3 16-bit with a fixed source (fill)")
    run_code(code, regs={0: DATA, 1: 0x03001206, 2: 0x80200000 | 4, 3: 0x04000000}, cpu=cpu)
    check(mem.read_bytes(0x03001200, 8) == bytes([6, 7, 4, 5, 2, 3, 0, 1]), "DMA3 16-bit, decrementing destination")
    run_code(code, regs={0: DATA, 1: 0x03001300, 2: 0x90000000 | 4, 3: 0x04000000}, cpu=cpu)
    check(mem.u32(0x03001300) == 0 and mem.u16(0x040000DE) & 0x8000, "VBlank-timed DMA is stored, not run")
    check(mem.dma_log[0] == (3, DATA, 0x03001000, 8, 4), "dma_log records transfers")
    code0 = [ldst(0, 0, 3, 0xB0), ldst(0, 1, 3, 0xB4), ldst(0, 2, 3, 0xB8)]
    run_code(code0, regs={0: DATA, 1: 0x03001400, 2: 0x84000000 | 2, 3: 0x04000000}, cpu=cpu)
    check(mem.read_bytes(0x03001400, 8) == bytes(range(8)), "DMA0 immediate")


# ------------------------------------------------------------------------------------------- BIOS references

def ref_lz77_compress(data, window=4096):
    out = bytearray([0x10]) + len(data).to_bytes(3, "little")
    heads = {}
    i = 0
    while i < len(data):
        fpos = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if i >= len(data):
                break
            best, bd = 0, 0
            for j in reversed(heads.get(bytes(data[i:i + 3]), [])[-64:]):
                d = i - j
                if d > window:
                    break
                n = 0
                while n < 18 and i + n < len(data) and data[j + n] == data[i + n]:
                    n += 1
                if n > best:
                    best, bd = n, d
            take = best if best >= 3 else 1
            if best >= 3:
                flags |= 0x80 >> bit
                v = ((best - 3) << 12) | (bd - 1)
                out += bytes([v >> 8, v & 0xFF])
            else:
                out.append(data[i])
            for k in range(i, i + take):
                heads.setdefault(bytes(data[k:k + 3]), []).append(k)
            i += take
        out[fpos] = flags
    return bytes(out)


def ref_lz77_decompress(src):
    size = int.from_bytes(src[1:4], "little")
    out, p = bytearray(), 4
    while len(out) < size:
        flags = src[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                v = (src[p] << 8) | src[p + 1]
                p += 2
                for _ in range((v >> 12) + 3):
                    out.append(out[-((v & 0xFFF) + 1)])
            else:
                out.append(src[p])
                p += 1
    return bytes(out[:size])


def ref_rl_compress(data):
    out = bytearray([0x30]) + len(data).to_bytes(3, "little")
    i = 0
    while i < len(data):
        run = 1
        while i + run < len(data) and run < 130 and data[i + run] == data[i]:
            run += 1
        if run >= 3:
            out += bytes([0x80 | (run - 3), data[i]])
            i += run
            continue
        j = i
        lit = bytearray()
        while j < len(data) and len(lit) < 128:
            if j + 2 < len(data) and data[j] == data[j + 1] == data[j + 2]:
                break
            lit.append(data[j])
            j += 1
        out += bytes([len(lit) - 1]) + lit
        i = j
    return bytes(out)


def ref_huff_compress(data, width):
    units = []
    for b in data:
        if width == 8:
            units.append(b)
        else:
            units += [b & 15, b >> 4]
    freq = {}
    for u in units:
        freq[u] = freq.get(u, 0) + 1
    if len(freq) == 1:
        freq[(units[0] + 1) % (1 << width)] = 0
    heap = [(f, i, ("leaf", u)) for i, (u, f) in enumerate(sorted(freq.items()))]
    heapq.heapify(heap)
    cnt = len(heap)
    while len(heap) > 1:
        f1, _i1, a = heapq.heappop(heap)
        f2, _i2, b = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, cnt, ("node", a, b)))
        cnt += 1
    root = heap[0][2]
    table = {0: None}
    nxt = 1
    queue = [(root, 0)]
    codes = {}
    paths = {id(root): ""}
    while queue:
        node, idx = queue.pop(0)
        pair = nxt
        nxt += 2
        off = ((5 + pair) - ((5 + idx) & ~1) - 2) // 2
        assert 0 <= off < 64
        flags = 0
        for k, child in enumerate(node[1:]):
            paths[id(child)] = paths[id(node)] + str(k)
            if child[0] == "leaf":
                flags |= 0x80 >> k
                table[pair + k] = child[1]
                codes[child[1]] = paths[id(child)]
            else:
                queue.append((child, pair + k))
        table[idx] = off | flags
    n = max(table) + 1
    tsize = (n + 1) // 2 - 1 + (1 if (n + 1) % 2 else 0)
    tbytes = bytearray((tsize + 1) * 2 - 1)
    for i, v in table.items():
        tbytes[i] = v
    bits = "".join(codes[u] for u in units)
    bits += "0" * (-len(bits) % 32)
    stream = b"".join(struct.pack("<I", int(bits[i:i + 32], 2)) for i in range(0, len(bits), 32))
    hdr = (len(data) << 8) | 0x20 | width
    return struct.pack("<I", hdr) + bytes([tsize]) + bytes(tbytes) + stream


def bios_call(cpu, num, regs, thumb=True):
    run_code([t_swi(num)] if thumb else [swi(num)], thumb=thumb, regs=regs, cpu=cpu)
    return cpu.regs


def test_bios():
    print("-- BIOS functions (Python HLE)")
    rnd = random.Random(99)
    cpu = ARM7(Memory())
    mem = cpu.mem
    r = bios_call(cpu, 6, {0: -7 & M, 1: 2})
    check((r[0], r[1], r[3]) == (-3 & M, -1 & M, 3), "Div -7/2 = -3 rem -1, |q| = 3")
    r = bios_call(cpu, 6, {0: 0x80000000, 1: M})
    check(r[0] == 0x80000000 and r[1] == 0, "Div -2^31 / -1 wraps")
    r = bios_call(cpu, 6, {0: 100, 1: 7}, thumb=False)
    check((r[0], r[1]) == (14, 2), "ARM SWI 0x060000 = Div")
    r = bios_call(cpu, 7, {0: 7, 1: 100})
    check((r[0], r[1]) == (14, 2), "DivArm swaps the operands")
    raises(lambda: bios_call(cpu, 6, {0: 5, 1: 0}), CpuError, "Div 5 / 0 is an error (the real BIOS hangs)")
    r = bios_call(cpu, 8, {0: 0xFFFFFFFF})
    check(r[0] == 0xFFFF, "Sqrt(FFFFFFFF) = FFFF")
    r = bios_call(cpu, 8, {0: 1000000})
    check(r[0] == 1000, "Sqrt(1000000)")
    r = bios_call(cpu, 9, {0: 0})
    check(r[0] == 0, "ArcTan(0) = 0")
    r = bios_call(cpu, 9, {0: 0x4000})
    check(abs(r[0] - 0x2000) <= 8, "ArcTan(1.0) ~ pi/4 = 0x2000 (%04X)" % r[0])
    worst = 0
    for x, y in [(0x100, 0), (0, 0x100), (-0x100, 0), (0, -0x100)] + [(rnd.randrange(-0x7FFF, 0x8000),
                                                                        rnd.randrange(-0x7FFF, 0x8000))
                                                                       for _ in range(300)]:
        if x == 0 and y == 0:
            continue
        r = bios_call(cpu, 0xA, {0: x & M, 1: y & M})
        want = int(round(math.atan2(y, x) * 0x8000 / math.pi)) & 0xFFFF
        d = min((r[0] - want) & 0xFFFF, (want - r[0]) & 0xFFFF)
        worst = max(worst, d)
    check(worst <= 0x10, "ArcTan2 over 300 random points within %d units of atan2 (worst %d)" % (0x10, worst))
    r = bios_call(cpu, 0xA, {0: 0, 1: 0x100})
    check(r[0] == 0x4000, "ArcTan2(0, +y) = 0x4000")
    r = bios_call(cpu, 0xA, {0: -0x100 & M, 1: 0})
    check(r[0] == 0x8000, "ArcTan2(-x, 0) = 0x8000")
    # CpuSet / CpuFastSet
    mem.load(DATA, bytes(range(64)))
    bios_call(cpu, 0xB, {0: DATA, 1: DATA + 0x100, 2: 5})
    check(mem.read_bytes(DATA + 0x100, 12) == bytes(range(10)) + b"\0\0", "CpuSet 16-bit copy x5")
    bios_call(cpu, 0xB, {0: DATA + 4, 1: DATA + 0x200, 2: 0x05000003})
    check(mem.read_bytes(DATA + 0x200, 16) == bytes([4, 5, 6, 7]) * 3 + bytes(4), "CpuSet 32-bit fill x3")
    bios_call(cpu, 0xC, {0: DATA, 1: DATA + 0x300, 2: 3})
    check(mem.read_bytes(DATA + 0x300, 36) == bytes(range(32)) + bytes(4), "CpuFastSet rounds 3 words up to 8")
    bios_call(cpu, 0xD, {})
    check(cpu.regs[0] == 0xBAAE187F, "GetBiosChecksum")
    # LZ77
    samples = [bytes(rnd.randrange(4) for _ in range(3000)), b"ABCDEFGH" * 300 + bytes(range(256)),
               bytes(rnd.getrandbits(8) for _ in range(777)), b"\x55" * 5000]
    long_rep = bytes(rnd.getrandbits(8) for _ in range(3000))
    samples.append(long_rep + long_rep[:500])            # a match 3000 bytes back
    ok_w = ok_v = True
    for data in samples:
        comp = ref_lz77_compress(data)
        if ref_lz77_decompress(comp) != data:
            ok_w = False
            continue
        rom = Memory(rom=comp)
        c = ARM7(rom)
        bios_call(c, 0x11, {0: 0x08000000, 1: 0x02000000})
        ok_w &= rom.read_bytes(0x02000000, len(data)) == data
        bios_call(c, 0x12, {0: 0x08000000, 1: 0x06000000})
        even = len(data) & ~1
        ok_v &= rom.read_bytes(0x06000000, even) == data[:even]
    check(ok_w, "LZ77UnCompWram matches the reference on %d samples (incl. a 3000-byte distance)" % len(samples))
    check(ok_v, "LZ77UnCompVram (halfword writes, into VRAM)")
    mem.load(DATA, struct.pack("<I", 0x20 << 8 | 0x30))
    raises(lambda: bios_call(cpu, 0x11, {0: DATA, 1: DATA + 0x100}), CpuError, "LZ77 refuses a non-LZ77 header")
    # RL
    ok = True
    for data in samples[:4] + [b"ab" * 100 + b"c" * 200 + bytes(range(200))]:
        comp = ref_rl_compress(data)
        m2 = Memory(rom=comp)
        c = ARM7(m2)
        bios_call(c, 0x14, {0: 0x08000000, 1: 0x02000000})
        ok &= m2.read_bytes(0x02000000, len(data)) == data
        bios_call(c, 0x15, {0: 0x08000000, 1: 0x06000000})
        ok &= m2.read_bytes(0x06000000, len(data) & ~1) == data[:len(data) & ~1]
    check(ok, "RLUnCompWram / RLUnCompVram against the reference encoder")
    # Huffman
    ok = True
    for width, data in ((8, bytes(rnd.choice(b"etaoinshrdlu") for _ in range(1000))),
                        (4, bytes(rnd.randrange(256) for _ in range(512))),
                        (8, b"\x07" * 64)):
        comp = ref_huff_compress(data, width)
        m2 = Memory(rom=comp)
        c = ARM7(m2)
        bios_call(c, 0x13, {0: 0x08000000, 1: 0x02000000})
        good = m2.read_bytes(0x02000000, len(data)) == data
        if not good:
            print("   huffman width %d mismatch" % width)
        ok &= good
    check(ok, "HuffUnComp (4- and 8-bit units) against the reference encoder")
    # Diff filters
    raw = bytes(rnd.getrandbits(8) for _ in range(64))
    deltas = bytes([raw[0]] + [(raw[i] - raw[i - 1]) & 0xFF for i in range(1, len(raw))])
    mem.load(DATA, struct.pack("<I", (len(raw) << 8) | 0x81) + deltas)
    bios_call(cpu, 0x16, {0: DATA, 1: DATA + 0x400})
    check(mem.read_bytes(DATA + 0x400, 64) == raw, "Diff8bitUnFilterWram")
    h = [rnd.getrandbits(16) for _ in range(16)]
    d16 = [h[0]] + [(h[i] - h[i - 1]) & 0xFFFF for i in range(1, 16)]
    mem.load(DATA, struct.pack("<I", (32 << 8) | 0x82) + struct.pack("<16H", *d16))
    bios_call(cpu, 0x18, {0: DATA, 1: DATA + 0x500})
    check(list(struct.unpack("<16H", mem.read_bytes(DATA + 0x500, 32))) == h, "Diff16bitUnFilter")
    # BitUnPack: 1 bit -> 4 bits, offset 1 added to non-zero units
    mem.load(DATA, bytes([0b10110001, 0xFF]) + bytes(2) + struct.pack("<HBBI", 2, 1, 4, 1))
    bios_call(cpu, 0x10, {0: DATA, 1: DATA + 0x600, 2: DATA + 4})
    check(mem.u32(DATA + 0x600) == 0x20220002 and mem.u32(DATA + 0x604) == 0x22222222,
          "BitUnPack 1->4 bits with offset (%08X)" % mem.u32(DATA + 0x600))
    # affine sets
    mem.load(DATA, struct.pack("<iihhhhH2x", 0x1000, 0x2000, 10, 20, 0x100, 0x200, 0))
    bios_call(cpu, 0xE, {0: DATA, 1: DATA + 0x700, 2: 1})
    pa, pb, pc, pd, x, y = struct.unpack("<4h2i", mem.read_bytes(DATA + 0x700, 16))
    check((pa, pb, pc, pd) == (0x100, 0, 0, 0x200) and x == 0x1000 - 0x100 * 10 and y == 0x2000 - 0x200 * 20,
          "BgAffineSet, angle 0")
    mem.load(DATA, struct.pack("<hhH2x", 0x100, 0x80, 0x4000))
    bios_call(cpu, 0xF, {0: DATA, 1: DATA + 0x800, 2: 1, 3: 2})
    check(struct.unpack("<4h", mem.read_bytes(DATA + 0x800, 8)) == (0, -0x100, 0x80, 0),
          "ObjAffineSet, 90 degrees")
    # hooks and unknown SWIs
    raises(lambda: bios_call(cpu, 0x2A, {}), CpuException, "SWI 2A (sound driver) has no Python function",
           ("code", EXC_SWI))
    cpu.swi_hooks[0x2A] = lambda c: c.regs.__setitem__(0, 0x1234)
    check(bios_call(cpu, 0x2A, {})[0] == 0x1234, "swi_hooks add a function")
    cpu.swi_hooks[0x06] = lambda c: c.regs.__setitem__(0, 77)
    check(bios_call(cpu, 0x06, {0: 10, 1: 2})[0] == 77, "swi_hooks override the Python BIOS")
    del cpu.swi_hooks[0x06]
    cpu.swi_hooks[0x05] = lambda c: c.stop()
    cpu.mem.load(CODE, pack([t_swi(5), t_i(0, 0, 1)], True)[0])
    cpu.set_pc(CODE, True)
    res = cpu.run(10)
    check(res.reason == "hook" and res.pc == CODE + 2 and res.steps == 1, "a SWI hook may stop the run after the SWI")
    del cpu.swi_hooks[0x05]
    cpu.swi_log = []
    bios_call(cpu, 0x8, {0: 4})
    check(cpu.swi_log == [(8, CODE)], "swi_log records SWIs")


def ref_arctan(i):
    """GBATEK's ArcTan, written out again here on C int32 arithmetic (i: the whole register, signed)."""
    def s32(v):
        return ((v & M) ^ 0x80000000) - 0x80000000
    i = s32(i)
    a = -(s32(i * i) >> 14)
    b = (s32(0xA9 * a) >> 14) + 0x390
    for c in (0x91C, 0xFB6, 0x16AA, 0x2081, 0x3651, 0xA2F9):
        b = (s32(b * a) >> 14) + c
    return s32(i * b) >> 16, a, b


def test_review_fixes():
    print("-- review fixes: KEYINPUT, ArcTan registers, empty PUSH, hook registers, BIOS budget, Div by 0, dma_log, "
          "Thumb BX H1, IRQ handlers, SRAM")
    # 1. KEYINPUT starts at 0x03FF (no key held), ignores CPU writes, the host can press keys, RamReset keeps it
    cpu = ARM7(Memory())
    mem = cpu.mem
    run_code([hw(1, 1, 0, 1)], regs={1: 0x04000130}, cpu=cpu)
    check(cpu.regs[0] == 0x3FF, "KEYINPUT reads 0x03FF (no key held) without any hook")
    run_code([hw(0, 1, 0, 1), hw(1, 1, 3, 1)], regs={0: 0, 1: 0x04000130}, cpu=cpu)
    check(cpu.regs[3] == 0x3FF, "a CPU STRH to KEYINPUT is ignored")
    run_code([ldst(0, 0, 1)], regs={0: 0, 1: 0x04000130}, cpu=cpu)
    check(mem.u16(0x04000130) == 0x3FF and mem.u16(0x04000132) == 0, "STR over KEYCNT: KEYINPUT kept, KEYCNT written")
    mem.w16h(0x04000130, 0x3FE)
    run_code([hw(1, 1, 0, 1)], regs={1: 0x04000130}, cpu=cpu)
    check(cpu.regs[0] == 0x3FE, "the host presses A with mem.w16h(0x04000130, 0x3FE)")
    bios_call(cpu, 1, {0: 0x80})
    check(mem.u16(0x04000130) == 0x3FE, "RegisterRamReset (I/O) keeps KEYINPUT")
    # 2. ArcTan / ArcTan2 use the whole registers
    for v in (0x4000, 0x14000, 0xFFFF4000, 0x7FFF, 0x12345678, 0x80000000):
        r = bios_call(cpu, 9, {0: v, 1: 0, 3: 0})
        want, a, b = ref_arctan(v)
        check((r[0], r[1], r[3]) == (want & M, a & M, b & M),
              "ArcTan(%08X) uses the whole register: r0 %08X, r1 / r3 = intermediates" % (v, r[0]))
    check(bios_call(cpu, 9, {0: 0x14000})[0] != bios_call(cpu, 9, {0: 0x4000})[0],
          "ArcTan(0x14000) differs from ArcTan(0x4000) (no 16-bit truncation)")
    r = bios_call(cpu, 0xA, {0: 0x10000, 1: 0x100})
    check(r[0] < 0x100 and r[3] == 0x170, "ArcTan2(0x10000, 0x100) is near 0 (%04X; x truncated to 0 would give "
          "0x4000), r3 = 0x170" % r[0])
    r = bios_call(cpu, 0xA, {0: 0, 1: 0x10000})
    check(r[0] == 0x4000, "ArcTan2(0, 0x10000) = 0x4000 (y = 0x10000 is not taken as 0)")
    worst = 0
    for x, y in ((0x10000, 0x10000), (-0x1F000, 0x10000), (0x18000, -0x1C000), (-0x1FFFF, -0x1F000),
                 (0x7FFF, 0x18000)):
        r = bios_call(cpu, 0xA, {0: x & M, 1: y & M})
        want = int(round(math.atan2(y, x) * 0x8000 / math.pi)) & 0xFFFF
        worst = max(worst, min((r[0] - want) & 0xFFFF, (want - r[0]) & 0xFFFF))
    check(worst <= 0x10, "ArcTan2 with coordinates past 16 bits (below 0x20000, where n << 14 still fits 32 bits) "
          "follows atan2 (worst %d units)" % worst)
    # 3. Thumb PUSH {} / STMIA r0!, {}: store PC + 6, the base moves by 0x40
    mem.load(DATA, bytes(0x100))
    run_code([T_NOP, t_push(0)], thumb=True, regs={13: DATA + 0x80}, cpu=cpu)
    check(mem.u32(DATA + 0x40) == CODE + 2 + 6 and cpu.regs[13] == DATA + 0x40,
          "Thumb PUSH {}: stores PC + 6 at sp - 0x40, sp -= 0x40 (%08X)" % mem.u32(DATA + 0x40))
    run_code([t_stmia(0, 0)], thumb=True, regs={0: DATA + 0x80}, cpu=cpu)
    check(mem.u32(DATA + 0x80) == CODE + 6 and cpu.regs[0] == DATA + 0xC0, "Thumb STMIA r0!, {}: PC + 6, base += 0x40")
    # 4. hooks must leave 32-bit registers in the original lists
    c = ARM7(Memory())
    c.mem.load(CODE, pack([T_NOP, t_io(0, 0, 0, 1, 0), T_NOP], True)[0])

    def go(hook, regs=None):
        c.pc_hooks.clear()
        c.flush_cache()
        c.add_pc_hook(CODE + 2, hook)
        c.regs[:] = [0] * 16
        c.regs[1] = 0x03001000
        c.regs[13] = 0x03007F00
        c.flags[:] = [0, 0, 0, 0]
        c.add_stop(CODE + 6)
        c.set_pc(CODE, True)
        return c.run(100)
    raises(lambda: go(lambda k: k.regs.__setitem__(0, -1)), CpuError, "a PC hook writing r0 = -1: CpuError")
    raises(lambda: go(lambda k: k.regs.__setitem__(3, 1 << 32)), CpuError, "a PC hook writing r3 = 2^32: CpuError")

    def replace(k):
        k.regs = [0] * 16
    raises(lambda: go(replace), CpuError, "a PC hook replacing cpu.regs: CpuError")
    c.regs = c._own[0]
    raises(lambda: go(lambda k: k.flags.__setitem__(2, 5)), CpuError, "a PC hook writing flag C = 5: CpuError")
    res = go(lambda k: k.regs.__setitem__(0, 0xDEADBEEF))
    check(res.reason == "trap" and c.mem.u32(0x03001000) == 0xDEADBEEF, "a hook writing a 32-bit value is fine")
    c.regs[0] = -5
    raises(lambda: c.run(10), CpuError, "run() refuses r0 = -5 set by the caller")
    c.regs[0] = 0
    c.swi_hooks[0x40] = lambda k: k.regs.__setitem__(2, "x")
    c.mem.load(CODE + 0x100, pack([t_swi(0x40)], True)[0])
    c.pc_hooks.clear()
    c.flush_cache()
    c.set_pc(CODE + 0x100, True)
    raises(lambda: c.run(10), CpuError, "a SWI hook writing r2 = 'x': CpuError")
    c.regs[2] = 0
    # 5. the Python BIOS work budget: garbage input raises StepLimit instead of running away
    raises(lambda: run_code([t_swi(0xB)], thumb=True, regs={0: DATA, 1: DATA + 0x1000, 2: 0x1FFFFF}, cpu=cpu,
                            steps=1000), StepLimit, "CpuSet of 0x1FFFFF units in a 1000-step run: StepLimit")
    raises(lambda: run_code([t_swi(0xC)], thumb=True, regs={0: DATA, 1: DATA + 0x1000, 2: 0x1FFFFF}, cpu=cpu,
                            steps=1000), StepLimit, "CpuFastSet likewise")
    raises(lambda: run_code([t_swi(0xE)], thumb=True, regs={0: DATA, 1: DATA + 0x1000, 2: M}, cpu=cpu),
           StepLimit, "BgAffineSet with count 0xFFFFFFFF: StepLimit (not 4 billion loops)")
    raises(lambda: run_code([t_swi(0xF)], thumb=True, regs={0: DATA, 1: DATA + 0x1000, 2: M, 3: 2}, cpu=cpu),
           StepLimit, "ObjAffineSet with count 0xFFFFFFFF: StepLimit")
    for num, hdr, name in ((0x11, 0x10, "LZ77UnCompWram"), (0x14, 0x30, "RLUnCompWram"),
                           (0x16, 0x81, "Diff8bitUnFilterWram"), (0x18, 0x82, "Diff16bitUnFilter")):
        mem.load(DATA, struct.pack("<I", 0xFFFFFF00 | hdr))
        raises(lambda: bios_call(cpu, num, {0: DATA, 1: DATA + 0x1000}), StepLimit,
               "%s with a 16 MB header size in a 10000-step run: StepLimit" % name)
    mem.load(DATA, struct.pack("<HBBI", 0xFFFF, 1, 32, 0))
    raises(lambda: run_code([t_swi(0x10)], thumb=True, regs={0: DATA + 0x100, 1: DATA + 0x1000, 2: DATA},
                            cpu=cpu, steps=1000), StepLimit, "BitUnPack of 64 KB, 1 -> 32 bits: StepLimit")
    # a Huffman tree with no leaf anywhere (every node 0: always another inner node)
    hm = Memory()
    hc = ARM7(hm)
    hm.load(DATA, struct.pack("<I", 0x100 << 8 | 0x28) + bytes([1, 0x00, 0x00, 0x00]) + bytes(64))
    t0 = time.perf_counter()
    raises(lambda: run_code([t_swi(0x13)], thumb=True, regs={0: DATA, 1: DATA + 0x10000}, cpu=hc, steps=3000),
           StepLimit, "HuffUnComp with a tree that never reaches a leaf: StepLimit")
    check(time.perf_counter() - t0 < 2, "... and it stops quickly")
    raises(lambda: cpu.run_call(_place(cpu, [t_swi(0xB), t_bx(LR)]), (DATA, DATA + 0x1000, 0x1FFFFF), max_steps=1000,
                        on_limit="return"), StepLimit, "the BIOS budget raises even with on_limit='return'")
    res = cpu.run_call(_place(cpu, [t_swi(0xB), t_bx(LR)]), (DATA, DATA + 0x1000, 900), max_steps=1000)
    check(res.reason == "trap", "CpuSet of 900 units fits a 1000-step run")
    # 6. Div by zero as the real BIOS: +-1 for |dividend| <= 1, otherwise it hangs (CpuError)
    for n, want in ((0, (1, 0, 1)), (1, (1, 1, 1)), (M, (M, M, 1))):
        r = bios_call(cpu, 6, {0: n, 1: 0, 3: 0x55})
        check((r[0], r[1], r[3]) == want, "Div %d / 0 = (r0, r1, r3) %s" % (arm7._s32(n), [hex(x) for x in want]))
    r = bios_call(cpu, 7, {0: 0, 1: M})
    check((r[0], r[1], r[3]) == (M, M, 1), "DivArm -1 / 0 likewise")
    raises(lambda: bios_call(cpu, 6, {0: 2, 1: 0}), CpuError, "Div 2 / 0: the real BIOS hangs, CpuError")
    raises(lambda: bios_call(cpu, 6, {0: -7 & M, 1: 0}), CpuError, "Div -7 / 0: CpuError")
    # 7. dma_log keeps the last Memory.DMA_LOG_LIMIT transfers
    dm = Memory()
    for i in range(Memory.DMA_LOG_LIMIT + 10):
        dm.bus_write(0x040000D4, 4, DATA)
        dm.bus_write(0x040000D8, 4, DATA + 0x100)
        dm.bus_write(0x040000DC, 4, 0x80000000 | (i % 4 + 1))
    check(len(dm.dma_log) == Memory.DMA_LOG_LIMIT and dm.dma_log[-1] == (3, DATA, DATA + 0x100, 2, 2)
          and dm.dma_log[0][3] == (10 % 4) + 1, "dma_log keeps the last %d transfers" % Memory.DMA_LOG_LIMIT)
    # 8. Thumb BX with H1 set runs as BX
    c3 = ARM7(Memory())
    c3.mem.load(CODE, pack([0x4780 | (1 << 3)], True)[0])
    c3.mem.load(CODE + 0x40, struct.pack("<I", NOP))
    c3.regs[1] = CODE + 0x40
    c3.regs[14] = 0x1234
    c3.add_stop(CODE + 0x40)
    c3.set_pc(CODE, True)
    res = c3.run(5)
    check(res.reason == "trap" and not c3.thumb and c3.regs[14] == 0x1234,
          "Thumb 0x4788 (BX r1 with H1 set) is a plain BX to ARM, lr untouched")
    # 9a. an IRQ handler needs IRQ mode: MRS SPSR in System mode is a CpuError, in IRQ mode it works
    c4 = ARM7(Memory())
    c4.mem.load(CODE, struct.pack("<II", mrs(0, spsr=1), bx(LR)))
    raises(lambda: c4.run_call(CODE), CpuError, "run_call of a handler reading the SPSR in System mode: CpuError")
    c4.cpsr = (c4.cpsr & ~0x1F) | MODE_IRQ
    c4.spsr = 0x6000001F
    res = c4.run_call(CODE)
    check(res.r0 == 0x6000001F and c4.mode == MODE_IRQ, "... after switching to IRQ mode it reads the SPSR")
    # 9b. SRAM wide accesses keep the exact address (8-bit bus)
    sm = ARM7(Memory())
    run_code([ldst(0, 0, 1)], regs={0: 0x11223344, 1: 0x0E000001}, cpu=sm)
    check(sm.mem.read_bytes(0x0E000000, 4) == b"\x00\x33\x00\x00",
          "SRAM STR at +1: one byte, the value rotated right by 8 (0x33)")
    run_code([ldst(0, 0, 1)], regs={0: 0x11223344, 1: 0x0E000010}, cpu=sm)
    check(sm.mem.read_bytes(0x0E000010, 4) == b"\x44\x00\x00\x00", "SRAM STR at +0: the low byte only")
    run_code([hw(0, 1, 0, 1)], regs={0: 0xBBAA, 1: 0x0E000023}, cpu=sm)
    check(sm.mem.read_bytes(0x0E000022, 2) == b"\x00\xBB", "SRAM STRH at an odd address: the high byte there")
    sm.mem.load(0x0E000030, b"\x10\x20\x30\x40")
    run_code([ldst(1, 0, 1), hw(1, 1, 2, 3)], regs={1: 0x0E000032, 3: 0x0E000031}, cpu=sm)
    check(sm.regs[0] == 0x30303030, "SRAM LDR at +2 reads the byte there repeated (%08X)" % sm.regs[0])
    check(sm.regs[2] == 0x20000020, "SRAM LDRH at +1: byte there repeated, then the odd-address rotation (%08X)"
          % sm.regs[2])
    run_code([ldst(1, 0, 1, B=1)], regs={1: 0x0E000033}, cpu=sm)
    check(sm.regs[0] == 0x40, "SRAM LDRB")


def test_review_fixes_2():
    print("-- review fixes 2: RamReset I/O, BIOS budget (pc, steps, floor, direct calls, Huffman), conditional "
          "undefined, bitmap-mode VRAM, ArcTan2 -2^31, ROM tail, MidiKey2Freq")
    # 1. RegisterRamReset: KEYINPUT survives every flag combination; KEYCNT is not a serial register
    io_vals = {0x130: 0x3FE, 0x132: 0x4321, 0x128: 0x1111, 0x134: 0x2222, 0x140: 0x5555, 0x80: 0x3333, 0x0: 0x4444}
    want_cleared = {0x20: {0x128, 0x134, 0x140}, 0x80: {0x132, 0x0}, 0xA0: {0x128, 0x134, 0x140, 0x132, 0x0},
                    0xFE: {0x128, 0x134, 0x140, 0x132, 0x0, 0x80}, 0xFF: {0x128, 0x134, 0x140, 0x132, 0x0, 0x80}}
    for flags, cleared in want_cleared.items():
        for how in ("direct", "SWI"):
            mem = Memory(rom=bytes(64))
            cpu = ARM7(mem)
            for o, v in io_vals.items():
                mem.w16h(0x04000000 + o, v)
            mem.w32h(0x03007FF0, 0xCAFEBABE)
            mem.w32h(0x02000000, 0x12345678)
            if how == "direct":
                cpu.regs[0] = flags
                arm7.BIOS_HLE[1](cpu)
            else:
                run_code([t_swi(1)], thumb=True, regs={0: flags}, cpu=cpu, at=0x08000000)
            got = {o: mem.u16(0x04000000 + o) for o in io_vals}
            want = {o: (0 if o in cleared else v) for o, v in io_vals.items()}
            want[0x0] = 0x0080                              # DISPCNT: forced blank, whatever r0 is
            if flags & 0x20:
                want[0x134] = 0x8000                        # RCNT: general-purpose mode
            ram_ok = (mem.u32(0x03007FF0) == 0xCAFEBABE
                      and mem.u32(0x02000000) == (0 if flags & 1 else 0x12345678))
            check(got == want and ram_ok, "RegisterRamReset r0 = %02X (%s): KEYINPUT kept, the right registers cleared "
                  "(%s)" % (flags, how, {hex(o): hex(v) for o, v in got.items() if want[o] != v}))
    # 2. a BIOS budget StepLimit names the SWI's address and the instructions run before it
    cpu = ARM7(Memory())
    before = cpu.steps
    try:
        run_code([T_NOP, T_NOP, t_swi(0xB), T_NOP], thumb=True, regs={0: DATA, 1: DATA + 0x1000, 2: 0x1FFFFF},
                 cpu=cpu, steps=1000)
        check(False, "CpuSet of 0x1FFFFF units: StepLimit")
    except StepLimit as e:
        check(e.pc == CODE + 4 and e.steps == 2 and cpu.steps - before == 2 and cpu.pc == CODE + 4,
              "BIOS budget StepLimit: pc = the SWI (%08X), steps = 2 (%r), cpu.steps += 2" % (e.pc, e.steps))
    # 3. BIOS_HLE functions called directly get their own budget
    cpu = ARM7(Memory())
    cpu.mem.load(DATA, bytes(range(16)))
    cpu.regs[0:3] = [DATA, DATA + 0x100, 5]
    arm7.BIOS_HLE[0x0B](cpu)
    check(cpu.mem.read_bytes(DATA + 0x100, 10) == bytes(range(10)), "a direct BIOS_HLE[0x0B](cpu) call copies")
    cpu.regs[2] = 0x8000
    arm7.BIOS_HLE[0x0B](cpu)
    arm7.BIOS_HLE[0x0B](cpu)
    check(True, "repeated direct calls each get a fresh budget")
    cpu.pc = 0x08001234
    cpu.regs[2] = 0x1FFFFF
    raises(lambda: arm7.BIOS_HLE[0x0B](cpu), StepLimit, "a direct call with garbage input: StepLimit",
           ("pc", 0x08001234))
    check(cpu._bios_left == 0 and cpu._depth == 0, "... and the CPU's budget state is left as it was")
    cpu.regs[0:2] = [9, 0]
    try:
        arm7.BIOS_HLE[6](cpu)
        check(False, "direct Div 9 / 0: CpuError")
    except CpuError as e:
        check("08001234" in str(e), "a direct Div 9 / 0 error names cpu.pc (%s)" % e)
    # inside a hook a direct call uses the run's budget; the run fills in the steps
    hc = ARM7(Memory())
    hc.mem.load(CODE, pack([T_NOP, T_NOP, T_NOP], True)[0])
    hc.regs[0:3] = [DATA, DATA + 0x1000, 0x1FFFFF]
    hc.add_pc_hook(CODE + 2, lambda k: arm7.BIOS_HLE[0x0B](k))
    hc.add_stop(CODE + 6)
    hc.set_pc(CODE, True)
    try:
        hc.run(100)
        check(False, "a hook's direct CpuSet of 0x1FFFFF: StepLimit")
    except StepLimit as e:
        check(e.steps == 1 and e.pc == CODE + 2, "a hook's direct BIOS call: StepLimit at the hook's PC after 1 step "
              "(%r, %08X)" % (e.steps, e.pc))
    # 4. the budget floor: ordinary BIOS calls fit short chunked runs; a leafless Huffman tree still stops quickly
    cpu = ARM7(Memory())
    _c, res = run_code([t_swi(0xC)], thumb=True, regs={0: DATA, 1: DATA + 0x20000, 2: 0x8000}, cpu=cpu, steps=5)
    check(res.reason == "trap", "CpuFastSet of 128 KB in a 5-step run (budget floor %X units)" % arm7.BIOS_BUDGET_FLOOR)
    comp = ref_lz77_compress(bytes(range(256)) * 64)
    cpu.mem.load(DATA, comp)
    _c, res = run_code([t_swi(0x11)], thumb=True, regs={0: DATA, 1: DATA + 0x10000}, cpu=cpu, steps=3)
    check(res.reason == "trap" and cpu.mem.read_bytes(DATA + 0x10000, 0x4000) == bytes(range(256)) * 64,
          "LZ77UnCompWram of 16 KB in a 3-step run")
    for steps in (10, 1000000):
        hm = Memory()
        hm.load(DATA, struct.pack("<I", 0x100 << 8 | 0x28) + bytes([1, 0x00, 0x00, 0x00]) + bytes(64))
        t0 = time.perf_counter()
        raises(lambda: run_code([t_swi(0x13)], thumb=True, regs={0: DATA, 1: DATA + 0x10000}, cpu=ARM7(hm),
                                steps=steps), StepLimit, "leafless Huffman tree, max_steps %d: StepLimit" % steps)
        dt = time.perf_counter() - t0
        check(dt < 2, "... in %.2f s (charged per bitstream bit)" % dt)
    # 5. undefined / coprocessor instructions trap only when their condition passes
    for w, what in ((0x0E000000, "coprocessor"), (0x07F000F0, "undefined space"), (0x01C000D0, "LDRD"),
                    (0x00400090, "multiply-space undefined"), (0x0E000010, "MCR")):
        def z(v):
            return lambda c: c.flags.__setitem__(1, v)
        _c, res = run_code([w], setup=z(0))
        check(res.reason == "trap", "EQ %s (%08X) with Z clear: skipped, no trap" % (what, w))
        raises(lambda: run_code([w], setup=z(1)), CpuException, "EQ %s with Z set: undefined" % what,
               ("code", EXC_UND))
    # 6. byte stores to VRAM 0x10000-0x13FFF are BG VRAM in the bitmap modes 3-5
    for mode, addr, dup in ((0, 0x06012000, False), (3, 0x06012000, True), (4, 0x06010001, True),
                            (5, 0x06013FFF, True), (3, 0x06014000, False), (1, 0x06013FFE, False)):
        cpu = ARM7(Memory())
        cpu.mem.w16h(0x04000000, mode)
        run_code([ldst(0, 0, 1, B=1)], regs={0: 0xA7, 1: addr}, cpu=cpu)
        got = cpu.mem.u16(addr & ~1)
        check(got == (0xA7A7 if dup else 0), "mode %d byte store at %08X: %s (%04X)"
              % (mode, addr, "duplicated (BG VRAM)" if dup else "dropped (OBJ VRAM)", got))
    # 7. ArcTan2 with -2^31: -x wraps in 32 bits as the BIOS's RSB
    cpu = ARM7(Memory())
    check(bios_call(cpu, 0xA, {0: 0x80000000, 1: 1})[0] == 0x4000, "ArcTan2(x = -2^31, y = 1): -x wraps, 0x4000")
    check(bios_call(cpu, 0xA, {0: 1, 1: 0x80000000})[0] == 0, "ArcTan2(x = 1, y = -2^31): -y wraps, 0")
    # ROM: the padding after a ROM whose size is not a multiple of 4 reads open bus
    for tail, want32, want8, want16 in ((b"\x11\x22\x33", 0x08332211, 0x08, 0x0833), (b"\x11\x22", 0x08012211, 0x08,
                                                                                         0x0801)):
        rm = Memory(rom=bytes(0x1000) + tail)
        _c, _r = run_code([ldst(1, 0, 3), ldst(1, 1, 3, 3, B=1), hw(1, 1, 2, 3, 2)], regs={3: 0x08001000},
                          cpu=ARM7(rm))
        got = (_c.regs[0], _c.regs[1], _c.regs[2])
        check(got == (want32, want8, want16), "ROM of 0x%X bytes: LDR / LDRB +3 / LDRH +2 at its end read open bus in "
              "the padding (%s)" % (0x1000 + len(tail), [hex(v) for v in got]))
    # MidiKey2Freq (floating point): key 168 is one octave under 180, so half the sample frequency
    cpu = ARM7(Memory())
    cpu.mem.w32h(DATA + 4, 0x10000)
    check(bios_call(cpu, 0x1F, {0: DATA, 1: 168, 2: 0})[0] == 0x8000, "MidiKey2Freq(key 168) = frequency / 2")


def test_review_fixes_3():
    print("-- review fixes 3: RamReset DISPCNT / RCNT, ROM padding fetch, CpuSet from the BIOS area, Huffman budget, "
          "IF acknowledge")
    # 1. RegisterRamReset: DISPCNT = 0x0080 whatever r0 is; bit 5 sets RCNT = 0x8000
    for flags, want_rcnt in ((0x00, 0x2222), (0x20, 0x8000), (0x80, 0x2222), (0x01, 0x2222)):
        mem = Memory(rom=bytes(64))
        cpu = ARM7(mem)
        mem.w16h(0x04000000, 0x1F43)
        mem.w16h(0x04000134, 0x2222)
        mem.w16h(0x04000136, 0x3333)
        cpu.regs[0] = flags
        arm7.BIOS_HLE[1](cpu)
        got = (mem.u16(0x04000000), mem.u16(0x04000134), mem.u16(0x04000136))
        check(got == (0x0080, want_rcnt, 0 if flags & 0x20 else 0x3333), "RegisterRamReset r0 = %02X: DISPCNT 0080, "
              "RCNT %04X (%s)" % (flags, want_rcnt, [hex(v) for v in got]))
    # 2. instruction fetch from the ROM's padding bytes reads the open-bus pattern (address / 2), as data reads do
    rm = Memory(rom=bytes(0x1000) + pack([T_NOP], True)[0])            # 0x1002 bytes: 0x08001002 is padding
    check(rm.fetch(0x08001002, 2) == (0x0801, 0x08001002), "Thumb fetch at 08001002 (padding): 0801 = address / 2")
    check(rm.fetch(0x08001000, 4) == (0x080146C0, 0x08001000), "ARM fetch at 08001000: the ROM halfword, then open "
          "bus 0801")
    check(rm.fetch(0x08001002, 2)[0] == rm.r16(0x08001002), "... the same value as a data read there")
    # executed: 0801 is LSR r1, r0, #32 (r1 = 0, C = bit 31 of r0); the zero padding would be MOVS r0, r0
    c = ARM7(rm)
    c.regs[0:2] = [0x80000000, 5]
    c.add_stop(0x08001004)
    c.set_pc(0x08001000, True)
    res = c.run(10)
    check(res.reason == "trap" and c.regs[1] == 0 and c.flags[2] == 1, "Thumb code running into the padding executes "
          "the open-bus halfword (LSR r1, r0, #32: r1 = %X, C = %d)" % (c.regs[1], c.flags[2]))
    # 3. CpuSet / CpuFastSet do nothing when the source starts or ends in the BIOS area
    bios = bytes(range(256)) * 64
    for num, ctl, what in ((0xB, 4, "CpuSet 16-bit"), (0xB, 0x04000004, "CpuSet 32-bit"),
                           (0xB, 0x05000004, "CpuSet 32-bit fill"), (0xC, 8, "CpuFastSet"),
                           (0xC, 0x01000008, "CpuFastSet fill"), (0xB, 0x1FFFFF, "CpuSet of 0x1FFFFF units"),
                           (0xC, 0x1FFFFF, "CpuFastSet of 0x1FFFFF words")):
        for src, where in ((0x100, "starts"), (0x3FFC, "starts (last word)"), (0xFFFFFFFC, "ends (wrapping)")):
            if src == 0xFFFFFFFC and ctl & 0x1FFFFF > 8:
                continue                                    # a huge count from there ends well past the BIOS
            cpu = ARM7(Memory(bios=bios))
            cpu.mem.load(DATA + 0x1000, b"\xAA" * 64)
            _c, res = run_code([t_swi(num)], thumb=True, regs={0: src, 1: DATA + 0x1000, 2: ctl}, cpu=cpu, steps=10)
            check(res.reason == "trap" and cpu.mem.read_bytes(DATA + 0x1000, 64) == b"\xAA" * 64,
                  "%s, source %08X %s in the BIOS area: nothing copied, no fault" % (what, src, where))
    cpu = ARM7(Memory(bios=bios))
    cpu.mem.load(0x02010000, bytes(range(32)))
    bios_call(cpu, 0xB, {0: 0x02010000, 1: DATA + 0x1000, 2: 0x04000008})
    bios_call(cpu, 0xC, {0: 0x02010000, 1: DATA + 0x2000, 2: 8})
    check(cpu.mem.read_bytes(DATA + 0x1000, 32) == bytes(range(32)) == cpu.mem.read_bytes(DATA + 0x2000, 32),
          "... a source outside it still copies")
    # 4. HuffUnComp: valid data filling all 256 KB of EWRAM fits the budget floor; a leafless tree still stops fast
    rnd = random.Random(13)
    data = bytes(rnd.choice(b"0123456789ABCDEF") for _ in range(0x40000))
    comp = ref_huff_compress(data, 8)
    stream_bits = (len(comp) - 4 - (comp[4] + 1) * 2) * 8
    check(len(data) + stream_bits > arm7.BIOS_BUDGET_FLOOR, "the 256 KB test data: %d output bytes + %d bitstream "
          "bits > the floor (a per-bit charge alone would not fit)" % (len(data), stream_bits))
    hm = Memory(rom=comp)
    t0 = time.perf_counter()
    _c, res = run_code([t_swi(0x13)], thumb=True, regs={0: 0x08000000, 1: 0x02000000}, cpu=ARM7(hm), steps=5)
    dt = time.perf_counter() - t0
    check(res.reason == "trap" and hm.read_bytes(0x02000000, 0x40000) == data, "HuffUnComp of 256 KB (16 symbols, "
          "8-bit units) into all of EWRAM in a 5-step run: fits the floor, output right (%.2f s)" % dt)
    for size in (0x100, 0x40000, 0xFFFFFF):
        hm = Memory()
        hm.load(DATA, struct.pack("<I", size << 8 | 0x28) + bytes([1, 0x00, 0x00, 0x00]) + bytes(64))
        t0 = time.perf_counter()
        raises(lambda: run_code([t_swi(0x13)], thumb=True, regs={0: DATA, 1: DATA + 0x10000}, cpu=ARM7(hm), steps=10),
               StepLimit, "leafless Huffman tree, header size %X: StepLimit" % size)
        check(time.perf_counter() - t0 < 2, "... in %.2f s" % (time.perf_counter() - t0))
    # 5. IF (0x04000202): a CPU write of 1 clears the bit (acknowledge), 0 leaves it; host writes set it
    for words, regs, want, what in (
            ([hw(0, 1, 0, 1, 2)], {0: 0x0005}, (0x0000, 0x00FA), "STRH 0005"),
            ([hw(0, 1, 0, 1, 2)], {0: 0x0000}, (0x0000, 0x00FF), "STRH 0000"),
            ([ldst(0, 0, 1)], {0: 0x00811234}, (0x1234, 0x007E), "STR (IE 1234, IF 0081)"),
            ([ldst(0, 0, 1, 3, B=1)], {0: 0x00}, (0x0000, 0x00FF), "STRB 00 to 0203"),
            ([ldst(0, 0, 1, 2, B=1)], {0: 0xF0}, (0x0000, 0x000F), "STRB F0 to 0202")):
        mem = Memory()
        mem.w16h(0x04000202, 0x00FF)
        if what == "STRH 0005":
            check(mem.u16(0x04000202) == 0x00FF, "host write sets IF")
        run_code(words, regs={**regs, 1: 0x04000200}, cpu=ARM7(mem))
        got = (mem.u16(0x04000200), mem.u16(0x04000202))
        check(got == want, "IF %s over IF 00FF: IE %04X, IF %04X (%s)" % (what, want[0], want[1],
                                                                        [hex(v) for v in got]))
    mem = Memory()
    mem.w16h(0x04000202, 0x0300)
    run_code([ldst(0, 0, 1, 3, B=1)], regs={0: 0x01, 1: 0x04000200}, cpu=ARM7(mem))
    check(mem.u16(0x04000202) == 0x0200, "STRB 01 to 0203 clears IF bit 8 only (%04X)" % mem.u16(0x04000202))


def _place(cpu, words, at=CODE + 0x800):
    cpu.mem.load(at, pack(words, True)[0])
    return at | 1


# ------------------------------------------------------------------------------------------- ROM smoke test

def find_rom():
    path = os.path.join(REPO, "Castlevania - Circle of the Moon (USA).zip")
    if not os.path.isfile(path):
        return None
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".gba")]
        if not names:
            return None
        return z.read(names[0])


def test_rom_smoke(rom):
    print("-- smoke test on the player's Circle of the Moon ROM")
    if rom[0xA0:0xB0] != b"DRACULA AGB1AAME":
        print("   (not the USA ROM: %r) skipped" % rom[0xA0:0xB0])
        return
    rnd = random.Random(7)
    mem = Memory(rom=rom)
    cpu = ARM7(mem)
    # 1. the cartridge start-up code (ARM): IRQ / System stacks set with MSR, the interrupt vector stored, then
    #    "mov lr, pc; bx r1" into AgbMain (Thumb). Addresses come from the start-up code's own literal pool.
    agb = struct.unpack_from("<I", rom, 0x220)[0]
    intr = 0x08000000 + 0xDC + 8 + 0x18                       # adr r0, intr_main
    cpu.add_stop(agb)
    cpu.set_pc(0x08000000, False)
    res = cpu.run(1000)
    cpu.remove_stop(agb)
    check(res.reason == "trap" and cpu.thumb and res.pc == agb & ~1, "start-up code reaches AgbMain %08X in Thumb "
          "state (%d instructions)" % (agb, res.steps))
    check(cpu.mode == MODE_SYS and cpu.regs[13] == 0x03007E00 and cpu._banked[MODE_IRQ][0] == 0x03007FA0,
          "System sp 03007E00, IRQ sp 03007FA0 (set through MSR mode switches)")
    check(mem.u32(0x03007FFC) == intr, "interrupt vector 03007FFC = intr_main %08X" % intr)
    # 2. AgbMain: initialisation (CpuSet, DMA3 copies, the IWRAM code copy) until it waits for the first VBlank
    #    interrupt (never raised here). VCOUNT counts up on every read; KEYINPUT reads "no key pressed" (0x03FF,
    #    the Memory default).
    vc = [0]

    def vcount(_a, _n):
        vc[0] = (vc[0] + 1) % 228
        return vc[0]
    mem.add_read_hook(0x04000006, 0x04000008, vcount)
    cpu.swi_log = []
    t0 = time.perf_counter()
    res = cpu.run(3000000, on_limit="return")
    dt = time.perf_counter() - t0
    print("   AgbMain: %d instructions in %.2f s = %.2f M instructions/s (game code, hooks on I/O)"
          % (res.steps, dt, res.steps / dt / 1e6))
    check(any(n == 0x0B for n, _pc in cpu.swi_log), "the game called the BIOS CpuSet (SWI 0B) %d time(s)"
          % sum(1 for n, _pc in cpu.swi_log if n == 0x0B))
    check((3, 0x080C39A8, 0x03000000, 0x20A, 4) in mem.dma_log,
          "DMA3 copied ROM 0xC39A8-0xC41D0 to IWRAM 0x03000000 (the IWRAM code of the research notes)")
    check(mem.read_bytes(0x03000000, 0xC41D0 - 0xC39A8) == rom[0xC39A8:0xC41D0], "IWRAM holds that copy")
    # 3. libgcc's Thumb __udivsi3 / __umodsi3 from the ROM, found by their opening instructions
    # cmp r1, #0; beq Ldiv0; mov r3, #1 and then: mov r2, #0; push {r4} (udiv) / cmp r0, r1; bcs; mov pc, lr (umod)
    head = re.escape(bytes.fromhex("0029")) + b"."
    m1 = re.search(head + re.escape(bytes.fromhex("d00123002210b4")), rom, re.S)
    m2 = re.search(head + re.escape(bytes.fromhex("d00123884200d2f746")), rom, re.S)
    if m1 and m2:
        udiv, umod = 0x08000001 + m1.start(), 0x08000001 + m2.start()
        pairs = [(100, 7), (0xFFFFFFFF, 1), (0xFFFFFFFF, 0xFFFFFFFF), (0x80000000, 3), (5, 10), (0, 9)]
        pairs += [(rnd.getrandbits(32), rnd.getrandbits(rnd.choice((4, 12, 20, 32))) or 1) for _ in range(300)]
        bad = 0
        steps = 0
        t0 = time.perf_counter()
        for a, b in pairs:
            q = cpu.run_call(udiv, (a, b), sp=0x03007E00)
            r_ = cpu.run_call(umod, (a, b), sp=0x03007E00)
            steps += q.steps + r_.steps
            if q.r0 != a // b or r_.r0 != a % b:
                bad += 1
        dt = time.perf_counter() - t0
        check(bad == 0, "ROM __udivsi3 (%08X) / __umodsi3 (%08X) on %d pairs: quotient and remainder right "
              "(%d instructions, %.2f M/s)" % (udiv, umod, len(pairs), steps, steps / dt / 1e6))
    else:
        check(False, "libgcc __udivsi3 / __umodsi3 found in the ROM")
    # 4. the game's own Thumb BIOS wrappers ("swi n; bx lr")
    wrappers = {}
    for m in re.finditer(b"[" + bytes([6, 8, 11, 17]) + b"]" + re.escape(bytes.fromhex("df7047")), rom):
        if m.start() % 2 == 0:
            wrappers.setdefault(rom[m.start()], 0x08000001 + m.start())
    check(sorted(wrappers) == [0x06, 0x08, 0x0B, 0x11], "Thumb wrappers for Div, Sqrt, CpuSet, LZ77UnCompWram found")
    if 0x06 in wrappers:
        res = cpu.run_call(wrappers[0x06], (-1000 & M, 7))
        check(res.r0 == -142 & M and res.r1 == -6 & M, "ROM Div wrapper: -1000 / 7 = -142 rem -6")
    if 0x08 in wrappers:
        check(cpu.run_call(wrappers[0x08], (144 * 144 + 5,)).r0 == 144, "ROM Sqrt wrapper")
    if 0x11 in wrappers:
        data = bytes(rnd.randrange(8) for _ in range(2000))
        comp = ref_lz77_compress(data)
        mem.load(0x02030000, comp)
        cpu.run_call(wrappers[0x11], (0x02030000, 0x02038000))
        check(mem.read_bytes(0x02038000, len(data)) == data, "ROM LZ77UnCompWram wrapper")


def bench():
    print("-- speed")
    cpu = ARM7(Memory())
    # Thumb: a checksum loop over the 256 KB of EWRAM (load, rotate, add, add, compare, branch)
    loop = [t_i(0, 0, 0), t_i(0, 1, 0), t_i(0, 3, 1), t_sh(0, 3, 3, 18),       # r3 = 0x40000
            t_ro(2, 1, 4, 2), t_alu(7, 0, 5), t_as(0, 0, 2), t_as(1, 1, 4, imm=1), t_alu(10, 1, 3),
            t_bc(11, -7 & 0xFF), t_bx(LR)]
    cpu.mem.load(CODE, pack(loop, True)[0])
    cpu.regs[4] = DATA
    cpu.regs[5] = 3
    t0 = time.perf_counter()
    res = cpu.run_call(CODE + 1, max_steps=5000000)
    dt = time.perf_counter() - t0
    print("   Thumb loop: %d instructions in %.2f s = %.2f M instructions/s" % (res.steps, dt, res.steps / dt / 1e6))
    # ARM: the same in ARM state with conditional execution and shifted operands
    loop = [dp(MOV, 0, 0, I(0)), dp(MOV, 1, 0, I(0)), dp(MOV, 3, 0, I(0x40000)),
            ldst(1, 2, 4, Rg(1), reg=True), dp(ADD, 0, 2, Rg(0, ROR, 3)), dp(EOR, 0, 0, Rg(2, LSL, 1), s=1),
            dp(ADD, 0, 0, I(1), cond=0), dp(ADD, 1, 1, I(4)), dp(CMP, 0, 1, Rg(3), s=1), b_(-8 & 0xFFFFFF, cond=11),
            bx(LR)]
    cpu.mem.load(CODE + 0x100, pack(loop, False)[0])
    t0 = time.perf_counter()
    res = cpu.run_call(CODE + 0x100, max_steps=5000000)
    dt = time.perf_counter() - t0
    print("   ARM loop:   %d instructions in %.2f s = %.2f M instructions/s" % (res.steps, dt, res.steps / dt / 1e6))


def main():
    t0 = time.perf_counter()
    test_flags_known_answers()
    test_shifter_known_answers()
    test_dp_differential()
    test_conditions()
    test_multiply()
    test_load_store()
    test_ldm_stm()
    test_branches_interworking()
    test_thumb_formats()
    test_modes_psr()
    test_exceptions()
    test_hooks_and_cache()
    test_memory_map()
    test_dma()
    test_bios()
    test_review_fixes()
    test_review_fixes_2()
    test_review_fixes_3()
    rom = find_rom()
    if rom is None:
        print("-- ROM smoke test skipped (no 'Castlevania - Circle of the Moon (USA).zip' in the repository root)")
    else:
        test_rom_smoke(rom)
    if "--bench" in sys.argv:
        bench()
    print("%d failure(s), %.1f s" % (len(FAILS), time.perf_counter() - t0))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
