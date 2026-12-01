"""Copy the repository's files into dist/github-upload, ready to drag into GitHub's "Add file → Upload files" page.

  python tools/make_repo_upload.py

Only files git knows about (tracked, or new and not ignored) are copied, so the game archives, the extracted game,
the library and everything else in .gitignore never get in. EXCLUDE drops a few tracked files that should not be
public. GitHub's upload page takes at most 100 files and 25 MB per file at a time: the script says if that is exceeded.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist", "github-upload")
EXCLUDE = ("tilesets/photo_test/",   # a photo used to test picture import: personal, not for a public repository
           "docs/research/charlotte_kick_costumes.png",   # sprite sheets cut from the game's own sprites (not screenshots)
           "docs/research/charlotte_dive_kick_frames.png",
           "docs/research/chapter3_layers.jpg",   # (a stage's layers as the game stores them)
           "projects/ch1_remake.json",            # the Chapter 1 remake and its pictures stay local (user, 2026-11-13)
           "docs/research/CH1_FIXED_", "docs/research/CH1_RECREATION", "docs/research/ch1_remake_measured.json")
MAX_FILES, MAX_BYTES = 100, 25 << 20


def main():
    names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT,
                           capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    names = sorted(n for n in names if n and not n.startswith(EXCLUDE) and os.path.isfile(os.path.join(ROOT, n)))
    # Nothing that names this PC's user folder goes public (scratch paths in notes, logs, debug paths built into a
    # DLL or exe; text and binary files alike): stop before copying.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import leakcheck
    home = os.path.expanduser("~")
    found = set(leakcheck.scan([os.path.join(ROOT, n) for n in names]))   # (one pass: the marks are worked out once)
    leaks = [n for n in names if os.path.join(ROOT, n) in found]
    if leaks:
        raise SystemExit("these files name your user folder (%s); fix them before uploading:\n  %s" % (home, "\n  ".join(leaks)))
    os.makedirs(OUT, exist_ok=True)
    for entry in os.listdir(OUT):   # empty it (the folder itself may be open in Explorer)
        p = os.path.join(OUT, entry)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    total, big = 0, []
    for n in names:
        src, dst = os.path.join(ROOT, n), os.path.join(OUT, *n.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        size = os.path.getsize(src)
        total += size
        if size > MAX_BYTES:
            big.append(n)
    print("%d files, %.1f MB -> %s" % (len(names), total / 1e6, OUT))
    if len(names) > MAX_FILES:
        print("note: more than %d files: upload them in several batches (folder by folder)" % MAX_FILES)
    for n in big:
        print("note: %s is over 25 MB: GitHub's upload page refuses it" % n)
    print("Open the folder, select everything in it (Ctrl+A) and drag it onto the upload page.")


if __name__ == "__main__":
    main()
