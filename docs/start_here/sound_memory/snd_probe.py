"""Read the running game's sound heap (read-only): its size and place, and the banks loaded into it.

  .venv/Scripts/python.exe -I snd_probe.py [--watch SECONDS]

Heap descriptor 0x8291E354 {name, base, size}; heap globals 0x8291CB24 {base, end, regions}; bank job table
0x8291C420: 64 entries of 0x1C bytes {name index (0xEFFF: loaded by path), kind (1 xsb, 2 xwb, 3 streamed), group
(1 music, 2 voices, 4 SEL; 0 boot presets), address, size, ...}. docs/research/SOUND_HEAP.md.
"""
import argparse
import struct
import sys
import time

sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
from hodlib import hodmod, procs  # noqa: E402

GROUPS = {0: "boot", 1: "music", 2: "voices", 4: "SEL"}


def u32(proc, a):
    b = proc.guest(a, 4)
    return struct.unpack(">I", b)[0] if b else None


def snapshot(proc):
    size, base = u32(proc, 0x8291E35C), u32(proc, 0x8291E358)
    hb, he = u32(proc, 0x8291CB24), u32(proc, 0x8291CB28)
    out = {"desc_size": size, "desc_base": base, "heap_base": hb, "heap_end": he, "banks": []}
    raw = proc.guest(0x8291C420, 64 * 0x1C) or b""
    for i in range(len(raw) // 0x1C):
        v = struct.unpack_from(">7I", raw, i * 0x1C)
        if v[0] == 0xFFFFFFFF or not any(v):
            continue
        out["banks"].append({"slot": i, "name": v[0], "kind": v[1], "group": v[2], "addr": v[3], "size": v[4]})
    return out


def show(s):
    f = lambda v: "None" if v is None else "0x%08X" % v
    print("descriptor: size %s base %s | heap base %s end %s (%s MiB)" % (
        f(s["desc_size"]), f(s["desc_base"]), f(s["heap_base"]), f(s["heap_end"]),
        "%.1f" % ((s["heap_end"] - s["heap_base"]) / 2 ** 20) if s["heap_base"] and s["heap_end"] else "?"))
    used = 0
    for b in s["banks"]:
        used += b["size"]
        print("  slot %2d %-6s kind %d name %-6s at 0x%08X size %10d" % (
            b["slot"], GROUPS.get(b["group"], b["group"]), b["kind"], "path" if b["name"] == 0xEFFF else b["name"],
            b["addr"], b["size"]))
    print("  banks: %d, %.2f MB of bank data" % (len(s["banks"]), used / 1e6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", type=float, default=0, help="print again whenever the bank list changes, this long")
    a = ap.parse_args()
    pid = procs.find_pid("harmonyrecomp.exe")
    if not pid:
        raise SystemExit("the game is not running")
    proc = hodmod.Proc(pid)
    last = None
    end = time.time() + a.watch
    while True:
        s = snapshot(proc)
        key = [(b["group"], b["kind"], b["size"]) for b in s["banks"]]
        if key != last:
            print(time.strftime("%H:%M:%S"), "pid", pid)
            show(s)
            last = key
        if time.time() >= end or not proc.alive():
            break
        time.sleep(0.5)


if __name__ == "__main__":
    main()
