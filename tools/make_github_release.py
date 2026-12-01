"""Make the GitHub release folder from the finished package (run tools/make_package.py first).

  python tools/make_github_release.py   -> dist/github-release-<version>/

The folder holds what gets dragged onto GitHub's "Draft a new release" page:
  HoD-Editor-<version>.zip         the package, without the game mods ported from Dana's CVHDmods (Dana's work, under
                                   Dana's MIT License, not this project's GPLv3: NOTICE.md); its LICENSE.txt and
                                   NOTICE.txt are this checkout's
  HODMOD_REFERENCE_FOR_AI.md       the .hodmod reference (every field, rule and error; for modders and their AIs)
  MARKUP_AND_BUILD.md              the longer .hodmod guide
The release description (RELEASE_DESCRIPTION.md) and the upload steps (HOW_TO_UPLOAD.md) are written next to them
by hand and are kept when this runs again."""
import os
import shutil
import sys
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from hodlib.version import VERSION   # noqa: E402

PACKAGE = os.path.join(ROOT, "dist", "HoD Editor")
OUT = os.path.join(ROOT, "dist", "github-release-" + VERSION)
STAGE = os.path.join(ROOT, "work", "github_release_stage")
# Dana's CVHDmods ports (the Charlotte triple jump is our own code from Dana's idea, so it stays)
LEFT_OUT = ("nathan.hodmod", "cotm-enemies.hodmod", "glyphs.hodmod", "shield-rod.hodmod", "familiars.hodmod")
# (the C++ of two of them, compiled on the player's PC: of no use without their .hodmod, and Dana's code; 0.5.1+)
LEFT_OUT_DIRS = (("tools", "nathanmodule", "src"), ("tools", "cotmmodule", "src"))
DOCS = ("HODMOD_REFERENCE_FOR_AI.md", "MARKUP_AND_BUILD.md")
NOTE = ("**Not in the GitHub download:** this download leaves out the five mods below (Shield Rod, Familiars, Glyphs,\r\n"
        "Nathan Graves, CotM enemies), which are Dana's work used with permission; the tools' support for them is\r\n"
        "included. The Charlotte triple jump (our own code, Dana's idea) is included.\r\n\r\n")


def main():
    if not os.path.isdir(PACKAGE):
        raise SystemExit("no package at %s: run python tools/make_package.py first" % PACKAGE)
    with open(os.path.join(PACKAGE, "CHANGELOG.txt"), encoding="utf-8") as f:
        top = next((ln for ln in f if ln.startswith("## ")), "")
    if not top.startswith("## " + VERSION):
        raise SystemExit("the package is not %s (its CHANGELOG starts %r): run make_package.py again" % (VERSION, top))
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    stage = os.path.join(STAGE, "HoD Editor")
    shutil.copytree(PACKAGE, stage)
    mods = os.path.join(stage, "HoD Editor Files", "tools", "modloader", "mods")
    for f in LEFT_OUT:
        p = os.path.join(mods, f)
        if not os.path.exists(p):
            raise SystemExit("expected %s in the package" % p)
        os.remove(p)
    for parts in LEFT_OUT_DIRS:
        d = os.path.join(stage, "HoD Editor Files", *parts)
        if os.path.isdir(d):   # (0.6.0+: make_package no longer ships them; older packages still did)
            shutil.rmtree(d)
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(stage, "LICENSE.txt"))
    shutil.copy2(os.path.join(ROOT, "LICENSE-docs"), os.path.join(stage, "LICENSE-docs.txt"))
    shutil.copy2(os.path.join(ROOT, "NOTICE.md"), os.path.join(stage, "NOTICE.txt"))
    cl = os.path.join(stage, "CHANGELOG.txt")
    raw = open(cl, "rb").read().decode("utf-8")
    head = "### Dana's CVHDmods in the Mod Loader\r\n"
    if raw.count(head) != 1:
        raise SystemExit("CHANGELOG.txt has no single %r heading" % head.strip())
    raw = raw.replace(head, head + NOTE, 1)
    open(cl, "wb").write(raw.encode("utf-8"))
    sys.path.insert(0, TOOLS)
    import leakcheck
    leaks = leakcheck.scan([stage])
    if leaks:
        raise SystemExit("these files name your user folder:\n  " + "\n  ".join(os.path.relpath(p, stage) for p in leaks))
    os.makedirs(OUT, exist_ok=True)
    z = os.path.join(OUT, "HoD-Editor-%s.zip" % VERSION)
    if os.path.exists(z):
        os.remove(z)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for root, _, files in os.walk(stage):
            for f in files:
                p = os.path.join(root, f)
                zf.write(p, os.path.relpath(p, STAGE))
    for f in DOCS:
        shutil.copy2(os.path.join(ROOT, "docs", f), os.path.join(OUT, f))
    shutil.rmtree(STAGE)
    print("GitHub release folder: %s (zip %d MB, left out: %s)" % (OUT, os.path.getsize(z) // 2 ** 20, ", ".join(LEFT_OUT)))


if __name__ == "__main__":
    main()
