"""Final command transcription with a local, CPU-only Whisper model."""
import io
import os
import wave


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
            hotwords="Jarvis, Chrome, Notepad, YouTube, GitHub, Tokyo, Japan",
        )
        # VAD and confidence filtering avoid turning silence into an action.
        return " ".join(segment.text.strip() for segment in segments
                        if segment.no_speech_prob < 0.6 and segment.avg_logprob > -1.0).strip()
