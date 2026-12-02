"""The .hodmod size caps (hodmod.MAX_ENTRIES, MAX_UNPACKED): a zip at the entry cap gets past the count check, one entry
more is refused with the caps in the message, and too many unpacked bytes are refused the same way.

  .venv/Scripts/python.exe -I tools/hodlib/test_hodmod_limits.py
"""
import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import hodmod  # noqa: E402

FAILS = []


def check(ok, what):
    print("%s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def zip_of(n, size=1):
    """A zip of hodmod.json (a minimal manifest) and n - 1 files under files/ of `size` bytes each."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", json.dumps({"format": "hodmod", "format_version": 1, "id": "caps", "version": 1,
                                              "title": "t", "needs": []}))
        for k in range(n - 1):
            z.writestr("files/x/f%03d.bin" % k, b"\0" * size)
    return buf.getvalue()


def error(data):
    try:
        hodmod.Patch(data)
    except hodmod.PatchError as e:
        return str(e)
    return None


if __name__ == "__main__":
    cap = hodmod.MAX_ENTRIES
    check(cap == 256, "MAX_ENTRIES is 256 (a character's full body: 60+ pages)")
    at = error(zip_of(cap))
    check(at is None or "holds too much" not in at, "%d entries pass the entry count (%s)" % (cap, at or "loads"))
    over = error(zip_of(cap + 1))
    check(over is not None and over.startswith("patch holds too much") and "%d entries" % cap in over and
          "%d MB unpacked" % (hodmod.MAX_UNPACKED >> 20) in over, "%d entries are refused, naming the caps (%s)" % (
              cap + 1, over))
    big = error(zip_of(3, (hodmod.MAX_UNPACKED >> 1) + 1))
    check(big is not None and big.startswith("patch holds too much"), "more than %d MB unpacked is refused (%s)" % (
        hodmod.MAX_UNPACKED >> 20, big))
    print("\n%s" % ("all passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
