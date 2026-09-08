"""Load speech's Windows runtime before Qt can select its older bundled DLLs."""
from __future__ import annotations

import ctypes
import importlib
import importlib.util
import logging
import sys
import threading
from pathlib import Path

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_prepared = False
_error = ""
_libraries = []  # Keep the preloaded runtime handles alive for this process.


def prepare_native_runtime() -> str:
    """Return an optional speech error; never prevent the desktop from opening.

    Call before importing PyQt5. Qt 5 wheels bundle an old MSVC runtime which
    can cause ONNX's DLL initialization to fail if Qt loads it first.
    """
    global _prepared, _error
    if sys.platform != "win32":
        return ""
    with _lock:
        if _prepared:
            return _error
        _prepared = True
        try:
            # Use Windows' own system directory, with no PATH or cwd lookup.
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetSystemDirectoryW.argtypes = (ctypes.c_wchar_p, ctypes.c_uint)
            kernel.GetSystemDirectoryW.restype = ctypes.c_uint
            buffer = ctypes.create_unicode_buffer(32768)
            size = kernel.GetSystemDirectoryW(buffer, len(buffer))
            if 0 < size < len(buffer):
                for name in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll",
                             "msvcp140_1.dll", "msvcp140_2.dll", "concrt140.dll"):
                    library = Path(buffer.value) / name
                    if library.is_file():
                        _libraries.append(ctypes.WinDLL(str(library)))
            if importlib.util.find_spec("onnxruntime") is not None:
                importlib.import_module("onnxruntime")
            if importlib.util.find_spec("ctranslate2") is not None:
                importlib.import_module("ctranslate2")
        except Exception as exc:
            _error = str(exc)
            logger.warning("Neural voice runtime unavailable: %s", exc)
        return _error
