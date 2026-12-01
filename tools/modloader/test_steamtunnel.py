"""Steam tunnel (steamtunnel.py) without Steam: room codes, the packet format, the toml write/restore, the owner's
slot table, two bridges exchanging datagrams on loopback through a fake transport, and the Online panel's
host/join/launch/leave flow on a fake Steam. Nothing here starts the game or Steam.

  .venv/Scripts/python.exe -I tools/modloader/test_steamtunnel.py
"""
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from modloader import steamtunnel as st  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def raises(fn, *a):
    try:
        fn(*a)
    except (ValueError, RuntimeError):
        return True
    return False


LOBBY = (1 << 56) | (8 << 52) | (0x40000 << 32) | 123456789   # (universe 1, chat, lobby flag, an account number)
CLAN = (1 << 56) | (7 << 52) | 4242   # (a Steam group: not a room)


def test_codes():
    for n in (0, 1, LOBBY, (1 << 64) - 1, 0x0123456789ABCDEF):
        c = st.encode_code(n)
        check(st.decode_code(c) == n and len(c.replace("-", "")) == st.CODE_LEN, "code round trip %x -> %s" % (n, c))
    c = st.encode_code(LOBBY)
    check(st.decode_code(c.lower().replace("-", " ")) == LOBBY, "codes: case and spaces don't matter")
    check(st.decode_code(c.replace("0", "O").replace("1", "I")) == LOBBY, "codes: O and I read as 0 and 1")
    check(raises(st.decode_code, "") and raises(st.decode_code, "U" * 13) and raises(st.decode_code, "1" * 14)
          and raises(st.decode_code, "Z" * 13), "codes: empty, U, too long, over 64 bits refused")
    check(st.is_lobby_id(LOBBY) and not st.is_lobby_id(76561197960265728) and not st.is_lobby_id(CLAN),
          "a lobby ID vs a player's SteamID and a group's")
    check(st.is_lobby_id(0x0186000000000000 | (0x40000 << 32) | 99), "a real-looking lobby ID (0x0186...) passes")
    check(raises(st.encode_code, -1) and raises(st.encode_code, 1 << 64), "encode refuses out-of-range numbers")


def test_packets():
    for port in st.PORTS:
        for data in (b"", b"x", bytes(range(256)) * 5):
            check(st.unpack(st.pack(port, data)) == (port, data), "packet %d, %d bytes" % (port, len(data)))
    p = st.pack(49000, b"abc")
    check(p[:3] == b"\x01\xbf\x68" and len(p) == 6, "header: version 1, port big-endian, then the datagram")
    check(st.unpack(b"\x02" + p[1:]) is None, "wrong version dropped")
    check(st.unpack(st.pack(1234, b"abc")) is None, "unknown port dropped")
    check(st.unpack(b"\x01\xbf") is None, "too short dropped")


def test_names():
    check(st.cut_name("Alucard") == "Alucard", "short name kept")
    check(st.cut_name("A" * 20) == "A" * 15, "cut to 15 bytes")
    n = st.cut_name("ドラキュラ伯爵です")   # (3 bytes a character)
    check(len(n.encode()) <= 15 and n == "ドラキュラ", "never half a character")
    check(st.cut_name("") == "Player" and st.cut_name("\x01\x02") == "Player", "empty -> Player")
    u = st.unique_names({1: "Shanoa", 2: "shanoa", 3: "Soma"})
    check(u[1] != u[2] and u[3] == "Soma" and u[1].endswith("~1") and u[2].endswith("~2"), "same names made unique")
    long = st.unique_names({1: "X" * 15, 4: "X" * 15})
    check(all(len(v.encode()) <= 15 for v in long.values()) and long[1] != long[4], "unique names stay in 15 bytes")


TOML = ('# Runtime settings\r\nlicense_mask = 1\r\n\r\n# ---- Online co-op\r\nnetplay_enabled = false\r\n'
        'netplay_name = "Me"\r\n# netplay_ip = "26.12.34.56"\r\n# netplay_peers = "26.98.76.54"\r\nfullscreen = false\r\n')


def test_toml(tmp):
    game, data = os.path.join(tmp, "game"), os.path.join(tmp, "data")
    os.makedirs(game)
    path = os.path.join(game, "harmonyrecomp.toml")
    with open(path, "wb") as f:
        f.write(TOML.encode())
    vals = st.netplay_values(2, "Shanoa")
    check(vals["netplay_ip"] == '"127.66.0.2"' and vals["netplay_server"] == '""', "values: pinned ip, no server")
    check(vals["netplay_peers"] == '"127.66.0.1,127.66.0.3,127.66.0.4,127.66.0.5,127.66.0.6"',
          "values: all five other slots as peers")
    st.write_netplay(path, vals, data)
    raw = open(path, "rb").read().decode()
    lines = raw.split("\r\n")
    check(raw.count("\r\n") == raw.count("\n"), "CRLF file stays CRLF")
    check("netplay_enabled = true" in lines and 'netplay_name = "Shanoa"' in lines and 'netplay_server = ""' in lines
          and 'netplay_ip = "127.66.0.2"' in lines, "netplay lines written")
    check(lines.index("netplay_enabled = true") == 4, "an existing key keeps its place")
    check('# netplay_ip = "26.12.34.56"' in lines and "fullscreen = false" in lines and "license_mask = 1" in lines,
          "comments and other keys untouched")
    check(os.path.isfile(os.path.join(data, st.BACKUP)), "backup written")
    # the game closes and writes its window size (LF, like WriteConfigValues): only netplay lines go back
    with open(path, "wb") as f:
        f.write(raw.replace("\r\n", "\n").replace("fullscreen = false", "fullscreen = true").encode())
    check(st.restore_pending(data) == os.path.abspath(path), "restore says which file")
    back = open(path, "rb").read().decode()
    check(back == TOML.replace("\r\n", "\n").replace("fullscreen = false", "fullscreen = true"),
          "restored: player's netplay lines back, the game's own change kept, added keys gone")
    check(not os.path.exists(os.path.join(data, st.BACKUP)) and st.restore_pending(data) is None,
          "backup gone after restore; a second restore does nothing")
    # a crash in between: the next write restores the first backup, so the player's lines are never lost
    with open(path, "wb") as f:
        f.write(TOML.encode())
    st.write_netplay(path, st.netplay_values(1, "A"), data)
    st.write_netplay(path, st.netplay_values(3, "B"), data)   # (no restore between: a crash)
    st.restore_pending(data)
    check(open(path, "rb").read().decode() == TOML, "two writes without a restore: still the player's own lines")
    # a BOM and duplicate keys; a key under a [table] is not top-level
    with open(path, "wb") as f:
        f.write(b"\xef\xbb\xbfnetplay_ip = \"1.2.3.4\"\nnetplay_ip = \"5.6.7.8\"\n[other]\nnetplay_peers = \"x\"\n")
    st.write_netplay(path, st.netplay_values(1, "A"), data)
    t = open(path, "rb").read()
    check(t.startswith(b"\xef\xbb\xbf") and t.count(b"netplay_ip") == 1, "BOM kept, duplicate key made one")
    check(t.index(b"netplay_peers = \"127") < t.index(b"[other]") and b"netplay_peers = \"x\"" in t,
          "new keys go before the first table; the table's own key untouched")
    st.restore_pending(data)
    t = open(path, "rb").read()
    check(t == b"\xef\xbb\xbfnetplay_ip = \"1.2.3.4\"\n[other]\nnetplay_peers = \"x\"\n",
          "restore: first original line back (its duplicate was already one key to the game)")
    # a backup that can't be read never blocks
    with open(os.path.join(data, st.BACKUP), "w") as f:
        f.write("{not json")
    check(st.restore_pending(data) is None and os.path.exists(os.path.join(data, st.BACKUP + ".bad")),
          "a broken backup is set aside")
    # the copy next to the toml (game folder): a crash, then a fresh tools folder (no loader_data backup)
    with open(path, "wb") as f:
        f.write(TOML.encode())
    st.write_netplay(path, st.netplay_values(2, "C"), data)
    side = st.side_backup(path)
    check(os.path.isfile(side) and os.path.dirname(side) == game, "a second backup is kept next to the toml")
    fresh = os.path.join(tmp, "fresh_data")
    check(st.pending(fresh, path) and not st.pending(fresh), "pending: seen through the copy next to the toml")
    check(st.restore_pending(fresh) is None and open(path, "rb").read().decode() != TOML,
          "without the toml's path, a fresh tools folder has nothing to restore")
    check(st.restore_pending(fresh, path) == path and open(path, "rb").read().decode() == TOML and
          not os.path.exists(side) and not st.pending(fresh, path), "a fresh tools folder restores from the copy next "
          "to the toml, and removes it")
    check(os.path.isfile(os.path.join(data, st.BACKUP)), "(the old loader_data backup is left where it was)")
    os.remove(os.path.join(data, st.BACKUP))
    st.write_netplay(path, st.netplay_values(2, "C"), data)
    st.restore_pending(data)
    check(open(path, "rb").read().decode() == TOML and not os.path.exists(side),
          "a restore from loader_data removes the copy next to the toml too")
    st.write_netplay(path, st.netplay_values(2, "C"), data)
    moved = os.path.join(tmp, "moved")   # (the game folder moved: the copy next to the toml goes by its own place)
    shutil.copytree(game, moved)
    mpath = os.path.join(moved, "harmonyrecomp.toml")
    st.restore_pending(fresh, mpath)
    check(open(mpath, "rb").read().decode() == TOML, "a moved game folder: restored from the copy beside it")
    st.restore_pending(data, path)
    with open(side, "w") as f:
        json.dump({"path": "x", "lines": {"netplay_ip": "fullscreen = true", "netplay_name": "netplay_name = 1\nx = 2"}},
                  f)
    with open(path, "wb") as f:
        f.write(b'netplay_ip = "9.9.9.9"\nnetplay_name = "Me"\nfullscreen = false\n')
    st.restore_pending(fresh, path)
    check(open(path, "rb").read() == b"fullscreen = false\n" and not os.path.exists(side),
          "a backup line that is not one line of its own key is not written back")
    with open(side, "w") as f:
        f.write("{not json")
    check(st.restore_pending(fresh, path) is None and os.path.exists(side + ".bad") and not st.pending(fresh, path),
          "a broken copy next to the toml is set aside too")


def test_allocate():
    a = st.allocate([10, 20, 30], {})
    check(a == {10: 1, 20: 2, 30: 3}, "first slots in member order")
    b = st.allocate([10, 30, 40], a)
    check(b == {10: 1, 30: 3, 40: 2}, "a gone member frees its slot; others keep theirs")
    c = st.allocate([30, 40], b)   # (the owner left: the new owner keeps the table)
    check(c == {30: 3, 40: 2}, "after the owner leaves: same addresses")
    d = st.allocate(list(range(1, 9)), {})
    check(sorted(d.values()) == [1, 2, 3, 4, 5, 6] and len(d) == 6, "over six: no slot for the rest")
    e = st.allocate([1, 2], {1: 2, 2: 2})
    check(e[1] != e[2], "two with one slot: made different")
    check(st.allocate([1], {1: 9}) == {1: 1}, "an out-of-range slot is replaced")


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def recv(sock, timeout=2.0):
    sock.settimeout(timeout)
    try:
        return sock.recvfrom(65535)
    except socket.timeout:
        return None, None


def test_bridges():
    lp, gp = free_port(), free_port()
    ports = (lp, gp)
    hub = st.FakeHub()
    ta, tb, tx = hub.transport("A"), hub.transport("B"), hub.transport("X")
    # two players on one PC: each "game" on its own loopback address (the real one is 127.0.0.1:47658 / :49000)
    ga, gb = "127.0.0.11", "127.0.0.12"
    games = {}
    for host in (ga, gb):
        for p in ports:
            k = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            k.bind((host, p))
            games[(host, p)] = k
    log = []
    a = st.Bridge(ta, 1, game_host=ga, ports=ports, lobby_port=lp, log=log.append, slots=(1, 2, 3, 4))
    b = st.Bridge(tb, 2, game_host=gb, ports=ports, lobby_port=lp, log=log.append, slots=(1, 2))
    a.set_peers({2: "B"})
    b.set_peers({1: "A"})
    a.start()
    b.start()
    try:
        games[(ga, gp)].sendto(b"hello from A", ("127.66.0.2", gp))
        data, src = recv(games[(gb, gp)])
        check(data == b"hello from A", "game packet A -> B")
        check(src == ("127.66.0.1", gp), "B's game sees A's stand-in address as the source")
        games[(gb, lp)].sendto(b"search", ("127.66.0.1", lp))
        data, src = recv(games[(ga, lp)])
        check(data == b"search" and src == ("127.66.0.2", lp), "lobby packet B -> A, from B's stand-in address")
        rel = {(s, r) for s, _p, _n, r in hub.sent}
        check(("A", False) in rel and ("B", True) in rel, "game packets unreliable, lobby packets reliable")
        big = bytes(1300)
        games[(ga, gp)].sendto(big, ("127.66.0.2", gp))
        data, _ = recv(games[(gb, gp)])
        check(data == big and a.stats["big"] == 1 and any("reliable" in m for m in log),
              "an oversized game packet goes reliable and is logged, not dropped")
        lobby_big = bytes(1400)
        games[(ga, lp)].sendto(lobby_big, ("127.66.0.2", lp))
        data, _ = recv(games[(gb, lp)])
        check(data == lobby_big, "a 1400-byte lobby packet arrives whole")
        # from a non-member, and with an unknown port: dropped
        before = b.stats["dropped"]
        tx.send("B", st.pack(gp, b"intruder"), False)
        ta.send("B", st.pack(4242, b"bad port"), False)
        ta.send("B", b"\x09junk", False)
        time.sleep(0.2)
        data, _ = recv(games[(gb, gp)], 0.3)
        check(data is None and b.stats["dropped"] - before == 3, "non-member, unknown port and junk are dropped")
        # every other slot is bound from the start; a packet to a slot with nobody is dropped (no reset)
        check((3, gp) in a.socks and (4, lp) in a.socks and (1, gp) not in a.socks,
              "all other slots bound at start, never the own one")
        before = a.stats["dropped"]
        games[(ga, lp)].sendto(b"search slot 4", ("127.66.0.4", lp))
        time.sleep(0.2)
        check(a.stats["dropped"] == before + 1, "a search to an empty slot is dropped quietly")
        cq = hub.transport("C")
        a.set_peers({2: "B", 3: "C"})
        games[(ga, gp)].sendto(b"to C", ("127.66.0.3", gp))
        time.sleep(0.2)
        check(any(d == st.pack(gp, b"to C") for _, d in cq.receive()), "a late joiner gets packets at once")
        a.set_peers({3: "C"})
        check("B" not in a.slots and (2, gp) in a.socks, "a player who left: no peer, socket kept")
        a.set_peers({2: "B", 3: "C"})
        games[(ga, gp)].sendto(b"again", ("127.66.0.2", gp))
        data, _ = recv(games[(gb, gp)])
        check(data == b"again", "rebound after coming back")
        # own slot ignored; a game that isn't there (port closed) never stops the bridge
        a.set_peers({1: "A", 2: "B"})
        check((1, gp) not in a.socks and 1 not in a.peers, "own stand-in address never bound or mapped")
        games.pop((gb, gp)).close()
        for _ in range(3):
            games[(ga, gp)].sendto(b"nobody", ("127.66.0.2", gp))
        time.sleep(0.3)
        check(a.running() and b.running(), "bridges keep running when the other game's port is closed")
    finally:
        a.stop()
        b.stop()
        for k in games.values():
            k.close()
    check(not a.socks and not b.socks and not a.running(), "stop closes every socket")
    # the address a stand-in socket needs: the game's own 0.0.0.0 socket on the same port shares it
    gport = free_port()
    g = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    g.bind(("0.0.0.0", gport))
    c = st.Bridge(hub.transport("Q"), 1, ports=(gport,), lobby_port=gport, slots=(5,))
    c.start()
    check((5, gport) in c.socks and not c.errors, "a stand-in socket binds next to a 0.0.0.0 socket on its port")
    c.stop()
    g.close()


# ---------------------------------------------------------------- a fake Steam for the Online flow
class Cloud:
    def __init__(self):
        self.hub = st.FakeHub()
        self.lobbies = {}   # id -> {"members": [...], "data": {}}
        self.names = {}
        self.next = LOBBY


class FakeSteam:
    def __init__(self, cloud, me, name):
        self.cloud, self.me = cloud, me
        cloud.names[me] = name
        self.t = cloud.hub.transport(me)
        self.events = []
        self.allowed = set()

    def poll(self):
        out, self.events = self.events, []
        return out

    def create_lobby(self, n):
        lid = self.cloud.next
        self.cloud.next += 1
        self.cloud.lobbies[lid] = {"members": [self.me], "data": {}}
        self.events.append({"kind": "entered", "ok": True, "lobby": lid})   # (Steam may tell the owner this first)
        self.events.append({"kind": "created", "ok": True, "lobby": lid})

    def join_lobby(self, lid):
        lb = self.cloud.lobbies.get(lid)
        if lb is None:
            self.events.append({"kind": "entered", "ok": False, "lobby": lid, "why": "gone"})
            return
        lb["members"].append(self.me)
        self.events.append({"kind": "entered", "ok": True, "lobby": lid})

    def leave_lobby(self, lid):
        lb = self.cloud.lobbies.get(lid)
        if lb and self.me in lb["members"]:
            lb["members"].remove(self.me)

    def members(self, lid):
        return list(self.cloud.lobbies[lid]["members"])

    def owner(self, lid):
        m = self.cloud.lobbies[lid]["members"]
        return m[0] if m else 0

    def get_lobby_data(self, lid, k):
        return self.cloud.lobbies[lid]["data"].get(k, "")

    def set_lobby_data(self, lid, k, v):
        assert self.owner(lid) == self.me, "only the owner sets lobby data"
        self.cloud.lobbies[lid]["data"][k] = str(v)
        return True

    def delete_lobby_data(self, lid, k):
        assert self.owner(lid) == self.me
        self.cloud.lobbies[lid]["data"].pop(k, None)
        return True

    def lobby_data(self, lid):
        return dict(self.cloud.lobbies[lid]["data"])

    def get_member_data(self, lid, member, k):
        return self.cloud.lobbies[lid].setdefault("mdata", {}).get((member, k), "")

    def set_member_data(self, lid, k, v):   # (only your own entry, as in Steam)
        self.cloud.lobbies[lid].setdefault("mdata", {})[(self.me, k)] = str(v)

    def my_id(self):
        return self.me

    def persona(self, sid):
        return self.cloud.names.get(sid, "")

    def allow_peers(self, ids):
        self.allowed = set(ids)

    def send(self, peer, data, reliable):
        return self.t.send(peer, data, reliable)

    def receive(self, limit=64):
        return self.t.receive(limit)

    def ping(self, peer):
        return 42

    def shutdown(self):
        pass


def test_online(tmp):
    cloud = Cloud()
    game_dir = os.path.join(tmp, "og")
    os.makedirs(game_dir)
    toml = os.path.join(game_dir, "harmonyrecomp.toml")
    exe = os.path.join(game_dir, "harmonyrecomp.exe")
    with open(exe, "wb") as f:
        f.write(b"exe v1")
    with open(toml, "wb") as f:
        f.write(TOML.encode())
    running = {"on": False}
    launches = []

    def launch_fn():   # (records the phase another thread sees during the start: the panel isn't held up)
        seen = []
        th = threading.Thread(target=lambda: seen.append(guest.state(status)["phase"]))
        th.start()
        th.join(2.0)
        launches.append(seen[0] if seen else "blocked")
    game = {"running": lambda: running["on"], "launch": launch_fn, "toml_path": lambda: toml,
            "exe": lambda: exe}
    status = {"running": True, "signed_in": True}
    host = st.Online(os.path.join(tmp, "hd"), lambda: FakeSteam(cloud, 101, "Alucard"), game, log=lambda m: None)
    guest = st.Online(os.path.join(tmp, "gd"), lambda: FakeSteam(cloud, 202, "Alucard"), game, log=lambda m: None)
    nobody = st.Online(os.path.join(tmp, "nd"), lambda: (_ for _ in ()).throw(RuntimeError("Steam is not running")),
                       game, log=lambda m: None)
    for o in (host, guest):   # (tick by hand: no threads)
        o._thread = object()
    check(raises(nobody.host) and "not running" in nobody.state(status)["steam"]["error"],
          "no Steam: a clear message, nothing else happens")
    check(open(toml, "rb").read().decode() == TOML, "no Steam: the toml untouched")
    host.host()
    host.tick()
    s = host.state(status)
    check(host.lobby in cloud.lobbies and 101 in cloud.lobbies[host.lobby]["members"],
          "host: an 'entered' before 'created' never leaves the new room")
    check(s["phase"] == "hosting" and s["code"] and s["players"][0]["address"] == "127.66.0.1",
          "host: room made, code shown, host gets 127.66.0.1")
    check(raises(guest.join, "not a code!") and raises(guest.join, st.encode_code(76561197960265728)),
          "join: a bad code and a player's ID refused")
    check(guest.phase == "idle", "after refused joins: still idle")
    guest.join(s["code"])
    guest.tick()
    check(guest.phase == "joined", "guest joined")
    check(raises(guest.launch), "guest can't launch before the host gave it a place")
    host.tick()
    guest.tick()
    gs = guest.state(status)
    check(gs["own_address"] == "127.66.0.2" and len(gs["players"]) == 2 and not gs["version_mismatch"],
          "guest gets 127.66.0.2 from the owner's lobby data; same version")
    check(any(p["host"] and p["address"] == "" and p["placed"] for p in gs["players"]) and
          all(p["route"] == "relay" for p in gs["players"]),
          "player list: the host (placed, its address not shown to others), relay route")
    guest.launch()
    t = open(toml, "rb").read().decode()
    check('netplay_ip = "127.66.0.2"' in t and 'netplay_name = "Alucard~2"' in t and launches == ["launching"],
          "launch: toml written (same Steam names made unique), game started")
    check(guest.bridge is not None and guest.bridge.running() and (1, st.GAME_PORT) in guest.bridge.socks,
          "launch: bridge running with the host's slot")
    running["on"] = True
    guest.tick()
    check(guest.phase == "playing", "playing while the game runs")
    running["on"] = False
    guest.tick()
    check(guest.phase == "idle" and guest.bridge is None and open(toml, "rb").read().decode() == TOML,
          "game closed: bridge stopped, toml restored, room left")
    check(202 not in cloud.lobbies[host.lobby]["members"], "guest left the Steam lobby")
    # Leave while the game still runs: the bridge stops, but the settings go back only once the game is closed
    guest.join(s["code"])
    guest.tick()
    host.tick()
    guest.tick()
    guest.launch()
    running["on"] = True
    guest.tick()
    guest.leave()
    check(guest.bridge is None and 'netplay_ip = "127.66.0.2"' in open(toml, "rb").read().decode(),
          "Leave during the game: bridge stopped, settings kept while the game runs")
    running["on"] = False
    for _ in range(40):
        if open(toml, "rb").read().decode() == TOML:
            break
        time.sleep(0.1)
    check(open(toml, "rb").read().decode() == TOML, "... and put back once the game is closed")
    # version mismatch shows; a failed launch puts everything back
    guest.join(s["code"])
    guest.tick()
    host.tick()
    guest.tick()
    with open(exe, "wb") as f:
        f.write(b"exe v2")
    check(guest.state(status)["version_mismatch"], "a different game build is flagged")

    def boom():
        raise RuntimeError("exe missing")
    game["launch"] = boom
    check(raises(guest.launch) and guest.bridge is None and open(toml, "rb").read().decode() == TOML,
          "a launch that fails: bridge stopped and toml restored")
    game["launch"] = launch_fn
    running["on"] = True
    check(raises(guest.launch), "the game already running: refused (it reads the settings only at start)")
    running["on"] = False
    # the owner leaves: the guest becomes owner and keeps its address
    host.leave()
    guest.tick()
    check(guest.state(status)["own_address"] == "127.66.0.2", "owner left: the new owner keeps the addresses")
    # a non-HoD lobby
    other = FakeSteam(cloud, 303, "Maria")
    other.create_lobby(6)
    other_id = other.poll()[0]["lobby"]
    joiner = st.Online(os.path.join(tmp, "jd"), lambda: FakeSteam(cloud, 404, "Jonathan"), game, log=lambda m: None)
    joiner._thread = object()
    joiner.join(st.encode_code(other_id))
    joiner.tick()
    check(joiner.phase == "idle" and "not a Harmony" in joiner.msg and 404 not in cloud.lobbies[other_id]["members"],
          "a lobby that is not a HoD room: left with a message")


def test_room_share(tmp):
    """Matching the host: the host's list reaches the player and is checked; files only once the host allows it."""
    cloud = Cloud()
    hdir, gdir = os.path.join(tmp, "rs_host"), os.path.join(tmp, "rs_guest")
    os.makedirs(hdir)
    exports = []

    def export(with_files):
        exports.append(with_files)
        p = os.path.join(hdir, "files.hodlist" if with_files else "list.hodlist")
        with open(p, "wb") as f:
            f.write((b"FILES" * 100000) if with_files else b"LIST")
        return p
    checked = []

    def check_fn(token):
        checked.append(token)
        return {"same": False, "complete": False, "missing": 2, "titles": ["A", "B"], "host_code": "HOST-CODE"}
    base = {"running": lambda: False, "exe": lambda: "", "toml_path": lambda: "", "launch": lambda: None}
    host = st.Online(os.path.join(tmp, "rs_hd"), lambda: FakeSteam(cloud, 101, "Host"),
                     dict(base, setup=lambda: ("HOST-CODE", {"c": [], "m": []}), export_list=export,
                          share_dir=lambda: hdir), log=lambda m: None)
    guest = st.Online(os.path.join(tmp, "rs_gd"), lambda: FakeSteam(cloud, 202, "Guest"),
                      dict(base, setup=lambda: ("GUEST-CODE", {"c": [], "m": []}), check_list=check_fn,
                           share_dir=lambda: gdir), log=lambda m: None)
    for o in (host, guest):
        o._thread = object()
    host.host()
    host.tick()
    guest.join(st.encode_code(host.lobby))

    def run(until, secs=10.0):
        t = time.time()
        while time.time() - t < secs:
            host.tick()
            guest.tick()
            if until():
                return True
            time.sleep(0.02)
        return False
    status = {"running": True, "signed_in": True}
    ok = run(lambda: (guest.state(status)["room"] or {}).get("list") and guest.state(status)["room"]["list"]["report"])
    room = guest.state(status)["room"]
    check(ok and room["list"]["report"]["missing"] == 2 and checked and exports == [False],
          "room share: the host's list (alone) reaches the player and is checked there")
    check(os.path.isfile(os.path.join(gdir, room["list"]["token"] + ".hodlist")), "room share: kept as <token>.hodlist")
    check(raises(guest.fetch) and not room["share_on"], "room share: no files until the host allows downloads")
    check(raises(guest.set_share, True), "room share: only the host allows downloads")
    host.set_share(True)
    run(lambda: guest.state(status)["room"]["share_on"], 3.0)
    guest.fetch()
    ok = run(lambda: guest.state(status)["room"]["files"])
    room = guest.state(status)["room"]
    got = open(os.path.join(gdir, room["files"] + ".hodlist"), "rb").read() if ok else b""
    check(ok and got == b"FILES" * 100000 and exports == [False, True],
          "room share: once allowed, the list with its files arrives whole (%d KB)" % (len(got) // 1024))
    host.set_share(False)
    run(lambda: not guest.state(status)["room"]["share_on"], 3.0)
    check(raises(guest.fetch), "room share: switched off again, no more files")
    guest.leave()
    check(guest.share is None and guest.state(status)["room"] is None, "room share: leaving forgets it all")
    host.leave()


def main():
    tmp = tempfile.mkdtemp(prefix="hodtunnel_")
    try:
        test_codes()
        test_packets()
        test_names()
        test_toml(tmp)
        test_allocate()
        test_bridges()
        test_online(tmp)
        test_room_share(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
