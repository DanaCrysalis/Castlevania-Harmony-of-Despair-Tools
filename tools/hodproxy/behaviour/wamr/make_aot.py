"""make_aot.py: compiles the dev AOT folder's gas copies to .aot (WASM_LOADTIME_COMPILE.md C2; dev only).

Every <key>.wasm in the folder (written by the dev proxy when HOD_WASM_AOT_DIR names the folder and a module has no
.aot yet, or by hodwasmprep.exe) whose FNV-1a 64 is its key becomes <key>.aot (wamrc, the C2 flags) and
<key>.aot.fnv (the .aot's FNV-1a 64 in hex), which the proxy checks before loading it.

  py -3 make_aot.py <folder> [wamrc.exe]     (default wamrc: work\\wamr_build_2.4.6\\wamrc.exe)
"""
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
WAMRC = os.path.join(ROOT, "work", "wamr_build_2.4.6", "wamrc.exe")
FLAGS = ["--target=x86_64", "--bounds-checks=1", "--stack-bounds-checks=1", "--disable-simd", "--opt-level=3"]


def fnv64(b):
    h = 0xCBF29CE484222325
    for c in b:
        h = ((h ^ c) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    folder = sys.argv[1]
    wamrc = sys.argv[2] if len(sys.argv) > 2 else WAMRC
    made = bad = 0
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".wasm") or len(name) != 21:
            continue
        key = name[:16]
        src = os.path.join(folder, name)
        data = open(src, "rb").read()
        if "%016x" % fnv64(data) != key:
            print("skip %s: its bytes don't match its key" % name)
            bad += 1
            continue
        aot = os.path.join(folder, key + ".aot")
        if os.path.exists(aot) and os.path.exists(aot + ".fnv"):
            continue
        r = subprocess.run([wamrc] + FLAGS + ["-o", aot, src], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(aot):
            print("wamrc failed on %s: %s" % (name, (r.stdout + r.stderr).strip()[-300:]))
            bad += 1
            continue
        with open(aot + ".fnv", "w", newline="\n") as f:
            f.write("%016x\n" % fnv64(open(aot, "rb").read()))
        made += 1
        print("made %s.aot" % key)
    print("make_aot: %d made, %d failed" % (made, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
