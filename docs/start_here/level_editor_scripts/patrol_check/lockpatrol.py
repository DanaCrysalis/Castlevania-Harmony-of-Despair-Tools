"""lockpatrol.py check|take|release [summary] : the shared Desktop test lock for the enemy patrol paths check (endings kept;
refuses to take a held lock, releases only its own)."""
import io
import os
import sys
import time

p = r"C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
lines = s.split(nl)
i = lines.index("## Current holder") + 1
t = time.strftime("%Y-%m-%d %H:%M")
me = r'"HoD enemy patrol paths check (patrol paths session, copy recomps\wrexxial\game)"'
if sys.argv[1] == "check":
    print("holder:", lines[i])
    raise SystemExit(0)
if sys.argv[1] == "take":
    if lines[i].strip() != "none":
        raise SystemExit("lock held: " + lines[i])
    what = os.environ.get("LOCK_WHAT") or "up to two launches: a patrol-path level (Skeleton, Axe Knight, Eye) and a vanilla check; ~25 min"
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
