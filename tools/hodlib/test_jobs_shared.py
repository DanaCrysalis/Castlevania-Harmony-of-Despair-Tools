"""Resource jobs shared between the editor server's process and the Mod Loader's: the registry under
loader_data/work/jobs (resources.Jobs), what view()/live() see of the other process, and the sweep leaving its
.partial folder alone. Offline."""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")
from hodlib import resources  # noqa: E402

FAILS = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        reg = os.path.join(tmp, "work", "jobs")
        root = os.path.join(tmp, "hodmods")
        a, b = resources.Jobs(reg), resources.Jobs(reg)   # (two Jobs in one process: same pid, so write the entry by hand)
        entry = {"pid": os.getpid() + 1, "source": "sotn", "done": 3, "total": 9, "what": "Extracting",
                 "started": time.time(), "beat": time.time()}
        os.makedirs(reg)
        path = os.path.join(reg, "mod-x.json")
        json.dump(entry, open(path, "w"))
        v = a.view("mod-x")
        check(v and v["state"] == "running" and v["done"] == 3 and v["other_process"], "view sees the other process's job")
        check(a.live() == {"mod-x"}, "live lists it")
        check(a.view("mod-y") is None, "no job: None")
        entry["beat"] = time.time() - 600
        json.dump(entry, open(path, "w"))
        check(a.view("mod-x") is None and a.live() == set(), "a stale heartbeat (stopped process) is no job")
        entry.update(pid=os.getpid(), beat=time.time())
        json.dump(entry, open(path, "w"))
        check(b.view("mod-x") is None, "an entry of this very process is not 'foreign'")
        open(path, "w").write("{bad")
        check(a.view("mod-x") is None, "a damaged entry is ignored")
        check(resources.Jobs().view("mod-x") is None, "no registry: as before")
        # sweep
        part = "mod-x-RESOURCES-0123456789ab.partial-sotn"
        os.makedirs(os.path.join(root, part))
        os.makedirs(os.path.join(root, "gone-RESOURCES-0123456789ab"))
        gone = resources.sweep(root, {"mod-x"}, {"mod-x"})
        check(gone == ["gone-RESOURCES-0123456789ab"] and os.path.isdir(os.path.join(root, part)),
              "sweep leaves a partial extraction another process is writing")
        gone = resources.sweep(root, {"mod-x"})
        check(gone == [part], "without that job, the leftover partial goes")
    print("%d failed" % len(FAILS) if FAILS else "all ok")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
