"""Sprite file stems must be unique game-wide.

The game finds sprites, pages and palettes by file stem, not by path (FROM_SCRATCH_ENEMY_DESIGN.md P0.1: the stem is
FNV-hashed into the sprite instance, and frame textures are cached under "%s%04x%04x%c" built from it). Two different
files with one stem share data, so a from-scratch enemy's p_/f_/c_ stems must differ from every stem in the game and
its DLC (and from other levels' own enemies; the same enemy installed twice brings the same files, which is fine).

taken() lists the stems in the game's data, every installed content package, and the names the shipped opd files
refer to (their page and palette names); check() refuses a stem in that list, or one of the wrong shape.
"""
import os
import re

from . import opdfile

STEM_RE = re.compile(r"^[pfc]_[a-z0-9_]{1,12}\Z")
_CACHE = {}


def _roots():
    from .. import library
    return [r for r in (library.GAME_DATA, library.CONTENT) if r and os.path.isdir(r)]


def taken(roots=None, skip=None):
    """{lower stem: where} of every sprite stem (opd, csr, col file names, and the page / palette names inside opd
    files) under roots (default: the game's data and the installed content). skip: a folder name left out wherever it
    is (an own enemy's own sprite folder, data/enemy/DLL_X, which installed levels may already hold)."""
    roots = roots or _roots()
    key = (tuple(roots), skip and skip.lower())
    if key in _CACHE:
        return _CACHE[key]
    out = {}
    for root in roots:
        for dp, dn, fn in os.walk(root):
            if skip and os.path.basename(dp).lower() == key[1]:
                continue
            for f in fn:
                low = f.lower()
                stem, ext = os.path.splitext(low)
                if ext not in (".opd", ".csr", ".col"):
                    continue
                out.setdefault(stem, os.path.join(dp, f))
                if ext == ".opd":
                    try:
                        o = opdfile.read(open(os.path.join(dp, f), "rb").read())
                    except (OSError, opdfile.OpdError, IndexError, ValueError):
                        continue
                    for n in [o.col] + [p for p, _ in o.pages]:
                        s = os.path.splitext(n.lower())[0]
                        out.setdefault(s, os.path.join(dp, f) + " (names %s)" % n)
    _CACHE[key] = out
    return out


def check(stems, roots=None, skip=None):
    """Raise ValueError when a stem has the wrong shape or the game already has it; stems: ["p_x", "f_x", "c_x"]."""
    have = taken(roots, skip)
    for s in stems:
        if not STEM_RE.match(s):
            raise ValueError("sprite stem %r: p_, f_ or c_ and 1-12 lower-case letters, digits or _" % s)
        if s.lower() in have:
            raise ValueError("sprite stem %s is already used by %s" % (s, have[s.lower()]))
    if len({s.lower() for s in stems}) != len(stems):
        raise ValueError("two sprite files share a stem")
    return True
