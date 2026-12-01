"""Drive my own Mod Loader instance (port 8797) for the sound-heap game test.

  .venv/Scripts/python.exe -I slot_run.py on 32      turn sound-heap on at 32 MiB (the loader saves it)
  .venv/Scripts/python.exe -I slot_run.py off        turn it off
  .venv/Scripts/python.exe -I slot_run.py launch     start the game the way the loader's Start button does
  .venv/Scripts/python.exe -I slot_run.py status     the game mods' session status (state, msg, checking)
"""
import json
import sys
import urllib.request

URL = "http://127.0.0.1:8797"


def call(path, body=None):
    req = urllib.request.Request(URL + path, data=json.dumps(body or {}).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "X-HoD-Loader": "1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def main(argv):
    cmd = argv[0]
    if cmd == "on":
        print(call("/api/hodmods/apply", {"changes": {"sound-heap": {"enabled": True, "options": {"size": argv[1]}}}}))
    elif cmd == "off":
        print(call("/api/hodmods/apply", {"changes": {"sound-heap": {"enabled": False}}}))
    elif cmd == "launch":
        print(call("/api/launch", {}))
    elif cmd == "status":
        st = call("/api/state")
        print(json.dumps(st.get("hodmod_session"), indent=1))
        print("launch:", st.get("launch"))
        print("sound note data present:", bool(st.get("sound")))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
