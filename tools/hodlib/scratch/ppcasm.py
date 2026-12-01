"""A small PowerPC assembler for Xbox 360 guest code (FROM_SCRATCH_ENEMY_DESIGN.md P0.4).

The Xbox 360 ABI as the game's own code uses it: integer arguments in r3-r10, floats in f1.., results in r3 / f1;
prologue `mflr r12; stw r12,-8(r1)`, non-volatile registers saved with 64-bit `std` below the entry stack pointer,
then `stwu r1,-N(r1)` with N a multiple of 16 that leaves the callee argument homes (+0x10..+0x4F) free; 32-bit
pointers; no TOC; r2 and r13 are never touched. Vtables hold raw code addresses.

A Module collects functions (each a list of instructions with local labels) and data (read-only and writable
blobs with symbols). link() lays it all out at the image base, resolves branches and address halves, and gives back
the bytes of each section plus a .pdata entry per function {start, prolog length, length in words}, which is how the
recompilers find every function (codegen requires .pdata, P0.3).

Only the instructions our generator uses are here; every encoding is checked against capstone by the self-test.
"""
import struct

R0, SP, TOC, R13 = 0, 1, 2, 13
FORBIDDEN = {2, 13}


class AsmError(ValueError):
    pass


def _r(x):
    if not isinstance(x, int) or not 0 <= x <= 31:
        raise AsmError("bad register %r" % (x,))
    return x


def _s16(v):
    if not -0x8000 <= v <= 0x7FFF:
        raise AsmError("immediate %d does not fit 16 bits (signed)" % v)
    return v & 0xFFFF


def _u16(v):
    if not 0 <= v <= 0xFFFF:
        raise AsmError("immediate %d does not fit 16 bits (unsigned)" % v)
    return v


def ha(a):
    return ((a + 0x8000) >> 16) & 0xFFFF


def lo(a):
    v = a & 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


# condition fields for bc: (BO, bit within the CR field)
COND = {"lt": (12, 0), "gt": (12, 1), "eq": (12, 2), "ge": (4, 0), "le": (4, 1), "ne": (4, 2)}


class Func:
    """One guest function. Methods emit instructions; labels are local (".name") or other symbols (function names,
    data symbols) resolved at link time."""

    def __init__(self, module, name):
        self.module, self.name = module, name
        self.code = []          # [word or (kind, word, target)]
        self.labels = {}
        self.prolog = 0
        self.frame = None       # (size, saved regs) of the standard frame, if any

    # ------------------------------------------------------------------ plumbing
    def emit(self, w):
        self.code.append(w & 0xFFFFFFFF)
        return self

    def _fix(self, kind, w, target):
        self.code.append((kind, w & 0xFFFFFFFF, target))
        return self

    def label(self, name):
        if name in self.labels:
            raise AsmError("%s: label %s twice" % (self.name, name))
        self.labels[name] = len(self.code)
        return self

    def _D(self, op, rt, ra, imm):
        return self.emit((op << 26) | (_r(rt) << 21) | (_r(ra) << 16) | imm)

    # ------------------------------------------------------------------ integer
    def addi(self, rt, ra, v): return self._D(14, rt, ra, _s16(v))
    def addis(self, rt, ra, v): return self._D(15, rt, ra, _s16(v) if v < 0 else _u16(v))
    def li(self, rt, v): return self.addi(rt, 0, v)
    def lis(self, rt, v): return self.addis(rt, 0, v if v < 0x8000 else v - 0x10000)
    def mulli(self, rt, ra, v): return self._D(7, rt, ra, _s16(v))
    def subfic(self, rt, ra, v): return self._D(8, rt, ra, _s16(v))
    def ori(self, ra, rs, v): return self._D(24, rs, ra, _u16(v))
    def oris(self, ra, rs, v): return self._D(25, rs, ra, _u16(v))
    def xori(self, ra, rs, v): return self._D(26, rs, ra, _u16(v))
    def andi_(self, ra, rs, v): return self._D(28, rs, ra, _u16(v))
    def nop(self): return self.ori(0, 0, 0)

    def li32(self, rt, v):
        """Any 32-bit constant (one or two instructions)."""
        v &= 0xFFFFFFFF
        s = v - (1 << 32) if v & 0x80000000 else v
        if -0x8000 <= s <= 0x7FFF:
            return self.li(rt, s)
        self.lis(rt, v >> 16)
        return self.ori(rt, rt, v & 0xFFFF) if v & 0xFFFF else self

    def la(self, rt, sym, off=0):
        """rt = address of a symbol (lis + addi, resolved at link)."""
        self._fix("ha", (15 << 26) | (_r(rt) << 21), (sym, off))
        return self._fix("lo", (14 << 26) | (rt << 21) | (rt << 16), (sym, off))

    def _XO(self, rt, ra, rb, xo, rc=0):
        return self.emit((31 << 26) | (_r(rt) << 21) | (_r(ra) << 16) | (_r(rb) << 11) | (xo << 1) | rc)

    def add(self, rt, ra, rb): return self._XO(rt, ra, rb, 266)
    def subf(self, rt, ra, rb): return self._XO(rt, ra, rb, 40)     # rt = rb - ra
    def mullw(self, rt, ra, rb): return self._XO(rt, ra, rb, 235)
    def divw(self, rt, ra, rb): return self._XO(rt, ra, rb, 491)
    def divwu(self, rt, ra, rb): return self._XO(rt, ra, rb, 459)
    def neg(self, rt, ra): return self._XO(rt, ra, 0, 104)

    def _X(self, rs, ra, rb, xo, rc=0):
        return self.emit((31 << 26) | (_r(rs) << 21) | (_r(ra) << 16) | (_r(rb) << 11) | (xo << 1) | rc)

    def or_(self, ra, rs, rb): return self._X(rs, ra, rb, 444)
    def mr(self, ra, rs): return self.or_(ra, rs, rs)
    def and_(self, ra, rs, rb): return self._X(rs, ra, rb, 28)
    def xor(self, ra, rs, rb): return self._X(rs, ra, rb, 316)
    def cntlzw(self, ra, rs): return self._X(rs, ra, 0, 26)
    def extsh(self, ra, rs): return self._X(rs, ra, 0, 922)
    def extsb(self, ra, rs): return self._X(rs, ra, 0, 954)
    def lwzx(self, rt, ra, rb): return self._X(rt, ra, rb, 23)
    def stwx(self, rs, ra, rb): return self._X(rs, ra, rb, 151)
    def lbzx(self, rt, ra, rb): return self._X(rt, ra, rb, 87)
    def stbx(self, rs, ra, rb): return self._X(rs, ra, rb, 215)

    def rlwinm(self, ra, rs, sh, mb, me):
        return self.emit((21 << 26) | (_r(rs) << 21) | (_r(ra) << 16) | (sh << 11) | (mb << 6) | (me << 1))

    def slwi(self, ra, rs, n): return self.rlwinm(ra, rs, n, 0, 31 - n)
    def srwi(self, ra, rs, n): return self.rlwinm(ra, rs, 32 - n, n, 31)
    def clrlwi(self, ra, rs, n): return self.rlwinm(ra, rs, 0, n, 31)

    def rldicl(self, ra, rs, sh, mb):
        mbf = ((mb & 0x1F) << 1) | (mb >> 5)
        return self.emit((30 << 26) | (_r(rs) << 21) | (_r(ra) << 16) | ((sh & 0x1F) << 11) | (mbf << 5) | (0 << 2)
                         | ((sh >> 5) << 1))

    def srdi(self, ra, rs, n): return self.rldicl(ra, rs, 64 - n, n)

    def cmpwi(self, crf, ra, v): return self.emit((11 << 26) | (crf << 23) | (_r(ra) << 16) | _s16(v))
    def cmplwi(self, crf, ra, v): return self.emit((10 << 26) | (crf << 23) | (_r(ra) << 16) | _u16(v))
    def cmpw(self, crf, ra, rb): return self.emit((31 << 26) | (crf << 23) | (_r(ra) << 16) | (_r(rb) << 11) | (0 << 1))
    def cmplw(self, crf, ra, rb): return self.emit((31 << 26) | (crf << 23) | (_r(ra) << 16) | (_r(rb) << 11) | (32 << 1))

    # ------------------------------------------------------------------ memory
    def lwz(self, rt, d, ra): return self._D(32, rt, ra, _s16(d))
    def lbz(self, rt, d, ra): return self._D(34, rt, ra, _s16(d))
    def lhz(self, rt, d, ra): return self._D(40, rt, ra, _s16(d))
    def lha(self, rt, d, ra): return self._D(42, rt, ra, _s16(d))
    def stw(self, rs, d, ra): return self._D(36, rs, ra, _s16(d))
    def stwu(self, rs, d, ra): return self._D(37, rs, ra, _s16(d))
    def stb(self, rs, d, ra): return self._D(38, rs, ra, _s16(d))
    def sth(self, rs, d, ra): return self._D(44, rs, ra, _s16(d))
    def lfs(self, ft, d, ra): return self._D(48, ft, ra, _s16(d))
    def lfd(self, ft, d, ra): return self._D(50, ft, ra, _s16(d))
    def stfs(self, fs, d, ra): return self._D(52, fs, ra, _s16(d))
    def stfd(self, fs, d, ra): return self._D(54, fs, ra, _s16(d))

    def ld(self, rt, d, ra):
        if d % 4:
            raise AsmError("ld offset must be a multiple of 4")
        return self._D(58, rt, ra, _s16(d) & 0xFFFC)

    def std(self, rs, d, ra):
        if d % 4:
            raise AsmError("std offset must be a multiple of 4")
        return self._D(62, rs, ra, _s16(d) & 0xFFFC)

    # ------------------------------------------------------------------ float
    def fmr(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (72 << 1))
    def fadds(self, ft, fa, fb): return self.emit((59 << 26) | (ft << 21) | (fa << 16) | (fb << 11) | (21 << 1))
    def fsubs(self, ft, fa, fb): return self.emit((59 << 26) | (ft << 21) | (fa << 16) | (fb << 11) | (20 << 1))
    def fmuls(self, ft, fa, fc): return self.emit((59 << 26) | (ft << 21) | (fa << 16) | (fc << 6) | (25 << 1))
    def fcmpu(self, crf, fa, fb): return self.emit((63 << 26) | (crf << 23) | (fa << 16) | (fb << 11))
    # (M2: float -> int for the exe's integer map queries, and a few float helpers)
    def fdivs(self, ft, fa, fb): return self.emit((59 << 26) | (ft << 21) | (fa << 16) | (fb << 11) | (18 << 1))
    def fneg(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (40 << 1))
    def fabs(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (264 << 1))
    def fctiwz(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (15 << 1))
    def extsw(self, ra, rs): return self._X(rs, ra, 0, 986)
    # (M3: the AI computes in double precision, as the reference VM and hodai_vm.h do)
    def fadd(self, ft, fa, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fa) << 16) | (_r(fb) << 11) | (21 << 1))
    def fsub(self, ft, fa, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fa) << 16) | (_r(fb) << 11) | (20 << 1))
    def fmul(self, ft, fa, fc): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fa) << 16) | (_r(fc) << 6) | (25 << 1))
    def fdiv(self, ft, fa, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fa) << 16) | (_r(fb) << 11) | (18 << 1))
    def fsqrt(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (22 << 1))
    def fcfid(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (846 << 1))
    def frsp(self, ft, fb): return self.emit((63 << 26) | (_r(ft) << 21) | (_r(fb) << 11) | (12 << 1))

    # ------------------------------------------------------------------ branches
    def mflr(self, r): return self.emit(0x7C0802A6 | (_r(r) << 21))
    def mtlr(self, r): return self.emit(0x7C0803A6 | (_r(r) << 21))
    def mtctr(self, r): return self.emit(0x7C0903A6 | (_r(r) << 21))
    def blr(self): return self.emit(0x4E800020)
    def bctrl(self): return self.emit(0x4E800421)

    def b(self, target): return self._fix("b", 0x48000000, target)
    def bl(self, target): return self._fix("b", 0x48000001, target)

    def bc(self, cond, crf, target):
        bo, bit = COND[cond]
        return self._fix("bc", (16 << 26) | (bo << 21) | ((4 * crf + bit) << 16), target)

    def bdnz(self, target):
        return self._fix("bc", (16 << 26) | (16 << 21), target)

    def bclr(self, cond, crf):
        """Conditional return (beqlr cr6 ...)."""
        bo, bit = COND[cond]
        return self.emit((19 << 26) | (bo << 21) | ((4 * crf + bit) << 16) | (16 << 1))

    # ------------------------------------------------------------------ frames
    def enter(self, saves=(), extra=0):
        """The standard prologue: mflr r12; stw r12,-8(r1); std rN,-16-8k(r1) for each saved register; stwu.
        saves: non-volatile registers (r14-r31) to keep. extra: bytes of locals (at r1+0x50..)."""
        for r in saves:
            if not 14 <= r <= 31:
                raise AsmError("only r14-r31 are saved")
        size = max(0x60, (0x50 + extra + 8 + 8 * len(saves) + 15) & ~15)
        self.mflr(12)
        self.stw(12, -8, 1)
        for k, r in enumerate(saves):
            self.std(r, -16 - 8 * k, 1)
        self.stwu(1, -size, 1)
        self.prolog = len(self.code)
        self.frame = (size, tuple(saves))
        return self

    def leave(self):
        """The matching epilogue (pops the frame, reloads LR and the saved registers, returns)."""
        if not self.frame:
            raise AsmError("%s: leave without enter" % self.name)
        size, saves = self.frame
        self.addi(1, 1, size)
        self.lwz(12, -8, 1)
        self.mtlr(12)
        for k, r in enumerate(saves):
            self.ld(r, -16 - 8 * k, 1)
        return self.blr()

    def call_ptr(self, reg):
        """Call the guest function whose address is in reg (an exe service or a pointer we were given)."""
        self.mtctr(reg)
        return self.bctrl()


class Module:
    def __init__(self):
        self.funcs = []
        self.byname = {}
        self.rdata = []         # [(name, bytes or callable(symbols) -> bytes, size, align)]
        self.data = []

    def func(self, name):
        if name in self.byname:
            raise AsmError("function %s twice" % name)
        f = Func(self, name)
        self.funcs.append(f)
        self.byname[name] = f
        return f

    def ro(self, name, blob, align=4, size=None):
        """A read-only blob (bytes, or a function of the symbol table giving them, e.g. a table of code addresses)."""
        self.rdata.append((name, blob, size if size is not None else len(blob), align))

    def rw(self, name, size, align=8):
        self.data.append((name, bytes(size), size, align))

    # ------------------------------------------------------------------ link
    def link(self, base, ro_at, text_at, data_at):
        """Lay out at base: read-only data from ro_at, code from text_at, writable data from data_at (offsets from
        base). -> {"text": bytes, "ro": bytes, "data": bytes, "symbols": {name: address}, "pdata": [(start, prolog,
        words)], "funcs": [(name, start, words)]}."""
        sym = {}
        at = base + text_at
        for f in self.funcs:
            sym[f.name] = at
            at += 4 * len(f.code)
        text_end = at

        def place(items, start):
            out, at = [], start
            for name, blob, size, align in items:
                at = (at + align - 1) & ~(align - 1)
                sym[name] = at
                out.append((at, blob, size))
                at += size
            return out, at
        ro_items, ro_end = place(self.rdata, base + ro_at)
        data_items, data_end = place(self.data, base + data_at)
        words = []
        for f in self.funcs:
            start = sym[f.name]
            for i, w in enumerate(f.code):
                pc = start + 4 * i
                if isinstance(w, int):
                    words.append(w)
                    continue
                kind, w, target = w
                if kind in ("ha", "lo"):
                    s, off = target
                    if s not in sym:
                        raise AsmError("%s: unknown symbol %s" % (f.name, s))
                    a = sym[s] + off
                    words.append(w | (ha(a) if kind == "ha" else lo(a) & 0xFFFF))
                    continue
                dest = start + 4 * f.labels[target] if target in f.labels else sym.get(target)
                if dest is None:
                    raise AsmError("%s: unknown branch target %s" % (f.name, target))
                rel = dest - pc
                if kind == "b":
                    if not -0x2000000 <= rel < 0x2000000:
                        raise AsmError("%s: branch out of range" % f.name)
                    words.append(w | (rel & 0x3FFFFFC))
                else:
                    if not -0x8000 <= rel < 0x8000:
                        raise AsmError("%s: conditional branch out of range" % f.name)
                    words.append(w | (rel & 0xFFFC))
        text = b"".join(struct.pack(">I", w) for w in words)

        def blobs(items, start, end):
            buf = bytearray(end - start)
            for a, blob, size in items:
                b = blob(sym) if callable(blob) else blob
                if len(b) != size:
                    raise AsmError("data at %08X: %d bytes, %d expected" % (a, len(b), size))
                buf[a - start:a - start + size] = b
            return bytes(buf)
        pdata = [(sym[f.name], f.prolog, len(f.code)) for f in self.funcs]
        return {"text": text, "text_end": text_end, "ro": blobs(ro_items, base + ro_at, ro_end),
                "data": blobs(data_items, base + data_at, data_end), "symbols": sym, "pdata": pdata,
                "funcs": [(f.name, sym[f.name], len(f.code)) for f in self.funcs]}


def check_subset(text, base):
    """Refuse code the Xbox ABI or our recompile path must not see: r2 or r13 written or read, VMX, an
    instruction capstone can't decode. -> [problem]."""
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_PPC, capstone.CS_MODE_32 | capstone.CS_MODE_BIG_ENDIAN)
    md.detail = True
    out = []
    n = 0
    for i in md.disasm(text, base):
        n += 1
        regs = {md.reg_name(r) for r in list(i.regs_read) + list(i.regs_write)}
        for op in i.operands:
            if op.type == capstone.ppc.PPC_OP_REG:
                regs.add(md.reg_name(op.reg))
            elif op.type == capstone.ppc.PPC_OP_MEM:
                regs.add(md.reg_name(op.mem.base))
        if regs & {"r2", "r13"}:
            out.append("%08X %s %s: uses r2/r13" % (i.address, i.mnemonic, i.op_str))
        if any(r.startswith("v") and r[1:].isdigit() for r in regs):
            out.append("%08X %s: VMX" % (i.address, i.mnemonic))
    if n * 4 != len(text):
        out.append("capstone decoded %d of %d words" % (n, len(text) // 4))
    return out
