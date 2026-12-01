"""M5 own-shot game check (2026-11-30): track the shot objects of the shot module at 0x86B00000 (m5_test_enemies.py's
DLL_M5sht) for N seconds: position +0x5C, velocity +0x64, killed +0x1F0, attack on +0x208 (SHOT_MODULE_CONTRACT.md),
and the player's HP / x. Scans guest 0x40A00000..0x40E00000 each round. usage: python m5_shots.py <exe> <secs>"""
import struct, sys, time
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
import dump_guest as dg
dg.set_target(sys.argv[1])
k32, h = dg.open_process(dg.find_pid())
rd = lambda a, n=4: dg.read_guest(k32, h, a, n)
u32 = lambda a: int.from_bytes(rd(a), "big")
f32 = lambda a: struct.unpack(">f", rd(a))[0]
m = u32(0x8291D9F0)
table, end = u32(m + 0xAC), u32(m + 0xB0)
raw = rd(table, end - table)
objs = [o for o in (struct.unpack_from(">I", raw, i * 16 + 4)[0] for i in range((end - table) // 16)) if o]
po = [o for o in objs if (u32(o + 8) & 2) and u32(o + 0x930) == 1][0]
stats = u32(u32(po + 0x924) + 88)


def scan():
    found = []
    for base in range(0x40A00000, 0x40E00000, 0x100000):
        d = rd(base, 0x100000)
        if not d:
            continue
        for i in range(0, len(d) - 0x300, 4):
            v = struct.unpack_from(">I", d, i)[0]
            if 0x86B00000 <= v < 0x86C00000 and v & 3 == 0:
                x, y = struct.unpack_from(">ff", d, i + 0x5C)
                if 0 < x < 5000 and 0 < y < 5000 and d[i + 0x1F0] in (0, 1) and d[i + 0x208] in (0, 1):
                    vt0 = u32(v)
                    if vt0 and 0x86B00000 <= vt0 < 0x86C00000:
                        found.append(base + i)
    return found


t0 = time.time()
seen = {}
while time.time() - t0 < float(sys.argv[2]):
    sh = scan()
    hp, px = f32(stats + 4), f32(po + 0x8EC)
    row = []
    for a in sh:
        x, y, vx, vy = struct.unpack(">4f", rd(a + 0x5C, 16))
        row.append("%x:(%.0f,%.0f) v=(%.0f,%.0f) k=%d atk=%d" % (a & 0xFFFFFF, x, y, vx, vy, rd(a + 0x1F0, 1)[0], rd(a + 0x208, 1)[0]))
    print("%.2f HP=%.0f px=%.1f n=%d | %s" % (time.time() - t0, hp, px, len(sh), " ; ".join(row)), flush=True)
