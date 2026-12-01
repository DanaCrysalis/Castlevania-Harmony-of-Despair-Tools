"""The post-boot check (late_if_set equals/then_nonzero), the rollback that stops at a failed undo, the known-offset rule."""
import os, sys, struct, copy
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod

EXE = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
p = hodmod.Patch(os.path.join(ROOT, r"tools\modloader\mods\sound-heap.hodmod"))
plan = hodmod.check(p, EXE, None, {"size": "128"}, set(hodmod.CAPABILITIES))["plan"]
checks = [(g, l) for g, l in plan["early_late"]]
print("late spec:", checks)
G = hodmod.GUEST_BASE


class Fake:
    def __init__(self, size=None, base=0, fail_writes=()):
        self.g = {}
        if size is not None:
            self.put(0x8291E35C, size)
        self.put(0x8291E358, struct.pack(">I", base))
        self.mem, self.n, self.fail = {}, 0, set(fail_writes)

    def put(self, a, b):
        for i, x in enumerate(b):
            self.g[G + a + i] = x

    def guest(self, a, n):
        return bytes(self.g.get(G + a + i, 0) for i in range(n))

    def alive(self):
        return True

    def read(self, a, n):
        return bytes(self.mem.get(a + i, 0) for i in range(n))

    def write(self, a, d, code=False):
        self.n += 1
        if self.n in self.fail:
            raise OSError("write %d failed" % self.n)
        for i, x in enumerate(d):
            self.mem[a + i] = x


def confirm(fake):
    s = hodmod.Session(fake, [("sound-heap", plan)])
    s._set("sound-heap", state="applied", msg="applied")
    s._confirm("sound-heap", checks, timeout=1, settle=0.3)
    return s.status()["sound-heap"]


ok = True
want = bytes.fromhex("08000000")
st = confirm(Fake(size=want, base=0xF0000000)); print("in effect:", st["state"], st["msg"]); ok &= st["state"] == "applied"
st = confirm(Fake(size=bytes.fromhex("01000000"), base=0xF89FC000)); print("late after the check:", st["state"], "|", st["msg"]); ok &= "too late" in st["msg"]
st = confirm(Fake(size=want, base=0)); print("allocation failed:", st["state"], "|", st["msg"]); ok &= "could not get" in st["msg"]
st = confirm(Fake()); print("game never boots:", st["state"], st["msg"]); ok &= st["state"] == "applied"

# rollback: 3 writes A, B, C; C fails; undo of B fails -> A must stay in (a prefix), and the message counts 2
f = Fake(fail_writes=(3, 4))
s = hodmod.Session(f, [])
todo = [(0x1000, b"\x01", b"\x00"), (0x2000, b"\x02", b"\x00"), (0x3000, b"\x03", b"\x00")]
try:
    s._write_all(todo)
except OSError as e:
    print("rollback:", e, {hex(a): f.mem.get(a) for a, _v, _e in todo})
    ok &= f.mem.get(0x1000) == 1 and f.mem.get(0x2000) == 2 and "2 changes" in str(e)

# known offset: right offset is used; a wrong offset whose 4 guard bytes match elsewhere is not trusted
e = hodmod.Exe(EXE)
w = next(w for g in p.m["groups"] for w in g["writes"] if w["id"].endswith("/size"))
print("known offset:", hex(hodmod.resolve_host(e, "wrexxial-v0.6.0", w)))
data = e.data
fake_rva = None
for _n, va, vs, raw, rs, x in e.sections:
    if x:
        pos = 0
        while fake_rva is None:
            pos = data.find(bytes([1,0,0,0]), raw + pos + 1, raw + rs) - raw
            if pos < 0:
                break
            if va + pos != 0x151EFD:
                fake_rva = va + pos
w2 = copy.deepcopy(w)
w2["target"]["rva"]["wrexxial-v0.6.0"] = fake_rva
print("decoy at", hex(fake_rva), "holds", e.read(fake_rva, 4).hex())
r = hodmod.resolve_host(e, "wrexxial-v0.6.0", w2)
print("with a wrong known offset ->", hex(r))
ok &= r == 0x151EFD
print("OK" if ok else "FAILED")
