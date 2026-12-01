"""Sprite pages (f_*.csr) and palette banks (c_*.col), written from scratch (FROM_SCRATCH_ENEMY_DESIGN.md P0.1).

.csr (8752 bytes): 03 74 at 0x00, zeros, *0x08 version 0 (one image at 0x230; 2 = 128x128 tiles in a row, anything else
     draws blank), *u16 w, *u16 h at 0x20 (128, 128), *0x24 depth 0 (4 bits per pixel, high nibble = left pixel),
     08 08 at 0x26 (as shipped, not read), zeros to 0x230, then 8192 bytes of pixels. Index 0 is transparent.
.col (16416 bytes): 03 74 at 0x00, zeros, *0x08 = 6 (else the palette has no data), *0x1F channel depth (0 = 8-bit,
     1 = 6-bit, 2 = 5-bit), then exactly 4096 entries B, G, R, T: 256 rows of 16 colours. T is a transparency level
     0..15 (alpha = 255 - 17 T), 0 for opaque colours. Colour 0 of every row is transparent whatever it holds.
The game reads nothing else in either file. Stems must be unique game-wide (hodlib/scratch/stems.py).
"""
import struct

import numpy as np

CSR_SIZE = 0x230 + 128 * 64
COL_SIZE = 0x20 + 4096 * 4
PAGE = 128
DEPTH_TOP = {2: 31, 1: 63, 0: 255}


class ArtError(ValueError):
    pass


# ---------------------------------------------------------------------- csr
def write_csr(indices, header=None):
    """A 128x128 page of palette indices (0-15) -> .csr bytes. header: 0x230 bytes kept from a read page (its unread
    bytes survive a read + write); the fields the game reads are set either way."""
    a = np.asarray(indices)
    if a.shape != (PAGE, PAGE):
        raise ArtError("a page is 128x128 (got %s)" % (a.shape,))
    if a.size and (int(a.min()) < 0 or int(a.max()) > 15):
        raise ArtError("page indices are 0-15")
    a = a.astype(np.uint8)
    h = bytearray(header if header is not None else bytes(0x230))
    if len(h) != 0x230:
        raise ArtError("a csr header is 0x230 bytes")
    if header is None:
        h[0:2] = b"\x03\x74"
        h[0x26:0x28] = b"\x08\x08"
    h[8] = 0
    struct.pack_into(">HH", h, 0x20, PAGE, PAGE)
    h[0x24] = 0
    flat = a.reshape(-1)
    return bytes(h) + ((flat[0::2] << 4) | flat[1::2]).astype(np.uint8).tobytes()


def read_csr(data):
    """-> (indices (128, 128) uint8, header bytes) of a 4 bpp single-image page; ArtError for other kinds."""
    d = bytes(data)
    if len(d) < CSR_SIZE or d[8] != 0 or struct.unpack_from(">HH", d, 0x20) != (PAGE, PAGE) or d[0x24] != 0:
        raise ArtError("not a 128x128 4 bpp single-image page")
    px = np.frombuffer(d, np.uint8, offset=0x230, count=PAGE * PAGE // 2)
    out = np.empty(PAGE * PAGE, np.uint8)
    out[0::2], out[1::2] = px >> 4, px & 15
    return out.reshape(PAGE, PAGE), d[:0x230]


def csr_view(data):
    """What the game reads from a page: (version, w, h, depth, pixel bytes)."""
    d = bytes(data)
    w, h = struct.unpack_from(">HH", d, 0x20)
    n = w * h // 2 if d[0x24] == 0 else w * h
    return d[8], w, h, d[0x24], d[0x230:0x230 + n]


# ---------------------------------------------------------------------- col
def write_col(rows, depth=2, header=None):
    """Palette rows -> .col bytes. rows: {row: [16 colours]} or a list (row = position); a colour is (r, g, b) in
    0..255, or (r, g, b, t) with a transparency level t 0..15 (0 opaque). Channels are stored at the bank's depth
    (2 = 5-bit, as most shipped banks; 1 = 6-bit; 0 = 8-bit), rounded. Rows not given are black.
    raw rows (already at the bank's depth, B,G,R,T order) can be given as bytes of 64 per row through raw_rows()."""
    if depth not in DEPTH_TOP:
        raise ArtError("depth is 0, 1 or 2")
    top = DEPTH_TOP[depth]
    h = bytearray(header if header is not None else bytes(0x20))
    if len(h) != 0x20:
        raise ArtError("a col header is 0x20 bytes")
    if header is None:
        h[0:2] = b"\x03\x74"
    h[8] = 6
    h[0x1F] = depth
    body = bytearray(4096 * 4)
    items = rows.items() if isinstance(rows, dict) else enumerate(rows)
    for r, cols in items:
        if not 0 <= r < 256:
            raise ArtError("palette rows are 0-255")
        if len(cols) > 16:
            raise ArtError("a palette row has 16 colours")
        for i, c in enumerate(cols):
            rr, gg, bb = (int(v) for v in c[:3])
            t = int(c[3]) if len(c) > 3 else 0
            if not all(0 <= v <= 255 for v in (rr, gg, bb)) or not 0 <= t <= 15:
                raise ArtError("colour %r out of range" % (c,))
            o = (r * 16 + i) * 4
            body[o:o + 4] = bytes((_down(bb, top), _down(gg, top), _down(rr, top), t))
    return bytes(h) + bytes(body)


def write_col_raw(entries, header):
    """A bank from its 4096 stored entries (B, G, R, T at the bank's depth) and a 0x20 header: for read + write."""
    if len(entries) != 4096 * 4:
        raise ArtError("a bank has 4096 entries")
    h = bytearray(header)
    h[8] = 6
    return bytes(h) + bytes(entries)


def _down(v, top):
    return (v * top + 127) // 255


def up(v, top):
    """A stored channel back to 0..255 (as hodlib/sprites.parse_col widens it)."""
    if top == 255:
        return v
    if top == 63:
        return min(255, (v << 2) | (v >> 4))
    return min(255, (v << 3) | (v >> 2))


def read_col(data):
    """-> (entries bytes (16384), header (0x20), depth)."""
    d = bytes(data)
    if len(d) != COL_SIZE or d[8] != 6:
        raise ArtError("not a palette bank the game loads (16416 bytes, byte 0x08 = 6)")
    return d[0x20:], d[:0x20], d[0x1F]


def col_view(data):
    """What the game reads from a bank: (byte 0x08, depth byte 0x1F, the 4096 entries)."""
    d = bytes(data)
    return d[8], d[0x1F], d[0x20:0x20 + 4096 * 4]


def rows_rgb(data, rows=None):
    """{row: [(r, g, b, t)]} of a bank, widened to 0..255 (rows: which; default every row that is not all zero)."""
    entries, _, depth = read_col(data)
    top = DEPTH_TOP.get(depth, 31)
    out = {}
    for r in range(256) if rows is None else rows:
        e = entries[r * 64:(r + 1) * 64]
        if rows is None and not any(e):
            continue
        out[r] = [(up(e[4 * i + 2], top), up(e[4 * i + 1], top), up(e[4 * i], top), e[4 * i + 3]) for i in range(16)]
    return out
