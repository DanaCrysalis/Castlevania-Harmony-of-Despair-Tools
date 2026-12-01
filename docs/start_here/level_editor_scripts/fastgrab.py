"""Fast in-process captures of the game window (PrintWindow with full content into one reused bitmap): ~20-40 frames
a second instead of a process per frame. grab() -> HxWx3 uint8 numpy array (RGB)."""
import ctypes
import ctypes.wintypes as w

import numpy as np

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:  # noqa: BLE001
    user32.SetProcessDPIAware()


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", w.DWORD), ("biWidth", w.LONG), ("biHeight", w.LONG), ("biPlanes", w.WORD),
                ("biBitCount", w.WORD), ("biCompression", w.DWORD), ("biSizeImage", w.DWORD),
                ("biXPelsPerMeter", w.LONG), ("biYPelsPerMeter", w.LONG), ("biClrUsed", w.DWORD),
                ("biClrImportant", w.DWORD)]


class Grabber:
    def __init__(self, hwnd):
        self.hwnd = hwnd
        r = w.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(r))
        self.w, self.h = r.right, r.bottom
        self.hdc = user32.GetDC(hwnd)
        self.mdc = gdi32.CreateCompatibleDC(self.hdc)
        self.bmp = gdi32.CreateCompatibleBitmap(self.hdc, self.w, self.h)
        gdi32.SelectObject(self.mdc, self.bmp)
        self.bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), self.w, -self.h, 1, 32, 0, 0, 0, 0, 0, 0)
        self.buf = ctypes.create_string_buffer(self.w * self.h * 4)

    def grab(self):
        user32.PrintWindow(self.hwnd, self.mdc, 3)   # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        gdi32.GetDIBits(self.mdc, self.bmp, 0, self.h, self.buf, ctypes.byref(self.bi), 0)
        a = np.frombuffer(self.buf, np.uint8).reshape(self.h, self.w, 4)
        return a[:, :, 2::-1].copy()   # BGRX -> RGB

    def close(self):
        gdi32.DeleteObject(self.bmp)
        gdi32.DeleteDC(self.mdc)
        user32.ReleaseDC(self.hwnd, self.hdc)
