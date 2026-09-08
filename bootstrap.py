"""Set up an isolated environment, then start JARVIS. Uses only the standard library."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"


def run(args):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def setup_voice(python, *, force=False):
    from voice_assets import assets_ready
    from app_state import Store
    requirements = ROOT / "requirements-voice.txt"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    stamp = ENV / "jarvis-voice.sha256"
    installed = stamp.read_text().strip() if stamp.exists() else ""
    check = "import importlib.util; raise SystemExit(not all(importlib.util.find_spec(n) for n in " \
            "('vosk', 'sounddevice', 'faster_whisper', 'piper', 'pyttsx3')))"
    ready = subprocess.run([str(python), "-c", check], cwd=ROOT, capture_output=True).returncode == 0
    if force or not ready or installed != digest:
        print("Installing local voice recognition and neural speech...", flush=True)
        install = [python, "-m", "pip", "install", "--disable-pip-version-check"]
        if force:
            install += ["--force-reinstall", "--no-cache-dir"]
        run(install + ["-r", requirements])
        stamp.write_text(digest)
    profile = Store().settings().recognition_profile
    if force or not assets_ready(profile):
        model_args = ["--profile", profile] + (["--repair"] if force else [])
        run([python, ROOT / "voice_assets.py", *model_args])


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", action="store_true", help="Install or repair voice activation and downloaded voice packs")
    parser.add_argument("--setup-only", action="store_true")
    parser.add_argument("--repair", action="store_true", help="Reinstall packages and replace downloaded voice models")
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--text", action="store_true", help="Set up core packages and start with voice off")
    args = parser.parse_args(argv)
    if args.text and (args.voice or args.repair):
        parser.error("--text cannot be combined with --voice or --repair")
    if not (args.setup_only or args.voice or args.repair or args.diagnose):
        from app_state import data_directory
        from window_activation import activate_existing
        if activate_existing(data_directory()):
            return 0
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        print("Please install Python 3.11, 3.12, or 3.13 from python.org, then run Start JARVIS.cmd again.")
        return 1
    python = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    try:
        # Diagnostics must work offline and never trigger an installation.
        if args.diagnose:
            if not python.exists():
                print("JARVIS environment is missing. Run Start JARVIS.cmd to set it up.")
                return 1
            return subprocess.run([str(python), str(ROOT / "main.py"), "--diagnose"], cwd=ROOT).returncode
        if not python.exists():
            print("First run: creating JARVIS's private Python environment...", flush=True)
            venv.EnvBuilder(with_pip=True).create(ENV)
        ready = subprocess.run([str(python), str(ROOT / "main.py"), "--check"],
                               cwd=ROOT, capture_output=True).returncode == 0
        requirements = ROOT / "requirements.txt"
        digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
        stamp = ENV / "jarvis-requirements.sha256"
        current = stamp.read_text().strip() if stamp.exists() else ""
        if args.repair or not ready or current != digest:
            print("Installing core packages. The first setup needs internet access...", flush=True)
            install = [python, "-m", "pip", "install", "--disable-pip-version-check"]
            if args.repair:
                install.append("--force-reinstall")
            run(install + ["-r", requirements])
            run([python, ROOT / "main.py", "--check"])
            stamp.write_text(digest)
        voice_failed = False
        if not args.text:
            try:
                setup_voice(python, force=args.voice or args.repair)
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                print(f"Voice setup could not finish: {exc}\n"
                      "Keyboard commands remain available. Retry Enable Voice.cmd when connected.", flush=True)
                if args.voice or args.repair:
                    return 1
                voice_failed = True
        if args.voice:
            print("Voice is installed. Open JARVIS and say Hey Jarvis.", flush=True)
            return 0
        if args.setup_only:
            print("JARVIS is ready. Double-click Start JARVIS.cmd to open it.", flush=True)
            return 0
        # pythonw avoids a lingering console after setup; app errors have a dialog and file log.
        launcher = python.with_name("pythonw.exe") if os.name == "nt" else python
        launch_args = [str(launcher), str(ROOT / "main.py")]
        if args.text or voice_failed:
            launch_args.append("--no-voice")
        subprocess.Popen(launch_args, cwd=ROOT)
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Setup could not finish: {exc}\nCheck your internet connection, then run Start JARVIS.cmd --repair.\n"
              "Your saved notes, tasks, and preferences are kept.", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
