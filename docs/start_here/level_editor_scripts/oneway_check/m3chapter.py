"""Release review 2026-12-04, MAJOR 3 check: an opted-in stairs level installed as a chapter next to Play's level.
  m3chapter.py install <port>   install %TEMP%\\oneway_check\\m3_optin.json (mktop.py's level, Stairs on) through the
                                editor server's Install, as its own level (id zztestonewaym3); the answer goes to
                                m3_install.json
  m3chapter.py uninstall        take that install out again (the Mod Loader's uninstall_editor_level; game closed)
Make the two levels first: mktop.py -> copy ow_level.json to m3_optin.json; OW_PLAIN=1 mktop.py -> m3_plain.json."""
import json
import os
import sys
import urllib.request

WORK = os.path.join(os.environ.get("TEMP", "."), "oneway_check")
OUT = os.path.join(WORK, "m3_install.json")
if sys.argv[1] == "install":
    p = json.load(open(os.path.join(WORK, "m3_optin.json"), encoding="utf-8"))
    p.update(id="zztestonewaym3", name="zz_test_oneway_m3", title="One-way stairs (installed)")
    save = urllib.request.Request("http://127.0.0.1:%s/api/project?name=%s" % (sys.argv[2], p["name"]),
                                  json.dumps(p).encode("utf-8"), {"Content-Type": "application/json"})
    print("saved:", urllib.request.urlopen(save, timeout=60).read()[:200])   # (Install packs the saved level)
    req = urllib.request.Request("http://127.0.0.1:%s/api/install" % sys.argv[2], json.dumps(p).encode("utf-8"),
                                 {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    json.dump(r, open(OUT, "w"), indent=1)
    print(json.dumps(r)[:1200])
else:
    sys.path.insert(0, r"C:\Users\<you>\Desktop\HoD Map Editor\tools")
    from modloader import modloader as ml
    r = json.load(open(OUT))["result"]
    # (Install puts it in through the Mod Loader's list: a "mod" package with a list entry and a .hodchapter in
    #  work\chapters; forget takes all three out)
    for m in ml.state()["mods"]:
        if (m.get("installed") or {}).get("package") == r.get("package") and m.get("title") == "One-way stairs (installed)":
            ml.forget(m["id"], True)
            print("forgot and uninstalled", m["id"], "package", r.get("package"))
    proj = os.path.join(r"C:\Users\<you>\Desktop\HoD Map Editor", "projects", "zz_test_oneway_m3.json")
    if os.path.isfile(proj):   # (the copy Install saved: not kept in the repo)
        os.remove(proj)
        print("removed", proj)
