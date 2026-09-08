import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import automation_tasks as actions


class FileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.other = self.root / "destination"
        self.other.mkdir()
        patcher = patch.object(actions, "_resolve_folder", side_effect=lambda loc: str(self.other if loc == "downloads" else self.root))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_path_traversal_and_reserved_names_rejected(self):
        for name in ("../outside.txt", r"..\outside.txt", r"C:\outside.txt", "..", "NUL.txt", "CON", "x:stream", "bad.", "trailing "):
            with self.subTest(name=name), self.assertRaises(ValueError):
                actions._file_path("desktop", name)

    def test_create_does_not_overwrite(self):
        target = self.root / "Ideas.txt"
        target.write_text("Keep this")
        self.assertIn("kept", actions.create_notes_file("Ideas"))
        self.assertEqual(target.read_text(), "Keep this")

    def test_move_does_not_overwrite(self):
        (self.root / "Ideas.txt").write_text("A")
        (self.other / "Ideas.txt").write_text("B")
        self.assertIn("Nothing was replaced", actions.move_file("Ideas.txt", "desktop", "downloads"))
        self.assertEqual((self.other / "Ideas.txt").read_text(), "B")
        self.assertTrue((self.root / "Ideas.txt").exists())

    def test_rename_does_not_overwrite(self):
        (self.root / "A.txt").write_text("A")
        (self.root / "B.txt").write_text("B")
        actions.rename_file("A.txt", "B.txt")
        self.assertEqual((self.root / "B.txt").read_text(), "B")

    def test_recycle_missing_file_does_not_fall_back(self):
        (self.root / "A.txt").write_text("A")
        with patch("send2trash.send2trash") as recycle:
            actions.delete_file("A.txt", "downloads")
            recycle.assert_not_called()

    def test_recycle_never_permanently_deletes(self):
        path = self.root / "A.txt"
        path.write_text("A")
        with patch("send2trash.send2trash") as recycle:
            actions.delete_file("A.txt")
            recycle.assert_called_once_with(str(path))
            self.assertTrue(path.exists())
        with patch.dict("sys.modules", {"send2trash": None}):
            self.assertIn("missing", actions.delete_file("A.txt"))
            self.assertTrue(path.exists())


class NetworkActionTests(unittest.TestCase):
    def test_search_query_is_encoded(self):
        query = "C++ & Python #1"
        with patch.object(actions.webbrowser, "open") as browser:
            actions.search_google(query)
            parsed = urlparse(browser.call_args.args[0])
            self.assertEqual(parse_qs(parsed.query)["q"], [query])

    def test_whatsapp_opens_draft_only(self):
        with patch.object(actions.webbrowser, "open") as browser:
            response = actions.send_whatsapp("+919876543210", "Hello & Goodbye")
            self.assertIn("draft", response)
            self.assertIn("Review", response)
            self.assertEqual(parse_qs(urlparse(browser.call_args.args[0]).query)["text"], ["Hello & Goodbye"])

    def test_website_protocol_restricted(self):
        with patch.object(actions.webbrowser, "open") as browser:
            for url in ("file:///C:/Windows", "javascript://alert", "https://", "https://user:pass@example.com"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    actions.open_website(url)
            browser.assert_not_called()

    def test_unknown_app_does_not_match_substring(self):
        with patch.object(actions, "_run") as launch:
            self.assertIn("don't know", actions.open_application("notepad malicious argument"))
            launch.assert_not_called()


class VoiceTests(unittest.TestCase):
    def test_constructor_does_not_touch_microphone(self):
        from app_state import Settings
        from voice_engine import VoiceEngine
        with patch.dict("sys.modules", {"vosk": None, "sounddevice": None, "pyttsx3": None}):
            voice = VoiceEngine(Settings(speak_responses=False))
            self.assertIsNone(voice._recognition_model)
            self.assertIsNone(voice._command_transcriber)
            voice.speak("Speech is disabled")
            self.assertIsNone(voice._speech_thread)
            voice.close()

    def test_missing_voice_is_actionable(self):
        import threading
        from voice_engine import VoiceEngine, VoiceUnavailable
        voice = VoiceEngine()
        with patch.object(voice, "available", return_value=False), self.assertRaisesRegex(VoiceUnavailable, "Enable Voice"):
            voice.listen_forever(threading.Event(), lambda *_: None, lambda *_: None,
                                 lambda *_: None, lambda *_: None)


class AITests(unittest.TestCase):
    def test_ai_is_opt_in_and_never_executes_response(self):
        from ai_client import ask_local
        with patch("ai_client.requests.Session") as session:
            self.assertIn("Settings", ask_local("Hello", ""))
            session.assert_not_called()
            reply = session.return_value.__enter__.return_value.post.return_value
            reply.status_code = 200
            reply.json.return_value = {"message": {"content": "shutdown computer"}}
            self.assertEqual(ask_local("Hello", "my-model"), "shutdown computer")
            args = session.return_value.__enter__.return_value.post.call_args
            self.assertEqual(args.args[0], "http://127.0.0.1:11434/api/chat")
            self.assertFalse(args.kwargs["json"]["stream"])


if __name__ == "__main__":
    unittest.main()
