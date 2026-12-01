"""Slot 1 (2026-11-23 00:00): baseline boot on Wrexxial v0.6.0, all new mods off, HOD_COLLSHAPES unset.
  python slot1.py check            # offline: what is there now (no launch)
  python slot1.py backup
  python slot1.py play|loader|plain   # one run each (the checkout tools must point at recomps\\wrexxial\\game)
  python slot1.py restore
Run from the PowerShell tool. Every run kills only the game PID it saw start."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import gt

W = os.path.join(gt.REPO, "recomps", "wrexxial", "game")
USER = os.path.join(W, "user", "0000000000000000", "58410A7A")
BK = os.path.join(gt.HERE, "backup", "slot1_wrex")
OUT = os.path.join(gt.HERE, "slot1")
os.makedirs(OUT, exist_ok=True)
WANT_MD5 = "39234e4373851ac01d1fc6450b9f6b9e"
LOADER_PORT = 8821


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def editor_pkgs():
    a = sorted(os.listdir(os.path.join(USER, "00000002"))) if os.path.isdir(os.path.join(USER, "00000002")) else []
    return [x for x in a if x.lower().startswith(("hodeditor_", "hodmod_"))]


def say(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8").write(s + "\n")


def check():
    say("exe in use by the tools:", gt.EXE)
    say("dxgi.dll md5", md5(os.path.join(W, "dxgi.dll")), "(want 39234e43)", "OK" if md5(os.path.join(W, "dxgi.dll")) == WANT_MD5 else "DIFFERENT")
    say("HOD_COLLSHAPES in env:", os.environ.get("HOD_COLLSHAPES"))
    say("installed editor/mod packages:", editor_pkgs())
    say("hodmods:", sorted(os.listdir(os.path.join(W, "hodmods"))) if os.path.isdir(os.path.join(W, "hodmods")) else None)
    say("dlc_packages.txt lines:", open(os.path.join(W, "dlc_packages.txt"), "rb").read().count(b"\r\n"))
    say("games running:", gt.game_pids())


def backup():
    if os.path.exists(BK):
        shutil.rmtree(BK)
    os.makedirs(BK)
    for n in editor_pkgs():
        shutil.copytree(os.path.join(USER, "00000002", n), os.path.join(BK, "pkg", n))
        h = os.path.join(USER, "Headers", "00000002", n + ".header")
        if os.path.exists(h):
            os.makedirs(os.path.join(BK, "hdr"), exist_ok=True)
            shutil.copy2(h, os.path.join(BK, "hdr", n + ".header"))
    shutil.copytree(os.path.join(W, "hodmods"), os.path.join(BK, "hodmods"))
    shutil.copy2(os.path.join(W, "dlc_packages.txt"), os.path.join(BK, "dlc_packages.txt"))
    shutil.copy2(os.path.join(W, "dxgi.dll"), os.path.join(BK, "dxgi.dll"))
    json.dump({"pkgs": editor_pkgs()}, open(os.path.join(BK, "list.json"), "w"))
    say("backed up", editor_pkgs(), "hodmods, dlc_packages.txt, dxgi.dll ->", BK)


def restore():
    keep = json.load(open(os.path.join(BK, "list.json")))["pkgs"]
    for n in editor_pkgs():
        if n not in keep:
            shutil.rmtree(os.path.join(USER, "00000002", n))
            h = os.path.join(USER, "Headers", "00000002", n + ".header")
            if os.path.exists(h):
                os.remove(h)
            say("removed", n)
    for n in keep:
        d = os.path.join(USER, "00000002", n)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(os.path.join(BK, "pkg", n), d)
        h = os.path.join(BK, "hdr", n + ".header")
        if os.path.exists(h):
            shutil.copy2(h, os.path.join(USER, "Headers", "00000002", n + ".header"))
    shutil.rmtree(os.path.join(W, "hodmods"))
    shutil.copytree(os.path.join(BK, "hodmods"), os.path.join(W, "hodmods"))
    shutil.copy2(os.path.join(BK, "dlc_packages.txt"), os.path.join(W, "dlc_packages.txt"))
    if md5(os.path.join(W, "dxgi.dll")) != md5(os.path.join(BK, "dxgi.dll")):
        shutil.copy2(os.path.join(BK, "dxgi.dll"), os.path.join(W, "dxgi.dll"))
        say("dxgi.dll put back")
    say("restored; packages now", editor_pkgs(), "dxgi", md5(os.path.join(W, "dxgi.dll")))


def proxy_report(tag):
    log = gt.proxylog()
    open(os.path.join(OUT, tag + "_hodproxy.log"), "w", encoding="utf-8").write(log)
    lines = log.splitlines()
    say(tag, "proxy log", len(lines), "lines; collshapes lines:", [l for l in lines if "collshape" in l.lower()][:3])
    for l in lines[:8]:
        say("   ", l)
    stage = [l for l in lines if "stage hook in place" in l]
    say(tag, "stage hook line:", bool(stage))


def copy_runtime_log(tag):
    logs = os.path.join(W, "logs")
    if os.path.isdir(logs):
        last = sorted(os.listdir(logs), key=lambda f: os.path.getmtime(os.path.join(logs, f)))[-1]
        shutil.copy(os.path.join(logs, last), os.path.join(OUT, tag + "_runtime.log"))


def wait_game(secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        p = gt.game_pids()
        if p:
            return p[0]
        time.sleep(0.5)
    return None


def hold_and_close(pid, tag, secs=25):
    t0 = time.time()
    alive = True
    while time.time() - t0 < secs:
        if pid not in gt.game_pids():
            alive = False
            break
        time.sleep(0.5)
    say(tag, "alive after %.0f s:" % (time.time() - t0), alive)
    try:
        g = gt.Grabber(gt.pc.find_window())
        from PIL import Image
        Image.fromarray(g.grab()[::2, ::2]).save(os.path.join(OUT, tag + "_screen.png"))
        g.close()
    except Exception as e:
        say(tag, "no screen grab:", e)
    if alive:
        gt.kill_pid(pid)
    return alive


def api(port, path, body=None, get=False):
    url = "http://127.0.0.1:%d%s" % (port, path)
    req = urllib.request.Request(url, data=None if get else json.dumps(body or {}).encode(),
                                 headers={"Content-Type": "application/json", "X-HoD-Loader": "1"}, method="GET" if get else "POST")
    try:
        return json.loads(urllib.request.urlopen(req, timeout=600).read())
    except urllib.error.HTTPError as e:
        return {"http": e.code, "body": e.read()[:1500].decode("utf-8", "replace")}


def run_play():
    """The editor's Play: export a plain level as Play's copy, then /api/play (editor server on 8811)."""
    L = gt.Level("zz_test_slot1_plain")
    p = L.build(players_x=58 * 16)
    r = gt.export(p)
    stage = r["result"]["stage"]
    say("play: exported", r["result"].get("content_id"), stage, "warnings", r["result"].get("warnings"))
    r2 = api(8811, "/api/play?stage=%s&difficulty=normal" % stage, {})
    say("play: /api/play ->", json.dumps(r2)[:300])
    pid = wait_game(60)
    say("play: game pid", pid)
    t0 = time.time()
    st = {}
    while time.time() - t0 < 120:
        st = api(8811, "/api/play/status", {})
        if not st.get("running"):
            break
        time.sleep(1)
    say("play: status", json.dumps(st)[:500])
    if pid:
        hold_and_close(pid, "play", 15)
    proxy_report("play")
    copy_runtime_log("play")
    os.remove(os.path.join(gt.REPO, "projects", "zz_test_slot1_plain.json"))


def run_loader():
    S = os.path.join(gt.HERE, "loader_slot1")
    pr = subprocess.Popen([gt.PY, os.path.join(gt.TOOLS, "modloader", "modloader.py"), "--port", str(LOADER_PORT), "--no-browser"],
                          cwd=gt.TOOLS, stdout=open(S + ".out", "w"), stderr=open(S + ".err", "w"))
    say("loader: server PID", pr.pid)
    try:
        for _ in range(40):
            try:
                st = api(LOADER_PORT, "/api/state", get=True)
                break
            except Exception:
                time.sleep(0.5)
        else:
            st = {}
        js = json.dumps(st)
        say("loader: state keys", list(st.keys())[:20])
        open(os.path.join(OUT, "loader_state.json"), "w").write(js)
        mods = st.get("hodmods") or st.get("game_mods") or []
        say("loader: game mods", [(m.get("id"), m.get("on")) for m in mods] if isinstance(mods, list) else mods)
        r = api(LOADER_PORT, "/api/launch", {})
        say("loader: /api/launch ->", json.dumps(r)[:500])
        pid = wait_game(90)
        for _ in range(60):
            st2 = api(LOADER_PORT, "/api/state", get=True)
            ln = st2.get("launch") or {}
            if ln.get("state") not in ("starting", "checking", "waiting"):
                break
            time.sleep(1)
        say("loader: launch state", json.dumps(st2.get("launch"))[:400])
        say("loader: game pid", pid)
        if pid:
            hold_and_close(pid, "loader", 30)
        proxy_report("loader")
        copy_runtime_log("loader")
    finally:
        pr.terminate()
        try:
            pr.wait(10)
        except Exception:
            pr.kill()
        say("loader: server stopped")


def run_plain():
    if gt.game_pids():
        raise SystemExit("a game is running: not mine")
    cmd = gt.gamepaths.launch_command(gt.library.PATHS)
    env = {k: v for k, v in os.environ.items() if k != "HOD_COLLSHAPES"}
    say("plain:", cmd)
    p = subprocess.Popen(cmd, cwd=os.path.dirname(cmd[0]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    hold_and_close(p.pid, "plain", 30)
    proxy_report("plain")
    copy_runtime_log("plain")


if __name__ == "__main__":
    {"check": check, "backup": backup, "restore": restore, "play": run_play, "loader": run_loader, "plain": run_plain}[sys.argv[1]]()
