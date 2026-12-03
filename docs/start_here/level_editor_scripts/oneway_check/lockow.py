"""lockow.py take|release : the shared Desktop test lock for this run (endings kept, text in this file)."""
import io
import sys
import time

p = r"C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
lines = s.split(nl)
i = lines.index("## Current holder") + 1
t = time.strftime("%Y-%m-%d %H:%M")
import os  # noqa: E402
me = '"HoD one-way collision master check (%s, copy recomps\\wrexxial\\game)"' % os.environ.get("OW_SESSION", "local_70eb5285")
if sys.argv[1] == "take":
    if lines[i].strip() != "none":
        raise SystemExit("lock held: " + lines[i])
    what = "one launch, one level: one-way stairs (both kinds, all angles), one-way walls, ceiling and floor, proxy hodkinds 4 boot; ~30 min"
    lines[i] = "%s since %s (%s)" % (me, t, what)
    log = "- %s taken by %s (%s)" % (t, me, what)
else:
    if me not in lines[i]:
        raise SystemExit("not my lock: " + lines[i])
    lines[i] = "none"
    log = "- %s released by %s (%s)" % (t, me, sys.argv[2] if len(sys.argv) > 2 else "done; game, server and pad closed by PID")
while lines and lines[-1] == "":
    lines.pop()
lines += [log, ""]
io.open(p, "w", encoding="utf-8", newline="").write(nl.join(lines))
s2 = io.open(p, encoding="utf-8", newline="").read().split(nl)
print("holder now:", s2[s2.index("## Current holder") + 1])
print(log)
