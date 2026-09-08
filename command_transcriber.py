"""Final English command transcription with local multilingual Whisper."""
import os
import re


def repetitive_transcript(text):
    """Reject decoder loops, including repeated words separated by punctuation."""
    words = re.findall(r"[a-z0-9']+", text.casefold())
    for size in range(1, 5):
        for start in range(len(words) - size * 4 + 1):
            phrase = words[start:start + size]
            if all(words[start + repeat * size:start + (repeat + 1) * size] == phrase
                   for repeat in range(1, 4)):
                return True
    return False


class CommandTranscriber:
    def __init__(self):
        from faster_whisper import WhisperModel
        from voice_assets import command_model_path, command_model_ready
        if not command_model_ready():
            raise RuntimeError("Command speech model is missing. Close JARVIS and run Enable Voice.cmd.")
        self.model = WhisperModel(
            str(command_model_path()), device="cpu", compute_type="int8",
            cpu_threads=max(1, min(4, os.cpu_count() or 2)), num_workers=1,
            local_files_only=True,
        )

    def transcribe(self, pcm, sample_rate, vocabulary="", preview=""):
        if not pcm:
            return ""
        import io
        import wave
        import numpy as np
        from faster_whisper.audio import decode_audio

        recording = io.BytesIO()
        with wave.open(recording, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            output.writeframes(pcm)
        recording.seek(0)
        audio = decode_audio(recording, sampling_rate=16000)
        if not audio.size:
            return ""
        # Remove DC offset, then gently lift quiet speech with peak headroom.
        # A bounded gain cannot fix clipping or replace a better microphone.
        audio = audio - np.mean(audio)
        peak = float(np.max(np.abs(audio)))
        if peak < 0.001:
            return ""
        width = 320
        frames = audio[:audio.size // width * width].reshape(-1, width)
        rms = float(np.percentile(np.sqrt(np.mean(frames * frames, axis=1)), 90)) if frames.size else peak
        gain = min(3.0, 0.08 / max(rms, 0.001), 0.95 / peak)
        audio = np.asarray(audio * gain, dtype=np.float32)
        # Hints are limited to saved names and media utterances. They never
        # contain generic command lists or determine an action on their own.
        names = [name.strip()[:50] for name in vocabulary.split(",") if name.strip()][:8]
        hints = ", ".join(names) if re.search(r"\b(play|song|music|youtube|listen)\b", preview, re.I) else None
        segments, _ = self.model.transcribe(
            audio, language="en", beam_size=5, best_of=1, temperature=0.0,
            condition_on_previous_text=False, vad_filter=True,
            vad_parameters={"threshold": 0.4, "min_speech_duration_ms": 100,
                            "min_silence_duration_ms": 1000, "speech_pad_ms": 400},
            hotwords=hints or None, max_new_tokens=128, repetition_penalty=1.1,
        )
        parts = []
        for segment in segments:
            if (segment.avg_logprob <= -1.0 or segment.compression_ratio > 2.4
                    or (segment.no_speech_prob >= 0.8 and segment.avg_logprob < -0.4)):
                return ""
            parts.append(segment.text.strip())
        text = " ".join(parts).strip()
        duration = len(pcm) / (sample_rate * 2)
        word_count = len(re.findall(r"\b\w+\b", text))
        if repetitive_transcript(text) or word_count > max(12, int(duration * 5)):
            return ""
        return text
