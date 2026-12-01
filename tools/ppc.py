"""Static helpers over the dumped default.xex guest image (work/re/default_image.bin).

  python tools/ppc.py xref <hex address>     instructions that build the address (lis + addi/ori/load/store)
  python tools/ppc.py str <text>             find a string and its xrefs
  python tools/ppc.py dis <hex func> [n]     disassemble a function (stops at next known function start)
  python tools/ppc.py callers <hex func>     bl sites calling the function
"""
import bisect
import glob
import os
import re
import struct
import sys

import capstone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE = os.path.join(ROOT, "work", "re", "default_image.bin")
GEN = os.path.join(ROOT, "external", "Harmony-of-Despair", "generated", "default")
BASE = 0x82000000
CODE_BASE, CODE_SIZE = 0x82220000, 0x6AC8C8

_img = None
_funcs = None
_md = None


def img():
    global _img
    if _img is None:
        _img = open(IMAGE, "rb").read()
    return _img


def u32(a):
    return struct.unpack_from(">I", img(), a - BASE)[0]


def cstr(a):
    b = img()
    o = a - BASE
    return b[o:b.index(b"\0", o)].decode("latin-1")


def funcs():
    global _funcs
    if _funcs is None:
        cache = os.path.join(ROOT, "work", "re", "funcs.txt")
        if os.path.exists(cache):
            _funcs = [int(x, 16) for x in open(cache).read().split()]
        else:
            s = set()
            for f in glob.glob(os.path.join(GEN, "harmonyrecomp_funcs*.h")):
                s.update(int(m, 16) for m in re.findall(r"\bsub_([0-9A-F]{8})\b", open(f).read()))
            _funcs = sorted(s)
            open(cache, "w").write("\n".join("%X" % f for f in _funcs))
    return _funcs


def func_of(addr):
    f = funcs()
    i = bisect.bisect_right(f, addr) - 1
    return f[i] if i >= 0 else None


def func_end(start):
    f = funcs()
    i = bisect.bisect_right(f, start)
    return f[i] if i < len(f) else CODE_BASE + CODE_SIZE


def md():
    global _md
    if _md is None:
        _md = capstone.Cs(capstone.CS_ARCH_PPC, capstone.CS_MODE_32 | capstone.CS_MODE_BIG_ENDIAN)
        _md.skipdata = True   # VMX128 opcodes capstone does not know would otherwise end the listing
    return _md


def words():
    b = img()
    off = CODE_BASE - BASE
    return struct.unpack_from(">%dI" % (CODE_SIZE // 4), b, off)


def xrefs(target):
    """Find lis rX,hi followed (within 12 insns, same reg) by addi/ori/D-form using rX with lo."""
    w = words()
    hi_a = (target + 0x8000) >> 16 & 0xFFFF   # for addi / D-form (signed lo)
    hi_o = target >> 16                        # for ori
    lo = target & 0xFFFF
    hits = []
    for i, ins in enumerate(w):
        if ins >> 26 != 15 or (ins >> 16) & 31 != 0:   # lis = addis rD,0,imm
            continue
        imm = ins & 0xFFFF
        if imm not in (hi_a, hi_o):
            continue
        rd = (ins >> 21) & 31
        for j in range(i + 1, min(i + 16, len(w))):
            n = w[j]
            op = n >> 26
            ra = (n >> 16) & 31
            if op == 24 and imm == hi_o and ra == ((n >> 21) & 31) and False:
                pass
            if op == 24 and imm == hi_o and ((n >> 21) & 31) == rd and (n & 0xFFFF) == lo:  # ori rA,rS
                hits.append(CODE_BASE + 4 * j)
                break
            if imm == hi_a and ra == rd and op in (14, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55) and (n & 0xFFFF) == lo:
                hits.append(CODE_BASE + 4 * j)
                break
            if ((n >> 21) & 31) == rd and op not in (36, 37, 38, 39, 44, 45, 47, 52, 53, 54, 55):  # rd overwritten
                if op != 14 or ra != rd:
                    break
    return hits


def callers(target):
    w = words()
    out = []
    for i, ins in enumerate(w):
        if ins >> 26 == 18 and ins & 1:  # bl
            off = ins & 0x03FFFFFC
            if off & 0x02000000:
                off -= 0x04000000
            pc = CODE_BASE + 4 * i
            if (pc + off) & 0xFFFFFFFF == target:
                out.append(pc)
    return out


def dis(start, count=None, end=None):
    end = end or func_end(start)
    if count:
        end = min(end, start + 4 * count)
    code = img()[start - BASE:end - BASE]
    lines = []
    for ins in md().disasm(code, start):
        note = ""
        lines.append("%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, note))
    return "\n".join(lines)


def find_str(text):
    b = img()
    out = []
    for m in re.finditer(re.escape(text.encode()), b):
        s = b.rfind(b"\0", 0, m.start()) + 1
        out.append(BASE + s)
    return sorted(set(out))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "xref":
        for a in xrefs(int(sys.argv[2], 16)):
            print("%08X in sub_%08X" % (a, func_of(a)))
    elif cmd == "str":
        for s in find_str(sys.argv[2]):
            print("%08X %r" % (s, cstr(s)))
            for a in xrefs(s):
                print("   xref %08X in sub_%08X" % (a, func_of(a)))
    elif cmd == "dis":
        print(dis(int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else None))
    elif cmd == "callers":
        for a in callers(int(sys.argv[2], 16)):
            print("%08X in sub_%08X" % (a, func_of(a)))
