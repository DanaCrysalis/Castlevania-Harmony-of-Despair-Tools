"""Write tools/hodlib/known_outputs.py: every game file version a game mod that came with the tools ever made, from every
version of tools/modloader/mods/*.hodmod in this repository's history (every branch and tag, so every release) plus
the files there now.

The Mod Loader (0.4.1 up to 0.5.5) wrote plain mods' files into the game. From the release after 0.5.5 it never
writes a game file: the HoD proxy hands the game the mods' versions. A game file that is one of these versions, with no
record of it in loader_data (the tools' folder was replaced), is a mod's version left behind, and the loader asks for
the game's own back (hodmods.Mods.restore_files). Run it again when a built-in mod changes:

    python -I tools/make_known_outputs.py
"""
import glob
import io
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = "tools/modloader/mods"
OUT = os.path.join(ROOT, "tools", "hodlib", "known_outputs.py")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
DLC_RE = re.compile(r"^dlc(:|mod:)", re.I)   # (official DLC files and modules: never written on disk)


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), check=True, capture_output=True).stdout


def blobs():
    """{blob sha: path} of every version of a built-in .hodmod in any branch or tag."""
    out = {}
    for line in git("rev-list", "--all", "--objects", "--", MODS + "/*.hodmod").decode().splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1].endswith(".hodmod"):
            out[parts[0]] = parts[1]
    return out


def outputs(data, into):
    """Add a .hodmod's game file versions to into ({target: {sha256}}). -> False when it can't be read."""
    try:
        m = json.loads(zipfile.ZipFile(io.BytesIO(data)).read("hodmod.json").decode("utf-8"))
    except (zipfile.BadZipFile, KeyError, ValueError, UnicodeDecodeError):
        return False
    for o in m.get("overlays") or []:
        if not isinstance(o, dict) or o.get("new"):
            continue
        t = str(o.get("target") or "").replace("\\", "/").lower()
        es, ns = str(o.get("expect_sha256") or "").lower(), str(o.get("sha256") or "").lower()
        if t and not DLC_RE.match(t) and SHA_RE.match(ns) and ns != es:
            into.setdefault(t, set()).add(ns)
    return True


def main():
    known, read, bad = {}, 0, []
    for sha, path in sorted(blobs().items()):
        if outputs(git("cat-file", "blob", sha), known):
            read += 1
        else:
            bad.append("%s (%s)" % (path, sha[:10]))
    for path in sorted(glob.glob(os.path.join(ROOT, *MODS.split("/"), "*.hodmod"))):   # (the files there now)
        with open(path, "rb") as f:
            if outputs(f.read(), known):
                read += 1
            else:
                bad.append(path)
    lines = ['"""Every game file version a game mod that came with the tools ever made: {target (lower case): {sha256}}.',
             'Made by tools/make_known_outputs.py (do not edit). Read by modloader/hodmods.py: a game file that is one of',
             'these with no record is a mod\'s version an older Mod Loader left in the game."""', "", "KNOWN = {"]
    for t in sorted(known):
        lines.append("    %r: frozenset({%s})," % (t, ", ".join("%r" % s for s in sorted(known[t]))))
    lines.append("}")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("%d mod file versions read, %d game files, %d versions -> %s" % (
        read, len(known), sum(len(v) for v in known.values()), os.path.relpath(OUT, ROOT)))
    for b in bad:
        print("could not read: %s" % b, file=sys.stderr)


if __name__ == "__main__":
    main()
