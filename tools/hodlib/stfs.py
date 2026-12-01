"""Read-only access to Xbox 360 STFS content packages (LIVE / PIRS / CON), such as DLC files people share.

Only reading: a package is opened, its file table listed and files read out. Nothing is verified against the
package's signature (sharing tools re-sign or don't sign at all); the hash tables are only used to follow
files whose blocks are not consecutive.

Layout used (big-endian unless noted):
  0x000 magic "LIVE" / "PIRS" / "CON "
  0x340 u32 header size (data blocks start at the next 4 KiB boundary)
  0x344 u32 content type (0x2 = marketplace content)
  0x379 STFS volume descriptor (0x24 bytes):
        +2 u8 block separation (bit 0 clear = two hash tables per level, "male")
        +3 u16 LE file table block count, +5 int24 LE file table first block
        +0x1C u32 total allocated blocks
  0x411 display name (UTF-16BE, 0x80 bytes per language; English first)
Blocks are 4 KiB; a level-0 hash block precedes every 170 data blocks and a level-1 block every 170*170.
"""
import struct

MAGICS = (b"LIVE", b"PIRS", b"CON ")
BLOCK = 0x1000
PER_TABLE = 0xAA
PER_L1 = 0x70E4
MAX_FILES = 4096
MAX_FILE = 272 << 20   # (musicpack.MAX_FILE: the largest track the Bigger sound and object memory game mod holds)


class StfsError(ValueError):
    pass


def _i24le(b, o):
    return b[o] | b[o + 1] << 8 | b[o + 2] << 16


class Stfs:
    def __init__(self, data):
        if len(data) < 0xA000 or data[:4] not in MAGICS:
            raise StfsError("not an Xbox 360 content package (no LIVE/PIRS/CON header)")
        self.data = data
        self.magic = data[:4].decode()
        self.header_size = struct.unpack_from(">I", data, 0x340)[0]
        self.content_type = struct.unpack_from(">I", data, 0x344)[0]
        self.title_id = struct.unpack_from(">I", data, 0x360)[0]
        if data[0x379] != 0x24:
            raise StfsError("not an STFS package (volume descriptor size %#x)" % data[0x379])
        self.sex = (~data[0x37B]) & 1      # 0: one hash table per level, 1: two
        self.ft_count = struct.unpack_from("<H", data, 0x37C)[0]
        self.ft_block = _i24le(data, 0x37E)
        self.total_blocks = struct.unpack_from(">I", data, 0x395)[0]
        self.first = (self.header_size + 0xFFF) & ~0xFFF
        self.step = (0xAB, 0x718F) if self.sex == 0 else (0xAC, 0x723A)
        self.display_name = data[0x411:0x411 + 0x80].decode("utf-16-be", "replace").split("\0")[0]
        self.files = self._read_table()

    # block maths (as community tools such as Velocity compute them)
    def _backing(self, n):
        r = ((n + PER_TABLE) // PER_TABLE << self.sex) + n
        if n < PER_TABLE:
            return r
        if n < PER_L1:
            return r + ((n + PER_L1) // PER_L1 << self.sex)
        return (1 << self.sex) + r + ((n + PER_L1) // PER_L1 << self.sex)

    def _addr(self, n):
        a = (self._backing(n) << 12) + self.first
        if a + BLOCK > len(self.data):
            raise StfsError("block %d lies past the end of the file (damaged or cut short)" % n)
        return a

    def _hash_entry(self, n):
        if n < PER_TABLE:
            t = 0
        else:
            t = (n // PER_TABLE) * self.step[0] + (((n // PER_L1) + 1) << self.sex)
            if n // PER_L1:
                t += 1 << self.sex
        return (t << 12) + self.first + (n % PER_TABLE) * 0x18

    def _next(self, n):
        a = self._hash_entry(n)
        return int.from_bytes(self.data[a + 0x15:a + 0x18], "big")

    def _blocks(self, start, count, consecutive):
        out, n, seen = [], start, set()
        limit = max(self.total_blocks, 1) + 0x10000
        for _ in range(count):
            if n >= limit or n in seen:
                raise StfsError("damaged block chain (it leaves the package or loops)")
            seen.add(n)
            out.append(n)
            n = n + 1 if consecutive else self._next(n)
        return out

    def _read_table(self):
        if not 1 <= self.ft_count <= MAX_FILES * 0x40 // BLOCK:
            raise StfsError("damaged file table (%d blocks)" % self.ft_count)
        raw = b"".join(self.data[self._addr(b):self._addr(b) + BLOCK]
                       for b in self._blocks(self.ft_block, self.ft_count, False))
        entries = []
        for i in range(min(len(raw) // 0x40, MAX_FILES)):
            e = raw[i * 0x40:(i + 1) * 0x40]
            flags = e[0x28]
            ln = flags & 0x3F
            if ln == 0:
                continue
            entries.append({"name": e[:ln].decode("latin-1"), "dir": bool(flags & 0x80),
                            "consecutive": bool(flags & 0x40), "blocks": _i24le(e, 0x29),
                            "start": _i24le(e, 0x2F), "parent": struct.unpack_from(">h", e, 0x32)[0],
                            "size": struct.unpack_from(">I", e, 0x34)[0], "index": i})
        by_index = {e["index"]: e for e in entries}
        out = []
        for e in entries:
            parts, p, guard = [e["name"]], e["parent"], 0
            while p != -1:
                guard += 1
                if p not in by_index or guard > 64:
                    raise StfsError("damaged file table (folder %d)" % p)
                parts.append(by_index[p]["name"])
                p = by_index[p]["parent"]
            e["path"] = "/".join(reversed(parts))
            if any(x in ("", ".", "..") or "\\" in x or ":" in x or "/" in x for x in parts):
                raise StfsError("unsafe name in the package: %r" % e["path"])
            out.append(e)
        return out

    def names(self):
        return [e["path"] for e in self.files if not e["dir"]]

    def read(self, path):
        for e in self.files:
            if e["path"] == path and not e["dir"]:
                if e["size"] > MAX_FILE or e["size"] > e["blocks"] * BLOCK:
                    raise StfsError("%s: bad size" % path)
                # (only as many blocks as its size needs: a damaged count can't make it read more)
                blocks = self._blocks(e["start"], min(e["blocks"], (e["size"] + BLOCK - 1) // BLOCK), e["consecutive"])
                buf = b"".join(self.data[self._addr(b):self._addr(b) + BLOCK] for b in blocks)
                return buf[:e["size"]]
        raise KeyError(path)

    def extract_all(self):
        """{path: bytes} for every file."""
        return {p: self.read(p) for p in self.names()}
