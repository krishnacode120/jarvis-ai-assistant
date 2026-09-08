"""User-triggered Windows shortcuts. Does not modify registry autorun settings."""
import os
from pathlib import Path
import subprocess


def configure_shortcut(kind):
    if os.name != "nt":
        return "Shortcuts are available on Windows."
    if kind not in {"desktop", "startup", "remove-startup"}:
        raise ValueError("Unknown shortcut type")
    script = Path(__file__).resolve().parent / "scripts" / "shortcut.ps1"
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                             "-File", str(script), "-Kind", kind],
                            capture_output=True, text=True, timeout=15,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        return "Shortcut could not be created. Run Start JARVIS.cmd once, then try again."
    return result.stdout.strip()
