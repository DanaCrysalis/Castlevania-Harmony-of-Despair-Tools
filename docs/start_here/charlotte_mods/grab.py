import ctypes, ctypes.wintypes as wt, os, sys
ROOT = r"C:\Users\<you>\Desktop\HoD Map Editor"
sys.path.insert(0, os.path.join(ROOT, "tools"))
import play_chapter as pc
from PIL import ImageGrab
hwnd = pc.find_window()
pc.focus(hwnd)
r = wt.RECT()
ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
out = sys.argv[1]
ImageGrab.grab((r.left, r.top, r.right, r.bottom), all_screens=True).save(out)
print(out, r.right - r.left, r.bottom - r.top)
