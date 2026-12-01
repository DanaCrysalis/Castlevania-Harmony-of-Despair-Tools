import os, sys
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod
import capstone

p = hodmod.Patch(open(os.path.join(ROOT, r"tools\modloader\mods\charlotte-triple-jump.hodmod"), "rb").read())
print("id", p.id, "version", p.m["version"])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for rel in [r"recomps\wrexxial\game\harmonyrecomp.exe", r"recomps\wrexxial\game_v060_tag\harmonyrecomp.exe",
            r"recomps\wrexxial\backup_v0.5.1_bin\harmonyrecomp.exe",
            r"test_release\wrexxial-v0.5.1\HarmonyRecomp\harmonyrecomp.exe"]:
    exe = os.path.join(ROOT, rel)
    res = hodmod.check(p, exe, allowed={"code-patch"})
    print("\n==", rel, "->", res["status"], "|", res["reason"])
    plan = res["plan"] or {}
    lib, e = hodmod.module_library(exe, "dllcharlotte.dll")
    for wid, libname, rva, expect, value, _g in plan.get("early_lib") or []:
        cur = e.read(rva, len(expect))
        print("  %-22s %s rva %X len %d expect-ok %s" % (wid, libname, rva, len(expect), cur == expect))
        if rel.endswith(r"game\harmonyrecomp.exe") and len(value) > 4:
            for ins in md.disasm(value, rva):
                print("     %X %s %s" % (ins.address, ins.mnemonic, ins.op_str))
            nxt = list(md.disasm(e.read(rva + len(value), 8), rva + len(value)))[0]
            print("     next: %X %s %s" % (nxt.address, nxt.mnemonic, nxt.op_str))
