"""Room share (roomshare.py) without Steam: two Share objects wired to each other, files of several sizes, the
window, a damaged file, files from someone who isn't the host, asks and refusals, a stalled sender.

  .venv/Scripts/python.exe -I tools/modloader/test_roomshare.py
"""
import os
import shutil
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from modloader import roomshare as rs  # noqa: E402

FAILS = []


def check(what, ok):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def wait(cond, secs=10.0):
    t = time.time()
    while time.time() - t < secs:
        if cond():
            return True
        time.sleep(0.01)
    return False


class Pair:
    """Host H and player P; messages go straight to the other side's handle (in order, like Steam's reliable)."""

    def __init__(self, tmp, tamper=None, drop_acks=False):
        self.files, self.asks, self.nos, self.sent = [], [], [], []
        self.tamper, self.drop_acks, self.full = tamper, drop_acks, None
        self.lock = threading.RLock()   # (an ack is sent while a chunk is being handled: same thread, nested)
        self.h = rs.Share(lambda peer, d: self._deliver("H", peer, d), os.path.join(tmp, "h"),
                          lambda *a: None, lambda peer, purpose: self.asks.append((peer, purpose)))
        self.p = rs.Share(lambda peer, d: self._deliver("P", peer, d), os.path.join(tmp, "p"),
                          lambda peer, purpose, tok, path: self.files.append((peer, purpose, tok, path)),
                          lambda *a: None, lambda peer, purpose, why: self.nos.append((purpose, why)))
        self.p.accept_from = "H"
        self.p.want(rs.BUNDLE)   # (as if this player had asked for the files)

    def _deliver(self, frm, to, data):
        with self.lock:   # (in order, one at a time)
            self.sent.append((frm, data[1], len(data)))
            if self.tamper and frm == "H" and data[1] == rs.CHUNK:
                data = self.tamper(data)
            if self.drop_acks and data[1] == rs.ACK:
                return True
            if self.full and frm == "H" and data[1] == rs.CHUNK and self.full[0] > 0:
                self.full[0] -= 1   # (Steam's buffer full: not taken this time)
                return False
            (self.p if to == "P" else self.h).handle(frm, data)
            return True


tmp = tempfile.mkdtemp()
try:
    for size in (0, 1, rs.CHUNK_SIZE, rs.CHUNK_SIZE * 7 + 13):
        pr = Pair(os.path.join(tmp, "s%d" % size))
        src = os.path.join(tmp, "src%d.bin" % size)
        data = os.urandom(size)
        open(src, "wb").write(data)
        pr.h.offer("P", rs.LIST, src)
        ok = wait(lambda: pr.files)
        got = open(pr.files[0][3], "rb").read() if ok else None
        check("a %d-byte file arrives whole, named <token>.hodlist" % size,
              ok and got == data and pr.files[0][3].endswith(pr.files[0][2] + ".hodlist"))
        if size > rs.CHUNK_SIZE * rs.WINDOW:
            in_flight, worst = 0, 0
            for frm, op, _ in pr.sent:
                in_flight += 1 if op == rs.CHUNK else -1 if op == rs.ACK else 0
                worst = max(worst, in_flight)
            check("never more than the window in flight", worst <= rs.WINDOW + 1)

    big = os.path.join(tmp, "big.bin")
    open(big, "wb").write(os.urandom(rs.CHUNK_SIZE * 3))
    flip = lambda d: d[:-1] + bytes([d[-1] ^ 1])   # noqa: E731
    pr = Pair(os.path.join(tmp, "bad"), tamper=flip)
    pr.h.offer("P", rs.BUNDLE, big)
    time.sleep(1.0)
    left = os.listdir(os.path.join(tmp, "bad", "p")) if os.path.isdir(os.path.join(tmp, "bad", "p")) else []
    check("a damaged file is thrown away (SHA-256), nothing left behind", not pr.files and left == [])

    pr = Pair(os.path.join(tmp, "stranger"))
    pr.p.accept_from = "SOMEONE ELSE"
    pr.h.offer("P", rs.LIST, big)
    time.sleep(0.5)
    check("files from anyone but the host are not taken", not pr.files)

    pr = Pair(os.path.join(tmp, "ask"))
    pr.p.ask("H", rs.BUNDLE)
    pr.h.refuse("P", rs.BUNDLE, "the host hasn't allowed\ndownloads")
    check("asks reach the host; refusals come back as one line", pr.asks == [("P", rs.BUNDLE)]
          and pr.nos == [(rs.BUNDLE, "the host hasn't allowed downloads")])

    pr = Pair(os.path.join(tmp, "junk"))
    for junk in (b"", b"S", b"S\x01", b"S\x02\x00\x00\x00\x01\x00\x00\x00\x00xx", b"S\x09", b"X\x01" + b"\x00" * 50):
        pr.p.handle("H", junk)
        pr.h.handle("P", junk)
    check("junk messages are ignored", not pr.files and not pr.asks)

    pr = Pair(os.path.join(tmp, "toobig"))
    import struct
    pr.p.handle("H", rs._msg(rs.OFFER, rs._OFFER.pack(7, rs.LIST, rs.MAX_SIZE[rs.LIST] + 1, b"\x00" * 32)))
    check("an offer over the size limit is refused", pr.p.progress(rs.LIST) is None)

    pr = Pair(os.path.join(tmp, "stall"))
    pr.p.handle("H", rs._msg(rs.OFFER, rs._OFFER.pack(9, rs.BUNDLE, 1000, b"\x00" * 32)))
    check("progress while a file arrives", pr.p.progress(rs.BUNDLE) == (0, 1000))
    for k in pr.p.incoming:
        pr.p.incoming[k]["at"] -= rs.IDLE + 1
    pr.p.tick()
    check("a file that stopped arriving is dropped, its part file removed",
          pr.p.progress(rs.BUNDLE) is None and not [f for f in os.listdir(os.path.join(tmp, "stall", "p"))])

    rs.ACK_WAIT = 0.5
    pr = Pair(os.path.join(tmp, "noack"), drop_acks=True)
    pr.h.offer("P", rs.BUNDLE, big)
    check("a sender with no acks gives up (and tells the other side)",
          wait(lambda: not pr.h.outgoing, 5.0) and any(op == rs.CANCEL for _, op, _ in pr.sent))

    pr = Pair(os.path.join(tmp, "notasked"))
    pr.p.unwant(rs.BUNDLE)
    pr.h.offer("P", rs.BUNDLE, big)
    time.sleep(0.5)
    check("the files bundle is taken only after this player asked for it", not pr.files)

    rs.ACK_WAIT = 30.0
    pr = Pair(os.path.join(tmp, "full"))
    pr.full = [5]
    pr.h.offer("P", rs.BUNDLE, big)
    check("a chunk Steam won't take yet (buffer full) is sent again, not lost", wait(lambda: pr.files, 10.0)
          and open(pr.files[0][3], "rb").read() == open(big, "rb").read())

    pr = Pair(os.path.join(tmp, "once"))
    a = pr.h.offer("P", rs.BUNDLE, big)
    b = pr.h.offer("P", rs.BUNDLE, big)
    check("one file of a kind on its way to a player at a time", a is not False and b is False)
    wait(lambda: pr.files)

    pr = Pair(os.path.join(tmp, "keep"))
    small = os.path.join(tmp, "small.bin")
    open(small, "wb").write(b"x" * 10)
    pr.h.offer("P", rs.LIST, small)
    wait(lambda: len(pr.files) == 1)
    pr.h.offer("P", rs.LIST, small)
    wait(lambda: len(pr.files) == 2)
    check("only the newest file of a kind is kept", not os.path.exists(pr.files[0][3]) and os.path.exists(pr.files[1][3]))
    pr.p.close()
    check("leaving removes the files that came", not os.path.exists(pr.files[1][3]))

    pr = Pair(os.path.join(tmp, "close"))
    pr.p.handle("H", rs._msg(rs.OFFER, rs._OFFER.pack(11, rs.BUNDLE, 1000, b"\x00" * 32)))
    pr.p.close()
    check("leaving the room drops what was arriving", pr.p.progress(rs.BUNDLE) is None)

    pr = Pair(os.path.join(tmp, "stop"))
    pr.full = [10 ** 9]   # (the transfer can't finish: Steam never takes a chunk)
    pr.h.offer("P", rs.BUNDLE, big)
    wait(lambda: pr.p.progress(rs.BUNDLE) is not None, 3.0)
    pr.h.stop(rs.BUNDLE)
    pr.p.stop(rs.BUNDLE)
    check("the game starting stops the files both ways", wait(lambda: not pr.h.outgoing, 3.0)
          and pr.p.progress(rs.BUNDLE) is None and not pr.p.expecting(rs.BUNDLE))

    pr = Pair(os.path.join(tmp, "want"))
    check("an ask for the files is open", pr.p.expecting(rs.BUNDLE))
    pr.p.handle("H", rs._msg(rs.OFFER, rs._OFFER.pack(12, rs.BUNDLE, 1000, b"\x00" * 32)))
    for k in pr.p.incoming:
        pr.p.incoming[k]["at"] -= rs.IDLE + 1
    pr.p.tick()
    check("a transfer that stopped closes the ask: the player can ask again", not pr.p.expecting(rs.BUNDLE))
    pr.p.want(rs.BUNDLE)
    pr.p.expect[rs.BUNDLE] = time.monotonic() - 1
    check("an ask that got no answer runs out", not pr.p.expecting(rs.BUNDLE))
    pr.p.want(rs.BUNDLE)
    pr.p.set_source("NEW HOST")
    check("a new host: nothing asked of the old one counts", not pr.p.expecting(rs.BUNDLE))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
