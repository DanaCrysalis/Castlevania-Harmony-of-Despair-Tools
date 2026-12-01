import sys
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
from hodlib.hodmod import Exe
import capstone
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
p = sys.argv[1]
a, b = int(sys.argv[2], 16), int(sys.argv[3], 16)
e = Exe(p)
for ins in md.disasm(e.read(a, b - a), a):
    print(hex(ins.address), ins.bytes.hex().ljust(24), ins.mnemonic, ins.op_str)
