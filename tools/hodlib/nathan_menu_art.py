"""Nathan's menu art (CVHDmods Nathan port, D8): data/menu/chara_SEL11, ui_chara11, ui_face11 and g_face11.dds cut from
DanaCrysalis's hand-made portrait (his art/menu/nathan_menu_art.png, carried in the mod as an input file), laid out
like the other characters' panels.

A clean port of Dana's builder (CVHDmods, ported with permission), read from its source and never run:
mods/nathan/tools/make_menu_art.py, called by make_nathan_package.py:89-97 (menu()) with his MENU_CROPS. For the
recorded copies of the game's panels (REFERENCE_SHA256, BASE_FACE_SHA256) every file is byte for byte what that
builder writes when it is given all ten other face panels (see "The face-panel frame"), checked by
test_nathan_menu_art.py against a transcription of it. His preview PNG is left out (nothing reads it); the
face panel interior he prints is in the report.

What each texture copies from the reference (Simon's own slot-09 textures: Dana's package is a clone of Simon's, so
his builder reads them renamed to slot 11):
  chara_SEL  select art: the portrait (MENU_CROPS "select") fitted into the reference's figure box (alpha > 24),
             top-aligned and centred, its bottom seventh faded out
  ui_chara   status art: the whole figure, bottom-aligned, as faint as the reference (its highest alpha)
  ui_face    face panel: the "panel" crop filling the panel, clipped to the inside of the ornamental frame
             (FRAME_INTERIOR), with the frame (Simon's panel at the frame mask's positions) on top
  g_face     HUD face: the "face" crop centred in the reference's round mask, times the mask's alpha
Textures are uncompressed 32-bit A8R8G8B8 (bytes A, R, G, B), one level; each output keeps its reference's 128-byte
header as it is.

The face-panel frame. Dana's builder takes as the frame the pixels of Simon's panel that every other character's face
panel shares (alpha >= 200, each colour channel within 20), over whichever ui_face00-08,10 his extracted assets hold.
Run on a player's install that would make ui_face11 depend on which other DLC characters the player owns, and fewer
panels give a visibly worse panel (the base game's five only: interior (32, 17, 289, 222) and ~131 dark specks).
Decision (made overnight 2026-11-24 by the CVHDmods plan session, the user asleep): ui_face11 must not depend on
which other DLC characters a player owns, and the mod must not carry the frame itself (a stored ten-panel mask, drawn
as an image, is a recognisable outline of the game's frame art: "a mod never carries another game's files"). Of the
options, (a) was chosen: the mask is computed at build time from the player's own files with Dana's rule, over
Simon's ui_face09 and the base game's five panels ui_face00, 01, 02, 05 and 06 (every install has them, in the base
game's data/menu). That mask is a superset of the ten-panel one (the ten-panel mask lies entirely inside it) and the
two differ by exactly 131 positions. So what this module stores is only those 131 positions
(FRAME_REMOVED: y * 320 + x, sorted, with FRAME_REMOVED_SHA256): they are removed from the mask computed from the
player's own panels, and the result is checked against FRAME_MASK_SHA256 (the sha256 of the ten-panel mask, made
2026-11-24 from the Wrexxial install: base 00-02, 05, 06 and the official DLC's 03, 04, 07, 08, 10) and its
FRAME_MASK_PIXELS (8541) before use. If it does not match, the player's panels differ from the recorded copies and
the build is refused (NathanMenuArtError). FRAME_INTERIOR is the inside Dana's builder finds for the ten-panel mask.
Nothing stored holds game pixels or colours. Drawn as an image, the 131 positions are mostly isolated points in 59
small groups (the largest a 42-position curl about 11x10 px); they are not the frame's outline (checked
2026-11-24). Any encoding that keeps the byte match with Dana carries this same small shape. The frame's shape and
colours come from the player's own panels.
frame_mask() does this at build time. frame_removed_from_panels() is how the 131 positions were made (never run by
build(); test_nathan_menu_art.py re-makes them from the ten real panels). No other DLC character's panel is read.
No compressed or encoded data is stored (the positions are plain integers).

Inputs (the player's own game files, read only, plus Dana's portrait):
  portrait    PNG bytes. Art with its own transparency is used as it is; art on white has the white background cut
              out (Dana's cutout()). Dana's is PORTRAIT_SHA256.
  reference   {"chara_SEL"|"ui_chara"|"ui_face"|"g_face": DDS bytes}: Simon (8-bit)'s chara_SEL09 .. g_face09.dds
  base_faces  {0|1|2|5|6: DDS bytes}: the base game's ui_face00, 01, 02, 05, 06.dds (BASE_SLOTS)
find_inputs() reads them from a game install (gamepaths.detect(): paths.json / use_game.py): the base panels from
the base game's data/menu only, Simon's textures from Simon Belmont's official DLC package folder only: the content
folder that is not one of this project's own packages (gamepaths is_official) and holds 000info/package15.dat
(official package 15, gamepaths.OFFICIAL_NAMES). Folder names follow the player's package files, so there is no
fixed list of them; the report names the folder and file each input came from. It never writes anything.

Pillow is needed: the bytes depend on Pillow's Lanczos resize and alpha_composite (the byte match with Dana's
builder was proven on Pillow 13.0.0; other Pillow versions may round differently). numpy is used directly
and through hodlib.dds. No expected output hash is pinned here: the outputs depend on the player's copy of the Simon DLC
(REFERENCE_SHA256 records the copy they were checked with); the test pins the hashes for that copy.
"""
import hashlib
import io
import os
import struct

import numpy as np

from . import dds

__all__ = ["NathanMenuArtError", "build", "find_inputs", "build_from_game", "NAMES", "SLOT", "REFERENCE_SLOT",
           "SIMON_PACKAGE", "FRAME_SLOTS", "BASE_SLOTS", "CROPS", "PORTRAIT_SHA256", "REFERENCE_SHA256",
           "BASE_FACE_SHA256", "FRAME_SIZE", "FRAME_INTERIOR", "FRAME_MASK_SHA256", "FRAME_MASK_PIXELS",
           "FRAME_REMOVED", "FRAME_REMOVED_SHA256", "frame_mask", "frame_mask_from_panels",
           "frame_removed_from_panels", "pack_frame_mask", "positions_sha256", "output_name"]


class NathanMenuArtError(ValueError):
    pass


def _need(cond, what):
    if not cond:
        raise NathanMenuArtError(what)


SEAT = 12                    # Nathan's seat (his character id; the default of every seat argument here)
SLOT = SEAT - 1              # Nathan's menu index (character ID 12 - 1)
REFERENCE_SLOT = 9           # Simon (8-bit), whose package Dana's is cloned from
SIMON_PACKAGE = 15           # Simon Belmont's official DLC package number (gamepaths.OFFICIAL_NAMES)
FRAME_SLOTS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 10)   # the ten face panels the recorded mask is Dana's rule over
BASE_SLOTS = (0, 1, 2, 5, 6)                    # the base game's face panels (every install has them)
NAMES = ("chara_SEL", "ui_chara", "ui_face", "g_face")
# make_nathan_package.py MENU_CROPS (left, top, right, bottom as fractions of the portrait); they replace every
# default of make_menu_art.py's __main__.
CROPS = {"select": (0, 0, 1, 1), "panel": (0.064, 0.124, 0.489, 0.409), "face": (0.170, 0.205, 0.362, 0.376)}
PORTRAIT_SHA256 = "5f300ff24ab442fdf3b646edfe317ab763e366c62c148df657b571dea63387e7"   # (CVHDmods-main, art/menu)
# v0.6.0's copy of the official Simon (8-bit) DLC (recorded 2026-11-24). With another copy the other three
# textures change; ui_face11 is refused unless that copy's frame pixels give the recorded mask (frame_mask).
REFERENCE_SHA256 = {
    "chara_SEL": "799f58f818ece8bcc3221026718e8d7998520a5d084f4bd1cec20f7688c2a6e5",
    "ui_chara": "de2a2464cdc5a0012908ee885638d3dc7145bcb46cb93eceb14bb4f68176212f",
    "ui_face": "9a513f5189dc65415ab52ab124f25faf19818bc28350a6db5cd632cf30a78bd9",
    "g_face": "36ca400ce9b3815d56805cc6d1662182dea40ccf443890015a5cd94da6e2c13c",
}
# The Wrexxial install's base-game face panels (recorded 2026-11-24): the copies FRAME_REMOVED was made with.
BASE_FACE_SHA256 = {
    0: "375683bd20032c100f34f775e2c025d91ad78efa1e703dca602b7b86a7af8c3e",
    1: "dd4605958939bd5da6776c30ee91446daaf928ba5e2d4af1804f1fb700b698a2",
    2: "ddb6135efa81fdc0ce96e586ed1daf9417d1e7575607804464554259bcc9e3a4",
    5: "f27fe5570893b90e320995c27610298fb2c35e73b8277380e578dcd36882e2f7",
    6: "561e3d70dc49fc28b837b6c14c588c00bcc1a0c0ec43d6aff5b58625f9724a8e",
}
MAX_SIDE = 4096
CONTENT_SUB = os.path.join("0000000000000000", "58410A7A", "00000002")

# The face-panel frame (see the module docstring). FRAME_MASK_SHA256 is the sha256 of the recorded ten-panel mask
# (Dana's rule over Simon's ui_face09 and the panels FRAME_SLOTS) as pack_frame_mask() packs it: FRAME_SIZE (width,
# height), row by row, one bit per pixel (numpy packbits order), FRAME_MASK_PIXELS set. FRAME_REMOVED are the
# positions (y * width + x, sorted) that Dana's rule over Simon's ui_face09 and the base game's five panels BASE_SLOTS
# marks as frame and the ten-panel mask does not; FRAME_REMOVED_SHA256 is positions_sha256() of them. Made
# 2026-11-24 with frame_removed_from_panels() from the Wrexxial install.
FRAME_SIZE = (320, 240)
FRAME_INTERIOR = (32, 17, 297, 222)    # (left, top, right, bottom), right/bottom exclusive: Dana's printed interior
FRAME_MASK_PIXELS = 8541
FRAME_MASK_SHA256 = "c7f215fd2b7de510deff0e1a6e20785110d2aaeb4b289b107941055bfb1cbd0c"
FRAME_REMOVED = (
    3287, 3290, 3291, 3292, 3601, 3612, 3613, 3614, 3615, 3922, 4588, 4985, 5002, 5216, 5304, 5542, 5857, 6792,
    7111, 7113, 7434, 7455, 7776, 8076, 8099, 8103, 8421, 9375, 9698, 10306, 10322, 10324, 10642, 10643, 10961,
    10962, 11267, 12546, 13824, 30251, 34267, 51077, 51079, 52998, 53319, 53641, 53960, 53961, 54265, 54286,
    55227, 55547, 55879, 59146, 59784, 63601, 63602, 63603, 63604, 63920, 63921, 63922, 63923, 63924, 63925,
    63926, 64240, 64241, 64244, 64245, 64246, 64253, 64559, 64560, 64565, 64566, 64567, 64879, 64886, 64887,
    65199, 65206, 65207, 65517, 65518, 65525, 65526, 65532, 65838, 65842, 65843, 65844, 65845, 65846, 66157,
    66161, 66162, 66477, 66482, 66493, 67442, 68047, 68404, 68418, 68723, 69313, 69365, 69645, 69651, 69652,
    69686, 69688, 70007, 70974, 71791, 71799, 72352, 72356, 72360, 72432, 73150, 73666, 73668, 74366, 74685,
    74697, 75001, 75006, 75018, 75019, 75338,
)
FRAME_REMOVED_SHA256 = "d6e728388e733f29605b742235252e8cede5a345b7c641f4305bc6b2d5466884"


def output_name(name, seat=SEAT):
    """The menu texture's path for a character's seat (12-15): NN = seat - 1 (Nathan's seat 12: 11)."""
    _need(isinstance(seat, int) and not isinstance(seat, bool) and 12 <= seat <= 15, "seat: a seat from 12 to 15")
    return "data/menu/%s%02d.dds" % (name, seat - 1)


# --------------------------------------------------------------------------------------------- DDS in and out
def _read_dds(blob, what):
    """(header bytes, RGBA Pillow image) of a 32-bit A8R8G8B8 texture as the menu ships them."""
    from PIL import Image
    _need(isinstance(blob, (bytes, bytearray)), "%s: not file bytes" % what)
    blob = bytes(blob)
    try:
        hd = dds.header(blob)
    except (ValueError, struct.error):
        raise NathanMenuArtError("%s: not a DDS texture" % what) from None
    _need(len(blob) >= 128, "%s: short DDS header" % what)
    w, h = hd["width"], hd["height"]
    _need(hd["fourcc"] == b"\0\0\0\0" and hd["bits"] == 32 and
          tuple(hd["masks"]) == (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000),
          "%s: not an uncompressed 32-bit A8R8G8B8 texture" % what)
    _need(0 < w <= MAX_SIDE and 0 < h <= MAX_SIDE, "%s: size %dx%d out of range" % (what, w, h))
    _need(len(blob) == 128 + w * h * 4, "%s: %d pixel bytes, %dx%d needs %d (one level)"
          % (what, len(blob) - 128, w, h, w * h * 4))
    return blob[:128], Image.fromarray(dds.decode(blob), "RGBA")


def _write_dds(img, header):
    return header + dds.encode_argb(np.asarray(img), mips=1)[128:]


# --------------------------------------------------------------------------------------------- Dana's steps
def _whiteness(c):
    return min(c[:3])


def _cutout(im):
    """Remove white background touching the border, plus enclosed pure-white areas (make_menu_art.cutout)."""
    from collections import deque
    from PIL import Image
    im = im.convert("RGB")
    w, h = im.size
    px = im.load()
    white = [[_whiteness(px[x, y]) for x in range(w)] for y in range(h)]
    bg = [[False] * w for _ in range(h)]
    q = deque((x, y) for x in range(w) for y in (0, h - 1))
    q.extend((x, y) for y in range(h) for x in (0, w - 1))
    while q:
        x, y = q.popleft()
        if bg[y][x] or white[y][x] < 228:
            continue
        bg[y][x] = True
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg[ny][nx]:
                q.append((nx, ny))
    seen = [[False] * w for _ in range(h)]
    for sy in range(h):
        for sx in range(w):
            if bg[sy][sx] or seen[sy][sx] or white[sy][sx] < 235:
                continue
            comp, q = [], deque([(sx, sy)])
            seen[sy][sx] = True
            while q:
                x, y = q.popleft()
                comp.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and not bg[ny][nx] and white[ny][nx] >= 235:
                        seen[ny][nx] = True
                        q.append((nx, ny))
            if len(comp) >= 150 and sum(white[y][x] >= 250 for x, y in comp) >= 0.9 * len(comp):
                for x, y in comp:
                    bg[y][x] = True
    out = Image.new("RGBA", (w, h))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if bg[y][x]:
                op[x, y] = (r, g, b, 0)
                continue
            a = 255
            if any(0 <= x + dx < w and 0 <= y + dy < h and bg[y + dy][x + dx]
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                wv = white[y][x]
                if wv > 170:
                    a = max(0, min(255, int((255 - wv) * 255 / 85)))
            op[x, y] = (r, g, b, a)
    return out


def _load_art(data):
    """make_menu_art.load_art: art with its own transparency is used as it is; otherwise the white background is
    cut out."""
    from PIL import Image
    _need(isinstance(data, (bytes, bytearray)) and data[:8] == b"\x89PNG\r\n\x1a\n", "portrait: not a PNG file")
    try:
        im = Image.open(io.BytesIO(bytes(data)), formats=("PNG",))
        _need(0 < im.width <= MAX_SIDE and 0 < im.height <= MAX_SIDE,
              "portrait: size %dx%d out of range (largest %d)" % (im.width, im.height, MAX_SIDE))
        im.load()
        if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
            rgba = im.convert("RGBA")
            if rgba.split()[3].getextrema()[0] < 255:
                return rgba
        return _cutout(im)
    except NathanMenuArtError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise NathanMenuArtError("portrait: unreadable PNG (%s)" % e) from None


def _fit(img, box_w, box_h):
    from PIL import Image
    s = min(box_w / img.width, box_h / img.height)
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


def _trim(img, what):
    box = img.getbbox()
    _need(box is not None, "portrait: the %s is empty (fully transparent)" % what)
    return img.crop(box)


def _scale_alpha(img, factor):
    from PIL import Image
    r, g, b, a = img.split()
    return Image.merge("RGBA", (r, g, b, a.point(lambda v: int(v * factor))))


def _fade_bottom(img, rows):
    from PIL import Image
    r, g, b, a = img.split()
    a = a.copy()
    ap = a.load()
    for y in range(max(0, img.height - rows), img.height):
        k = (img.height - y) / rows
        for x in range(img.width):
            ap[x, y] = int(ap[x, y] * k)
    return Image.merge("RGBA", (r, g, b, a))


def _alpha_box(img, threshold, what):
    box = img.split()[3].point(lambda v: 255 if v > threshold else 0).getbbox()
    _need(box is not None, "%s: no pixel more opaque than %d" % (what, threshold))
    return box


def _check_crops(crops):
    _need(isinstance(crops, dict) and set(crops) == {"select", "panel", "face"},
          "crops: needs exactly the boxes select, panel and face")
    out = {}
    for k, v in crops.items():
        _need(isinstance(v, (tuple, list)) and len(v) == 4 and
              all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in v),
              "crops: %s is not four numbers" % k)
        _need(0 <= v[0] < v[2] <= 1 and 0 <= v[1] < v[3] <= 1, "crops: %s is not a box inside the portrait" % k)
        out[k] = tuple(v)
    return out


def _face_frame(ref, others):
    """The pixels of the reference panel that every other face panel shares (alpha >= 200, channels within 20)."""
    from PIL import Image
    r = np.asarray(ref).astype(np.int16)
    keep = r[..., 3] >= 200
    for o in others:
        o = np.asarray(o).astype(np.int16)
        keep &= (o[..., 3] >= 200) & (np.abs(o[..., :3] - r[..., :3]).max(-1) <= 20)
    out = np.zeros(r.shape, np.uint8)
    out[keep] = r[keep]
    return Image.fromarray(out, "RGBA")


def _frame_interior(frame):
    """Inner edge of each border line, scanning outward from the centre; the median over five lines so corner
    ornaments don't count. (left + 1, top + 1, right, bottom), right/bottom exclusive."""
    fa = frame.split()[3].load()
    W, H = frame.size

    def first_hit(points):
        for i, (x, y) in enumerate(points):
            if fa[x, y] > 0:
                return i
        return None

    def median(vals, side):
        vals = sorted(v for v in vals if v is not None)
        _need(vals, "face panels: no frame line found on the %s side (the panels share no border)" % side)
        return vals[len(vals) // 2]

    cols = [int(W * k / 10) for k in range(3, 8)]
    rows = [int(H * k / 10) for k in range(3, 8)]
    bottom = H // 2 + median((first_hit([(x, y) for y in range(H // 2, H)]) for x in cols), "bottom")
    top = H // 2 - median((first_hit([(x, y) for y in range(H // 2, -1, -1)]) for x in cols), "top")
    right = W // 2 + median((first_hit([(x, y) for x in range(W // 2, W)]) for y in rows), "right")
    left = W // 2 - median((first_hit([(x, y) for x in range(W // 2, -1, -1)]) for y in rows), "left")
    inner = (left + 1, top + 1, right, bottom)
    _need(inner[0] < inner[2] and inner[1] < inner[3], "face panels: the frame leaves no room inside it %r" % (inner,))
    return inner


# --------------------------------------------------------------------------------------------- the frame mask
def frame_mask_from_panels(simon_face, other_faces):
    """(mask, interior) under Dana's rule: mask is a (height, width) bool array of the positions of Simon's face panel
    (DDS bytes) that every other face panel ([DDS bytes]) shares, interior what Dana's builder finds inside it."""
    _, ref = _read_dds(simon_face, "ui_face%02d.dds" % REFERENCE_SLOT)
    _need(isinstance(other_faces, (list, tuple)) and other_faces, "needs at least one other face panel")
    others = [_read_dds(b, "face panel %d" % i)[1] for i, b in enumerate(other_faces)]
    for i, o in enumerate(others):
        _need(o.size == ref.size, "face panel %d: %dx%d, Simon's is %dx%d" % ((i,) + o.size + ref.size))
    frame = _face_frame(ref, others)
    return np.asarray(frame)[..., 3] > 0, _frame_interior(frame)


def frame_removed_from_panels(simon_face, base_faces, all_faces):
    """How FRAME_REMOVED was made (never run by build()): the sorted positions (y * width + x) that Dana's rule marks
    as frame over the base panels base_faces but not over all ten panels all_faces ([DDS bytes] each). Refuses if the
    ten-panel mask is not inside the base one (then removing positions could not give it)."""
    base, _ = frame_mask_from_panels(simon_face, list(base_faces))
    full, _ = frame_mask_from_panels(simon_face, list(all_faces))
    _need(not (full & ~base).any(), "the ten-panel frame mask is not inside the base panels' one")
    return tuple(int(p) for p in np.flatnonzero((base & ~full).reshape(-1)))


def pack_frame_mask(mask):
    """{"size", "pixels", "bytes", "sha256"} of a bool mask as FRAME_MASK_SHA256 hashes it (packbits, row by row)."""
    mask = np.asarray(mask, bool)
    packed = np.packbits(mask.reshape(-1)).tobytes()
    return {"size": (mask.shape[1], mask.shape[0]), "pixels": int(mask.sum()), "bytes": len(packed),
            "sha256": hashlib.sha256(packed).hexdigest()}


def positions_sha256(positions):
    """sha256 of positions as big-endian 32-bit integers, as FRAME_REMOVED_SHA256 hashes them."""
    return hashlib.sha256(np.asarray(positions, ">u4").tobytes()).hexdigest()


def _base_faces(base_faces):
    _need(isinstance(base_faces, dict) and set(base_faces) == set(BASE_SLOTS),
          "base_faces: needs exactly the base game's %s" % ", ".join("ui_face%02d.dds" % s for s in BASE_SLOTS))
    for s in BASE_SLOTS:
        _need(isinstance(base_faces[s], (bytes, bytearray)), "ui_face%02d.dds: not file bytes" % s)
    return [bytes(base_faces[s]) for s in BASE_SLOTS]


def frame_mask(simon_face, base_faces):
    """The ten-panel frame mask, a (height, width) bool array, rebuilt from the player's own panels: Dana's rule over
    Simon's ui_face09 (DDS bytes) and the base game's five panels ({slot: DDS bytes}, BASE_SLOTS), less the stored
    FRAME_REMOVED positions, checked against FRAME_MASK_PIXELS and FRAME_MASK_SHA256. Refused if it does not match
    (the player's panels differ from the recorded copies)."""
    w, h = FRAME_SIZE
    removed = FRAME_REMOVED
    _need(isinstance(removed, tuple) and all(isinstance(p, int) and 0 <= p < w * h for p in removed) and
          list(removed) == sorted(set(removed)) and positions_sha256(removed) == FRAME_REMOVED_SHA256,
          "the stored face-panel frame positions are damaged")
    panels = _base_faces(base_faces)
    _, ref = _read_dds(simon_face, "ui_face%02d.dds" % REFERENCE_SLOT)
    _need(ref.size == FRAME_SIZE, "ui_face%02d.dds: %dx%d, the face-panel frame is for %dx%d"
          % ((REFERENCE_SLOT,) + ref.size + FRAME_SIZE))
    for s, b in zip(BASE_SLOTS, panels):
        size = _read_dds(b, "ui_face%02d.dds" % s)[1].size
        _need(size == FRAME_SIZE, "ui_face%02d.dds: %dx%d, the face-panel frame is for %dx%d"
              % ((s,) + size + FRAME_SIZE))
    differ = [n for n, b, want in [("ui_face%02d.dds (Simon's DLC)" % REFERENCE_SLOT, simon_face,
                                    REFERENCE_SHA256["ui_face"])] +
              [("ui_face%02d.dds (base game)" % s, b, BASE_FACE_SHA256[s]) for s, b in zip(BASE_SLOTS, panels)]
              if hashlib.sha256(bytes(b)).hexdigest() != want]
    why = ("the face-panel frame could not be rebuilt from your game's panels (%s): they differ from the copies the "
           "frame was recorded with%s" % ("%s", "; differing: " + ", ".join(differ) if differ else ""))
    try:
        mask, _ = frame_mask_from_panels(simon_face, panels)
    except NathanMenuArtError as e:
        raise NathanMenuArtError(why % e) from None
    flat = mask.reshape(-1).copy()
    idx = np.asarray(removed, np.int64)
    _need(flat[idx].all(), why % "a stored position is not frame in them")
    flat[idx] = False
    mask = flat.reshape(h, w)
    packed = pack_frame_mask(mask)
    _need(packed["pixels"] == FRAME_MASK_PIXELS and packed["sha256"] == FRAME_MASK_SHA256,
          why % ("%d frame pixels, sha256 %s..., recorded %d, %s..."
                 % (packed["pixels"], packed["sha256"][:12], FRAME_MASK_PIXELS, FRAME_MASK_SHA256[:12])))
    _need(_frame_interior(_mask_image(mask)) == FRAME_INTERIOR, why % "the frame's interior is not FRAME_INTERIOR")
    mask.setflags(write=False)
    return mask


def _mask_image(mask):
    from PIL import Image
    return Image.fromarray(np.where(mask[..., None], 255, 0).astype(np.uint8).repeat(4, -1), "RGBA")


# --------------------------------------------------------------------------------------------- build
def build(portrait, reference, base_faces, crops=None, seat=SEAT, reference_slot=REFERENCE_SLOT, frame="recorded"):
    """({"data/menu/chara_SEL11.dds": bytes, ...}, report) from Dana's portrait (PNG bytes), Simon's four slot-09
    textures ({name: DDS bytes}) and the base game's five face panels ({slot: DDS bytes}, BASE_SLOTS), from which
    frame_mask() rebuilds the face-panel frame. seat (12-15) names the files (output_name); the pixels are the
    same for every seat. See the module docstring.
    Generic use (resource recipe character-menu-art): reference may be any character's four menu textures, at
    reference_slot (names in messages only); frame "recorded" is the ten-panel frame above (Simon's panel only: other
    panels are refused by its sha256 check), "shared" is Dana's rule over the reference's panel and the base game's
    five as they are (frame_mask_from_panels: no stored positions, its own interior)."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        raise NathanMenuArtError("Pillow is needed for the menu art (pip install pillow)") from None
    crops = _check_crops(CROPS if crops is None else crops)
    _need(isinstance(reference_slot, int) and 0 <= reference_slot <= 99, "reference_slot: 0 to 99")
    _need(frame in ("recorded", "shared"), "frame: recorded or shared")
    _need(isinstance(reference, dict) and set(reference) == set(NAMES),
          "reference: needs exactly %s" % ", ".join("%s%02d.dds" % (n, reference_slot) for n in NAMES))
    refs = {n: _read_dds(reference[n], "%s%02d.dds" % (n, reference_slot)) for n in NAMES}
    if frame == "recorded":
        mask, inner = frame_mask(reference["ui_face"], base_faces), FRAME_INTERIOR
    else:
        mask, inner = frame_mask_from_panels(reference["ui_face"], _base_faces(base_faces))
    art = _load_art(portrait)
    w, h = art.size

    def frac(key):
        box = crops[key]
        px = (int(w * box[0]), int(h * box[1]), int(w * box[2]), int(h * box[3]))
        _need(px[0] < px[2] and px[1] < px[3], "crops: %s is under one pixel of this %dx%d portrait %r"
              % (key, w, h, px))
        return art.crop(px)

    results = {}
    # Select art: same figure box as the reference, faded bottom edge.
    ref = refs["chara_SEL"][1]
    bx0, by0, bx1, by1 = _alpha_box(ref, 24, "chara_SEL%02d.dds" % reference_slot)
    fig = _fit(_trim(frac("select"), "select crop"), bx1 - bx0, by1 - by0)
    fig = _fade_bottom(fig, max(1, fig.height // 7))
    c = Image.new("RGBA", ref.size, (0, 0, 0, 0))
    c.alpha_composite(fig, (bx0 + (bx1 - bx0 - fig.width) // 2, by0))
    results["chara_SEL"] = c

    # Status art: whole figure, bottom-aligned, as faint as the reference.
    ref = refs["ui_chara"][1]
    bx0, by0, bx1, by1 = _alpha_box(ref, 8, "ui_chara%02d.dds" % reference_slot)
    level = max(ref.split()[3].getextrema()[1], 1) / 255
    fig = _fit(_trim(art, "art"), ref.width, ref.height - by0)
    c = Image.new("RGBA", ref.size, (0, 0, 0, 0))
    c.alpha_composite(_scale_alpha(fig, level), ((ref.width - fig.width) // 2, ref.height - fig.height))
    results["ui_chara"] = c

    # Face panel: portrait filling the panel, clipped to the frame's inside, the shared frame on top.
    ref = refs["ui_face"][1]
    portrait_img = _fit(frac("panel"), ref.width, ref.height)
    c = Image.new("RGBA", ref.size, (0, 0, 0, 0))
    c.alpha_composite(portrait_img, ((ref.width - portrait_img.width) // 2, ref.height - portrait_img.height))
    r_arr = np.asarray(ref)
    keep = mask & (r_arr[..., 3] >= 200)
    f_arr = np.zeros(r_arr.shape, np.uint8)
    f_arr[keep] = r_arr[keep]
    frame_img = Image.fromarray(f_arr, "RGBA")
    clip = Image.new("L", ref.size, 0)
    clip.paste(255, inner)
    r_, g_, b_, a_ = c.split()
    c = Image.merge("RGBA", (r_, g_, b_, ImageChops.multiply(a_, clip)))
    c.alpha_composite(frame_img)
    results["ui_face"] = c

    # HUD face: face in the reference's round mask.
    ref = refs["g_face"][1]
    bx0, by0, bx1, by1 = _alpha_box(ref, 24, "g_face%02d.dds" % reference_slot)
    face = _fit(frac("face"), bx1 - bx0, by1 - by0)
    c = Image.new("RGBA", ref.size, (0, 0, 0, 0))
    c.alpha_composite(face, (bx0 + (bx1 - bx0 - face.width) // 2, by0 + (by1 - by0 - face.height) // 2))
    r, g, b, a = c.split()
    results["g_face"] = Image.merge("RGBA", (r, g, b, ImageChops.multiply(a, ref.split()[3])))

    files = {output_name(n, seat): _write_dds(results[n], refs[n][0]) for n in NAMES}
    sha = lambda b: hashlib.sha256(bytes(b)).hexdigest()  # noqa: E731
    report = {"face_panel_interior": list(inner), "frame": frame,
              "frame_mask_sha256": FRAME_MASK_SHA256 if frame == "recorded" else pack_frame_mask(mask)["sha256"],
              "portrait_is_danas": sha(portrait) == PORTRAIT_SHA256,
              "reference_as_recorded": all(sha(reference[n]) == REFERENCE_SHA256[n] for n in NAMES),
              "base_faces_as_recorded": all(sha(base_faces[s]) == BASE_FACE_SHA256[s] for s in BASE_SLOTS),
              "files": {k: sha(v) for k, v in files.items()}}
    return files, report


# --------------------------------------------------------------------------------------------- the player's files
def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _simon_folder(content_root):
    """(folder name, its path) of Simon Belmont's official DLC package in the content root: the one folder that is
    not this project's own (gamepaths.is_official) and holds 000info/package15.dat."""
    from . import gamepaths
    dlc = os.path.join(content_root, CONTENT_SUB) if content_root else None
    title = "%s (8-bit) DLC, official package %d" % (gamepaths.OFFICIAL_NAMES.get(SIMON_PACKAGE, "Simon Belmont"),
                                                     SIMON_PACKAGE)
    _need(dlc and os.path.isdir(dlc), "the %s, is needed: no DLC content folder (%s)" % (title, dlc))
    hits = [d for d in sorted(os.listdir(dlc))
            if gamepaths.is_official(d) and os.path.isfile(os.path.join(dlc, d, "000info", "package%02d.dat"
                                                                        % SIMON_PACKAGE))]
    _need(hits, "the %s, is needed: no folder in %s holds 000info/package%02d.dat" % (title, dlc, SIMON_PACKAGE))
    _need(len(hits) == 1, "%d folders say they are the %s (%s): take out the copies that are not the official one"
          % (len(hits), title, ", ".join(hits)))
    return hits[0], os.path.join(dlc, hits[0])


def find_inputs(game_data=None, content_root=None):
    """(reference, base_faces, sources) from a game install, read only: Simon's four slot-09 textures, from the
    data/menu of Simon Belmont's official DLC package folder only (see _simon_folder), and the base game's five face
    panels (BASE_SLOTS), from the base game's data/menu only. game_data / content_root default to gamepaths.detect()
    (paths.json, use_game.py). sources names where each input came from: {"folder": the package folder's name,
    "package": 15, "reference": {name: path}, "base_faces": {slot: path}}."""
    from . import gamepaths
    if game_data is None or content_root is None:
        found = gamepaths.detect()
        game_data = game_data if game_data is not None else found.get("game_data")
        content_root = content_root if content_root is not None else found.get("content_root")
    _need(game_data and os.path.isdir(os.path.join(game_data, "data", "menu")),
          "the game's files were not found (%s); choose the game with tools/use_game.py" % game_data)
    base_menu = os.path.join(game_data, "data", "menu")
    base_faces, base_paths = {}, {}
    for s in BASE_SLOTS:
        p = os.path.join(base_menu, "ui_face%02d.dds" % s)
        _need(os.path.isfile(p), "ui_face%02d.dds not found in the base game's %s" % (s, base_menu))
        base_faces[s], base_paths[s] = _read(p), p
    folder, path = _simon_folder(content_root)
    menu = os.path.join(path, "data", "menu")
    reference, sources = {}, {"folder": folder, "package": SIMON_PACKAGE, "reference": {}, "base_faces": base_paths}
    for n in NAMES:
        p = os.path.join(menu, "%s%02d.dds" % (n, REFERENCE_SLOT))
        _need(os.path.isfile(p), "%s%02d.dds not found in Simon Belmont's DLC package folder %s"
              % (n, REFERENCE_SLOT, menu))
        reference[n], sources["reference"][n] = _read(p), p
    return reference, base_faces, sources


def build_from_game(portrait, game_data=None, content_root=None, crops=None):
    """build() on find_inputs(); the report also names the folder and files read."""
    reference, base_faces, sources = find_inputs(game_data, content_root)
    files, report = build(portrait, reference, base_faces, crops)
    report["sources"] = sources
    return files, report
