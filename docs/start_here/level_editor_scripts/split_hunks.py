"""Split `git diff -U0 HEAD -- FILE` into hunks; keep the Extended collision ones (by content), print the choice, and
write the kept hunks as a patch for `git apply --cached --unidiff-zero`.  split_hunks.py OUT.patch FILE..."""
import re
import subprocess
import sys

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
MINE = re.compile(r"collision|collext|EXT_|isExt|extCells|needs_hodmods|NEEDABLE|FEATURE|feats|features|HOD_COLLSHAPES|"
                  r"FORMAT_COLLISION|_ext_collision|LEVEL_FORMAT|SHARE_PACK_VERSION|half and quarter|HODMOD_ID_RE|"
                  r"self\.CODE|collExtFollow|l-collext|collision_build|play_copy_needs|0x11-0x16|x0: 0, x1: CELL|"
                  r"k\.x0|x1 - k\.x0|fillCollCell|0x11, 0x12|levelFormat\(\) \{ return|Install, Play and Export", re.I)
out_path, files = sys.argv[1], sys.argv[2:]
patch = []
for f in files:
    d = subprocess.run(["git", "-C", REPO, "diff", "-U0", "HEAD", "--", f], capture_output=True).stdout.decode("utf-8")
    if not d:
        continue
    head, *rest = re.split(r"(?m)^(?=@@ )", d)
    kept = []
    for h in rest:
        body = "".join(l for l in h.splitlines(True)[1:])
        mine = bool(MINE.search(body))
        first = next((l for l in h.splitlines()[1:] if l.startswith(("+", "-"))), "")[:110]
        print("%s %-34s %s" % ("KEEP" if mine else "skip", f.split("/")[-1] + " " + h.split("@@")[1].strip(), first))
        if mine:
            kept.append(h)
    if kept:
        patch.append(head + "".join(kept))
open(out_path, "w", encoding="utf-8", newline="").write("".join(patch))
