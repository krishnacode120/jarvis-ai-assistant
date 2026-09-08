"""Regression coverage for speech assets, command normalization, and capture lifecycle."""
import io
import json
import tempfile
import threading
import unittest
import zipfile
from array import array
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app_state import Settings
from command_text import prepare_command
from spoken_commands import normalize_spoken_command
from voice_engine import VoiceEngine
import voice_assets


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.enterContext(patch('voice_assets.model_directory', return_value=self.directory))

    def test_command_model_downloads_text_vocabulary_and_skips_existing_files(self):
        requested = []
        def download(url, target):
            requested.append(url)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'model data')
        with patch('voice_assets.download', side_effect=download):
            voice_assets.install_command_model()
            self.assertTrue(voice_assets.command_model_ready())
            self.assertTrue(any(url.endswith('/vocabulary.txt') for url in requested))
            self.assertFalse(any(url.endswith('/vocabulary.json') for url in requested))
            voice_assets.install_command_model()
            self.assertEqual(len(requested), 4)

    def test_interrupted_download_preserves_existing_file(self):
        target = self.directory / 'voice.onnx'
        target.write_bytes(b'working model')
        response = MagicMock()
        response.headers = {'Content-Length': '100'}
        response.__enter__.return_value = response
        response.read.side_effect = [b'partial', b'']
        with patch('voice_assets.urllib.request.urlopen', return_value=response):
            with self.assertRaisesRegex(OSError, 'Incomplete'):
                voice_assets.download('https://example.org/model', target)
        self.assertEqual(target.read_bytes(), b'working model')
        self.assertFalse(target.with_name('voice.onnx.part').exists())

    def test_archive_cannot_escape_model_directory(self):
        def download(url, target):
            with zipfile.ZipFile(target, 'w') as archive:
                archive.writestr('../outside.txt', 'unexpected')
        with patch('voice_assets.download', side_effect=download):
            with self.assertRaisesRegex(ValueError, 'Unexpected path'):
                voice_assets.install_recognition()
        self.assertFalse((self.directory / 'outside.txt').exists())

    def test_invalid_voice_config_is_not_ready(self):
        path = voice_assets.voice_path()
        path.write_bytes(b'voice')
        path.with_suffix('.onnx.json').write_text('{invalid')
        self.assertFalse(voice_assets.voice_ready())


class SpeechTextTests(unittest.TestCase):
    def test_spoken_durations_and_alarm(self):
        for original, expected in (
            ('set a timer for one hour and thirty minutes', 'set a timer for 1 hour and 30 minutes'),
            ('set alarm for seven thirty am', 'set alarm for 7:30 am'),
            ('set alarm for seven oh five pm', 'set alarm for 7:05 pm'),
            ('random number between one and twenty', 'random number between 1 and 20'),
            ('calculate twenty five plus five', 'calculate 25 plus 5'),
        ):
            with self.subTest(original=original):
                self.assertEqual(normalize_spoken_command(original), expected)

    def test_dictated_content_keeps_numbers_and_punctuation(self):
        for text in ('take a note Twenty One Pilots!', 'type One, two, three.', 'search One Direction'):
            self.assertEqual(normalize_spoken_command(prepare_command(text)), text)
        self.assertEqual(normalize_spoken_command('remind me in five minutes to Read chapter twenty one.'),
                         'remind me in 5 minutes to Read chapter twenty one.')


class CaptureTests(unittest.TestCase):
    def capture(self, text, *, armed=False, direct=False, cancel=False):
        voice = VoiceEngine(Settings(speak_responses=False, direct_listening=True))
        voice._recognition_model = object()
        voice._recognition_profile = voice.settings.recognition_profile
        voice.allow_direct_commands(direct)
        if armed:
            voice.arm_command()
        stopped = threading.Event()
        commands = []
        captions = []
        stream_callback = None
        injected = False
        class Stream:
            def __init__(inner, **kwargs):
                nonlocal stream_callback
                stream_callback = kwargs['callback']
            def __enter__(inner):
                return inner
            def __exit__(inner, *args):
                pass
        device = SimpleNamespace(query_devices=lambda *_: {'default_samplerate': 8000},
                                 RawInputStream=Stream, PortAudioError=RuntimeError)
        recognizer = MagicMock()
        recognizer.AcceptWaveform.return_value = True
        recognizer.Result.return_value = json.dumps({'text': 'speech'})
        vosk = SimpleNamespace(Model=MagicMock(), KaldiRecognizer=lambda *_: recognizer,
                               SetLogLevel=lambda *_: None)
        def transcribe(*_):
            if cancel:
                voice.disarm()
                stopped.set()
            return text
        voice._command_transcriber = SimpleNamespace(transcribe=transcribe)
        def state(mode, hint):
            nonlocal injected
            desired = 'listening' if armed or direct else 'standby'
            if mode == desired and not injected:
                injected = True
                stream_callback(array('h', [2000] * 2400).tobytes(), 2400, None, None)
            if hint.startswith('Heard only'):
                stopped.set()
        def accept(command):
            commands.append(command)
            stopped.set()
        watchdog = threading.Timer(2, stopped.set)
        watchdog.start()
        try:
            with patch.object(voice, 'available', return_value=True), \
                    patch('voice_assets.recognition_ready', return_value=True), \
                    patch.dict('sys.modules', {'sounddevice': device, 'vosk': vosk}):
                voice.listen_forever(stopped, accept, state, lambda *_: None, lambda *_: None,
                                     lambda text, final: captions.append(text))
        finally:
            watchdog.cancel()
        return commands, captions

    def test_addressed_speech_is_normalized(self):
        commands, _ = self.capture('Hey Jarvis, set a timer for five minutes.')
        self.assertEqual(commands, ['set a timer for 5 minutes'])

    def test_background_speech_is_captioned_without_execution(self):
        commands, captions = self.capture('open Chrome')
        self.assertEqual(commands, [])
        self.assertEqual(captions, ['open Chrome'])

    def test_speak_now_accepts_one_command_without_wake_phrase(self):
        self.assertEqual(self.capture('open Chrome', armed=True)[0], ['open Chrome'])

    def test_direct_mode_accepts_only_when_allowed(self):
        self.assertEqual(self.capture('open Chrome', direct=True)[0], ['open Chrome'])

    def test_disarming_during_transcription_discards_result(self):
        self.assertEqual(self.capture('Hey Jarvis, shutdown computer', cancel=True)[0], [])

    def test_system_speech_stop_reaches_engine(self):
        voice = VoiceEngine()
        engine = MagicMock()
        engine.iterate.side_effect = voice._speech_stop.set
        voice._speak_system(engine, 'Test reply')
        engine.stop.assert_called_once()
        engine.endLoop.assert_called_once()


if __name__ == '__main__':
    unittest.main()
