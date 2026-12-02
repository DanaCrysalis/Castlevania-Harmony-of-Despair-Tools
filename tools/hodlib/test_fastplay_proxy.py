"""Play's fast start and the proxy next to the game, outside the game: by default a different HoD proxy build next to the
game is replaced by tools/bin's (as before); --keep-proxy leaves a tester's build there, --proxy places a chosen build, and
a file that is not a proxy build is refused. A fake game folder and proxy files; the game is never started.
  .venv/Scripts/python.exe -I tools/hodlib/test_fastplay_proxy.py"""
import os
import shutil
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
from hodlib import enemyproxy as ep  # noqa: E402

FAILS = []


def check(cond, what):
    print("%s %s" % ("ok  " if cond else "FAIL", what))
    if not cond:
        FAILS.append(what)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def fake_pe():
    b = bytearray(0x400)
    b[0:2] = b"MZ"
    struct.pack_into("<I", b, 0x3C, 0x80)
    b[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<I", b, 0x80 + 8, 0x6AF3B5DA)
    struct.pack_into("<I", b, 0x80 + 24 + 56, 0x00D40000)
    return bytes(b)


def main():
    root = tempfile.mkdtemp(prefix="fastplay_proxy_")
    saved = (ep.PROXY, ep._approved_path, ep._game_running)
    try:
        gdir = os.path.join(root, "game")
        exe = os.path.join(gdir, "harmonyrecomp.exe")
        write(exe, b"MZ fake exe importing rexruntime.dll")
        write(os.path.join(gdir, "rexruntime.dll"), fake_pe())
        tools_proxy = os.path.join(root, "tools", "dxgi.dll")
        test_proxy = os.path.join(root, "test", "dxgi.dll")
        write(tools_proxy, ep.PROXY_MARK + b"\0tools build")
        write(test_proxy, ep.PROXY_MARK + b"\0test build with boss rules")
        ep.PROXY = tools_proxy
        ep._approved_path = lambda: os.path.join(root, "approved.json")
        ep._game_running = lambda e: False
        market = os.path.join(root, "market")
        os.makedirs(market)
        dxgi = os.path.join(gdir, "dxgi.dll")
        tools_md5, test_md5 = ep.proxy_md5(tools_proxy), ep.proxy_md5(test_proxy)
        check(tools_md5 and test_md5 and tools_md5 != test_md5, "two different proxy builds")

        def reset():
            shutil.rmtree(os.path.join(gdir, ep.FOLDER), ignore_errors=True)
            if os.path.exists(dxgi):
                os.remove(dxgi)
            ep._SHA.clear()

        reset()   # nothing next to the game: tools/bin's is placed, with or without --keep-proxy
        check(ep.prepare_fastplay(exe, market, keep_proxy=True) and ep.proxy_md5(dxgi) == tools_md5,
              "no proxy there: tools/bin's is placed even with keep_proxy")
        reset()
        shutil.copyfile(test_proxy, dxgi)
        check(ep.prepare_fastplay(exe, market) and ep.proxy_md5(dxgi) == tools_md5,
              "default: a different proxy build next to the game is replaced by tools/bin's (unchanged behaviour)")
        reset()
        shutil.copyfile(test_proxy, dxgi)
        check(ep.prepare_fastplay(exe, market, keep_proxy=True) and ep.proxy_md5(dxgi) == test_md5
              and ep.PROXY == tools_proxy, "keep_proxy: the tester's build stays, the module's PROXY is put back")
        check(os.path.exists(os.path.join(gdir, ep.FOLDER, ep.KEEP)), "keep_proxy: the fast start's keep file is there")
        reset()
        write(dxgi, b"another mod's dxgi, not the proxy")
        check(ep.prepare_fastplay(exe, market, keep_proxy=True) and ep.proxy_md5(dxgi) == tools_md5
              and os.path.exists(os.path.join(gdir, ep.CHAIN)),
              "keep_proxy with another mod's dxgi.dll: tools/bin's is placed, the other one chained")
        reset()
        shutil.copyfile(tools_proxy, dxgi)
        check(ep.prepare_fastplay(exe, market, proxy=test_proxy) and ep.proxy_md5(dxgi) == test_md5
              and ep.PROXY == tools_proxy, "proxy=<file>: that build is placed over tools/bin's")
        reset()
        raised = False
        try:
            ep.prepare_fastplay(exe, market, proxy=os.path.join(root, "market", "nothing.dll"))
        except ep.SyncError:
            raised = True
        check(raised and not os.path.exists(dxgi), "proxy=<missing file>: refused, nothing placed")
        write(os.path.join(root, "fake.dll"), b"not a proxy")
        raised = False
        try:
            ep.prepare_fastplay(exe, market, proxy=os.path.join(root, "fake.dll"))
        except ep.SyncError:
            raised = True
        check(raised and not os.path.exists(dxgi), "proxy=<not a proxy build>: refused, nothing placed")
        check(ep.proxy_md5(os.path.join(root, "gone.dll")) is None, "proxy_md5 of a missing file is None")
    finally:
        ep.PROXY, ep._approved_path, ep._game_running = saved
        shutil.rmtree(root, ignore_errors=True)
    print("\n%s" % ("all ok" if not FAILS else "%d FAILED" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
