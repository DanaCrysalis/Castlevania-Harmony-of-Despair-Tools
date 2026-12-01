"""Which sound banks the running game holds: the job table at 0x8291C420 (64 x 0x1C) and the bank names at each address."""
import struct
import sys

sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
import dump_guest as dg  # noqa: E402

k32, h = dg.open_process(dg.find_pid())
tab = dg.read_guest(k32, h, 0x8291C420, 64 * 0x1C)
heap = struct.unpack_from(">3I", dg.read_guest(k32, h, 0x8291CB24, 12))
print("heap base %08X end %08X (size %d)" % (heap[0], heap[1], heap[1] - heap[0]))
for i in range(64):
    w = struct.unpack_from(">7I", tab, i * 0x1C)
    if not any(w):
        continue
    names = []
    for a in (w[3], w[4], w[5]):
        if 0x40000000 <= a < 0xA0000000:
            b = dg.read_guest(k32, h, a, 0x100)
            for off in (0, 0x18):
                m = b[off:off + 4]
                if m == b"WBND":   # wave bank: name at segs[0] offset + 8 (big-endian, header at 0x0C)
                    seg0 = struct.unpack_from(">I", b, off + 0x0C)[0]
                    nb = dg.read_guest(k32, h, a + off + seg0 + 8, 64)
                    names.append("xwb:" + nb.split(b"\0")[0].decode("latin-1"))
                elif m == b"SDBK":
                    names.append("xsb@%08X" % (a + off))
    print("%2d %s %s" % (i, " ".join("%08X" % x for x in w), " ".join(names)))
