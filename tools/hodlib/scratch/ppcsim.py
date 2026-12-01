"""A small PowerPC interpreter: enough to run our generated guest code (and the one-line library bodies it is
compared against) offline, with no recompiler and no game.

64-bit general registers (as on the Xbox 360's Xenon), effective addresses from their low 32 bits (as the recompilers
compute them), big-endian memory in 64 KB pages that must be mapped first (a stray pointer is an error, not a silent
read). Host functions stand in for the exe: a call or jump to an address in `host` runs a Python function instead
(the exe's allocator and free, its services), then returns to LR.
"""
import math
import struct

MASK64 = (1 << 64) - 1
MASK32 = 0xFFFFFFFF
RETURN = 0xDEAD0000          # LR given to a call from the harness: reaching it ends the call
PAGE = 0x10000


class SimError(RuntimeError):
    pass


def s32(v):
    v &= MASK32
    return v - (1 << 32) if v & 0x80000000 else v


def s64(v):
    v &= MASK64
    return v - (1 << 64) if v >> 63 else v


def sext16(v):
    return v - 0x10000 if v & 0x8000 else v


class Memory:
    def __init__(self):
        self.pages = {}
        self.writes = 0

    def map(self, addr, size, data=None):
        for p in range(addr // PAGE, (addr + size + PAGE - 1) // PAGE):
            self.pages.setdefault(p, bytearray(PAGE))
        if data is not None:
            self.write(addr, data)

    def mapped(self, addr):
        return (addr & MASK32) // PAGE in self.pages

    def _page(self, a):
        try:
            return self.pages[a // PAGE]
        except KeyError:
            raise SimError("access to unmapped memory at %08X" % a)

    def read(self, addr, n):
        addr &= MASK32
        out = bytearray()
        while n:
            pg = self._page(addr)
            o = addr % PAGE
            k = min(n, PAGE - o)
            out += pg[o:o + k]
            addr, n = addr + k, n - k
        return bytes(out)

    def write(self, addr, data):
        addr &= MASK32
        data = bytes(data)
        self.writes += 1
        while data:
            pg = self._page(addr)
            o = addr % PAGE
            k = min(len(data), PAGE - o)
            pg[o:o + k] = data[:k]
            addr, data = addr + k, data[k:]

    def u8(self, a): return self.read(a, 1)[0]
    def u16(self, a): return struct.unpack(">H", self.read(a, 2))[0]
    def u32(self, a): return struct.unpack(">I", self.read(a, 4))[0]
    def u64(self, a): return struct.unpack(">Q", self.read(a, 8))[0]
    def f32(self, a): return struct.unpack(">f", self.read(a, 4))[0]
    def w8(self, a, v): self.write(a, bytes([v & 0xFF]))
    def w16(self, a, v): self.write(a, struct.pack(">H", v & 0xFFFF))
    def w32(self, a, v): self.write(a, struct.pack(">I", v & MASK32))
    def w64(self, a, v): self.write(a, struct.pack(">Q", v & MASK64))
    def wf32(self, a, v):
        try:
            b = struct.pack(">f", v)
        except OverflowError:   # (stfs of a double beyond the single range: infinity, as the hardware rounds it)
            b = struct.pack(">f", math.copysign(math.inf, v))
        self.write(a, b)

    def cstr(self, a, limit=256):
        out = bytearray()
        while len(out) < limit:
            c = self.u8(a + len(out))
            if not c:
                return out.decode("latin-1")
            out.append(c)
        raise SimError("string at %08X too long" % a)


def _ieee_div(a, b):
    """a / b as IEEE double division (Python raises where the hardware gives inf or NaN)."""
    try:
        return a / b
    except ZeroDivisionError:
        if a != a or a == 0:
            return math.nan
        neg = (math.copysign(1.0, a) < 0) != (math.copysign(1.0, b) < 0)
        return -math.inf if neg else math.inf
    except OverflowError:
        neg = (a < 0) != (math.copysign(1.0, b) < 0)
        return -math.inf if neg else math.inf


def _single(v):
    return struct.unpack(">f", struct.pack(">f", v))[0]


class CPU:
    def __init__(self, mem):
        self.mem = mem
        self.r = [0] * 32
        self.f = [0.0] * 32
        self.cr = [0] * 8       # per field: bit 3 LT, bit 2 GT, bit 1 EQ, bit 0 SO
        self.lr = self.ctr = self.ca = 0
        self.pc = 0
        self.host = {}
        self.steps = 0
        self.trace = None

    # ------------------------------------------------------------------ calls
    def call(self, addr, *args, fargs=(), limit=2_000_000):
        """Call guest function `addr` with integer args in r3.. and float args in f1..; -> r3 (64-bit) after it
        returns. r1 must point at a stack."""
        for i, a in enumerate(args):
            self.r[3 + i] = a & MASK64
        for i, a in enumerate(fargs):
            self.f[1 + i] = float(a)
        self.lr = RETURN
        self.pc = addr & MASK32
        sp = self.r[1]
        n = 0
        while self.pc != RETURN:
            if self.pc in self.host:
                self.host[self.pc](self)
                self.pc = self.lr & MASK32
                continue
            self.step()
            n += 1
            if n > limit:
                raise SimError("call to %08X did not return" % addr)
        if self.r[1] != sp:
            raise SimError("call to %08X left the stack pointer moved (%X -> %X)" % (addr, sp, self.r[1]))
        return self.r[3]

    def crbit(self, bi):
        return (self.cr[bi >> 2] >> (3 - (bi & 3))) & 1

    def setcr(self, fld, a, b, signed=True):
        if a < b:
            v = 8
        elif a > b:
            v = 4
        else:
            v = 2
        self.cr[fld] = v

    def rc(self, v):
        self.setcr(0, s64(v), 0)

    def ea(self, ra, d):
        return ((self.r[ra] if ra else 0) + d) & MASK32

    # ------------------------------------------------------------------ one instruction
    def step(self):
        pc = self.pc
        w = self.mem.u32(pc)
        if self.trace is not None:
            self.trace.append(pc)
        op = w >> 26
        rt = (w >> 21) & 31
        ra = (w >> 16) & 31
        rb = (w >> 11) & 31
        imm = w & 0xFFFF
        simm = sext16(imm)
        r, mem = self.r, self.mem
        npc = pc + 4
        if op == 14:      # addi
            r[rt] = ((r[ra] if ra else 0) + simm) & MASK64
        elif op == 15:    # addis
            r[rt] = ((r[ra] if ra else 0) + (simm << 16)) & MASK64
        elif op == 7:     # mulli
            r[rt] = (s64(r[ra]) * simm) & MASK64
        elif op == 8:     # subfic
            v = (simm - s64(r[ra]))
            self.ca = 1 if ((~r[ra] & MASK64) + (simm & MASK64) + 1) >> 64 else 0
            r[rt] = v & MASK64
        elif op == 12 or op == 13:   # addic / addic.
            t = r[ra] + (simm & MASK64)
            self.ca = 1 if t >> 64 else 0
            r[rt] = t & MASK64
            if op == 13:
                self.rc(r[rt])
        elif op == 10:    # cmpli
            fld = rt >> 2
            if rt & 1:
                self.setcr(fld, r[ra], imm)
            else:
                self.setcr(fld, r[ra] & MASK32, imm)
        elif op == 11:    # cmpi
            fld = rt >> 2
            self.setcr(fld, s64(r[ra]) if rt & 1 else s32(r[ra]), simm)
        elif op == 3:     # twi: a trap (the game's code uses it for asserts): taken = an error here
            a, b = s32(r[ra]), simm
            to = rt
            ua, ub = a & MASK32, b & MASK32
            if (to & 16 and a < b) or (to & 8 and a > b) or (to & 4 and a == b) or (to & 2 and ua < ub) or (to & 1 and ua > ub):
                raise SimError("trap (twi) at %08X" % pc)
        elif op == 24:
            r[ra] = r[rt] | imm
        elif op == 25:
            r[ra] = r[rt] | (imm << 16)
        elif op == 26:
            r[ra] = r[rt] ^ imm
        elif op == 28:    # andi.
            r[ra] = r[rt] & imm
            self.rc(r[ra])
        elif op == 16:    # bc
            bo, bi = rt, ra
            bd = sext16(w & 0xFFFC)
            if not bo & 4:
                self.ctr = (self.ctr - 1) & MASK64
            ctr_ok = bool(bo & 4) or ((self.ctr != 0) != bool(bo & 2))
            cond_ok = bool(bo & 16) or (self.crbit(bi) == ((bo >> 3) & 1))
            if w & 1:
                self.lr = npc
            if ctr_ok and cond_ok:
                npc = (bd if w & 2 else pc + bd) & MASK32
        elif op == 18:    # b
            li = w & 0x3FFFFFC
            if li & 0x2000000:
                li -= 0x4000000
            if w & 1:
                self.lr = npc
            npc = (li if w & 2 else pc + li) & MASK32
        elif op == 19:
            xo = (w >> 1) & 0x3FF
            bo, bi = rt, ra
            if xo in (16, 528):      # bclr / bcctr
                if xo == 16 and not bo & 4:
                    self.ctr = (self.ctr - 1) & MASK64
                ctr_ok = xo == 528 or bool(bo & 4) or ((self.ctr != 0) != bool(bo & 2))
                cond_ok = bool(bo & 16) or (self.crbit(bi) == ((bo >> 3) & 1))
                target = (self.lr if xo == 16 else self.ctr) & MASK32 & ~3
                if w & 1:
                    self.lr = npc
                if ctr_ok and cond_ok:
                    npc = target
            else:
                raise SimError("unsupported op19 xo %d at %08X" % (xo, pc))
        elif op == 21:    # rlwinm
            sh, mb, me = rb, (w >> 6) & 31, (w >> 1) & 31
            v = r[rt] & MASK32
            rot = ((v << sh) | (v >> (32 - sh))) & MASK32 if sh else v
            if mb <= me:
                mask = ((1 << (32 - mb)) - 1) & ~((1 << (31 - me)) - 1)
            else:
                mask = (((1 << (32 - mb)) - 1) | ~((1 << (31 - me)) - 1)) & MASK32
            r[ra] = rot & mask
            if w & 1:
                self.rc(r[ra])
        elif op == 30:    # rldicl / rldicr
            sh = rb | (((w >> 1) & 1) << 5)
            mbf = (w >> 5) & 63
            m6 = ((mbf & 1) << 5) | (mbf >> 1)
            kind = (w >> 2) & 7
            v = r[rt]
            rot = ((v << sh) | (v >> (64 - sh))) & MASK64 if sh else v
            if kind == 0:
                mask = (1 << (64 - m6)) - 1
            elif kind == 1:
                mask = MASK64 & ~((1 << (63 - m6)) - 1)
            else:
                raise SimError("unsupported op30 form at %08X" % pc)
            r[ra] = rot & mask
        elif op == 31:
            self._op31(w, rt, ra, rb, pc)
        elif op in (32, 33, 34, 35, 40, 41, 42):   # loads
            a = self.ea(ra, simm)
            if op in (32, 33):
                r[rt] = mem.u32(a)
            elif op in (34, 35):
                r[rt] = mem.u8(a)
            elif op in (40, 41):
                r[rt] = mem.u16(a)
            else:
                r[rt] = sext16(mem.u16(a)) & MASK64
            if op in (33, 35, 41):
                r[ra] = a
        elif op in (36, 37, 38, 39, 44, 45):       # stores
            a = self.ea(ra, simm)
            if op in (36, 37):
                mem.w32(a, r[rt])
            elif op in (38, 39):
                mem.w8(a, r[rt])
            else:
                mem.w16(a, r[rt])
            if op in (37, 39, 45):
                r[ra] = a if op != 37 else (r[ra] + simm) & MASK64
        elif op == 48:
            self.f[rt] = mem.f32(self.ea(ra, simm))
        elif op == 50:
            self.f[rt] = struct.unpack(">d", mem.read(self.ea(ra, simm), 8))[0]
        elif op == 52:
            mem.wf32(self.ea(ra, simm), self.f[rt])
        elif op == 54:
            mem.write(self.ea(ra, simm), struct.pack(">d", self.f[rt]))
        elif op == 58:    # ld / ldu / lwa
            ds = sext16(w & 0xFFFC)
            a = self.ea(ra, ds)
            if w & 3 == 2:
                r[rt] = s32(mem.u32(a)) & MASK64
            else:
                r[rt] = mem.u64(a)
                if w & 3 == 1:
                    r[ra] = a
        elif op == 62:    # std / stdu
            ds = sext16(w & 0xFFFC)
            a = self.ea(ra, ds)
            mem.w64(a, r[rt])
            if w & 3 == 1:
                r[ra] = a
        elif op == 59:
            xo = (w >> 1) & 31
            fa, fb, fc = ra, rb, (w >> 6) & 31
            if xo == 21:
                self.f[rt] = _single(self.f[fa] + self.f[fb])
            elif xo == 20:
                self.f[rt] = _single(self.f[fa] - self.f[fb])
            elif xo == 25:
                self.f[rt] = _single(self.f[fa] * self.f[fc])
            elif xo == 18:
                self.f[rt] = _single(self.f[fa] / self.f[fb])
            else:
                raise SimError("unsupported op59 xo %d at %08X" % (xo, pc))
        elif op == 63 and ((w >> 1) & 31) >= 18:   # (M3) A-form doubles: fdiv fsub fadd fsqrt fmul, IEEE as the hardware
            xo5, fa, fb, fc = (w >> 1) & 31, ra, rb, (w >> 6) & 31
            if xo5 == 21:
                self.f[rt] = self.f[fa] + self.f[fb]
            elif xo5 == 20:
                self.f[rt] = self.f[fa] - self.f[fb]
            elif xo5 == 25:
                self.f[rt] = self.f[fa] * self.f[fc]
            elif xo5 == 18:
                self.f[rt] = _ieee_div(self.f[fa], self.f[fb])
            elif xo5 == 22:
                v = self.f[fb]
                self.f[rt] = math.sqrt(v) if v >= 0 else (v if v == 0 else math.nan)
            else:
                raise SimError("unsupported op63 A-form xo %d at %08X" % (xo5, pc))
        elif op == 63:
            xo = (w >> 1) & 0x3FF
            if xo == 846:     # fcfid: the 64-bit integer in the register's bits -> double
                bits = struct.unpack(">q", struct.pack(">d", self.f[rb]))[0]
                self.f[rt] = float(bits)
            elif xo == 72:
                self.f[rt] = self.f[rb]
            elif xo == 0:
                a, b = self.f[ra], self.f[rb]
                self.cr[rt >> 2] = 8 if a < b else 4 if a > b else 2 if a == b else 1
            elif xo == 12:
                self.f[rt] = _single(self.f[rb])
            elif xo == 40:
                self.f[rt] = -self.f[rb]
            elif xo == 264:   # fabs
                self.f[rt] = abs(self.f[rb])
            elif xo == 15:    # fctiwz: toward zero, saturated; the int in the low word (the high word 0xFFF80000, as
                v = self.f[rb]   # the Xenon leaves it); only stfd + lwz of the low word reads it
                if v != v:
                    iv = -0x80000000
                else:
                    iv = max(-0x80000000, min(0x7FFFFFFF, int(v)))
                self.f[rt] = struct.unpack(">d", struct.pack(">II", 0xFFF80000, iv & MASK32))[0]
            else:
                raise SimError("unsupported op63 xo %d at %08X" % (xo, pc))
        else:
            raise SimError("unsupported instruction %08X at %08X" % (w, pc))
        self.pc = npc
        self.steps += 1

    def _op31(self, w, rt, ra, rb, pc):
        r, mem = self.r, self.mem
        xo = (w >> 1) & 0x3FF
        xo9 = xo & 0x1FF
        rcbit = w & 1
        if xo9 == 266:
            r[rt] = (r[ra] + r[rb]) & MASK64
        elif xo9 == 40:
            r[rt] = (r[rb] - r[ra]) & MASK64
        elif xo9 == 235:
            r[rt] = (s32(r[ra]) * s32(r[rb])) & MASK64
        elif xo9 == 491:
            a, b = s32(r[ra]), s32(r[rb])
            if b == 0:
                raise SimError("divide by zero at %08X" % pc)
            q = abs(a) // abs(b)
            r[rt] = (q if (a < 0) == (b < 0) else -q) & MASK32
        elif xo9 == 459:
            b = r[rb] & MASK32
            if b == 0:
                raise SimError("divide by zero at %08X" % pc)
            r[rt] = (r[ra] & MASK32) // b
        elif xo9 == 104:
            r[rt] = (-r[ra]) & MASK64
        elif xo9 == 136:   # subfe
            t = (~r[ra] & MASK64) + r[rb] + self.ca
            self.ca = 1 if t >> 64 else 0
            r[rt] = t & MASK64
        elif xo9 == 138:   # adde
            t = r[ra] + r[rb] + self.ca
            self.ca = 1 if t >> 64 else 0
            r[rt] = t & MASK64
        elif xo == 444:
            r[ra] = r[rt] | r[rb]
        elif xo == 28:
            r[ra] = r[rt] & r[rb]
        elif xo == 316:
            r[ra] = r[rt] ^ r[rb]
        elif xo == 26:
            v = r[rt] & MASK32
            r[ra] = 32 - v.bit_length()
        elif xo == 922:
            r[ra] = sext16(r[rt] & 0xFFFF) & MASK64
        elif xo == 954:
            v = r[rt] & 0xFF
            r[ra] = (v - 0x100 if v & 0x80 else v) & MASK64
        elif xo == 986:    # extsw
            r[ra] = s32(r[rt]) & MASK64
        elif xo == 23:
            r[rt] = mem.u32(self.ea(ra, 0) + r[rb])
        elif xo == 151:
            mem.w32(self.ea(ra, 0) + r[rb], r[rt])
        elif xo == 87:
            r[rt] = mem.u8(self.ea(ra, 0) + r[rb])
        elif xo == 215:
            mem.w8(self.ea(ra, 0) + r[rb], r[rt])
        elif xo == 279:
            r[rt] = mem.u16(self.ea(ra, 0) + r[rb])
        elif xo == 407:
            mem.w16(self.ea(ra, 0) + r[rb], r[rt])
        elif xo == 0:      # cmp
            fld = rt >> 2
            if rt & 1:
                self.setcr(fld, s64(r[ra]), s64(r[rb]))
            else:
                self.setcr(fld, s32(r[ra]), s32(r[rb]))
        elif xo == 32:     # cmpl
            fld = rt >> 2
            if rt & 1:
                self.setcr(fld, r[ra], r[rb])
            else:
                self.setcr(fld, r[ra] & MASK32, r[rb] & MASK32)
        elif xo == 339:    # mfspr
            spr = ((w >> 16) & 31) | (((w >> 11) & 31) << 5)
            r[rt] = {8: self.lr, 9: self.ctr}[spr]
        elif xo == 467:    # mtspr
            spr = ((w >> 16) & 31) | (((w >> 11) & 31) << 5)
            if spr == 8:
                self.lr = r[rt]
            elif spr == 9:
                self.ctr = r[rt]
            else:
                raise SimError("mtspr %d at %08X" % (spr, pc))
        elif xo == 824:    # srawi
            sh = rb
            v = s32(r[rt])
            r[ra] = (v >> sh) & MASK64
            self.ca = 1 if v < 0 and (v & ((1 << sh) - 1)) else 0
        elif xo == 792:    # sraw
            sh = r[rb] & 63
            v = s32(r[rt])
            r[ra] = (v >> min(sh, 31)) & MASK64
            self.ca = 1 if v < 0 and sh and (v & ((1 << min(sh, 32)) - 1)) else 0
        elif xo in (278, 246, 54, 86, 1014, 598, 854):   # dcbt, dcbtst, dcbst, dcbf, dcbz-like hints, sync, eieio
            if xo == 1014:   # dcbz: 32 bytes zeroed (the Xenon's cache line is 128; the game uses dcbz128 elsewhere)
                a = (self.ea(ra, 0) + r[rb]) & ~31
                mem.write(a, bytes(32))
        elif xo == 24:     # slw
            n = r[rb] & 63
            r[ra] = ((r[rt] & MASK32) << n) & MASK32 if n < 32 else 0
        elif xo == 536:    # srw
            n = r[rb] & 63
            r[ra] = (r[rt] & MASK32) >> n if n < 32 else 0
        else:
            raise SimError("unsupported op31 xo %d at %08X" % (xo, pc))
        if rcbit and xo not in (0, 32):
            self.rc(r[ra] if xo in (444, 28, 316, 26, 922, 954, 24, 536, 824, 792) else r[rt])


class Heap:
    """The exe's allocator and free, for the harness: blocks from a bump region; free checks every pointer."""

    def __init__(self, mem, base=0x50000000, size=0x01000000):
        self.mem, self.base, self.top, self.end = mem, base, base, base + size
        mem.map(base, size)
        self.live = {}
        self.freed = []
        self.allocs = 0

    def allocate(self, cpu):
        n = cpu.r[3] & MASK32
        if n == 0 or n > 0x100000:
            raise SimError("allocate(%d)" % n)
        a = (self.top + 15) & ~15
        if a + n > self.end:
            cpu.r[3] = 0
            return
        self.top = a + n
        self.mem.write(a, bytes([0xCD]) * n)   # (not zeroed: the caller must set everything it relies on)
        self.live[a] = n
        self.allocs += 1
        cpu.r[3] = a

    def free(self, cpu):
        p = cpu.r[3] & MASK32
        if p == 0:
            return
        if p not in self.live:
            raise SimError("free(%08X): not a live block" % p)
        self.freed.append((p, self.live.pop(p)))
