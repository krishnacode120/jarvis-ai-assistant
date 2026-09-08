"""Show the existing Windows instance without loading a second speech runtime."""
import ctypes
from ctypes import wintypes
import json
import logging
import os
from pathlib import Path

ACTIVATE_MESSAGE = 0x8000 + 74
WINDOW_FILE = "instance-window.json"
logger = logging.getLogger(__name__)


def publish_window(directory, window_id):
    if os.name != "nt":
        return
    path = Path(directory) / WINDOW_FILE
    pending = path.with_suffix(".tmp")
    try:
        pending.write_text(json.dumps({"pid": os.getpid(), "window": int(window_id)}), encoding="utf-8")
        pending.replace(path)
    except OSError:
        logger.exception("Could not save window activation information")


def forget_window(directory):
    path = Path(directory) / WINDOW_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("pid") == os.getpid():
            path.unlink(missing_ok=True)
    except (OSError, ValueError, AttributeError):
        pass


def activate_existing(directory):
    """Return True when a live window received the show request; no process starts."""
    if os.name != "nt":
        return False
    try:
        data = json.loads((Path(directory) / WINDOW_FILE).read_text(encoding="utf-8"))
        pid, window_id = data["pid"], data["window"]
        if type(pid) is not int or type(window_id) is not int or pid <= 0 or window_id <= 0:
            return False
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.IsWindow.argtypes = [wintypes.HWND]
        user32.IsWindow.restype = wintypes.BOOL
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        user32.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
        user32.AllowSetForegroundWindow.restype = wintypes.BOOL
        user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.PostMessageW.restype = wintypes.BOOL
        owner = wintypes.DWORD()
        if not user32.IsWindow(window_id):
            return False
        user32.GetWindowThreadProcessId(window_id, ctypes.byref(owner))
        if owner.value != pid:
            return False
        # A launcher started by the user's shortcut may grant its focus permission
        # to the existing app. Qt then restores even a window hidden in the tray.
        user32.AllowSetForegroundWindow(pid)
        return bool(user32.PostMessageW(window_id, ACTIVATE_MESSAGE, 0, 0))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, ctypes.ArgumentError):
        return False
