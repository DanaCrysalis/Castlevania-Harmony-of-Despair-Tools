"""Object memory: the game's 24 MiB object heap and the sizes the Bigger sound and object memory game mod (sound-heap,
its "objects" option) gives it (docs/research/OBJECT_HEAP.md).

A level's need is worked out by the level editor (stageLimits in editor.js, from static/enemy_costs.json) and saved in
the level as "object_memory_mib": the smallest size that holds its objects with room for shots and drops, or nothing
when the game's own 24 MiB does. Its chapter then needs the game mod (needs_hodmods) and carries the size
("needs_object_heap_mib"), and the Mod Loader's Start and the editor's Play refuse while Object memory is set lower.
"""
import json
import os
import zipfile

from . import library

MOD_ID = "sound-heap"
OPTION = "objects"
STOCK_MIB = 24
MOD_FILE = os.path.join(library.ROOT, "tools", "modloader", "mods", MOD_ID + ".hodmod")
_FALLBACK = (32, 48, 64)   # (make_hodmods.py OBJECT_HEAP_MIB, when the mod can't be read)
_TITLE = "Bigger sound and object memory"
_CACHE = {}


def sizes():
    """The sizes (MiB, above the game's own 24) the game mod's Object memory option offers."""
    return _read()[0]


def title():
    """The game mod's title, as the Mod Loader shows it."""
    return _read()[1]


def _read():
    try:
        st = os.stat(MOD_FILE)
        key = (st.st_mtime, st.st_size)
    except OSError:
        return _FALLBACK, _TITLE
    if key not in _CACHE:
        try:
            with zipfile.ZipFile(MOD_FILE) as z:
                m = json.loads(z.read("hodmod.json").decode("utf-8"))
            opt = next(o for o in m.get("options") or [] if o.get("id") == OPTION)
            got = tuple(sorted(int(c["value"]) for c in opt["choices"]
                               if str(c.get("value", "")).isdigit() and int(c["value"]) > STOCK_MIB))
            _CACHE.clear()
            _CACHE[key] = (got or _FALLBACK, str(m.get("title") or _TITLE)[:80])
        except (OSError, ValueError, KeyError, StopIteration, TypeError, AttributeError, zipfile.BadZipFile):
            return _FALLBACK, _TITLE
    return _CACHE[key]


def need_of(value):
    """A level's or chapter's object memory need from its saved value: one of the mod's sizes, else 0 (the game's own
    24 MiB is enough, or a value this tool can't give, which the level check reports)."""
    try:
        v = int(value)
    except (TypeError, ValueError):
        return 0
    return v if v in sizes() else 0


def chosen(mod):
    """The Object memory size (MiB) a Mod Loader list entry of the game mod is set to (the game's own 24 when unset)."""
    try:
        return int(((mod or {}).get("chosen") or {}).get(OPTION) or STOCK_MIB)
    except (TypeError, ValueError):
        return STOCK_MIB


def shortfall(needs, active):
    """Why a start can't go ahead for object memory ('' when it can). needs: [(title, MiB)] of what is started; active:
    the Mod Loader's active game mods (entries with "id" and "chosen"). The mod being off at all is chapter_needs'
    message (needs_hodmods): here only a size set too low."""
    needs = [(t, n) for t, n in needs if n > STOCK_MIB]
    mod = next((m for m in active or [] if m.get("id") == MOD_ID), None)
    if not needs or mod is None:
        return ""
    have = chosen(mod)
    short = [(t, n) for t, n in needs if n > have]
    if not short:
        return ""
    want = max(n for _t, n in short)
    titles = ", ".join(t for t, _n in short)
    return ("%s need%s %d MiB of object memory, and the game mod %s is set to %d MiB: set its Object memory to %d MiB "
            "or more (its gear in Game mods)" % (titles, "" if len(short) > 1 else "s", want,
                                                 mod.get("title") or MOD_ID, have, want))
