"""Qt signal bridge for the continuous microphone loop."""
import logging
import threading

from PyQt5.QtCore import QObject, QThread, pyqtSignal
from voice_engine import VoiceUnavailable


class SpeechSignals(QObject):
    caption = pyqtSignal(str, str)


class VoiceWorker(QThread):
    command = pyqtSignal(str, int, float)
    state = pyqtSignal(str, str)
    partial = pyqtSignal(str)
    level = pyqtSignal(float)
    problem = pyqtSignal(str)
    transcript = pyqtSignal(str, bool)
    quality = pyqtSignal(str)

    def __init__(self, voice, parent=None):
        super().__init__(parent)
        self.voice = voice
        self.stopped = threading.Event()

    def run(self):
        try:
            self.voice.listen_forever(self.stopped,
                                      lambda text: self.command.emit(text, self.voice.listen_generation, self.voice.command_started_at), self.state.emit,
                                      self.partial.emit, self.level.emit, self.transcript.emit, self.quality.emit)
        except VoiceUnavailable as exc:
            self.problem.emit(str(exc))
        except Exception:
            logging.getLogger(__name__).exception("Voice activation could not start")
            self.problem.emit("Voice activation could not start. Close JARVIS, run Repair JARVIS.cmd, and select your microphone in Configuration.")

    def stop(self):
        self.stopped.set()
