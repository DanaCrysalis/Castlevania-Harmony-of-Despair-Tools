"""One-off: screenshot the running editor with headless Edge over the DevTools protocol (stdlib only).

  python cdpshot.py SETUP.js OUT.jpg WIDTH HEIGHT [x y w h]

Opens http://127.0.0.1:8766/ at WIDTH x HEIGHT, waits for the editor (S.ready), runs SETUP.js (an async function body;
awaited), then captures the clip (default: the whole page) as JPEG."""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

EDGE = [os.path.join(os.environ.get(v, ""), "Microsoft", "Edge", "Application", "msedge.exe") for v in ("ProgramFiles(x86)", "ProgramFiles")]


class WS:
    def __init__(self, url):
        hostport, path = url[len("ws://"):].split("/", 1)
        host, port = hostport.split(":")
        self.s = socket.create_connection((host, int(port)))
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, hostport, key)).encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        self.rest = buf.split(b"\r\n\r\n", 1)[1]
        self.n = 0

    def _read(self, n):
        while len(self.rest) < n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise EOFError
            self.rest += chunk
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        head = bytes([0x81])
        n = len(data)
        head += bytes([0x80 | n]) if n < 126 else (bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        msg = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            msg += payload
            if b0 & 0x80:
                return json.loads(msg.decode())

    def call(self, method, **params):
        self.n += 1
        self.send({"id": self.n, "method": method, "params": params})
        while True:
            m = self.recv()
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError("%s: %s" % (method, m["error"]))
                return m.get("result", {})


def main():
    setup, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    clip = [int(v) for v in sys.argv[5:9]] if len(sys.argv) >= 9 else [0, 0, w, h]
    browser = next(b for b in EDGE if os.path.isfile(b))
    port = 9333
    profile = tempfile.mkdtemp(prefix="hod-shot-")
    proc = subprocess.Popen([browser, "--headless=new", "--disable-gpu", "--remote-debugging-port=%d" % port, "--user-data-dir=" + profile,
                             "--window-size=%d,%d" % (w, h), "--hide-scrollbars", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % port, timeout=2))
                page = next(t for t in targets if t.get("type") == "page")
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        ws = WS(page["webSocketDebuggerUrl"])
        ws.call("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=False)
        ws.call("Page.enable")
        ws.call("Page.navigate", url="http://127.0.0.1:8766/")
        for _ in range(200):
            r = ws.call("Runtime.evaluate", expression="typeof S !== 'undefined' && !!S.ready", returnByValue=True)
            if r.get("result", {}).get("value"):
                break
            time.sleep(0.1)
        js = open(setup, encoding="utf-8").read()
        r = ws.call("Runtime.evaluate", expression="(async () => {\n%s\n})()" % js, awaitPromise=True, returnByValue=True)
        val = r.get("result", {}).get("value")
        print("setup ->", val, r.get("exceptionDetails", {}).get("exception", {}).get("description", ""))
        if isinstance(val, dict) and val.get("clip"):
            clip = [int(round(v)) for v in val["clip"]]
        time.sleep(0.3)
        shot = ws.call("Page.captureScreenshot", format="jpeg", quality=92,
                       clip={"x": clip[0], "y": clip[1], "width": clip[2], "height": clip[3], "scale": 1})
        open(out, "wb").write(base64.b64decode(shot["data"]))
        print(out, os.path.getsize(out))
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        for _ in range(40):
            shutil.rmtree(profile, ignore_errors=True)
            if not os.path.exists(profile):
                break
            time.sleep(0.5)


if __name__ == "__main__":
    main()
