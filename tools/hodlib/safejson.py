"""JSON from files the tools did not write themselves (packs, enemy files, other installs' package folders): parsed,
then checked for nesting deeper than any real file has. Python's encoders and str() give up long before its parser
(the file writer at about 1000 levels), so a deep value that loads fine would fail later, when it is saved or shown.
Too deep, or too deep even to parse, is a ValueError like any other damaged JSON."""
import json

MAX_DEPTH = 64   # (the deepest real file, a level with its custom enemies' AI forms, stays well under 20)


def check_depth(value, limit=MAX_DEPTH):
    """ValueError when lists/objects nest deeper than `limit` (no recursion: any depth is safe to check)."""
    stack = [(value, 1)]
    while stack:
        v, d = stack.pop()
        if isinstance(v, (dict, list)):
            if d > limit:
                raise ValueError("nested too deep (more than %d levels)" % limit)
            stack.extend((x, d + 1) for x in (v.values() if isinstance(v, dict) else v))
    return value


def loads(text, limit=MAX_DEPTH):
    try:
        v = json.loads(text)
    except RecursionError:
        raise ValueError("nested too deep to read")
    return check_depth(v, limit)


def load(f, limit=MAX_DEPTH):
    return loads(f.read(), limit)
