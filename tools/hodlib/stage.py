"""Stage data files: *_set.dat (placements), *_hit.hit2 (collision/rooms), stageNN_def.dat.

All big-endian. Unknown fields are kept as raw bytes so files round-trip byte-exact.

set.dat ('SSD*')
  0x00 'SSD*'
  0x04 u32 players_off (0x40)   0x08 u32 spawners_off   0x0C u32 enemies_off
  0x10 u32 gimmicks_off         0x14 u32 gimmicks_size
  0x18 u16 n_players, n_spawners, n_enemies, 0, 0, floats_off (0x40 + 4*n_players), 0, 0
  players : n * (u16 x, u16 y) then 6 floats
  spawners: 0x28 each  u16 x1,y1,x2,y2 | 8 bytes params | char name[16] | 8 bytes
  enemies : 0x20 each  u32 flags | u16 x, y | char name[16] | 8 bytes params
  gimmicks: variable   u16 flags<<14|len | s16 x, y | char name[26] (kept as name[16] + 10 tail bytes) | len bytes params
            The game hashes all 26 name bytes, so the tail must be kept (it finishes "ceilingGuillotine",
            "lightningWeather"). A leading '+' / '++' on the name makes the object a child of the most recent
            object one level shallower (switch -> door, sluice -> water, ...).
Enemy/player x = pixel << 1 | facing (1 = right); spawner x1/x2 are plain pixels (the stages hold odd values, and
Origins' fishman areas only cover its water read that way). Enemy/player y fields are 14-bit pixels whose
top bits gate placement: 0x4000 = only in multiplayer sessions, 0x8000 = only otherwise (0xC000 = always). A spawner's y
has no such switch: the stages never set those bits, and in a solo test a spawner with them spawned nothing.
Gimmicks carry that gate in the flags of their length word instead; their x and y are plain signed pixels
(falling rocks start at y = -32).

hit2 ('*HT*')
  0x04 u16 width, u16 height (cells of 16 px), 0x08 u32 grid_off, 0x0C u32 n_rooms
  0x10 room adjacency lists: n_rooms * (u8 count, u8 neighbours[count])
  grid_off: width*height u16 cells, high byte = room id (0 = outside), low byte = collision.
"""
import struct
from dataclasses import dataclass, field


GIMMICK_LEN_MASK = 0x3FFF   # gimmick record u16: low 14 bits = param byte count, top 2 bits = flags


def _name(raw):
    return raw.split(b"\0")[0].decode("ascii")


def _pad_name(s, n=16):
    b = s.encode("ascii")
    if len(b) > n:
        raise ValueError("name too long: %r" % s)
    return b.ljust(n, b"\0")


@dataclass
class Spawner:
    x1: int
    y1: int
    x2: int
    y2: int
    name: str
    params: bytes = b"\0" * 8
    tail: bytes = b"\0" * 8


@dataclass
class Enemy:
    x: int
    y: int
    name: str
    flags: int = 0
    params: bytes = b"\0" * 8


@dataclass
class Gimmick:
    x: int
    y: int
    name: str
    params: bytes = b""
    mid: bytes = b"\0" * 10
    flags: int = 0             # top two bits of the u16 length field (seen: 0x4000 on ironMaiden)

    @property
    def depth(self):
        return len(self.name) - len(self.name.lstrip("+"))


@dataclass
class SetFile:
    players: list = field(default_factory=list)      # [(x, y)]
    player_floats: bytes = struct.pack(">6f", *[1.0] * 6)
    spawners: list = field(default_factory=list)
    enemies: list = field(default_factory=list)
    gimmicks: list = field(default_factory=list)
    trailer: bytes = b""
    size_delta: int = 0     # some shipped files declare a gimmick size a few bytes off; kept for exact output

    @classmethod
    def parse(cls, b):
        if b[:4] != b"SSD*":
            raise ValueError("not a set file")
        p_off, s_off, e_off, g_off, g_size = struct.unpack_from(">5I", b, 4)
        n_p, n_s, n_e = struct.unpack_from(">3H", b, 0x18)
        sf = cls()
        sf.players = [struct.unpack_from(">HH", b, p_off + 4 * i) for i in range(n_p)]
        sf.player_floats = b[p_off + 4 * n_p:s_off]
        for i in range(n_s):
            o = s_off + 0x28 * i
            x1, y1, x2, y2 = struct.unpack_from(">4H", b, o)
            sf.spawners.append(Spawner(x1, y1, x2, y2, _name(b[o + 16:o + 32]), b[o + 8:o + 16], b[o + 32:o + 40]))
        for i in range(n_e):
            o = e_off + 0x20 * i
            flags, x, y = struct.unpack_from(">IHH", b, o)
            sf.enemies.append(Enemy(x, y, _name(b[o + 8:o + 24]), flags, b[o + 24:o + 32]))
        o, end = g_off, g_off + g_size
        while o + 0x20 <= end:
            raw, x, y = struct.unpack_from(">3H", b, o)
            extra = raw & GIMMICK_LEN_MASK
            sf.gimmicks.append(Gimmick(x, y, _name(b[o + 6:o + 22]), b[o + 32:o + 32 + extra], b[o + 22:o + 32],
                                       raw & ~GIMMICK_LEN_MASK))
            o += 0x20 + extra
        sf.trailer = b[o:]
        sf.size_delta = g_size - (len(b) - g_off)
        return sf

    def serialize(self):
        n_p = len(self.players)
        players = b"".join(struct.pack(">HH", x, y) for x, y in self.players) + self.player_floats
        spawners = b"".join(struct.pack(">4H", s.x1, s.y1, s.x2, s.y2) + s.params + _pad_name(s.name) + s.tail
                            for s in self.spawners)
        enemies = b"".join(struct.pack(">IHH", e.flags & 0xFFFFFFFF, e.x, e.y) + _pad_name(e.name) + e.params
                           for e in self.enemies)
        for g in self.gimmicks:
            if len(g.params) > GIMMICK_LEN_MASK or len(g.mid) != 10 or len(g.params) % 4:
                raise ValueError("gimmick %s: params must be whole words (<= %d bytes), mid 10 bytes"
                                 % (g.name, GIMMICK_LEN_MASK))
        for e in self.enemies:
            if len(e.params) != 8:
                raise ValueError("enemy %s: params must be 8 bytes" % e.name)
        for sp in self.spawners:
            if len(sp.params) != 8 or len(sp.tail) != 8:
                raise ValueError("spawner %s: params and tail must be 8 bytes each" % sp.name)
        gimmicks = b"".join(struct.pack(">3H", (g.flags & ~GIMMICK_LEN_MASK) | len(g.params), g.x, g.y)
                            + _pad_name(g.name) + g.mid + g.params for g in self.gimmicks)
        p_off = 0x40
        s_off = p_off + len(players)
        e_off = s_off + len(spawners)
        g_off = e_off + len(enemies)
        head = bytearray(0x40)
        head[0:4] = b"SSD*"
        struct.pack_into(">5I", head, 4, p_off, s_off, e_off, g_off, len(gimmicks) + len(self.trailer) + self.size_delta)
        struct.pack_into(">8H", head, 0x18, n_p, len(self.spawners), len(self.enemies), 0, 0, 0x40 + 4 * n_p, 0, 0)
        return bytes(head) + players + spawners + enemies + gimmicks + self.trailer


@dataclass
class Hit2:
    width: int
    height: int
    cells: list           # height rows of width ints (u16)
    rooms: list           # adjacency lists, index 0 = room 1
    head_tail: bytes = b""

    @classmethod
    def parse(cls, b):
        if b[:4] != b"*HT*":
            raise ValueError("not a hit2 file")
        w, h, grid_off, n_rooms = struct.unpack_from(">HHII", b, 4)
        rooms, o = [], 0x10
        for _ in range(n_rooms):
            n = b[o]
            rooms.append(list(b[o + 1:o + 1 + n]))
            o += 1 + n
        flat = struct.unpack_from(">%dH" % (w * h), b, grid_off)
        cells = [list(flat[r * w:(r + 1) * w]) for r in range(h)]
        return cls(w, h, cells, rooms, b[o:grid_off])

    def serialize(self, recompute_rooms=False):
        rooms = self.adjacency() if recompute_rooms else self.rooms
        lists = b"".join(bytes([len(r)] + list(r)) for r in rooms)
        tail = self.head_tail if not recompute_rooms else b""
        grid_off = 0x10 + len(lists) + len(tail)
        if recompute_rooms:
            grid_off = (grid_off + 0x1F) & ~0x1F
            tail = b"\0" * (grid_off - 0x10 - len(lists))
        out = b"*HT*" + struct.pack(">HHII", self.width, self.height, grid_off, len(rooms)) + lists + tail
        return out + b"".join(struct.pack(">%dH" % self.width, *row) for row in self.cells)

    def adjacency(self):
        """Room neighbour lists from the grid: rooms whose cells touch (4-neighbourhood)."""
        n = max((c >> 8 for row in self.cells for c in row), default=0)
        adj = [set() for _ in range(n)]
        for y in range(self.height):
            for x in range(self.width):
                a = self.cells[y][x] >> 8
                if not a:
                    continue
                for dx, dy in ((1, 0), (0, 1)):
                    if x + dx < self.width and y + dy < self.height:
                        b = self.cells[y + dy][x + dx] >> 8
                        if b and b != a:
                            adj[a - 1].add(b)
                            adj[b - 1].add(a)
        return [sorted(s) for s in adj]


@dataclass
class StageDef:
    """One 0x98-byte record of data/stage/stageNN_def.dat (field names from the stage object ctor)."""
    stage: str
    map: str
    chapter: int
    stage_id: int          # +0x24 -> stage object +0x08, (pkg*4)<<24 | 0x0C<<16 | n
    u28: int               # +0x28 -> u16 at object +0x18
    u2c: int               # +0x2C -> u16 at object +0x1A
    u30: int               # +0x30 -> object +0x1C
    u34: int               # +0x34 -> object +0x20
    bgm: str               # +0x38 stage music cue
    bgm_boss: str          # +0x58 boss music cue
    bgm_extra: str = ""    # +0x78
    pad: bytes = b"\0" * 0x18

    SIZE = 0x98

    @classmethod
    def parse_all(cls, b):
        out = []
        for o in range(0, len(b) - cls.SIZE + 1, cls.SIZE):
            r = b[o:o + cls.SIZE]
            ch, sid, a, c, d, e = struct.unpack_from(">6I", r, 0x20)
            out.append(cls(_name(r[0:16]), _name(r[16:32]), ch, sid, a, c, d, e,
                           _name(r[0x38:0x58]), _name(r[0x58:0x78]), _name(r[0x78:0x80]), r[0x80:0x98]))
        return out

    def serialize(self):
        return (_pad_name(self.stage) + _pad_name(self.map) +
                struct.pack(">6I", self.chapter, self.stage_id, self.u28, self.u2c, self.u30, self.u34) +
                _pad_name(self.bgm, 32) + _pad_name(self.bgm_boss, 32) + _pad_name(self.bgm_extra, 8) + self.pad)
