"""M5 attack-box game check (2026-11-30): focus the game, walk the player to x=<target> with a ViGEm pad, then for
<hold> s log the player's HP / x and each listed stand-in's body and attack-box collision records (flags, power,
rect); while an attack box is registered, step the player into it (to tell "not registered" from "out of reach").
usage: py -3.12 m5_bite_walk.py <exe> <target> <hold> <stand-in hex,stand-in hex>  (stand-ins: vtable 0x821E1960)"""
import ctypes, os, struct, sys, time
sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
import dump_guest as dg
import vgamepad as vg

exe, target, hold = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
dg.set_target(exe)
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
SI = [int(a, 16) for a in sys.argv[4].split(",")]
G = u32(0x8291D918)


def rec(id_):
    if id_ == 0xFFFFFFFF:
        return None
    area, idx = (id_ >> 22) & 0xFF, id_ & 0x3FFFFF
    at = u32(u32(G + 4) + 4 * area)
    r = u32(u32(at + 48 + 4) + 4 * idx)
    w = struct.unpack(">8I", rd(r, 32))
    sh = struct.unpack(">2I4f", rd(w[3], 24))
    return "flags=%08x owner=%x pow=%d rect=(%.1f,%.1f)-(%.1f,%.1f)" % (w[1], w[4], w[6], *sh[2:])


def line(tag):
    out = ["%s %.2f HP=%.0f px=%.1f py=%.1f" % (tag, time.time() - t0, f32(stats + 4), f32(po + 0x8EC), f32(po + 0x8F0))]
    for s in SI:
        sp = u32(s + 264)
        g = u32(sp + 4)
        d = u32(u32(s + 62376))
        out.append("  b%x x=%.1f a0=%d a1=%d xid=%x %s main=%s" % (s & 0xFFFF, f32(s + 88), u32(u32(sp) + 8) >> 16,
                   u32(g + 8) >> 16, u32(d), rec(u32(d)), rec(u32(s + 452))))
    print("\n".join(out), flush=True)


import play_chapter
u = ctypes.windll.user32
u.keybd_event(0x12, 0, 0, 0); u.SetForegroundWindow(play_chapter.find_window()); u.keybd_event(0x12, 0, 2, 0)
pad = vg.VX360Gamepad()
time.sleep(1.2)
B = vg.XUSB_BUTTON
t0 = time.time()
hist = []
n = 0
while time.time() - t0 < 20:
    x = f32(po + 0x8EC)
    if abs(x - target) <= 5:
        break
    d = B.XUSB_GAMEPAD_DPAD_RIGHT if target > x else B.XUSB_GAMEPAD_DPAD_LEFT
    hist.append(x)
    stuck = len(hist) > 15 and abs(hist[-15] - x) < 1.0
    pad.reset(); pad.press_button(button=d)
    if stuck:
        pad.press_button(button=B.XUSB_GAMEPAD_A); pad.update(); time.sleep(0.35)
        pad.reset(); pad.press_button(button=d); hist.clear()
    pad.update()
    n += 1
    if n % 25 == 0:
        line("walk")
    time.sleep(0.02)
pad.reset(); pad.update()
t1 = time.time()
last = None
done = 0
while time.time() - t1 < hold:
    line("hold")
    s0 = SI[-1]
    xid = u32(u32(u32(s0 + 62376)))
    if xid != 0xFFFFFFFF and done < 2:
        area, idx = (xid >> 22) & 0xFF, xid & 0x3FFFFF
        r = u32(u32(u32(u32(G + 4) + 4 * area) + 52) + 4 * idx)
        x0, y0, x1, y1 = struct.unpack(">4f", rd(u32(r + 12) + 8, 16))
        px = f32(po + 0x8EC)
        bx = f32(s0 + 88)
        inside = x0 - 3 < px < x1 + 3
        if not inside:
            d = B.XUSB_GAMEPAD_DPAD_LEFT if px > x1 else B.XUSB_GAMEPAD_DPAD_RIGHT
            pad.reset(); pad.press_button(button=d); pad.update(); time.sleep(0.03); pad.reset(); pad.update()
            print("STEP px=%.1f box=%.1f-%.1f" % (px, x0, x1), flush=True)
        else:
            print("IN px=%.1f box=%.1f-%.1f HP=%.0f" % (px, x0, x1, f32(stats + 4)), flush=True)
    elif xid == 0xFFFFFFFF and done == 0 and any(l for l in []):
        pass
    time.sleep(0.02)
del pad
