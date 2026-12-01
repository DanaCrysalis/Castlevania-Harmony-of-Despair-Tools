"""Send a key sequence to the running game window.

  python tools/game_keys.py s space w:3 space    (key[:times]; wait:<seconds> pauses)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from play_chapter import find_window, press  # noqa: E402

hwnd = find_window()
if not hwnd:
    raise SystemExit("game window not found")
for token in sys.argv[1:]:
    key, _, n = token.partition(":")
    if key == "wait":
        time.sleep(float(n))
    else:
        press(hwnd, key, int(n or 1), gap=0.9)
