import os, sys
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hodlib import hodmod
import capstone

exe = os.path.join(ROOT, r"recomps\wrexxial\game\harmonyrecomp.exe")
lib, e = hodmod.module_library(exe, "dllcharlotte.dll")
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for g in sys.argv[1:]:
    guest = int(g, 16)
    h = e.host_func(guest, hodmod.MODULES["dllcharlotte.dll"][2])
    a, b = e.func_range(h)
    print("=== sub_%08X host rva %X..%X" % (guest, a, b))
    code = e.read(a, b - a)
    for ins in md.disasm(code, a):
        print("%08X  %-24s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
