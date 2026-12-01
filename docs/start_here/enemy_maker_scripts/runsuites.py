"""Run editor browser suites in headless Edge against an editor server started here on a spare port (own PIDs only)."""
import json, os, subprocess, sys, tempfile, time, urllib.request, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdpshot import WS, EDGE
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
PORT, DBG = 8841, 9401
suites = sys.argv[1:]
srv = subprocess.Popen([os.path.join(ROOT, ".venv", "Scripts", "python.exe"), os.path.join(ROOT, "tools", "editor", "server.py"), "--port", str(PORT)],
                       cwd=ROOT, stdout=open(os.path.join(os.path.dirname(__file__), "suites", "server8841.log"), "w"), stderr=subprocess.STDOUT)
browser = next(b for b in EDGE if os.path.isfile(b))
profile = tempfile.mkdtemp(prefix="hod-suite-")
edge = None
try:
    for _ in range(300):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/api/index" % PORT, timeout=5); break
        except Exception:
            time.sleep(0.5)
    edge = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--remote-debugging-port=%d" % DBG, "--user-data-dir=" + profile,
                             "--window-size=1600,1000", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % DBG, timeout=2))
            page = next(t for t in targets if t.get("type") == "page"); break
        except Exception:
            time.sleep(0.2)
    ws = WS(page["webSocketDebuggerUrl"])
    ws.call("Emulation.setDeviceMetricsOverride", width=1600, height=1000, deviceScaleFactor=1, mobile=False)
    ws.call("Page.enable")
    for s in suites:
        ws.call("Page.navigate", url="http://127.0.0.1:%d/" % PORT)
        time.sleep(1.0)
        for _ in range(600):
            r = ws.call("Runtime.evaluate", expression="typeof S !== 'undefined' && !!S.ready", returnByValue=True)
            if r.get("result", {}).get("value"): break
            time.sleep(0.2)
        t = time.time()
        expr = "(async () => await (await fetch('/static/tests/%s', { cache: 'no-store' })).text().then((t) => (0, eval)(t)))()" % s
        r = ws.call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True, timeout=900000)
        val = r.get("result", {}).get("value")
        if not isinstance(val, list):
            print(s, "-> no result", r.get("exceptionDetails", {}).get("exception", {}).get("description", "")[:500], flush=True); continue
        bad = [v for v in val if not v[1]]
        print("%s: %d/%d passed (%.0f s)" % (s, len(val) - len(bad), len(val), time.time() - t), flush=True)
        for b in bad: print("   FAIL", b[0], str(b[2])[:300], flush=True)
finally:
    if edge:
        edge.terminate()
        try: edge.wait(10)
        except Exception: edge.kill()
    srv.terminate()
    try: srv.wait(10)
    except Exception: srv.kill()
    shutil.rmtree(profile, ignore_errors=True)
