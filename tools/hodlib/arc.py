"""HoD .arc container (magic 0x19751120): a list of zlib-compressed named files.

Layout (big-endian):
  0x00 u32 magic 0x19751120
  0x04 u32 version (1)
  0x08 u32 entry count
  0x0C u32 reserved
  0x10 entry table, `count` records of 16 bytes:
       u32 name_offset, u32 data_offset, u32 raw_size, u32 packed_size
  names are NUL-terminated paths, data is a zlib stream.
"""
import struct
import zlib

MAX_ENTRY = 256 << 20   # (the largest shipped entry, a stage background, is about 50 MB)
MAX_TOTAL = 512 << 20   # one arc's entries together (the largest shipped arc holds about 54 MB)
MAX_COUNT = 4096        # (shipped arcs hold at most a few dozen)

MAGIC = 0x19751120


def read_arc(blob):
    """[(name, bytes)] of an arc. A chapter from elsewhere is someone else's file: sizes are capped per entry and in
    total (many entries could point at the same small zlib bomb), and a damaged table raises ValueError."""
    if len(blob) < 0x10:
        raise ValueError("not a HoD arc (too short)")
    magic, version, count, _ = struct.unpack_from(">IIII", blob, 0)
    if magic != MAGIC:
        raise ValueError("not a HoD arc (magic %08X)" % magic)
    if count > MAX_COUNT or 0x10 + 16 * count > len(blob):
        raise ValueError("damaged arc (%d entries)" % count)
    entries, total = [], 0
    for i in range(count):
        name_off, data_off, raw_size, packed_size = struct.unpack_from(">IIII", blob, 0x10 + 16 * i)
        name = blob[name_off:blob.index(b"\0", name_off)].decode("ascii")
        total += raw_size
        if raw_size > MAX_ENTRY or total > MAX_TOTAL:
            raise ValueError("%s: too large for an arc (%d bytes, %d in all)" % (name, raw_size, total))
        data = blob[data_off:data_off + packed_size]
        if packed_size != raw_size:
            try:
                data = zlib.decompressobj().decompress(data, raw_size + 1)   # (at most what it declares, plus one byte to notice more)
            except zlib.error as e:
                raise ValueError("%s: damaged (%s)" % (name, e)) from None
        if len(data) != raw_size:
            raise ValueError("%s: size %d != %d" % (name, len(data), raw_size))
        entries.append((name, data))
    return entries


def write_arc(entries, level=9, stored=()):
    """entries: list of (name, bytes). Returns arc bytes laid out like the originals."""
    count = len(entries)
    names = b""
    name_offs = []
    base = 0x10 + 16 * count
    for name, _ in entries:
        name_offs.append(base + len(names))
        names += name.encode("ascii") + b"\0"
    pos = base + len(names)
    pos = (pos + 0x3F) & ~0x3F
    header = bytearray(struct.pack(">IIII", MAGIC, 1, count, 0))
    table = bytearray()
    body = bytearray()
    for (name, data), name_off in zip(entries, name_offs):
        packed = data if name in stored else zlib.compress(data, level)
        table += struct.pack(">IIII", name_off, pos + len(body), len(data), len(packed))
        body += packed
        body += b"\0" * ((-len(body)) & 0x3F)
    out = header + table + names
    out += b"\0" * ((pos) - len(out))
    return bytes(out + body)
