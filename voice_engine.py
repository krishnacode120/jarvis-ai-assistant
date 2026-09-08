"""Hands-free local recognition and downloaded neural speech output."""
from __future__ import annotations

import importlib.util
import json
import logging
import queue
import re
import threading
import time

logger = logging.getLogger(__name__)
from command_text import WAKE


class VoiceUnavailable(RuntimeError):
    pass


class VoiceEngine:
    def __init__(self, settings=None):
        from app_state import Settings
        self.settings = settings or Settings()
        self.last_error = ""
        self.voice_name = "Voice not loaded"
        self._speech_queue = queue.Queue(maxsize=8)
        self._closed = threading.Event()
        self._busy = threading.Event()
        self._arm = threading.Event()
        self._disarm = threading.Event()
        self._arm_seconds = 15.0
        self._speech_stop = threading.Event()
        self._speech_thread = None
        self._thread_lock = threading.RLock()
        self._speaking = False
        self._quiet_until = 0.0
        self._recognition_model = None
        self._recognition_profile = None
        self._command_transcriber = None
        self._transcribing = threading.Event()
        self._capturing = threading.Event()
        self._confirmation = threading.Event()
        self._media_reply = threading.Event()
        self.command_started_at = 0.0
        self._direct_allowed = threading.Event()
        self._sleeping = threading.Event()
        self._listen_generation = 0
        self.caption_callback = None
        self.recognition_name = "Recognition not loaded"

    @property
    def is_speaking(self):
        with self._thread_lock:
            return self._speaking or not self._speech_queue.empty()

    @property
    def listen_generation(self):
        with self._thread_lock:
            return self._listen_generation

    @property
    def is_transcribing(self):
        return self._transcribing.is_set()

    @property
    def is_busy(self):
        return self._busy.is_set()

    @property
    def is_capturing(self):
        return self._capturing.is_set()

    @property
    def listening_gap(self):
        return 0.6 if self._confirmation.is_set() else self.settings.command_gap_seconds

    @property
    def pause_remaining(self):
        return max(0.0, self._quiet_until - time.monotonic())

    def allow_direct_commands(self, allowed):
        (self._direct_allowed.set if allowed else self._direct_allowed.clear)()

    def pause_listening(self):
        with self._thread_lock:
            self._quiet_until = max(self._quiet_until, time.monotonic() + self.listening_gap)

    @staticmethod
    def available():
        return all(importlib.util.find_spec(name) is not None for name in ("vosk", "sounddevice", "faster_whisper"))

    def set_busy(self, busy):
        if busy:
            self._busy.set()
        else:
            self.pause_listening()
            self._busy.clear()

    def arm_command(self, seconds=15, confirmation=False, media=False):
        """Accept the next phrase after any reply has finished."""
        with self._thread_lock:
            self._listen_generation += 1
            self._sleeping.clear()
            self._arm_seconds = max(1.0, min(float(seconds), 30.0))
            (self._confirmation.set if confirmation else self._confirmation.clear)()
            (self._media_reply.set if media else self._media_reply.clear)()
            self._disarm.clear()
            self._arm.set()

    def disarm(self):
        with self._thread_lock:
            self._listen_generation += 1
            self._arm.clear()
            self._confirmation.clear()
            self._media_reply.clear()
            self._disarm.set()

    def listen_forever(self, stopped, on_command, on_state, on_partial, on_level,
                       on_transcript=None, on_quality=None):
        on_transcript = on_transcript or (lambda text, final: None)
        on_quality = on_quality or (lambda text: None)
        if stopped.is_set() or self._closed.is_set():
            return
        if not self.available():
            raise VoiceUnavailable("Speech packages are missing. Close JARVIS and run Enable Voice.cmd.")
        from voice_assets import (
            recognition_path, recognition_ready, command_model_path, command_model_ready,
            install_recognition, install_command_model, RECOGNITION_PROFILES,
        )
        from speech_input import audio_quality
        from array import array
        profile = self.settings.recognition_profile
        logger.info("Voice startup: profile=%s, model_directory=%s", profile, recognition_path(profile).parent)
        # The desktop launcher normally installs these. Recover here as well for
        # direct launches, newly selected profiles, and interrupted installations.
        try:
            if not recognition_ready(profile=profile):
                path = recognition_path(profile)
                logger.warning("Installing missing recognition model for %s at %s", profile, path)
                on_state("loading", f"Installing {RECOGNITION_PROFILES[profile][0]} speech model - please wait")
                install_recognition(profile)
            if stopped.is_set() or self._closed.is_set():
                return
            if not command_model_ready():
                logger.warning("Installing missing command model at %s", command_model_path())
                on_state("loading", "Installing command speech model - this download can take several minutes")
                install_command_model()
        except Exception as exc:
            logger.exception("Speech model recovery failed for profile %s at %s", profile, recognition_path(profile))
            raise VoiceUnavailable(
                "Speech model setup could not finish. Check your internet connection, then press Enable microphone "
                f"to retry. Model folder: {recognition_path(profile).parent}. Details are in jarvis.log."
            ) from exc
        if stopped.is_set() or self._closed.is_set():
            return
        try:
            import sounddevice as sd
            from vosk import Model, KaldiRecognizer, SetLogLevel
            SetLogLevel(-1)
            on_state("loading", "Loading local speech models")
            if self._recognition_model is None or self._recognition_profile != profile:
                self._recognition_model = None
                self._recognition_model = Model(str(recognition_path(profile)))
                self._recognition_profile = profile
            if self._command_transcriber is None:
                from command_transcriber import CommandTranscriber
                self._command_transcriber = CommandTranscriber()
            self.recognition_name = "Whisper multilingual / " + RECOGNITION_PROFILES[profile][0]
        except Exception as exc:
            logger.exception("Speech model initialization failed")
            raise VoiceUnavailable("Speech models could not load. Close JARVIS and run Enable Voice.cmd. See jarvis.log.") from exc
        if stopped.is_set() or self._closed.is_set():
            return
        audio = queue.Queue(maxsize=30)
        overflow = threading.Event()

        def blocked():
            return (self._busy.is_set() or self._transcribing.is_set()
                    or self._speaking or not self._speech_queue.empty()
                    or time.monotonic() < self._quiet_until)

        def callback(data, frame_count, timing, status):
            # Discard audio immediately while executing, replying, or pausing.
            # No delayed speech from these intervals can become the next command.
            if stopped.is_set() or self._closed.is_set() or blocked():
                return
            if status:
                overflow.set()
            try:
                audio.put_nowait(bytes(data))
            except queue.Full:
                overflow.set()

        try:
            device = self.settings.microphone_index
            info = sd.query_devices(device, "input")
            rate = int(info["default_samplerate"])
            frames = max(800, int(rate * 0.05))
            recognizer = KaldiRecognizer(self._recognition_model, rate)
            recognizer.SetWords(True)
            recording = bytearray()
            phrase_results = []
            endpoint_pending = False
            endpoint_due = 0.0
            recognized_start = None
            has_signal = False
            deadline = resume_window = 0.0
            suspended = False
            last_direct = None
            last_partial = last_quality = ""
            last_level = 0.0

            def clear_audio():
                while True:
                    try:
                        audio.get_nowait()
                    except queue.Empty:
                        return

            def reset_phrase():
                nonlocal has_signal, last_partial, endpoint_pending, endpoint_due, recognized_start
                recognizer.Reset()
                phrase_results.clear()
                endpoint_pending = False
                endpoint_due = 0.0
                recognized_start = None
                self._capturing.clear()
                recording.clear()
                has_signal = False
                last_partial = ""

            def direct_mode():
                return (self.settings.direct_listening and self._direct_allowed.is_set()
                        and not self._sleeping.is_set())

            def ready_state():
                if deadline and self._confirmation.is_set():
                    on_state("listening", "Ready - say yes or no")
                elif deadline or direct_mode():
                    on_state("listening", "Ready - speak one command")
                else:
                    on_state("standby", 'Ready - say "Hey Jarvis" and your command')

            with sd.RawInputStream(samplerate=rate, blocksize=frames, device=device,
                                   dtype="int16", channels=1, callback=callback):
                logger.info("Microphone ready: profile=%s, sample_rate=%s", profile, rate)
                ready_state()
                while not stopped.is_set() and not self._closed.is_set():
                    now = time.monotonic()
                    if blocked():
                        if not suspended:
                            resume_window = max(0.0, deadline - now)
                            deadline = 0.0
                            reset_phrase()
                            clear_audio()
                            on_partial("")
                            on_level(0.0)
                            suspended = True
                        stopped.wait(0.05)
                        continue
                    if suspended:
                        reset_phrase()
                        clear_audio()
                        overflow.clear()
                        suspended = False
                        deadline = now + resume_window if resume_window else 0.0
                        resume_window = 0.0
                        ready_state()
                    with self._thread_lock:
                        if self._disarm.is_set():
                            self._disarm.clear()
                            deadline = 0.0
                            reset_phrase()
                            clear_audio()
                            ready_state()
                        if self._arm.is_set():
                            self._arm.clear()
                            deadline = now + self._arm_seconds
                            reset_phrase()
                            clear_audio()
                            ready_state()
                    if deadline and now > deadline and not has_signal:
                        deadline = 0.0
                        self._confirmation.clear()
                        self._media_reply.clear()
                        reset_phrase()
                        ready_state()
                    if last_direct != direct_mode():
                        last_direct = direct_mode()
                        ready_state()
                    try:
                        data = audio.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    if blocked():
                        continue
                    if overflow.is_set():
                        overflow.clear()
                        clear_audio()
                        reset_phrase()
                        on_quality("Audio dropped - please repeat after Ready")
                        self.pause_listening()
                        continue
                    samples = array("h", data)
                    gain = self.settings.microphone_gain / 100
                    if gain != 1:
                        samples = array("h", (max(-32768, min(32767, round(n * gain))) for n in samples))
                        data = samples.tobytes()
                    level, quality = audio_quality(samples)
                    if level > 0.04:
                        has_signal = True
                        self._capturing.set()
                    if now - last_level >= 0.1:
                        on_level(level)
                        if quality != last_quality:
                            on_quality(quality)
                            last_quality = quality
                        last_level = now
                    recording.extend(data)
                    if not has_signal:
                        # Keep a little pre-roll, without counting idle silence as a long command.
                        del recording[:-rate * 2]
                    if len(recording) > rate * 2 * 30:
                        reset_phrase()
                        on_quality("Use one command under 30 seconds, then pause")
                        self.pause_listening()
                        continue
                    if recognizer.AcceptWaveform(data):
                        result = json.loads(recognizer.Result())
                        if result.get("text"):
                            if recognized_start is None:
                                recognized_start = now
                            phrase_results.append(result)
                        endpoint_pending = True
                        endpoint_due = now + (0.15 if self._confirmation.is_set() else 0.45)
                        last_partial = ""
                    else:
                        partial = json.loads(recognizer.PartialResult()).get("partial", "")
                        if partial and partial != last_partial:
                            if recognized_start is None:
                                recognized_start = now
                            has_signal = True
                            self._capturing.set()
                            endpoint_pending = False
                            last_partial = partial
                            caption = " ".join([row["text"] for row in phrase_results] + [partial])
                            on_transcript(caption, False)
                            on_partial(caption)
                    # Vosk's first endpoint is only a candidate. Preserve audio
                    # across a short thinking pause before a name or platform.
                    if not endpoint_pending or now < endpoint_due:
                        continue
                    tail = json.loads(recognizer.FinalResult())
                    if tail.get("text"):
                        phrase_results.append(tail)
                    preview = " ".join(row["text"] for row in phrase_results).strip()
                    words = [word for row in phrase_results for word in row.get("result", [])]
                    pcm = bytes(recording)
                    contains_speech = bool(preview) or has_signal
                    self.command_started_at = recognized_start if recognized_start is not None else now
                    generation = self._listen_generation
                    armed = bool(deadline)
                    direct = direct_mode()
                    self._transcribing.set()
                    reset_phrase()
                    if not contains_speech or len(pcm) < rate // 2:
                        self._transcribing.clear()
                        continue
                    on_state("transcribing", "Understanding one command - please wait")
                    try:
                        from conversation import answer
                        from command_text import prepare_command
                        short_reply = answer(prepare_command(preview))
                        # Clear short yes/no answers do not need slow Whisper
                        # decoding. Never constrain a recognizer to invent yes.
                        if (self._confirmation.is_set() and short_reply is not None and words
                                and all(word.get("conf", 0) >= 0.9 for word in words)
                                and len(words) <= 4):
                            text = preview
                        else:
                            text = self._command_transcriber.transcribe(
                                pcm, rate, self.settings.speech_vocabulary,
                                ("play " + preview) if self._media_reply.is_set() else preview)
                    except Exception:
                        self._transcribing.clear()
                        logger.exception("Command transcription failed")
                        on_quality("Could not transcribe - speak again after Ready")
                        self.pause_listening()
                        continue
                    finally:
                        clear_audio()
                        overflow.clear()
                    if (stopped.is_set() or self._closed.is_set() or self._busy.is_set()
                            or generation != self._listen_generation):
                        self._transcribing.clear()
                        continue
                    if not text:
                        self._transcribing.clear()
                        on_quality("No clear command - speak again after Ready")
                        self.pause_listening()
                        continue
                    on_transcript(text, True)
                    wake = WAKE.match(text)
                    if wake:
                        self._sleeping.clear()
                        text = text[wake.end():].strip()
                    elif not armed and not (direct and direct_mode()):
                        self._transcribing.clear()
                        on_state("standby", 'Heard only - say "Hey Jarvis" first, or activate the JARVIS window')
                        self.pause_listening()
                        continue
                    if text.casefold().strip(" .?!") in ("go to sleep", "stand by", "standby", "stop listening"):
                        deadline = 0.0
                        self.disarm()
                        self._sleeping.set()
                        self._transcribing.clear()
                        self.speak("Standing by. Say Hey Jarvis when you need me.")
                        self.pause_listening()
                        continue
                    if not text:
                        self._transcribing.clear()
                        self.speak("Yes. Wait for Ready, then tell me your command.")
                        self.arm_command()
                        self.pause_listening()
                        deadline = 0.0
                        continue
                    from command_text import prepare_command
                    from spoken_commands import normalize_spoken_command
                    command = normalize_spoken_command(prepare_command(text))
                    on_partial(command)
                    with self._thread_lock:
                        if generation != self._listen_generation or stopped.is_set() or self._closed.is_set():
                            self._transcribing.clear()
                            continue
                        self._busy.set()
                        self._transcribing.clear()
                        deadline = 0.0
                        on_state("processing", "Command accepted - working")
                        on_command(command)
        except (OSError, ValueError, sd.PortAudioError) as exc:
            logger.exception("Microphone capture failed")
            raise VoiceUnavailable("Microphone unavailable. Choose an input in Configuration and allow access in Windows.") from exc
        finally:
            self._transcribing.clear()
            self._capturing.clear()
            on_level(0.0)

    def _caption(self, state, text=""):
        callback = self.caption_callback
        if callback is not None:
            try:
                callback(state, text)
            except Exception:
                logger.debug("Caption receiver unavailable", exc_info=True)

    def speak(self, text):
        if not self.settings.speak_responses or not text or self._closed.is_set():
            return
        clean = re.sub(r"https?://\S+", "the linked address", str(text))
        clean = clean.replace("JARVIS", "Jarvis").replace("#", "number ")
        with self._thread_lock:
            if self._closed.is_set():
                return
            try:
                self._speech_queue.put_nowait(clean[:1600])
            except queue.Full:
                return
            if self._speech_thread is None or not self._speech_thread.is_alive():
                self._speech_thread = threading.Thread(target=self._speech_loop, name="jarvis-neural-voice", daemon=True)
                self._speech_thread.start()

    def _clear_speech_queue(self):
        while True:
            try:
                self._speech_queue.get_nowait()
            except queue.Empty:
                return

    def stop_speech(self):
        with self._thread_lock:
            self._speech_stop.set()
            self._quiet_until = time.monotonic() + self.listening_gap
            self._clear_speech_queue()
            self._caption("stopped")
            try:
                import sounddevice as sd
                sd.stop()
            except Exception:
                logger.debug("No active neural playback to stop", exc_info=True)

    def _speech_loop(self):
        engine = system_voice = com = None
        try:
            self.voice_name = "Loading voice"
            from voice_assets import voice_path
            try:
                from native_runtime import prepare_native_runtime
                runtime_error = prepare_native_runtime()
                if runtime_error:
                    raise VoiceUnavailable(runtime_error)
                from piper import PiperVoice
                engine = PiperVoice.load(str(voice_path()), use_cuda=False)
                self.voice_name = "Alan / British English"
                self.last_error = ""
            except Exception:
                logger.exception("Downloaded voice could not load; using Windows speech")
                self.last_error = "Alan voice unavailable. Using Windows speech. Close JARVIS and run Repair JARVIS.cmd."
                try:
                    import pythoncom
                    pythoncom.CoInitialize()
                    com = pythoncom
                except ImportError:
                    pass
                import pyttsx3
                system_voice = pyttsx3.init()
                self.voice_name = "Windows system voice"
                for voice in system_voice.getProperty("voices"):
                    if "david" in voice.name.lower() or "george" in voice.name.lower():
                        system_voice.setProperty("voice", voice.id)
                        break
            while not self._closed.is_set():
                with self._thread_lock:
                    try:
                        text = self._speech_queue.get_nowait()
                    except queue.Empty:
                        text = None
                    if text is not None and self.settings.speak_responses and not self._closed.is_set():
                        self._speech_stop.clear()
                        self._speaking = True
                    else:
                        text = None
                if text is None:
                    self._closed.wait(0.05)
                    continue
                caption_state = "finished"
                try:
                    if engine is not None:
                        self._speak_neural(engine, text)
                    else:
                        for sentence in self._sentences(text):
                            if self._closed.is_set() or self._speech_stop.is_set():
                                break
                            self._caption("speaking", sentence)
                            self._speak_system(system_voice, sentence)
                except Exception:
                    logger.exception("Speech playback failed")
                    caption_state = "error"
                    self.last_error = "Speaker playback failed. Check your Windows output device."
                    self._caption("error", self.last_error)
                finally:
                    self._caption("stopped" if self._speech_stop.is_set() else caption_state)
                    with self._thread_lock:
                        self._quiet_until = time.monotonic() + self.listening_gap
                        self._speaking = False
        except Exception:
            logger.exception("Speech output could not initialize")
            self.voice_name = "Speech unavailable"
            self.last_error = "Speech output is unavailable. Close JARVIS and run Repair JARVIS.cmd."
        finally:
            if system_voice is not None:
                try:
                    system_voice.stop()
                except Exception:
                    logger.debug("System voice cleanup failed", exc_info=True)
            if com is not None:
                com.CoUninitialize()
            with self._thread_lock:
                self._quiet_until = time.monotonic() + self.listening_gap
                self._speaking = False
                self._clear_speech_queue()
                self._speech_thread = None

    def _speak_system(self, engine, text):
        if self._closed.is_set() or self._speech_stop.is_set():
            return
        engine.setProperty("rate", self.settings.speech_rate)
        engine.say(text)
        # Keep COM callbacks and cancellation on the speech thread.
        engine.startLoop(False)
        try:
            while not self._closed.is_set() and not self._speech_stop.is_set():
                engine.iterate()
                if not engine.isBusy():
                    break
                self._speech_stop.wait(0.02)
        finally:
            if self._closed.is_set() or self._speech_stop.is_set():
                engine.stop()
            engine.endLoop()

    @staticmethod
    def _sentences(text):
        # Caption-sized chunks also make long replies easier to interrupt.
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
            words = sentence.split()
            while words:
                chunk, words = words[:24], words[24:]
                yield " ".join(chunk)

    def _speak_neural(self, engine, text):
        import io
        import wave
        import numpy as np
        import sounddevice as sd
        from piper import SynthesisConfig
        config = SynthesisConfig(length_scale=175 / max(100, self.settings.speech_rate))
        for sentence in self._sentences(text):
            if self._closed.is_set() or self._speech_stop.is_set():
                return
            if not sentence.strip():
                continue
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav:
                engine.synthesize_wav(sentence, wav, syn_config=config)
            buffer.seek(0)
            with wave.open(buffer, "rb") as wav:
                samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16)
                samples = samples.reshape(-1, wav.getnchannels())
                rate = wav.getframerate()
            with self._thread_lock:
                if self._closed.is_set() or self._speech_stop.is_set():
                    return
                self._caption("speaking", sentence)
                sd.play(samples, samplerate=rate)
            sd.wait()

    def close(self):
        self._closed.set()
        self.disarm()
        self.stop_speech()
