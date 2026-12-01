"""Dev helper: mark chapters cleared (normal+hard) in the running game's save block.

Uses the TU2 addresses documented in external/Harmony-of-Despair/src/chapter_unlock_hooks.h.
  python tools/dev_unlock.py [last_chapter=32]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dump_guest import open_process, find_pid, read_guest, write_guest

GAME_STATE = 0x82933588
SAVE_BLOCK = GAME_STATE + 4120
CLEAR_FLAGS = SAVE_BLOCK + 14012

last = int(sys.argv[1]) if len(sys.argv) > 1 else 32
k32, h = open_process(find_pid())
before = read_guest(k32, h, CLEAR_FLAGS, 64)
write_guest(CLEAR_FLAGS, bytes([1, 1]) * last)
print("clear flags before:", before.hex())
print("marked chapters 1..%d cleared" % last)
