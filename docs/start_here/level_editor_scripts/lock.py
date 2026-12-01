"""lock.py take|release TEXT : edit the shared Desktop test lock."""
import io
import sys
import time

p = r"C:\Users\<you>\Desktop\COMPUTER_TEST_LOCK.md"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
lines = s.split(nl)
i = lines.index("## Current holder") + 1
t = time.strftime("%Y-%m-%d %H:%M")
me = '"HoD map & enemy editor (continue)"'
if sys.argv[1] == "take":
    lines[i] = '%s since %s (%s)' % (me, t, sys.argv[2])
    log = '- %s taken by %s (%s)' % (t, me, sys.argv[2])
else:
    lines[i] = sys.argv[3] if len(sys.argv) > 3 else "none"
    log = '- %s released by %s (%s)' % (t, me, sys.argv[2])
while lines and lines[-1] == "":
    lines.pop()
lines += [log, ""]
io.open(p, "w", encoding="utf-8", newline="").write(nl.join(lines))
print(lines[i]); print(log)
