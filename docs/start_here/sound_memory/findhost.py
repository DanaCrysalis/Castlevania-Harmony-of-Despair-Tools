import sys, os
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
from hodlib.hodmod import Exe
import capstone
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
paths = sys.argv[1:] or [r"C:\Users\<you>\Desktop\HoD Map Editor\recomps\wrexxial\game\harmonyrecomp.exe",
         r"C:\Users\<you>\Desktop\HoD Map Editor\recomps\wrexxial\game_v060_tag\harmonyrecomp.exe"]
for p in paths:
    if not os.path.exists(p):
        print("missing", p); continue
    e = Exe(p)
    print("==", p, e.sha256[:16], e.build, e.family)
    h = e.host_func(0x82221030)
    r = e.func_range(h)
    print("host", hex(h), [hex(x) for x in r])
    b, en = r
    code = e.read(b, en - b)
    hits = []
    i = code.find(b"\x00\x00\x00\x01")
    while i >= 0:
        hits.append(b + i); i = code.find(b"\x00\x00\x00\x01", i + 1)
    print("imm hits", [hex(x) for x in hits])
    for ins in md.disasm(code, b):
        if "0x1000000" in ins.op_str:
            ctx = e.read(ins.address - 8, 8 + ins.size + 8)
            print(hex(ins.address), ins.mnemonic, ins.op_str, ins.bytes.hex(), "| ctx", ctx.hex())
