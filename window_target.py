"""Remember the requested Windows target across a spoken confirmation."""
import ctypes
from ctypes import wintypes
from functools import lru_cache
import os


@lru_cache(maxsize=1)
def _api():
    api = ctypes.WinDLL("user32", use_last_error=True)
    api.GetForegroundWindow.argtypes = []
    api.GetForegroundWindow.restype = wintypes.HWND
    api.IsWindow.argtypes = [wintypes.HWND]
    api.IsWindow.restype = wintypes.BOOL
    api.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    api.GetWindowThreadProcessId.restype = wintypes.DWORD
    api.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    api.GetWindowTextW.restype = ctypes.c_int
    api.SetForegroundWindow.argtypes = [wintypes.HWND]
    api.SetForegroundWindow.restype = wintypes.BOOL
    api.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    api.ShowWindow.restype = wintypes.BOOL
    api.IsIconic.argtypes = [wintypes.HWND]
    api.IsIconic.restype = wintypes.BOOL
    return api


def _details(handle):
    api = _api()
    if not handle or not api.IsWindow(handle):
        return None
    owner = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(owner))
    title = ctypes.create_unicode_buffer(1024)
    api.GetWindowTextW(handle, title, len(title))
    if owner.value == os.getpid() or not title.value:
        return None
    return {"handle": handle, "pid": owner.value, "title": title.value}


def foreground():
    if os.name != "nt":
        return None
    return _details(_api().GetForegroundWindow())


def activate(target):
    """Refuse stale/reused handles or a changed tab instead of closing another."""
    if os.name != "nt":
        return
    if not target or _details(target["handle"]) != target:
        raise ValueError("The target window or tab changed. Focus it and ask again.")
    api = _api()
    handle = target["handle"]
    if api.IsIconic(handle):
        api.ShowWindow(handle, 9)
    api.SetForegroundWindow(handle)
    if api.GetForegroundWindow() != handle:
        raise ValueError("Focus the window you want to close, then ask again.")
