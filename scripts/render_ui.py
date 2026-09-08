"""Render each workspace page with real Windows fonts and isolated demo data."""
import os
from pathlib import Path
import sys
import tempfile
from dataclasses import replace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from native_runtime import prepare_native_runtime
prepare_native_runtime()
from PyQt5.QtWidgets import QApplication
from app_state import Store, Settings
from command_processor import CommandProcessor
from system_monitor import SystemMonitor
from voice_engine import VoiceEngine
from ui_workspace import JARVISWindow


def main():
    output = ROOT / '.test-data' / 'screens'
    output.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with tempfile.TemporaryDirectory(prefix='jarvis-preview-') as directory:
        store = Store(directory)
        store.save_settings(Settings(auto_listen=False, speak_responses=False))
        store.add_task('Review the completed project')
        store.add_note('Voice, notes, tasks, and reminders are ready.')
        store.schedule('Take a short break', 600)
        store.record('Calculate 25 times 4', 'The result is 100.', 'calculate')
        voice = VoiceEngine(store.settings())
        with patch.object(JARVISWindow, '_refresh_microphones', lambda self, initial=False: self.mic_combo.addItem('System default microphone', None)):
            window = JARVISWindow(voice, CommandProcessor(store), SystemMonitor(), enable_voice=False)
        window.show()
        for width, height in ((1220, 860), (980, 680)):
            window.resize(width, height)
            for index, name in enumerate(('core', 'missions', 'protocols', 'activity', 'configuration')):
                window.nav.setCurrentIndex(index)
                app.processEvents()
                app.processEvents()
                target = output / f'{name}-{width}.png'
                if not window.grab().save(str(target)):
                    raise RuntimeError(f'Could not save {target}')
                print(name, window.width(), window.height(), 'page:', window.pages.size().width(), window.pages.size().height())
        window._force_quit = True
        window.close()
        app.processEvents()
    print(output)


if __name__ == '__main__':
    main()
