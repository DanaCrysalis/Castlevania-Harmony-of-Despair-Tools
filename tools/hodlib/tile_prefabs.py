"""Prefabs of a game tileset: named multi-tile pieces (a platform's left, middle and right tiles) placed in one click.

One file per tileset, prefabs/tilesets/<stage key>.json (tile numbers only, no game art, so it can be committed):
  {"format": 1, "tileset": key, "prefabs": [{"id", "name", "layer": "fg"|"bg", "w", "h", "tiles": [...], "version"}]}
tiles: w*h tile numbers of that layer's atlas, row by row, 0 = empty (placing leaves the level as it is there).
version goes up on every edit, so placed copies in levels know when to follow it.

suggest() looks through the stage itself for small groups of tiles that come back in the same layout.
"""
import json
import os
import re
import threading
import uuid

import numpy as np

FORMAT = 1
KEY_RE = re.compile(r"^stage\w{1,16}\Z")
MAX_W, MAX_H = 64, 64
_LOCK = threading.Lock()


def _root(root):
    return os.path.join(root, "prefabs", "tilesets")


def _path(root, key):
    if not KEY_RE.match(key or ""):
        raise ValueError("bad tileset key")
    return os.path.join(_root(root), key + ".json")


def _stage(lib, key):
    if not KEY_RE.match(key or ""):
        raise ValueError("bad tileset key")
    try:
        with open(os.path.join(lib, key, "stage.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        raise ValueError("tileset %s is not in the library" % key)


def load(root, key, strict=False):
    """The tileset's prefabs. A missing file is an empty list; an unreadable one too, unless `strict` (before writing:
    rewriting or deleting it would lose every prefab in it)."""
    p = _path(root, key)
    if not os.path.exists(p):
        return []
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return [x for x in d.get("prefabs", []) if isinstance(x, dict)]
    except (OSError, ValueError, AttributeError, TypeError) as e:
        if strict:
            raise ValueError("%s can't be read (%s): fix or move that file first; nothing was changed" % (p, e))
        return []


def load_all(root):
    """{tileset key: [prefab]} for every tileset that has prefabs."""
    out = {}
    folder = _root(root)
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if f.endswith(".json") and KEY_RE.match(f[:-5]):
            p = load(root, f[:-5])
            if p:
                out[f[:-5]] = p
    return out


def _write(root, key, prefabs):
    os.makedirs(_root(root), exist_ok=True)
    path = _path(root, key)
    tmp = path + ".%s.tmp" % uuid.uuid4().hex[:6]
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"format": FORMAT, "tileset": key, "prefabs": prefabs}, f, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def _check(lib, key, p):
    name = str(p.get("name", "")).strip()
    if not 1 <= len(name) <= 48 or any(ord(c) < 32 for c in name):
        raise ValueError("a prefab needs a name of 1 to 48 characters")
    layer = p.get("layer")
    if layer not in ("fg", "bg"):
        raise ValueError("a prefab is on the foreground or the background")
    w, h = int(p.get("w", 0)), int(p.get("h", 0))
    if not (1 <= w <= MAX_W and 1 <= h <= MAX_H):
        raise ValueError("prefabs are 1 to %d cells wide and high" % MAX_W)
    tiles = [int(t) for t in p.get("tiles", [])]
    count = int(_stage(lib, key)["tiles_" + layer])
    if len(tiles) != w * h or any(t < 0 or t >= count for t in tiles):
        raise ValueError("the prefab's tiles do not belong to this tileset")
    if not any(tiles):
        raise ValueError("the prefab has no tiles")
    return {"name": name, "layer": layer, "w": w, "h": h, "tiles": tiles}


def save(root, lib, key, prefab):
    """Add a prefab (no id) or change one (id): returns it as stored."""
    clean = _check(lib, key, prefab)
    with _LOCK:
        prefabs = load(root, key, strict=True)
        old = next((p for p in prefabs if p.get("id") == prefab.get("id")), None) if prefab.get("id") else None
        if old:
            changed = any(old.get(k) != clean[k] for k in ("layer", "w", "h", "tiles"))
            old.update(clean, version=int(old.get("version", 1)) + (1 if changed else 0))
            out = old
        else:
            out = dict(clean, id=uuid.uuid4().hex[:10], version=1)
            prefabs.append(out)
        _write(root, key, prefabs)
    return out


def remove(root, key, pid):
    with _LOCK:
        prefabs = load(root, key, strict=True)
        keep = [p for p in prefabs if p.get("id") != pid]
        if not keep and os.path.exists(_path(root, key)):
            os.remove(_path(root, key))   # (no empty files left behind)
        elif len(keep) != len(prefabs):
            _write(root, key, keep)


def _components(grid):
    """Groups of non-empty cells touching side by side: [(x0, y0, x1, y1, cells)], skipping ones over the size limit."""
    h, w = grid.shape
    seen = np.zeros(grid.shape, dtype=bool)
    filled = grid != 0
    out = []
    ys, xs = np.nonzero(filled)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        stack, cells, big = [(sx, sy)], [], False
        seen[sy, sx] = True
        while stack:
            x, y = stack.pop()
            if not big:
                cells.append((x, y))
                if len(cells) > MAX_W * MAX_H:
                    big = True   # (a wall or a floor: still walked over so it is not started again)
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and filled[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((nx, ny))
        if big:
            continue
        x0, x1 = min(c[0] for c in cells), max(c[0] for c in cells)
        y0, y1 = min(c[1] for c in cells), max(c[1] for c in cells)
        out.append((x0, y0, x1, y1, cells))
    return out


def suggest(root, lib, key, layer, limit=40, max_w=12, max_h=8):
    """Small separate groups of tiles that the stage shows at least twice in the same layout, most frequent first:
    [{w, h, tiles, count, at: [x, y], exists}] (exists: a prefab of this tileset has exactly these tiles)."""
    if layer not in ("fg", "bg"):
        raise ValueError("layer is fg or bg")
    meta = _stage(lib, key)
    w, h = int(meta["width"]), int(meta["height"])
    raw = open(os.path.join(lib, key, "cells.bin"), "rb").read()
    grid = np.frombuffer(raw, dtype="<u4", count=w * h, offset=0 if layer == "fg" else 4 * w * h).reshape(h, w) & 0x7FFFFF
    found = {}

    def add(bw, bh, tiles, x0, y0):
        k = (bw, bh, tuple(tiles))
        if k in found:
            found[k]["count"] += 1
        else:
            found[k] = {"w": bw, "h": bh, "tiles": list(tiles), "count": 1, "at": [x0, y0]}

    # Separate groups of tiles (a free-standing platform, a window)...
    for x0, y0, x1, y1, cells in _components(grid):
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if len(cells) < 2 or bw > max_w or bh > max_h:
            continue
        tiles = [0] * (bw * bh)
        for x, y in cells:
            tiles[(y - y0) * bw + (x - x0)] = int(grid[y, x])
        add(bw, bh, tiles, x0, y0)
    # ...and runs of tiles with empty cells at both ends, across or down (ledges and pillars that join a wall).
    for axis, (n, length, cap) in enumerate(((h, w, max_w), (w, h, max_h))):
        for i in range(n):
            line = (grid[i] if axis == 0 else grid[:, i]).tolist()
            j = 0
            while j < length:
                if not line[j]:
                    j += 1
                    continue
                s = j
                while j < length and line[j]:
                    j += 1
                if 2 <= j - s <= cap:
                    seg = line[s:j]
                    if axis == 0:
                        add(j - s, 1, seg, s, i)
                    else:
                        add(1, j - s, seg, i, s)
    have = {(p["w"], p["h"], tuple(p["tiles"])) for p in load(root, key) if p.get("layer") == layer}
    out = [dict(s, exists=(s["w"], s["h"], tuple(s["tiles"])) in have) for s in found.values() if s["count"] >= 2]
    # Bigger pieces seen often first (a 4-tile ledge seen 19 times before a 2-tile pair seen 25 times).
    out.sort(key=lambda s: (-s["count"] * sum(1 for t in s["tiles"] if t), -s["count"], s["at"][1], s["at"][0]))
    return out[:limit]
