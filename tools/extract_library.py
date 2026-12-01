"""Build the editor's asset library from the installed game + DLC.

  python tools/extract_library.py [stage ...]

For every stage writes library/<stage>/:
  fg.png, bg.png        full-resolution layers (RGBA)
  far.png, map.png      parallax background and pause-menu minimap
  tiles_fg.png/_bg.png  deduplicated 16 px tiles, 64 per row (tile 0 is the empty tile)
  cells.bin             little-endian arrays, each width*height cells (row major):
                          u32 fg tile id | u32 bg tile id | u16 hit2 cell (room << 8 | collision)
  stage.json            def fields, sizes, tile counts, per-tile default collision, placements
library/index.json lists every stage plus the enemy/gimmick catalogs gathered from all of them.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hodlib import dds, library  # noqa: E402
from hodlib.arc import read_arc  # noqa: E402
from hodlib.stage import Hit2, SetFile  # noqa: E402

ROOT = library.ROOT
OUT = os.path.join(ROOT, "library")
CELL = 16
ATLAS_COLS = 64


def layer_image(arc_path):
    name, data = read_arc(open(arc_path, "rb").read())[0]
    return dds.decode(data)


def tileize(img, w_cells, h_cells):
    """Split into 16 px cells (padding with transparency) and dedupe. Returns ids, unique tiles."""
    H, W = h_cells * CELL, w_cells * CELL
    pad = np.zeros((H, W, 4), np.uint8)
    h, w = min(H, img.shape[0]), min(W, img.shape[1])
    pad[:h, :w] = img[:h, :w]
    cells = pad.reshape(h_cells, CELL, w_cells, CELL, 4).transpose(0, 2, 1, 3, 4).reshape(-1, CELL * CELL * 4)
    empty = cells.reshape(-1, CELL * CELL, 4)[:, :, 3].max(1) == 0
    cells[empty] = 0
    uniq, inverse = np.unique(cells, axis=0, return_inverse=True)
    inverse = inverse.reshape(-1)
    # Put the empty tile first so id 0 always means "nothing".
    empty_idx = np.where(uniq.reshape(len(uniq), -1, 4)[:, :, 3].max(1) == 0)[0]
    order = np.arange(len(uniq))
    if len(empty_idx):
        e = empty_idx[0]
        order = np.concatenate([[e], np.delete(order, e)])
    remap = np.empty(len(uniq), np.int64)
    remap[order] = np.arange(len(uniq))
    tiles = uniq[order].reshape(-1, CELL, CELL, 4)
    if not len(empty_idx):
        tiles = np.concatenate([np.zeros((1, CELL, CELL, 4), np.uint8), tiles])
        remap += 1
    return remap[inverse].astype(np.uint32), tiles


def atlas(tiles):
    rows = (len(tiles) + ATLAS_COLS - 1) // ATLAS_COLS
    a = np.zeros((rows * CELL, ATLAS_COLS * CELL, 4), np.uint8)
    for i, t in enumerate(tiles):
        r, c = divmod(i, ATLAS_COLS)
        a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = t
    return Image.fromarray(a)


def default_collision(ids, hit_low, n_tiles):
    """Most common collision value under each tile (the tile's 'physics')."""
    out = np.zeros(n_tiles, np.int64)
    counts = {}
    for t, c in zip(ids.tolist(), hit_low.tolist()):
        if t:
            d = counts.setdefault(t, {})
            d[c] = d.get(c, 0) + 1
    for t, d in counts.items():
        out[t] = max(d.items(), key=lambda kv: kv[1])[0]
    return out.tolist()


def placements(sf):
    return {
        "players": [list(p) for p in sf.players],
        "player_floats": sf.player_floats.hex(),
        "spawners": [{"x1": s.x1, "y1": s.y1, "x2": s.x2, "y2": s.y2, "name": s.name,
                      "params": s.params.hex(), "tail": s.tail.hex()} for s in sf.spawners],
        "enemies": [{"x": e.x, "y": e.y, "name": e.name, "flags": e.flags, "params": e.params.hex()}
                    for e in sf.enemies],
        "gimmicks": [{"x": g.x, "y": g.y, "name": g.name, "params": g.params.hex(), "mid": g.mid.hex(),
                      "flags": g.flags} for g in sf.gimmicks],
        "trailer": sf.trailer.hex(), "size_delta": sf.size_delta,
    }


def extract(src):
    out = os.path.join(OUT, src.key)
    os.makedirs(out, exist_ok=True)
    hit = Hit2.parse(open(src.hit, "rb").read())
    grid = np.array(hit.cells, np.uint16)
    meta = {
        "key": src.key, "package": src.package, "content_id": src.content_id,
        "def": {k: getattr(src.sdef, k) for k in ("stage", "map", "chapter", "stage_id", "u28", "u2c", "u30",
                                                  "u34", "bgm", "bgm_boss", "bgm_extra")},
        "width": hit.width, "height": hit.height, "rooms": hit.rooms,
    }
    cells = [None, None]
    for li, (layer, arc) in enumerate((("fg", src.arc_fg), ("bg", src.arc_bg))):
        img = layer_image(arc)
        meta[layer + "_size"] = [int(img.shape[1]), int(img.shape[0])]
        Image.fromarray(img).save(os.path.join(out, layer + ".png"), optimize=False, compress_level=3)
        ids, tiles = tileize(img, hit.width, hit.height)
        atlas(tiles).save(os.path.join(out, "tiles_%s.png" % layer), compress_level=3)
        meta["tiles_" + layer] = len(tiles)
        meta["tile_collision_" + layer] = default_collision(ids, grid.reshape(-1) & 0xFF, len(tiles))
        cells[li] = ids
    for name, path in (("far", src.far), ("map", src.minimap)):
        if os.path.exists(path):
            Image.fromarray(dds.decode(open(path, "rb").read())).save(os.path.join(out, name + ".png"))
            meta["has_" + name] = True
    with open(os.path.join(out, "cells.bin"), "wb") as f:
        f.write(cells[0].astype("<u4").tobytes())
        f.write(cells[1].astype("<u4").tobytes())
        f.write(grid.astype("<u2").tobytes())
    meta["normal"] = placements(SetFile.parse(open(src.set_normal, "rb").read()))
    if os.path.exists(src.set_hard):
        meta["hard"] = placements(SetFile.parse(open(src.set_hard, "rb").read()))
    json.dump(meta, open(os.path.join(out, "stage.json"), "w"))
    return meta


def catalog(metas):
    enemies, gimmicks, spawners = {}, {}, {}
    for m in metas:
        for mode in ("normal", "hard"):
            p = m.get(mode)
            if not p:
                continue
            for e in p["enemies"]:
                d = enemies.setdefault(e["name"], {"name": e["name"], "stages": [], "template": e})
                if m["key"] not in d["stages"]:
                    d["stages"].append(m["key"])
            for s in p["spawners"]:
                d = spawners.setdefault(s["name"], {"name": s["name"], "stages": [], "template": s})
                if m["key"] not in d["stages"]:
                    d["stages"].append(m["key"])
            stack = []
            for g in p["gimmicks"]:
                base = g["name"].lstrip("+")
                depth = len(g["name"]) - len(base)
                stack = stack[:depth]
                d = gimmicks.setdefault(base, {"name": base, "stages": [], "templates": {}, "parents": []})
                if m["key"] not in d["stages"]:
                    d["stages"].append(m["key"])
                d["templates"].setdefault(str(len(g["params"]) // 2), dict(g, stage=m["key"]))
                if depth and stack and stack[-1] not in d["parents"]:
                    d["parents"].append(stack[-1])
                stack.append(base)
    return {"enemies": sorted(enemies.values(), key=lambda d: d["name"].lower()),
            "spawners": sorted(spawners.values(), key=lambda d: d["name"].lower()),
            "gimmicks": sorted(gimmicks.values(), key=lambda d: d["name"].lower())}


def main():
    wanted = set(sys.argv[1:])
    srcs = [s for s in library.stages() if not wanted or s.key in wanted]
    metas = []
    for s in srcs:
        print("extracting", s.key, "pkg", s.package, flush=True)
        metas.append(extract(s))
    if not wanted:
        index = {"stages": [{k: m[k] for k in ("key", "package", "content_id", "width", "height", "def",
                                               "tiles_fg", "tiles_bg")} for m in metas]}
        index.update(catalog(metas))
        json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1)
        print("index:", len(index["enemies"]), "enemies,", len(index["gimmicks"]), "gimmicks")


if __name__ == "__main__":
    main()
