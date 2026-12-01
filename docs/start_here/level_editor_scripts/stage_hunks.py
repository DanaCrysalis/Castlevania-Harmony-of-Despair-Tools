"""Stage a -U0 patch's hunks into the index by HEAD line numbers (no fuzz): for each file, HEAD's content with the
patch's hunks applied bottom-up, written with hash-object + update-index. The working tree is not touched.
  stage_hunks.py PATCH"""
import re
import subprocess
import sys

REPO = r"C:\Users\<you>\Desktop\HoD Map Editor"
BASE = sys.argv[2] if len(sys.argv) > 2 else "HEAD"


def git(*a, inp=None):
    r = subprocess.run(["git", "-C", REPO, *a], input=inp, capture_output=True)
    if r.returncode:
        raise SystemExit("git %s: %s" % (" ".join(a), r.stderr.decode()))
    return r.stdout


text = open(sys.argv[1], encoding="utf-8", newline="").read()
for part in re.split(r"(?m)^(?=diff --git )", text):
    if not part.strip():
        continue
    path = re.search(r"(?m)^\+\+\+ b/(.+)$", part).group(1).strip()
    head = git("show", BASE + ":" + path).decode("utf-8")
    nl = "\r\n" if "\r\n" in head else "\n"
    lines = head.split(nl)
    hunks = []
    for m in re.finditer(r"(?ms)^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@[^\n]*\n(.*?)(?=^@@ |\Z)", part):
        start, count = int(m.group(1)), int(m.group(2)) if m.group(2) is not None else 1
        body = [l for l in m.group(3).split("\n") if l != ""]
        old = [l[1:].rstrip("\r") for l in body if l.startswith("-")]
        new = [l[1:].rstrip("\r") for l in body if l.startswith("+")]
        assert len(old) == count, (path, start, count, len(old))
        hunks.append((start, count, old, new))
    for start, count, old, new in sorted(hunks, reverse=True):
        i = start - 1 if count else start   # (count 0: insert after line `start`)
        assert lines[i:i + count] == old, (path, start, lines[i:i + count], old)
        lines[i:i + count] = new
    blob = nl.join(lines).encode("utf-8")
    mode = git("ls-files", "-s", "--", path).split()[0].decode()
    sha = git("hash-object", "-w", "--stdin", inp=blob).decode().strip()
    git("update-index", "--cacheinfo", "%s,%s,%s" % (mode, sha, path))
    print("staged", path, len(hunks), "hunks")
