"""The object memory part of sound-heap.hodmod against a fake game process: the early write, the "too late" refusal, and the post-boot check
(no "equals"; then_nonzero on the heap's base)."""
import os, sys, struct
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod

EXE = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
p = hodmod.Patch(os.path.join(ROOT, r"tools\modloader\mods\sound-heap.hodmod"))
plan = hodmod.check(p, EXE, None, {"size": "32", "objects": "48"}, set(hodmod.CAPABILITIES))["plan"]
checks = [(g, l) for g, l in plan["early_late"] if g == "object-heap"]   # (the object memory group's check only)
print("late spec:", checks)
G = hodmod.GUEST_BASE
BASE = 0x40000000
SIZE, HEAPBASE = 0x8291A0BC, 0x8291A0D4


class Fake:
    def __init__(self, size=0, base=0):
        self.mem = {}
        for _wid, rva, expect, _val, _g in plan["early"]:
            for i, b in enumerate(expect):
                self.mem[BASE + rva + i] = b
        self.put(SIZE, struct.pack(">I", size))
        self.put(HEAPBASE, struct.pack(">I", base))

    def put(self, a, b):
        for i, x in enumerate(b):
            self.mem[G + a + i] = x

    def guest(self, a, n):
        return bytes(self.mem.get(G + a + i, 0) for i in range(n))

    def alive(self):
        return True

    def exe_base(self):
        return BASE

    def read(self, a, n):
        return bytes(self.mem.get(a + i, 0) for i in range(n))

    def write(self, a, d, code=False):
        for i, x in enumerate(d):
            self.mem[a + i] = x


def confirm(fake):
    s = hodmod.Session(fake, [("sound-heap", plan)])
    s._set("sound-heap", state="applied", msg="applied")
    s._confirm("sound-heap", checks, timeout=1, settle=0.3)
    return s.status()["sound-heap"]


ok = True
_wid, rva, expect, val, _g = next(w for w in plan["early"] if w[0] == "object-heap/size")
print("write:", hex(rva), expect.hex(), "->", val.hex())
ok &= val == bytes.fromhex("00000003")
st = confirm(Fake(size=48 << 20, base=0x40510050)); print("in effect:", st["state"], "|", st["msg"])
ok &= st["state"] == "applied" and "in effect" in st["msg"]
st = confirm(Fake(size=48 << 20, base=0)); print("allocation failed:", st["state"], "|", st["msg"])
ok &= st["state"] == "failed" and "could not get" in st["msg"]
st = confirm(Fake()); print("game never boots:", st["state"], "|", st["msg"])
ok &= st["state"] == "applied"

# the whole early apply: in time (size field still 0) writes the immediate; already set -> refused as too late
for name, fake, want in (("in time", Fake(), "applied"), ("too late", Fake(size=0x1800000, base=0x40510050), "failed")):
    s = hodmod.Session(fake, [("sound-heap", plan)])
    s.apply_early(timeout=1)
    st = s.status()["sound-heap"]
    got = fake.read(BASE + rva, 4)
    print("%s: %s | %s | code now %s" % (name, st["state"], st["msg"], got.hex()))
    ok &= st["state"] == want and got == (val if want == "applied" else expect)
print("OK" if ok else "FAILED")
