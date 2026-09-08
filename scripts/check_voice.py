"""Check local speech models using generated audio, without a microphone or playback.

Run from the project: .venv/Scripts/python.exe scripts/check_voice.py
"""
from pathlib import Path
import sys
import io
import json
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native_runtime import prepare_native_runtime


def main():
    error = prepare_native_runtime()
    if error:
        raise RuntimeError(error)
    from voice_assets import voice_path, recognition_path, assets_ready
    from app_state import Store
    from command_transcriber import CommandTranscriber
    from piper import PiperVoice
    from vosk import Model, KaldiRecognizer, SetLogLevel
    from command_text import prepare_command
    from spoken_commands import normalize_spoken_command
    profile = Store().settings().recognition_profile
    if not assets_ready(profile):
        raise RuntimeError('Speech files are incomplete. Run Enable Voice.cmd.')
    speaker = PiperVoice.load(str(voice_path()), use_cuda=False)
    transcription = CommandTranscriber()
    SetLogLevel(-1)
    recognition = Model(str(recognition_path(profile)))
    for phrase, expected in (
        ('Hey Jarvis, set a timer for five minutes.', 'set a timer for 5 minutes'),
        ('Hey Jarvis, open Chrome.', 'open Chrome'),
    ):
        recording = io.BytesIO()
        with wave.open(recording, 'wb') as output:
            speaker.synthesize_wav(phrase, output)
        recording.seek(0)
        with wave.open(recording, 'rb') as audio:
            rate = audio.getframerate()
            pcm = audio.readframes(audio.getnframes())
        recognizer = KaldiRecognizer(recognition, rate)
        recognizer.AcceptWaveform(pcm)
        print('Live caption:', json.loads(recognizer.FinalResult()).get('text', ''))
        heard = transcription.transcribe(pcm, rate)
        command = normalize_spoken_command(prepare_command(heard))
        print('Command:', command)
        if command.casefold() != expected.casefold():
            raise RuntimeError(f'Expected {expected!r}, received {command!r}')
    print('PASS: Alan synthesis, Vosk recognition, Whisper transcription, and command normalization.')
    print('No microphone recording, speaker playback, or desktop actions were performed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
