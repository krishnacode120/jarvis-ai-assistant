"""JARVIS entry point with automatic hands-free activation."""
from __future__ import annotations

import argparse
import importlib.util
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys

REQUIRED = {"PyQt5": "PyQt5", "psutil": "psutil", "requests": "requests",
            "pyautogui": "PyAutoGUI", "send2trash": "Send2Trash", "PIL": "Pillow"}


def check_dependencies():
    return [package for module, package in REQUIRED.items() if importlib.util.find_spec(module) is None]


def configure_logging(directory):
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / "jarvis.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[handler])


def main(argv=None):
    parser = argparse.ArgumentParser(description="JARVIS desktop assistant")
    parser.add_argument("--check", action="store_true", help="Check core packages without opening the GUI or microphone")
    parser.add_argument("--diagnose", action="store_true", help="Report Python, data directory, and optional voice status")
    parser.add_argument("--smoke-test", metavar="PNG", help="Render the dashboard to a PNG and exit")
    parser.add_argument("--no-voice", action="store_true", help="Start with microphone and spoken replies off")
    args = parser.parse_args(argv)
    missing = check_dependencies()
    if args.check or args.diagnose:
        print("Python:", sys.version.split()[0])
        print("Core packages:", ", ".join(missing) if missing else "ready")
        if args.diagnose:
            from app_state import data_directory
            from voice_engine import VoiceEngine
            print("Data:", data_directory())
            from voice_assets import recognition_ready, command_model_ready, voice_ready
            from native_runtime import prepare_native_runtime
            profile = "en-in"
            if (data_directory() / "jarvis.db").exists():
                from app_state import Store
                profile = Store().settings().recognition_profile
            print("Voice packages:", "installed" if VoiceEngine.available() else "missing; run Enable Voice.cmd")
            print("Recognition model:", "ready" if recognition_ready(profile=profile) else "missing")
            print("Command speech model:", "ready" if command_model_ready() else "missing")
            print("Neural voice model:", "ready" if voice_ready() else "missing")
            print("Native speech runtime:", prepare_native_runtime() or "ready")
            print("Microphone and speaker: hardware not tested")
        return 1 if missing else 0
    if missing:
        message = "Missing packages: " + ", ".join(missing) + ". Double-click Start JARVIS.cmd to set up the app."
        if sys.stdout:
            print(message)
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "JARVIS setup", 0x10)
        return 1

    from app_state import Store
    from command_processor import CommandProcessor
    from system_monitor import SystemMonitor
    from voice_engine import VoiceEngine
    from native_runtime import prepare_native_runtime
    prepare_native_runtime()
    from PyQt5.QtCore import QLockFile, QTimer
    from PyQt5.QtWidgets import QApplication, QMessageBox
    from ui_workspace import JARVISWindow
    from window_activation import activate_existing, publish_window, forget_window

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("JARVIS")
    app.setOrganizationName("JARVIS")
    try:
        store = Store()
        configure_logging(store.directory)
        # The lock is scoped to the data directory, so test profiles remain isolated.
        lock = QLockFile(str(store.directory / "instance.lock"))
        lock.setStaleLockTime(0)
        if not args.smoke_test and not lock.tryLock(100):
            if activate_existing(store.directory):
                return 0
            QMessageBox.information(None, "JARVIS is already running",
                                    "JARVIS is already open. Check its window or the JARVIS icon in the system tray.")
            return 0
        voice = VoiceEngine(store.settings())
        window = JARVISWindow(voice, CommandProcessor(store), SystemMonitor(),
                              enable_voice=not (args.no_voice or args.smoke_test))
        window.show()
        if not args.smoke_test:
            publish_window(store.directory, window.winId())
            app.aboutToQuit.connect(lambda: forget_window(store.directory))
        if args.smoke_test:
            def capture():
                target = Path(args.smoke_test).resolve()
                target.parent.mkdir(parents=True, exist_ok=True)
                if not window.grab().save(str(target)):
                    app.exit(1)
                    return
                window._force_quit = True
                window.close()
            QTimer.singleShot(250, capture)
        result = app.exec_()
        voice.close()
        lock.unlock()
        return result
    except Exception as exc:
        logging.exception("JARVIS could not start")
        QMessageBox.critical(None, "JARVIS could not start",
                             f"{exc}\n\nClose JARVIS, then run Repair JARVIS.cmd to repair dependencies. Check the data folder for jarvis.log.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
