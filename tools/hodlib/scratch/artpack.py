"""User art -> sprite pages, palette rows and opd frames (FROM_SCRATCH_ENEMY_DESIGN.md 2.a).

A frame is a picture (RGBA; alpha below 128 is transparent) with a pivot (the point the game places at the enemy's
position, usually between the feet) and up to 4 hitboxes in picture coordinates (hitbox 0 is the body: it hurts on
touch and is what players hit). pack():

  1. crops each frame to its opaque pixels and cuts it into parts of at most 128x128 (even sizes: the game draws
     part sizes rounded up to even);
  2. gives each part a palette row of at most 15 colours plus transparent index 0: exact when the part has 15 colours
     or fewer, else reduced (median cut). Parts share a row when their colours fit in one;
  3. drops repeated parts (same pixels, same row: e.g. a frame that repeats another);
  4. packs the parts onto 128x128 pages (shelves, tallest first);
  5. returns the pages (index arrays), the palette rows and the opd frames (pivot at 0, 0; parts and boxes relative
     to it, as the DLC's own enemy sprites are laid out).

Colour loss (step 2): Packed.reduced lists each part that had more than 15 colours and was reduced (frame, part,
colours before, its rectangle in the picture); warnings(packed) says it in words.
"""
import hashlib

import numpy as np

from . import opdfile
from .csrcol import ArtError, PAGE

ALPHA_CUT = 128
MAX_ROWS = 256


class Packed:
    def __init__(self, pages, rows, frames, parts_total, parts_unique, reduced=None):
        self.pages, self.rows, self.frames = pages, rows, frames
        self.parts_total, self.parts_unique = parts_total, parts_unique
        # [{"frame", "part" (index in that frame's parts), "colours" (before), "kept", "rect" [x, y, w, h] in the
        #   frame's picture}]: parts with more than 15 colours, reduced (median cut)
        self.reduced = reduced or []


def _rgba(img):
    from PIL import Image
    if isinstance(img, str):
        with Image.open(img) as im:
            if im.width * im.height > 4096 * 4096:
                raise ArtError("a frame picture is too large")
            return np.asarray(im.convert("RGBA"))
    if isinstance(img, Image.Image):
        return np.asarray(img.convert("RGBA"))
    a = np.asarray(img)
    if a.ndim != 3 or a.shape[2] != 4:
        raise ArtError("a frame must be an RGBA picture")
    return a


def _reduce(rgb, n=15, info=None):
    """[(r, g, b)] of at most n colours for an (k, 3) array of opaque pixels: exact when it has n colours or fewer.
    info (a dict): gets "colours", the number of colours before."""
    uniq = np.unique(rgb.reshape(-1, 3), axis=0)
    if info is not None:
        info["colours"] = len(uniq)
    if len(uniq) <= n:
        return [tuple(int(v) for v in c) for c in uniq]
    from PIL import Image
    img = Image.fromarray(rgb.reshape(1, -1, 3).astype(np.uint8), "RGB")
    q = img.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:3 * n]
    used = sorted(set(np.asarray(q).reshape(-1).tolist()))
    return [tuple(pal[3 * i:3 * i + 3]) for i in used]


def _nearest(rgb, palette):
    """Index (1-based, 0 is transparent) of the nearest palette colour for each pixel of an (h, w, 3) array."""
    p = np.asarray(palette, np.int32)
    d = ((rgb[..., None, :].astype(np.int32) - p[None, None, :, :]) ** 2).sum(-1)
    return d.argmin(-1).astype(np.uint8) + 1


def pack(frames, max_part=PAGE):
    """frames: [{"image": RGBA array / PIL image / path, "pivot": (x, y), "hitboxes": [(x0, y0, x1, y1)],
    "name": optional}] -> Packed (pages: [128x128 uint8], rows: {row: [16 (r, g, b)]}, frames: [opdfile.Frame])."""
    if not frames:
        raise ArtError("no frames")
    if not 2 <= max_part <= PAGE or max_part % 2:
        raise ArtError("parts are 2-128 pixels (even)")
    rows = []          # [[(r, g, b)] up to 15]
    cuts = []          # per frame: [(x, y, w, h, row, indices)]
    reduced = []       # parts with more than 15 colours (Packed.reduced)
    for fi, fr in enumerate(frames):
        a = _rgba(fr["image"])
        op = a[..., 3] >= ALPHA_CUT
        if not op.any():
            raise ArtError("frame %d is empty (no opaque pixels)" % fi)
        ys, xs = np.nonzero(op)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        lst = []
        for ty in range(y0, y1, max_part):
            for tx in range(x0, x1, max_part):
                w, h = min(max_part, x1 - tx), min(max_part, y1 - ty)
                sub = a[ty:ty + h, tx:tx + w]
                m = sub[..., 3] >= ALPHA_CUT
                if not m.any():
                    continue
                info = {}
                pal = _reduce(sub[..., :3][m], info=info)
                if info["colours"] > 15:
                    reduced.append({"frame": fi, "part": len(lst), "colours": info["colours"], "kept": len(pal),
                                    "rect": [tx, ty, w, h]})
                row = _row_for(rows, pal)
                idx = np.zeros((h + h % 2, w + w % 2), np.uint8)
                idx[:h, :w] = np.where(m, _nearest(sub[..., :3], rows[row]), 0)
                lst.append([tx, ty, idx.shape[1], idx.shape[0], row, idx])
        cuts.append((lst, fr))
    # repeated parts are packed once
    uniq, place = {}, []
    for lst, _ in cuts:
        for c in lst:
            k = hashlib.sha1(c[5].tobytes() + bytes([c[4]]) + bytes(str(c[5].shape), "ascii")).hexdigest()
            if k not in uniq:
                uniq[k] = len(place)
                place.append(c[5])
            c.append(uniq[k])
    pos = _shelves([p.shape for p in place])
    pages = [np.zeros((PAGE, PAGE), np.uint8) for _ in range(1 + max(pg for pg, _, _ in pos))]
    for (pg, u, v), idx in zip(pos, place):
        pages[pg][v:v + idx.shape[0], u:u + idx.shape[1]] = idx
    out = []
    total = 0
    for fi, (lst, fr) in enumerate(cuts):
        px, py = fr.get("pivot", (0, 0))
        parts = []
        for tx, ty, w, h, row, idx, k in lst:
            pg, u, v = pos[k]
            parts.append(opdfile.Part(int(tx - px), int(ty - py), pg, u, v, w, h, row, 0))
            total += 1
        boxes = []
        for b in fr.get("hitboxes") or []:
            bx0, by0, bx1, by1 = (int(round(v)) for v in b)
            if bx1 < bx0 or by1 < by0:
                raise ArtError("frame %d: a hitbox has a negative size" % fi)
            boxes.append((bx0 - int(px), by0 - int(py), bx1 - bx0, by1 - by0))
        if len(boxes) > 4:
            raise ArtError("frame %d: 4 hitboxes at most" % fi)
        out.append(opdfile.Frame(str(fr.get("name") or "f%d" % fi)[:15], 0, 0, boxes, parts))
    return Packed(pages, {r: [(0, 0, 0)] + list(p) + [(0, 0, 0)] * (15 - len(p)) for r, p in enumerate(rows)},
                  out, total, len(place), reduced)


def warnings(packed, names=None):
    """The colour-loss warnings of a pack in words, one per frame that lost colours: [str]. names: frame labels."""
    per = {}
    for r in getattr(packed, "reduced", None) or []:
        per.setdefault(r["frame"], []).append(r)
    out = []
    for fi in sorted(per):
        lst = per[fi]
        label = names[fi] if names and fi < len(names) else "frame %d" % fi
        most = max(r["colours"] for r in lst)
        out.append("%s had more than 15 colours (%s): reduced to 15, so some colours changed"
                   % (label, "%d" % most if len(lst) == 1 else "%d parts, up to %d" % (len(lst), most)))
    return out


def _row_for(rows, pal):
    """The row that holds all of pal (or can take the rest of it), else a new one."""
    s = set(pal)
    for i, r in enumerate(rows):
        if s <= set(r):
            return i
    for i, r in enumerate(rows):
        extra = [c for c in pal if c not in r]
        if len(r) + len(extra) <= 15:
            r.extend(extra)
            return i
    if len(rows) >= MAX_ROWS:
        raise ArtError("the art needs more than %d palette rows" % MAX_ROWS)
    rows.append(list(pal))
    return len(rows) - 1


def _shelves(sizes):
    """(page, u, v) for each (h, w): shelf packing onto 128x128 pages, tallest first."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][0], -sizes[i][1]))
    out = [None] * len(sizes)
    page, x, y, shelf = 0, 0, 0, 0
    for i in order:
        h, w = sizes[i]
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
        out[i] = (page, x, y)
        x += w
        shelf = max(shelf, h)
    return out


def render(packed, frame):
    """Draw a packed frame back (RGBA, origin at the parts' bounding box) to check a pack: -> (image, (x0, y0))."""
    fr = packed.frames[frame]
    x0 = min(p.x for p in fr.parts)
    y0 = min(p.y for p in fr.parts)
    x1 = max(p.x + p.w for p in fr.parts)
    y1 = max(p.y + p.h for p in fr.parts)
    img = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    for p in fr.parts:
        idx = packed.pages[p.page][p.v:p.v + p.h, p.u:p.u + p.w]
        pal = np.array([(0, 0, 0, 0)] + [c + (255,) for c in packed.rows[p.pal][1:]], np.uint8)
        rgba = pal[idx]
        m = idx > 0
        dst = img[p.y - y0:p.y - y0 + p.h, p.x - x0:p.x - x0 + p.w]
        dst[m] = rgba[m]
    return img, (x0, y0)
