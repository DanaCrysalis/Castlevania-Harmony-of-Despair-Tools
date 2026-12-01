"""Ready-made rooms: every room of the base game's chapters, and of the official DLC stages the player has installed,
as a piece for the editor (tiles, collision, walls).

Rooms come from the player's own library (nothing of the game is shipped): only each room's stage and bounds are
listed, plus a thumbnail; the editor copies the cells from the library stage the way "Copy from stage" does.
A room's cells are those with its room number (they normally include its walls) plus solid cells with no room number
that touch it (the walls of a few rooms). Identical rooms are listed once; tiny, huge and mostly-empty boxes are left out.
"""
import hashlib
import json
import os
import threading

import numpy as np

from . import gamepaths

FORMAT = 5   # (4: the official DLC's stages too, each room with its "dlc" name; 5: duplicates only within a stage)
THUMB_W, THUMB_H = 192, 144
MIN_W, MIN_H = 6, 5          # smaller "rooms" are trigger strips, not places
MAX_W, MAX_H = 192, 128      # bigger ones are whole level parts
MIN_FILL = 0.5               # share of the bounding box that is the room (L-shapes are fine, slivers are not)
_LOCK = threading.Lock()


def _stage_cells(folder, meta):
    w, h = meta["width"], meta["height"]
    n = w * h
    raw = open(os.path.join(folder, "cells.bin"), "rb").read()
    fg = np.frombuffer(raw, dtype="<u4", count=n).reshape(h, w)
    bg = np.frombuffer(raw, dtype="<u4", count=n, offset=4 * n).reshape(h, w)
    hit = np.frombuffer(raw, dtype="<u2", count=n, offset=8 * n).reshape(h, w)
    return fg, bg, hit


def _thumb(images, box, mask, path):
    from PIL import Image
    x0, y0, x1, y1 = box
    px = (x0 * 16, y0 * 16, (x1 + 1) * 16, (y1 + 1) * 16)
    im = Image.new("RGBA", (px[2] - px[0], px[3] - px[1]), (0, 0, 0, 255))
    for layer in images:
        part = layer.crop(px)
        im.alpha_composite(part)
    if not mask.all():   # cells of other rooms in the bounding box stay black
        m = Image.fromarray(np.where(np.kron(mask, np.ones((16, 16), bool)), 255, 0).astype(np.uint8))
        black = Image.new("RGBA", im.size, (0, 0, 0, 255))
        im = Image.composite(im, black, m)
    s = min(THUMB_W / im.width, THUMB_H / im.height, 1.0)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BOX)
    im.convert("RGB").save(path)


def build(lib, out):
    """Write out/<stage>_<room>.png for the base game's and the official DLC's stages in the library at lib; returns
    the room list."""
    from PIL import Image
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):   # thumbnails of an earlier library
        if f.endswith(".png"):
            os.remove(os.path.join(out, f))
    rooms, seen = [], set()
    for key in sorted(os.listdir(lib)):
        folder = os.path.join(lib, key)
        try:
            meta = json.load(open(os.path.join(folder, "stage.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pkg = meta.get("package")
        if pkg != 0 and pkg not in gamepaths.OFFICIAL_NAMES:   # (the library holds only these; anything else stays out)
            continue
        fg, bg, hit = _stage_cells(folder, meta)
        rid = hit >> 8
        loose_wall = (rid == 0) & ((hit & 0xFF) != 0)
        images = None
        for r in [int(v) for v in np.unique(rid) if v]:
            own = rid == r
            near = own.copy()   # the room grown by one cell in all eight directions
            near[1:] |= own[:-1]; near[:-1] |= own[1:]
            near[:, 1:] |= near[:, :-1].copy(); near[:, :-1] |= near[:, 1:].copy()
            cells = own | (near & loose_wall)
            ys, xs = np.nonzero(cells)
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
            w, h = x1 - x0 + 1, y1 - y0 + 1
            if not (MIN_W <= w <= MAX_W and MIN_H <= h <= MAX_H):
                continue
            mask = cells[y0:y1 + 1, x0:x1 + 1]
            if mask.mean() < MIN_FILL:
                continue
            sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
            digest = hashlib.sha1(key.encode() + b"".join(np.where(mask, a[sl], 0).tobytes() for a in (fg, bg, hit & 0xFF)) + mask.tobytes()).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            if images is None:
                images = [Image.open(os.path.join(folder, n)).convert("RGBA") for n in ("bg.png", "fg.png")]
            name = "%s_%d" % (key, r)
            _thumb(images, (x0, y0, x1, y1), mask, os.path.join(out, name + ".png"))
            rooms.append({"id": name, "stage": key, "chapter": meta["def"]["chapter"], "room": r,
                          "dlc": gamepaths.OFFICIAL_NAMES.get(pkg, "") if pkg else "",
                          "x": x0, "y": y0, "w": w, "h": h, "fill": round(float(mask.mean()), 2)})
    rooms.sort(key=lambda d: (d["chapter"], d["w"] * d["h"], d["y"], d["x"]))
    return rooms


def library_stamp(lib):
    """Changes whenever the library is rebuilt (built_from.json by start.py, index.json by extract_library.py)."""
    stamps = [os.path.getmtime(os.path.join(lib, f)) for f in ("built_from.json", "index.json") if os.path.exists(os.path.join(lib, f))]
    return max(stamps) if stamps else None


def rooms(lib):
    """The room list, built on first use and again whenever the library was rebuilt."""
    out = os.path.join(lib, "room_prefabs")
    idx = os.path.join(out, "index.json")
    stamp = library_stamp(lib)
    if stamp is None:
        return []
    with _LOCK:
        try:
            d = json.load(open(idx, encoding="utf-8"))
            if d.get("format") == FORMAT and d.get("stamp") == stamp:
                return d["rooms"]
        except (OSError, ValueError):
            pass
        found = build(lib, out)
        with open(idx, "w", encoding="utf-8") as f:
            json.dump({"format": FORMAT, "stamp": stamp, "rooms": found}, f)
        return found
