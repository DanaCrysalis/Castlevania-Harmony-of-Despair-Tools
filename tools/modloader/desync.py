"""Desync check for online co-op (docs/research/ONLINE_SYNC_AND_DESYNC.md, plan (2)).

An opt-in switch in the Online dialog. While the game runs online, the Mod Loader reads a small fingerprint of the
stage's enemies out of the game's memory twice a second (ReadProcessMemory, as tools/dump_guest.py does: guest
address G is host 0x1_0000_0000 + G, big-endian). Every 2 s it sends the fingerprint to the other players over the
Steam bridge's control channel, and compares the ones it gets with its own. A difference that lasts gives a warning
in the dialog and a line in online_desync.log. Nothing is written to the game, nothing is hooked, and nothing is
blocked: it only reads and tells.

What HoD keeps in sync, and why these checks (the research doc, section 1): every machine runs every enemy; the host
sends the AI decisions; each machine keeps its own enemy HP and adds the damage deltas the attacker sends (type 3);
a death on one machine forces it on the others (type 9). Enemy net ids follow spawn order. So:
- the same net id with a different max HP = the machines have different enemies (different levels, mods, clones);
- an enemy dead here and alive there for a while = a lost death, or a lost damage delta;
- different HP while neither side has taken damage for a while = a lost damage delta.
"""
import ctypes
import os
import struct
import threading
import time

# ---------------------------------------------------------------- where things are in the game (guest addresses)
GUEST_BASE = 0x100000000
GAME_STATE = 0x82933588          # (hodlib/hodmod.py)
PRESENCE = GAME_STATE + 0x1013   # 4 = entering a stage, 5 = in-stage places (docs/research/FAST_PLAY.md 2.2)
CHAPTER = GAME_STATE + 4035      # u8 chapter list position, +4036 difficulty (FAST_PLAY.md 2.5)
ENEMY_MANAGER = 0x8291D8F4       # pointer; +20/+24 begin/end of the enemy handle vector (sub_8224DCE8)
HANDLE_TABLE = 0x8291D9F0        # pointer; +172 the table: entry (handle << 4) & 0xFFFF0 = (handle, object)
E_HP, E_ID, E_PENDING = 152, 552, 576   # f32 HP, f32 max HP at +156; u16 net id; f32 incoming damage (sub_8224B5F0)
MAX_ENEMIES = 512
NO_ID = 0xFFFF


def _guest_ok(a):
    return 0x10000 <= a < 0xFFFF0000


class GameMemory:
    """Read-only access to a running game's guest memory (one process, by its exe's full path)."""

    def __init__(self, pid):
        import ctypes.wintypes as wt
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.OpenProcess.restype = wt.HANDLE
        self.k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                               ctypes.POINTER(ctypes.c_size_t)]
        self.k32.CloseHandle.argtypes = [wt.HANDLE]
        self.h = self.k32.OpenProcess(0x0010 | 0x0400, False, pid)   # (PROCESS_VM_READ | QUERY_INFORMATION)
        if not self.h:
            raise OSError(ctypes.get_last_error(), "can't read the game's memory")
        self._buf = ctypes.create_string_buffer(4096)

    def read(self, guest, n):
        """n bytes, or None when any of them can't be read."""
        if not _guest_ok(guest) or n <= 0 or n > len(self._buf):
            return None
        got = ctypes.c_size_t()
        if not self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(GUEST_BASE + guest), self._buf, n,
                                          ctypes.byref(got)) or got.value != n:
            return None
        return self._buf.raw[:n]

    def close(self):
        if self.h:
            self.k32.CloseHandle(self.h)
            self.h = None


def _u32(mem, a):
    b = mem.read(a, 4)
    return None if b is None else struct.unpack(">I", b)[0]


def read_fingerprint(mem):
    """{"stage": (chapter, difficulty) or None, "enemies": {net id: (hp, max hp, pending damage)}} or None when the
    read failed (the game mid-change: try again next time)."""
    head = mem.read(PRESENCE, 1)
    if head is None:
        return None
    if head[0] not in (4, 5):
        return {"stage": None, "enemies": {}}
    st = mem.read(CHAPTER, 2)
    mgr, table = _u32(mem, ENEMY_MANAGER), _u32(mem, HANDLE_TABLE)
    if st is None or mgr is None or table is None:
        return None
    if not mgr or not table:
        return {"stage": (st[0], st[1]), "enemies": {}}
    vec = mem.read(mgr + 20, 8)
    tbl = _u32(mem, table + 172)
    if vec is None or tbl is None or not _guest_ok(tbl):
        return None
    begin, end = struct.unpack(">II", vec)
    n = (end - begin) // 4 if end >= begin else -1
    if n < 0 or n > MAX_ENEMIES:
        return None
    raw = mem.read(begin, n * 4) if n else b""
    if raw is None:
        return None
    enemies = {}
    for (h,) in struct.iter_unpack(">I", raw):
        if not h:
            continue
        ent = mem.read(tbl + ((h << 4) & 0xFFFF0), 8)
        if ent is None:
            continue
        h2, obj = struct.unpack(">II", ent)
        if h2 != h or not _guest_ok(obj):
            continue
        hp = mem.read(obj + E_HP, 8)
        nid = mem.read(obj + E_ID, 2)
        pend = mem.read(obj + E_PENDING, 4)
        if hp is None or nid is None or pend is None:
            continue
        net = struct.unpack(">H", nid)[0]
        if net == NO_ID:
            continue
        cur, top = struct.unpack(">ff", hp)
        p = struct.unpack(">f", pend)[0]
        if not all(x == x and abs(x) < 1e9 for x in (cur, top, p)):   # (NaN or garbage: a torn read)
            continue
        enemies[net] = (cur, top, p)
    return {"stage": (st[0], st[1]), "enemies": enemies}


# ---------------------------------------------------------------- the message: a fingerprint on the wire
MSG_KIND = 0x44   # "D": the first byte of a control-channel message from this module
MSG_VERSION = 1
_MSG = struct.Struct(">BBBBBH")   # kind, version, in stage, chapter, difficulty, count
_ENEMY = struct.Struct(">Hffb")   # net id, hp, max hp, damage pending (0/1)


def encode(fp):
    st = fp.get("stage")
    items = sorted(fp.get("enemies", {}).items())[:MAX_ENEMIES]
    out = [_MSG.pack(MSG_KIND, MSG_VERSION, 1 if st else 0, st[0] if st else 0, st[1] if st else 0, len(items))]
    out += [_ENEMY.pack(i, float(hp), float(top), 1 if p > 0 else 0) for i, (hp, top, p) in items]
    return b"".join(out)


def decode(data):
    """The fingerprint a peer sent, or None for anything malformed (a peer's bytes are not trusted)."""
    if len(data) < _MSG.size:
        return None
    kind, ver, on, ch, diff, n = _MSG.unpack_from(data)
    if kind != MSG_KIND or ver != MSG_VERSION or n > MAX_ENEMIES or len(data) != _MSG.size + n * _ENEMY.size:
        return None
    enemies = {}
    for k in range(n):
        i, hp, top, p = _ENEMY.unpack_from(data, _MSG.size + k * _ENEMY.size)
        if not all(x == x and abs(x) < 1e9 for x in (hp, top)):
            return None
        enemies[i] = (hp, top, 1.0 if p else 0.0)
    return {"stage": (ch, diff) if on else None, "enemies": enemies}


# ---------------------------------------------------------------- comparing
HOLD_MISSING = 10.0   # s an enemy may exist on one side only (spawns and removals reach the machines at their own pace)
HOLD_DEAD = 5.0       # s dead on one side, alive on the other (a death reaches the others within a moment)
HP_QUIET = 3.0        # s with no HP change and no damage pending on both sides before HP is compared
HOLD_HP = 2.0         # s the HP difference must then last
HP_TOLERANCE = 1.0
REPEAT = 60.0         # s before the same problem is warned about again
STALE = 8.0           # s: a peer's fingerprint older than this is not compared


class Side:
    """One machine's latest fingerprint, and when each enemy's HP last changed."""

    def __init__(self):
        self.fp, self.at, self.changed = None, 0.0, {}

    def update(self, fp, now):
        old = (self.fp or {}).get("enemies", {}) if self.fp and fp and self.fp.get("stage") == fp.get("stage") else {}
        for i, (hp, _top, p) in fp.get("enemies", {}).items():
            was = old.get(i)
            if was is None or abs(was[0] - hp) > 1e-3 or p > 0:
                self.changed[i] = now
        for i in list(self.changed):
            if i not in fp.get("enemies", {}):
                del self.changed[i]
        self.fp, self.at = fp, now

    def quiet(self, i, now):
        return now - self.changed.get(i, now) >= HP_QUIET


class Checker:
    """Compares this machine's fingerprints with each peer's. Problems that last are warned about once per REPEAT."""

    def __init__(self, warn):
        self.warn = warn   # warn(peer, key, text)
        self.local = Side()
        self.peers = {}    # peer -> Side
        self.since = {}    # (peer, key) -> when the problem was first seen
        self.told = {}     # (peer, key) -> when it was last warned about

    def local_update(self, fp, now):
        self.local.update(fp, now)

    def remote_update(self, peer, fp, now):
        self.peers.setdefault(peer, Side()).update(fp, now)

    def forget(self, peer):
        self.peers.pop(peer, None)
        for d in (self.since, self.told):
            for k in [k for k in d if k[0] == peer]:
                del d[k]

    def compare(self, now, name=lambda p: str(p)):
        seen = set()
        a = self.local.fp
        for peer, side in self.peers.items():
            b = side.fp
            if not a or not b or now - side.at > STALE or not a["stage"] or a["stage"] != b["stage"]:
                continue
            ea, eb = a["enemies"], b["enemies"]
            who = name(peer)
            if not ea or not eb:   # (one side still loading the stage: nothing to compare yet)
                continue
            for i in sorted(set(ea) | set(eb)):
                x, y = ea.get(i), eb.get(i)
                if x and y:
                    if abs(x[1] - y[1]) > HP_TOLERANCE:
                        self._hold(seen, peer, ("enemy", i), 0.0, now,
                                   "enemy %d is a different enemy here (max HP %g) than for %s (max HP %g): the "
                                   "stages or mods differ" % (i, x[1], who, y[1]))
                        continue
                    if (x[0] > 0) != (y[0] > 0):
                        here = "dead" if x[0] <= 0 else "alive"
                        there = "dead" if y[0] <= 0 else "alive"
                        self._hold(seen, peer, ("life", i), HOLD_DEAD, now,
                                   "enemy %d is %s here but %s for %s" % (i, here, there, who))
                    elif x[0] > 0 and x[2] == 0 and y[2] == 0 and self.local.quiet(i, now) and side.quiet(i, now) \
                            and abs(x[0] - y[0]) > HP_TOLERANCE:
                        self._hold(seen, peer, ("hp", i), HOLD_HP, now,
                                   "enemy %d has %g HP here but %g for %s" % (i, x[0], y[0], who))
                elif x and x[0] > 0:
                    self._hold(seen, peer, ("only", i), HOLD_MISSING, now,
                               "enemy %d is here but not in %s's stage" % (i, who))
                elif y and y[0] > 0:
                    self._hold(seen, peer, ("only", i), HOLD_MISSING, now,
                               "enemy %d is in %s's stage but not here" % (i, who))
        for k in [k for k in self.since if k not in seen]:
            del self.since[k]

    def _hold(self, seen, peer, key, hold, now, text):
        k = (peer, key)
        seen.add(k)
        first = self.since.setdefault(k, now)
        if now - first >= hold and now - self.told.get(k, -1e9) >= REPEAT:
            self.told[k] = now
            self.warn(peer, key, text)


# ---------------------------------------------------------------- the running check (one per online game)
READ_EVERY, SEND_EVERY = 0.5, 2.0
KEEP_WARNINGS = 20
LOG_NAME = "online_desync.log"
LOG_MAX = 1 << 20


class Watch:
    """Reads, sends, receives and compares while the game runs online.

    open_game() -> an object with read(guest, n) and close() (GameMemory on the running game), or raises OSError.
    send(data): to every other player over the bridge's control channel. name(peer): a player's display name."""

    def __init__(self, data_dir, open_game, send, name, log=None):
        self.data_dir, self.open_game, self.send, self.name = data_dir, open_game, send, name
        self.log = log or (lambda m: None)
        self.lock = threading.Lock()
        self.checker = Checker(self._warn)
        self.warnings = []   # newest last: {"time", "peer", "text"}
        self.status = "starting"
        self._stop = threading.Event()
        self._thread = None
        self._inbox = []

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="online-desync", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(2.0)
        self._thread = None

    def received(self, peer, data):
        """From the bridge thread: a peer's control-channel message (only ours are looked at)."""
        fp = decode(data)
        if fp is not None:
            with self.lock:   # (one fingerprint per player waits: a noisy player can't crowd out the others)
                self._inbox = [x for x in self._inbox if x[0] != peer] + [(peer, fp)]

    def keep_only(self, peers):
        """Forget players who left the room."""
        with self.lock:
            for p in [p for p in self.checker.peers if p not in peers]:
                self.checker.forget(p)

    def state(self):
        with self.lock:
            return {"status": self.status, "warnings": list(self.warnings),
                    "log": os.path.join(self.data_dir, LOG_NAME)}

    def _warn(self, peer, key, text):
        text = " ".join(str(text).split())   # (names come from Steam: no line breaks into the log)
        line = {"time": time.strftime("%H:%M:%S"), "peer": self.name(peer), "text": text}
        self.warnings = (self.warnings + [line])[-KEEP_WARNINGS:]
        self.log("desync: " + text)
        path = os.path.join(self.data_dir, LOG_NAME)
        try:
            if os.path.isfile(path) and os.path.getsize(path) > LOG_MAX:   # (one older log is kept)
                os.replace(path, path + ".old")
            with open(path, "a", encoding="utf-8", newline="\n") as f:
                f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))
        except OSError:
            pass

    def _run(self):
        mem, last_send, fp = None, 0.0, None
        try:
            while not self._stop.is_set():
                now = time.monotonic()
                if mem is None:
                    try:
                        mem = self.open_game()
                        with self.lock:
                            self.status = "checking"
                    except OSError:
                        with self.lock:
                            self.status = "waiting for the game"
                if mem is not None:
                    got = read_fingerprint(mem)
                    if got is not None:
                        fp = got
                        with self.lock:
                            self.checker.local_update(fp, now)
                    if fp is not None and now - last_send >= SEND_EVERY:
                        last_send = now
                        try:
                            self.send(encode(fp))
                        except Exception as e:  # noqa: BLE001  (a send problem never stops the check)
                            self.log("desync: send: %s" % e)
                with self.lock:
                    inbox, self._inbox = self._inbox, []
                    for peer, rfp in inbox:
                        self.checker.remote_update(peer, rfp, now)
                    self.checker.compare(now, self.name)
                self._stop.wait(READ_EVERY)
        except Exception as e:  # noqa: BLE001
            self.log("desync: stopped: %s: %s" % (type(e).__name__, e))
            with self.lock:
                self.status = "stopped (%s)" % e
        finally:
            if mem is not None:
                mem.close()
