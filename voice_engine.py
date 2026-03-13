"""
JARVIS - Voice Engine Module
Handles speech recognition (mic -> text) and text-to-speech (text -> audio).
"""

import speech_recognition as sr
import pyttsx3
import threading
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VoiceEngine:
    """Manages both speech recognition and text-to-speech for JARVIS."""

    def __init__(self):
        # --- Text-to-Speech Setup ---
        self.tts_engine = pyttsx3.init()
        self._configure_tts()

        # --- Speech Recognition Setup ---
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000   # Adjust for ambient noise
        self.recognizer.pause_threshold = 0.8     # Seconds of silence before phrase end
        self.microphone = sr.Microphone()

        # Calibrate ambient noise on startup
        self._calibrate_microphone()

        # Thread lock for TTS (prevent simultaneous speech)
        self._tts_lock = threading.Lock()

        logger.info("VoiceEngine initialized successfully.")

    def _configure_tts(self):
        """Configure voice speed, volume, and select a suitable voice."""
        voices = self.tts_engine.getProperty("voices")
        self.tts_engine.setProperty("rate", 175)       # Words per minute
        self.tts_engine.setProperty("volume", 1.0)     # 0.0 to 1.0

        # Prefer a male English voice (JARVIS-style)
        for voice in voices:
            if "english" in voice.name.lower() or "david" in voice.name.lower():
                self.tts_engine.setProperty("voice", voice.id)
                break

    def _calibrate_microphone(self):
        """Calibrate microphone to filter ambient background noise."""
        try:
            with self.microphone as source:
                logger.info("Calibrating microphone for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("Microphone calibrated.")
        except Exception as e:
            logger.warning(f"Microphone calibration failed: {e}")

    def speak(self, text: str):
        """
        Convert text to speech and play it aloud.
        Thread-safe: only one speech output at a time.
        """
        if not text:
            return
        logger.info(f"JARVIS speaking: {text}")
        with self._tts_lock:
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except RuntimeError as e:
                logger.error(f"TTS error: {e}")

    def listen(self, timeout: int = 5, phrase_limit: int = 8) -> str | None:
        """
        Listen via microphone and return recognized text.

        Args:
            timeout: Seconds to wait for speech to begin.
            phrase_limit: Max seconds to record a phrase.

        Returns:
            Recognized command string (lowercase), or None on failure.
        """
        try:
            with self.microphone as source:
                logger.info("Listening...")
                audio = self.recognizer.listen(
                    source, timeout=timeout, phrase_time_limit=phrase_limit
                )

            logger.info("Processing speech...")
            command = self.recognizer.recognize_google(audio)
            command = command.lower().strip()
            logger.info(f"Recognized: '{command}'")
            return command

        except sr.WaitTimeoutError:
            logger.warning("Listening timed out — no speech detected.")
            return None
        except sr.UnknownValueError:
            logger.warning("Could not understand audio.")
            return None
        except sr.RequestError as e:
            logger.error(f"Google Speech API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected listen error: {e}")
            return None
