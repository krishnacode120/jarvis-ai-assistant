"""
JARVIS - AI Voice Controlled Desktop Assistant
================================================
Entry point. Initializes all modules and launches the GUI.

Usage:
    python main.py

Requirements: See requirements.txt
"""

import sys
import os
import logging

# ── Ensure project root is on the path ──────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

# ── Configure logging ────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("JARVIS.main")


def check_dependencies():
    """Verify all required packages are installed before starting."""
    required = {
        "speech_recognition": "SpeechRecognition",
        "pyttsx3":            "pyttsx3",
        "pyautogui":          "pyautogui",
        "wikipedia":          "wikipedia",
        "psutil":             "psutil",
        "PyQt5":              "PyQt5",
    }
    missing = []
    for module, package in required.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)

    if missing:
        print("\n" + "═" * 52)
        print("  JARVIS — Missing Dependencies")
        print("═" * 52)
        print("  Please install the following packages:\n")
        for pkg in missing:
            print(f"    pip install {pkg}")
        print("\n  Or run:  pip install -r requirements.txt")
        print("═" * 52 + "\n")
        sys.exit(1)


def main():
    print("""
╔══════════════════════════════════════════════╗
║   J.A.R.V.I.S — AI Desktop Assistant v1.0   ║
║   Just A Rather Very Intelligent System      ║
╚══════════════════════════════════════════════╝
    """)

    # Dependency check
    check_dependencies()

    logger.info("Initializing modules...")

    # ── Import after dependency check ────────────────────────────────────────
    from voice_engine      import VoiceEngine
    from command_processor import CommandProcessor
    from system_monitor    import SystemMonitor
    from gui_interface     import launch_gui

    try:
        voice_engine      = VoiceEngine()
        logger.info("✓ VoiceEngine ready")

        command_processor = CommandProcessor()
        logger.info("✓ CommandProcessor ready")

        system_monitor    = SystemMonitor()
        logger.info("✓ SystemMonitor ready")

    except Exception as e:
        logger.critical(f"Failed to initialize JARVIS: {e}")
        print(f"\n[ERROR] Could not start JARVIS: {e}")
        print("Ensure your microphone is connected and pyaudio is installed.\n")
        sys.exit(1)

    logger.info("Launching GUI...")
    launch_gui(voice_engine, command_processor, system_monitor)


if __name__ == "__main__":
    main()
