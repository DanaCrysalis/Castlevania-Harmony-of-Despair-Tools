"""The injection pass's reference copy (WASM_LOADTIME_COMPILE.md §3.2, G1, §14).

The proxy's pass is tools/hodproxy/behaviour/bh_wasminject.h (also hodwasmprep.exe); this module gives byte-identical
output for the same input and refuses the same modules with the same reasons (test_wasminject.py compares them on
the dev modules and on fuzz mutants). Input: a module the precheck accepted (wasmcheck.py / bh_wasmcheck.h).

    inject(data, pure=False) -> bytes   (raises InjectError)

normal: the AOT copy of a normal module (C2): a `__hod_gas` i64 global, charged at each function entry and loop head.
pure: the pure-function pool's copy (both tiers): the same charges, `__hod_depth` (+1 at entry, past 64 unreachable,
-1 at each exit; the body wrapped in one block), every store checked against the shadow stack window
[sp - 4096, sp) of the first defined global (a mutable i32 with an i32.const start; none: every store traps), and
`__hod_sp` exporting that global.
"""

UNITS_PER_OP = 50
GAS, DEPTH, SP = "__hod_gas", "__hod_depth", "__hod_sp"
DEPTH_CAP = 64
STACK_BYTES = 4096
MAX_DEPTH = 1024          # (bh_wasmcheck.h kWasmMaxDepth)
MAX_TYPES = 4096
MAX_FUNCS = 10000


class InjectError(Exception):
    pass


def uleb(v):
    out = bytearray()
    while True:
        c = v & 0x7F
        v >>= 7
        if v:
            out.append(c | 0x80)
        else:
            out.append(c)
            return bytes(out)


def sleb(v):
    out = bytearray()
    while True:
        c = v & 0x7F
        v >>= 7
        done = (v == 0 and not c & 0x40) or (v == -1 and c & 0x40)
        out.append(c if done else c | 0x80)
        if done:
            return bytes(out)


class Reader:
    def __init__(self, b, p=0, end=None):
        self.b, self.p, self.end = b, p, len(b) if end is None else end

    def byte(self):
        if self.p >= self.end:
            raise InjectError("truncated")
        c = self.b[self.p]
        self.p += 1
        return c

    def uleb(self):
        r = shift = 0
        for _ in range(5):
            c = self.byte()
            r |= (c & 0x7F) << shift
            shift += 7
            if not c & 0x80:
                return r & 0xFFFFFFFF
        raise InjectError("bad leb")

    def sleb(self, bits):
        n = (bits + 6) // 7
        for _ in range(n):
            if not self.byte() & 0x80:
                return
        raise InjectError("bad leb")

    def skip(self, n):
        if self.end - self.p < n:
            raise InjectError("truncated")
        self.p += n

    def name(self):
        n = self.uleb()
        s = self.b[self.p:self.p + n]
        self.skip(n)
        return s


def _s32(r):
    """An i32.const's value (sleb32) read at r."""
    v = shift = 0
    c = 0x80
    while r.p < r.end and c & 0x80 and shift < 35:
        c = r.b[r.p]
        r.p += 1
        v |= (c & 0x7F) << shift
        shift += 7
    if c & 0x80:
        return None
    if shift < 32 and c & 0x40:
        v |= (~0 << shift)
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def charge(g, ops):
    cost = (ops or 1) * UNITS_PER_OP
    return (b"\x23" + uleb(g) + b"\x42" + sleb(cost) + b"\x7d\x24" + uleb(g) + b"\x23" + uleb(g) +
            b"\x42\x00\x53\x04\x40\x00\x0b")


def depth_in(d):
    return (b"\x23" + uleb(d) + b"\x41\x01\x6a\x24" + uleb(d) + b"\x23" + uleb(d) + b"\x41" + sleb(DEPTH_CAP) +
            b"\x4b\x04\x40\x00\x0b")


def depth_out(d):
    return b"\x23" + uleb(d) + b"\x41\x01\x6b\x24" + uleb(d)


def skip_imm(r, op):
    if op in (0x02, 0x03, 0x04):
        r.byte()
    elif op in (0x0C, 0x0D, 0x10, 0x20, 0x21, 0x22, 0x23, 0x24):
        r.uleb()
    elif op == 0x0E:
        n = r.uleb()
        for _ in range(n + 1):
            r.uleb()
    elif op == 0x11:
        r.uleb()
        r.byte()
    elif op in (0x3F, 0x40):
        r.byte()
    elif op == 0x41:
        r.sleb(32)
    elif op == 0x42:
        r.sleb(64)
    elif op == 0x43:
        r.skip(4)
    elif op == 0x44:
        r.skip(8)
    elif 0x28 <= op <= 0x3E:
        r.uleb()
        r.uleb()


STORES = {0x36: (4, 0x7F), 0x37: (8, 0x7E), 0x38: (4, 0x7D), 0x39: (8, 0x7C), 0x3A: (1, 0x7F), 0x3B: (2, 0x7F),
          0x3C: (1, 0x7E), 0x3D: (2, 0x7E), 0x3E: (4, 0x7E)}
SCRATCH = (0x7F, 0x7F, 0x7E, 0x7D, 0x7C)


def body(b, start, end, g, pu=None):
    """One body's new bytes (b[start:end] after its size). pu: (depth global, lo, hi, block type, params) or None."""
    r = Reader(b, start, end)
    groups = r.uleb()
    groups0 = r.p
    nlocals = 0
    for _ in range(groups):
        nlocals += r.uleb()
        r.byte()
    code0 = r.p
    nbytes = end - code0
    max_regions = min(nbytes // 2 + 2, 65536)
    cost = [0] * max_regions
    stack = [0]
    nreg = 1
    while r.p < end:
        op = r.byte()
        skip_imm(r, op)
        cur = stack[-1]
        cost[cur] += 1
        if op in (0x02, 0x03, 0x04):
            if len(stack) > MAX_DEPTH:
                raise InjectError("malformed")
            if op == 0x03:
                if nreg >= max_regions:
                    raise InjectError("malformed")
                stack.append(nreg)
                nreg += 1
            else:
                stack.append(cur)
        elif op == 0x0B:
            if len(stack) == 1:
                break
            stack.pop()
    out = bytearray()
    c = Reader(b, code0, end)
    reg = 1
    if pu is None:
        out += b[start:code0]
        out += charge(g, cost[0])
        while c.p < end:
            at = c.p
            op = c.byte()
            skip_imm(c, op)
            out += b[at:c.p]
            if op == 0x03:
                out += charge(g, cost[reg])
                reg += 1
        return bytes(out)
    d, lo, hi, bt, nparams = pu
    base = nparams + nlocals
    if base + 5 > 0xFFFFFFFF:
        raise InjectError("malformed")
    out += uleb(groups + 5) + b[groups0:code0]
    for t in SCRATCH:
        out += bytes((1, t))
    out += charge(g, cost[0]) + depth_in(d) + bytes((0x02, bt))
    depth = 0
    closed = False
    while c.p < end:
        at = c.p
        op = c.byte()
        if op in STORES:
            width, vt = STORES[op]
            c.uleb()
            off = c.uleb()
            lv = base + {0x7F: 1, 0x7E: 2, 0x7D: 3, 0x7C: 4}[vt]
            limit = hi - width - lo
            if limit < 0:
                out += b"\x1a\x1a\x00"
                continue
            out += (b"\x21" + uleb(lv) + b"\x22" + uleb(base) + b"\xad\x42" + sleb(off - lo) + b"\x7c\x42" + sleb(limit) +
                    b"\x56\x04\x40\x00\x0b\x20" + uleb(base) + b"\x20" + uleb(lv) + b[at:c.p])
            continue
        skip_imm(c, op)
        if op == 0x0B and depth == 0:
            out += b"\x0b" + depth_out(d) + b"\x0b"
            closed = True
            break
        if op == 0x0F:
            out += depth_out(d)
        out += b[at:c.p]
        if op in (0x02, 0x03, 0x04):
            depth += 1
        elif op == 0x0B:
            depth -= 1
        if op == 0x03:
            out += charge(g, cost[reg])
            reg += 1
    if not closed or c.p != end:
        raise InjectError("malformed")
    return bytes(out)


def _scan(b, pure):
    info = {"imp_globals": 0, "def_globals": 0, "have_global": False, "have_export": False, "types": [],
            "func_type": [], "sp": None}
    s = Reader(b, 8)
    while s.p < s.end:
        sid = s.byte()
        size = s.uleb()
        if s.end - s.p < size:
            raise InjectError("bad section")
        r = Reader(b, s.p, s.p + size)
        if sid == 1 and pure:
            n = r.uleb()
            if n > MAX_TYPES:
                raise InjectError("bad types")
            for _ in range(n):
                r.byte()
                np_ = r.uleb()
                for _ in range(np_):
                    r.byte()
                nr = r.uleb()
                if nr > 1:
                    raise InjectError("bad types")
                info["types"].append((np_, r.byte() if nr else 0x40))
        elif sid == 2:
            for _ in range(r.uleb()):
                r.name()
                r.name()
                kind = r.byte()
                if kind == 0:
                    r.uleb()
                elif kind == 3:
                    info["imp_globals"] += 1
                    r.byte()
                    r.byte()
                else:
                    raise InjectError("an import other than a function or global")
        elif sid == 3 and pure:
            n = r.uleb()
            if n > MAX_FUNCS:
                raise InjectError("bad functions")
            for _ in range(n):
                ti = r.uleb()
                if ti >= len(info["types"]):
                    raise InjectError("a function's type index")
                info["func_type"].append(ti)
        elif sid == 6:
            info["have_global"] = True
            info["def_globals"] = r.uleb()
            if pure and info["def_globals"] and r.end - r.p >= 3 and r.b[r.p:r.p + 3] == b"\x7f\x01\x41":
                r.p += 3
                v = _s32(r)
                if v is not None and r.p < r.end and r.b[r.p] == 0x0B and v > 0:
                    info["sp"] = v
        elif sid == 7:
            info["have_export"] = True
            for _ in range(r.uleb()):
                nm = r.name()
                r.byte()
                r.uleb()
                if pure and nm in (GAS.encode(), DEPTH.encode(), SP.encode()):
                    raise InjectError("the module exports a reserved name (__hod_gas, __hod_depth, __hod_sp)")
                if not pure and nm == GAS.encode():
                    raise InjectError("the module exports __hod_gas (reserved)")
        elif sid == 11 and pure and info["sp"] is not None:
            sp = info["sp"]
            lo = sp - STACK_BYTES if sp > STACK_BYTES else 0
            for _ in range(r.uleb()):
                r.uleb()
                op = r.byte()
                at = -1
                if op == 0x41:
                    v = _s32(r)
                    if v is None:
                        raise InjectError("bad data")
                    at = v & 0xFFFFFFFF
                elif op == 0x23:
                    r.uleb()
                else:
                    raise InjectError("bad data")
                if r.byte() != 0x0B:
                    raise InjectError("bad data")
                dl = r.uleb()
                r.skip(dl)
                if at < 0:
                    raise InjectError("a data segment at a global's address (pure: fixed addresses only)")
                if dl and at < sp and at + dl > lo:
                    raise InjectError("a data segment inside the shadow stack (pure: 4 KB below __stack_pointer's start)")
        s.p += size
    return info


def inject(b, pure=False):
    """The injected module (bytes); raises InjectError with the C pass's reason."""
    b = bytes(b)
    if len(b) < 8:
        raise InjectError("truncated")
    try:
        info = _scan(b, pure)
    except InjectError as e:
        if str(e) in ("truncated", "bad leb"):   # (the C reader's failures inside a section: its own words)
            raise InjectError("bad section") from None
        raise
    g = info["imp_globals"] + info["def_globals"]
    d = g + 1
    spg = info["imp_globals"]
    sp = info["sp"] if pure else None
    lo = hi = 0
    if sp is not None:
        hi = sp
        lo = hi - STACK_BYTES if hi > STACK_BYTES else 0

    def emit_global(payload):
        n = 0
        rest = b""
        if payload is not None:
            r = Reader(payload)
            n = r.uleb()
            rest = payload[r.p:]
        p = uleb(n + (2 if pure else 1)) + rest + b"\x7e\x01\x42\x00\x0b"
        if pure:
            p += b"\x7f\x01\x41\x00\x0b"
        return b"\x06" + uleb(len(p)) + p

    def emit_export(payload):
        n = 0
        rest = b""
        if payload is not None:
            r = Reader(payload)
            n = r.uleb()
            rest = payload[r.p:]
        p = uleb(n + ((3 if sp is not None else 2) if pure else 1)) + rest
        p += uleb(len(GAS)) + GAS.encode() + b"\x03" + uleb(g)
        if pure:
            p += uleb(len(DEPTH)) + DEPTH.encode() + b"\x03" + uleb(d)
            if sp is not None:
                p += uleb(len(SP)) + SP.encode() + b"\x03" + uleb(spg)
        return b"\x07" + uleb(len(p)) + p

    out = bytearray(b[:8])
    r = Reader(b, 8)
    did_global = did_export = False
    try:
        while r.p < r.end:
            sid = r.byte()
            size = r.uleb()
            start = r.p
            payload = b[start:start + size]
            if sid != 0:
                if not did_global and not info["have_global"] and sid > 6:
                    out += emit_global(None)
                    did_global = True
                if not did_export and not info["have_export"] and sid > 7:
                    out += emit_export(None)
                    did_export = True
            if sid == 6:
                out += emit_global(payload)
                did_global = True
            elif sid == 7:
                out += emit_export(payload)
                did_export = True
            elif sid == 10:
                br = Reader(b, start, start + size)
                n = br.uleb()
                if pure and n != len(info["func_type"]):
                    raise InjectError("malformed")
                p = bytearray(uleb(n))
                for i in range(n):
                    bs = br.uleb()
                    if br.end - br.p < bs:
                        raise InjectError("malformed")
                    pu = None
                    if pure:
                        np_, bt = info["types"][info["func_type"][i]]
                        pu = (d, lo, hi, bt, np_)
                    f = body(b, br.p, br.p + bs, g, pu)
                    p += uleb(len(f)) + f
                    br.p += bs
                out += b"\x0a" + uleb(len(p)) + p
            else:
                out += bytes((sid,)) + uleb(size) + payload
            r.p = start + size
        if not did_global:
            out += emit_global(None)
        if not did_export:
            out += emit_export(None)
    except InjectError:
        raise InjectError("the gas pass failed (out of memory or a malformed body)") from None
    return bytes(out)


def fnv64(b):
    h = 0xCBF29CE484222325
    for c in b:
        h = ((h ^ c) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h
