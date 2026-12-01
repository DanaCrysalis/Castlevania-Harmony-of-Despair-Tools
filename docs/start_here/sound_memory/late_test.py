"""Session.apply_early against a fake game process: in time, too late, already in, a failed write's rollback."""
import os, sys, struct
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod

EXE = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
p = hodmod.Patch(os.path.join(ROOT, r"tools\modloader\mods\sound-heap.hodmod"))
plan = hodmod.check(p, EXE, None, {"size": "128"}, set(hodmod.CAPABILITIES))["plan"]
e = hodmod.Exe(EXE)
BASE = 0x40000000


class Fake:
    def __init__(self, heap_size=0, fail_at=None):
        self.mem = {}
        for wid, rva, expect, val, g in plan["early"]:
            for i, b in enumerate(expect):
                self.mem[BASE + rva + i] = b
        self.guest_mem = {hodmod.GUEST_BASE + 0x8291E35C + i: b for i, b in enumerate(struct.pack(">I", heap_size))}
        self.log, self.fail_at = [], fail_at

    def alive(self):
        return True

    def exe_base(self):
        return BASE

    def read(self, addr, n):
        src = self.guest_mem if addr >= hodmod.GUEST_BASE else self.mem
        if addr >= hodmod.GUEST_BASE and addr not in src:
            return b"\0" * n
        return bytes(src[addr + i] for i in range(n))

    def guest(self, addr, n):
        return self.read(hodmod.GUEST_BASE + addr, n)

    def write(self, addr, data, code=False):
        self.log.append((addr - BASE, data.hex()))
        if self.fail_at is not None and len(self.log) == self.fail_at:
            raise OSError("writing at %X did not hold" % addr)
        for i, b in enumerate(data):
            self.mem[addr + i] = b


def run(fake):
    s = hodmod.Session(fake, [("sound-heap", plan)])
    s.apply_early(timeout=1)
    return s.status()["sound-heap"]


ok = True
f = Fake()
st = run(f)
print("in time:", st["state"], st["msg"], f.log)
ok &= st["state"] == "applied" and [w[1] for w in f.log] == ["00000008", "08000000"]
f = Fake(heap_size=0x1000000)
st = run(f)
print("too late:", st["state"], "|", st["msg"], f.log)
ok &= st["state"] == "failed" and "too late" in st["msg"] and not f.log
f = Fake(heap_size=0x8000000)
for wid, rva, expect, val, g in plan["early"]:
    for i, b in enumerate(val):
        f.mem[BASE + rva + i] = b
st = run(f)
print("already in (second loader start):", st["state"], st["msg"], f.log)
ok &= st["state"] == "applied" and not f.log
f = Fake(fail_at=2)
st = run(f)
print("second write fails:", st["state"], "|", st["msg"], f.log)
ok &= st["state"] == "failed" and f.log[-1][1] == "00000001"   # (alloc put back)
print("OK" if ok else "FAILED")
