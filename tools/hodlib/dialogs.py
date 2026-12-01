"""File and folder pickers for the Mod Loader's Settings and Add buttons.

Windows' own dialogs (comdlg32 / shell32), which Wine and Proton implement too, so the compiled program needs no Tk.
On another system Tk is used when it is there; without it the player types or drops the path instead.
"""
import ctypes
import os


def _owner():
    """A tiny invisible top-most window to own the dialog, so it opens in front of the browser."""
    u32 = ctypes.windll.user32
    u32.CreateWindowExW.restype = ctypes.c_void_p
    u32.CreateWindowExW.argtypes = (ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                                    ctypes.c_void_p, ctypes.c_void_p)
    h = u32.CreateWindowExW(0x00000008 | 0x00000080, "STATIC", "HoD tools", 0x80000000, 200, 200, 0, 0,
                            None, None, None, None)   # WS_EX_TOPMOST | WS_EX_TOOLWINDOW, WS_POPUP
    if h:
        u32.SetForegroundWindow(ctypes.c_void_p(h))
    return h


def _done(h):
    if h:
        ctypes.windll.user32.DestroyWindow(ctypes.c_void_p(h))


def open_file(title, filters, initial=""):
    """A file chosen by the player ("" when they cancel). filters: [(label, "*.ext;*.ext2"), ...]."""
    if os.name != "nt":
        return _tk(lambda fd: fd.askopenfilename(title=title, filetypes=[(lab, pat.split(";")) for lab, pat in filters],
                                                 initialdir=initial or None))
    return _file_dialog(title, filters, initial, save=False)


def save_file(title, filters, name="", default_ext=""):
    """Where the player wants a file saved ("" when they cancel); name: the file name offered. Asks before an
    existing file is replaced."""
    if os.name != "nt":
        return _tk(lambda fd: fd.asksaveasfilename(title=title, filetypes=[(lab, pat.split(";")) for lab, pat in filters],
                                                   initialfile=name or None,
                                                   defaultextension=("." + default_ext) if default_ext else ""))
    return _file_dialog(title, filters, "", save=True, name=name, default_ext=default_ext)


def _file_dialog(title, filters, initial, save, name="", default_ext=""):
    import ctypes.wintypes as wt

    class OFN(ctypes.Structure):
        _fields_ = [("lStructSize", wt.DWORD), ("hwndOwner", ctypes.c_void_p), ("hInstance", ctypes.c_void_p),
                    ("lpstrFilter", ctypes.c_void_p), ("lpstrCustomFilter", ctypes.c_void_p), ("nMaxCustFilter", wt.DWORD),
                    ("nFilterIndex", wt.DWORD), ("lpstrFile", ctypes.c_void_p), ("nMaxFile", wt.DWORD),
                    ("lpstrFileTitle", ctypes.c_void_p), ("nMaxFileTitle", wt.DWORD), ("lpstrInitialDir", ctypes.c_wchar_p),
                    ("lpstrTitle", ctypes.c_wchar_p), ("Flags", wt.DWORD), ("nFileOffset", wt.WORD),
                    ("nFileExtension", wt.WORD), ("lpstrDefExt", ctypes.c_wchar_p), ("lCustData", ctypes.c_void_p),
                    ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", ctypes.c_wchar_p), ("pvReserved", ctypes.c_void_p),
                    ("dwReserved", wt.DWORD), ("FlagsEx", wt.DWORD)]

    flt = "".join("%s\0%s\0" % f for f in filters) + "\0"
    fbuf = ctypes.create_unicode_buffer(flt, len(flt) + 1)   # (pairs of NUL-ended strings, NUL at the end)
    out = ctypes.create_unicode_buffer(name[:4000], 4096)
    o = OFN()
    o.lStructSize = ctypes.sizeof(OFN)
    o.lpstrFilter = ctypes.addressof(fbuf)
    o.lpstrFile = ctypes.addressof(out)
    o.nMaxFile = len(out)
    o.lpstrTitle = title
    o.lpstrInitialDir = initial or None
    o.lpstrDefExt = default_ext or None
    if save:   # OVERWRITEPROMPT | HIDEREADONLY | PATHMUSTEXIST | EXPLORER | NOCHANGEDIR
        o.Flags = 0x00000002 | 0x00000004 | 0x00000800 | 0x00080000 | 0x00000008
    else:      # FILEMUSTEXIST | PATHMUSTEXIST | EXPLORER | NOCHANGEDIR
        o.Flags = 0x00001000 | 0x00000800 | 0x00080000 | 0x00000008
    h = _owner()
    o.hwndOwner = h
    try:
        dlg = ctypes.windll.comdlg32.GetSaveFileNameW if save else ctypes.windll.comdlg32.GetOpenFileNameW
        ok = dlg(ctypes.byref(o))
    finally:
        _done(h)
    return out.value if ok else ""


def pick_folder(title, initial=""):
    """A folder chosen by the player ("" when they cancel)."""
    if os.name != "nt":
        return _tk(lambda fd: fd.askdirectory(title=title, initialdir=initial or None))
    import ctypes.wintypes as wt

    class BI(ctypes.Structure):
        _fields_ = [("hwndOwner", ctypes.c_void_p), ("pidlRoot", ctypes.c_void_p), ("pszDisplayName", ctypes.c_void_p),
                    ("lpszTitle", ctypes.c_wchar_p), ("ulFlags", wt.UINT), ("lpfn", ctypes.c_void_p),
                    ("lParam", ctypes.c_void_p), ("iImage", ctypes.c_int)]

    sh, ole = ctypes.windll.shell32, ctypes.windll.ole32
    sh.SHBrowseForFolderW.restype = ctypes.c_void_p
    sh.SHGetPathFromIDListW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
    ole.CoTaskMemFree.argtypes = (ctypes.c_void_p,)
    ole.CoInitializeEx(None, 0x2)   # (apartment threaded, as the shell's folder dialog needs)
    name = ctypes.create_unicode_buffer(260)
    b = BI()
    b.pszDisplayName = ctypes.addressof(name)
    b.lpszTitle = title
    b.ulFlags = 0x0001 | 0x0040   # BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE
    h = _owner()
    b.hwndOwner = h
    try:
        pidl = sh.SHBrowseForFolderW(ctypes.byref(b))
    finally:
        _done(h)
    if not pidl:
        return ""
    path = ctypes.create_unicode_buffer(1024)
    ok = sh.SHGetPathFromIDListW(pidl, path)
    ole.CoTaskMemFree(pidl)
    return path.value if ok else ""


def _tk(ask):
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        raise OSError("no file dialog on this system: type the path, or drop the file on the page") from None
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return ask(filedialog) or ""
    finally:
        root.destroy()
