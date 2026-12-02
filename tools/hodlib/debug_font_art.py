"""The debug-draw art (resource recipe kind debug-font-art; HITBOX_OVERLAY_DESIGN.md §1): one sprite with a white
8x8 block (frame 0) and a 5x7 font (frames 32-126: the ASCII code; lower case drawn as upper case), white, in the
game's effect sprite container (ooe_glyphs.write_files: the player's own data/opd/skill/rbc/ files, so no game bytes
ship). A mod tints the frames with vertex colours (hod.draw_quads' color, hod.draw's tint): flat colour quads and
short text, e.g. the Hitbox overlay's boxes and legend.

  files(read) -> {"p_dbg00.opd", "f_dbg00.csr", "c_dbg00.col": bytes}
  FOLDER      the game folder the files go in ("data/opd/skill/dbg/")
"""
from . import ooe_glyphs as og

NAME = "dbg00"
FOLDER = "data/opd/skill/dbg/"
OUTPUTS = ("p_%s.opd" % NAME, "f_%s.csr" % NAME, "c_%s.col" % NAME)
BLOCK = 8                  # (frame 0: an 8x8 white block)
GLYPH_W, GLYPH_H = 5, 7    # (each glyph's cell on the page is 6x8)
FIRST, LAST = 32, 126

# 5x7 glyphs: 7 rows each, bit 4 the left column
FONT = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "!": (4, 4, 4, 4, 4, 0, 4), '"': (10, 10, 0, 0, 0, 0, 0), "#": (10, 31, 10, 10, 10, 31, 10),
    "$": (4, 15, 20, 14, 5, 30, 4), "%": (25, 25, 2, 4, 8, 19, 19), "&": (12, 18, 20, 8, 21, 18, 13),
    "'": (4, 4, 0, 0, 0, 0, 0), "(": (2, 4, 8, 8, 8, 4, 2), ")": (8, 4, 2, 2, 2, 4, 8),
    "*": (0, 4, 21, 14, 21, 4, 0), "+": (0, 4, 4, 31, 4, 4, 0), ",": (0, 0, 0, 0, 12, 4, 8),
    "-": (0, 0, 0, 31, 0, 0, 0), ".": (0, 0, 0, 0, 0, 12, 12), "/": (1, 1, 2, 4, 8, 16, 16),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14), "2": (14, 17, 1, 2, 4, 8, 31),
    "3": (31, 2, 4, 2, 1, 17, 14), "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8), "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12), ":": (0, 12, 12, 0, 12, 12, 0), ";": (0, 12, 12, 0, 12, 4, 8),
    "<": (2, 4, 8, 16, 8, 4, 2), "=": (0, 0, 31, 0, 31, 0, 0), ">": (8, 4, 2, 1, 2, 4, 8),
    "?": (14, 17, 1, 2, 4, 0, 4), "@": (14, 17, 1, 13, 21, 21, 14),
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30), "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28), "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17), "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12), "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 17, 25, 21, 19, 17, 17), "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16), "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4), "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4), "W": (17, 17, 17, 21, 21, 21, 10), "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 17, 10, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "[": (14, 8, 8, 8, 8, 8, 14), "\\": (16, 16, 8, 4, 2, 1, 1), "]": (14, 2, 2, 2, 2, 2, 14),
    "^": (4, 10, 17, 0, 0, 0, 0), "_": (0, 0, 0, 0, 0, 0, 31), "`": (8, 4, 0, 0, 0, 0, 0),
    "{": (2, 4, 4, 8, 4, 4, 2), "|": (4, 4, 4, 4, 4, 4, 4), "}": (8, 4, 4, 2, 4, 4, 8), "~": (0, 0, 8, 21, 2, 0, 0),
}


class DebugFontError(Exception):
    pass


def glyph_rows(code):
    """The 7 row masks of an ASCII code 32-126 (lower case: the upper case glyph)."""
    ch = chr(code)
    return FONT[ch.upper() if ch.isalpha() else ch]


def layout():
    """(frames, pages, palette) for ooe_glyphs.write_files: frame k is ASCII k for 32-126, frame 0 the block, the
    others empty."""
    page = [0] * (og.PAGE * og.PAGE)
    frames = [[] for _ in range(LAST + 1)]
    for v in range(BLOCK):
        for u in range(BLOCK):
            page[v * og.PAGE + u] = 1
    frames[0] = [(0, 0, 0, 0, 0, BLOCK, BLOCK, 0)]
    per_row = og.PAGE // (GLYPH_W + 1)
    for k in range(FIRST + 1, LAST + 1):   # (space: an empty frame)
        i = k - FIRST - 1
        gx, gy = (i % per_row) * (GLYPH_W + 1), 16 + (i // per_row) * (GLYPH_H + 1)
        for row, bits in enumerate(glyph_rows(k)):
            for col in range(GLYPH_W):
                if bits & (1 << (GLYPH_W - 1 - col)):
                    page[(gy + row) * og.PAGE + gx + col] = 1
        frames[k] = [(0, 0, 0, gx, gy, GLYPH_W, GLYPH_H, 0)]
    palette = [(0, 0, 0), (31, 31, 31)] + [(0, 0, 0)] * 14
    return frames, [page], palette


def files(read):
    """{output name: bytes}; read(rel under data/) -> the game's file bytes. Raises DebugFontError."""
    frames, pages, palette = layout()
    try:
        return og.write_files(NAME, frames, pages, [palette], read)
    except og.GlyphArtError as e:
        raise DebugFontError(str(e)) from None
