"""Final command transcription with a local, CPU-only Whisper model."""
import io
import os
import re
import wave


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

    def transcribe(self, pcm, sample_rate):
        if not pcm:
            return ""
        recording = io.BytesIO()
        with wave.open(recording, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            output.writeframes(pcm)
        recording.seek(0)
        segments, _ = self.model.transcribe(
            recording, language="en", beam_size=5, best_of=1, temperature=0.0,
            condition_on_previous_text=False, vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 300},
            # A fixed app-name prompt can be hallucinated on short/noisy audio.
            # Bound decoding so a failed utterance cannot produce a long loop.
            max_new_tokens=128, repetition_penalty=1.1,
        )
        parts = []
        for segment in segments:
            if (segment.no_speech_prob >= 0.6 or segment.avg_logprob <= -1.0
                    or segment.compression_ratio > 2.4):
                # Do not execute a fragment when any segment is unreliable.
                return ""
            parts.append(segment.text.strip())
        text = " ".join(parts).strip()
        duration = len(pcm) / (sample_rate * 2)
        word_count = len(re.findall(r"\b\w+\b", text))
        if repetitive_transcript(text) or word_count > max(12, int(duration * 5)):
            return ""
        return text
