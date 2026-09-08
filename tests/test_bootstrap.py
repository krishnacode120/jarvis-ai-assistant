import contextlib
import hashlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bootstrap


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = Path(self.temp.name)
        executable = self.env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        executable.parent.mkdir()
        executable.touch()
        digest = hashlib.sha256((bootstrap.ROOT / "requirements.txt").read_bytes()).hexdigest()
        (self.env / "jarvis-requirements.sha256").write_text(digest)
        voice_digest = hashlib.sha256((bootstrap.ROOT / "requirements-voice.txt").read_bytes()).hexdigest()
        (self.env / "jarvis-voice.sha256").write_text(voice_digest)
        self.enterContext(patch("voice_assets.assets_ready", return_value=True))
        self.enterContext(patch.dict(os.environ, {"JARVIS_DATA_DIR": str(self.env / "profile")}))
        env_patch = patch.object(bootstrap, "ENV", self.env)
        env_patch.start()
        self.addCleanup(env_patch.stop)
        self.capture = contextlib.redirect_stdout(io.StringIO())
        self.capture.__enter__()
        self.addCleanup(self.capture.__exit__, None, None, None)

    def test_second_start_skips_pip_and_venv_creation(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run") as run, patch("bootstrap.venv.EnvBuilder") as builder:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--setup-only"]), 0)
            run.assert_not_called()
            builder.assert_not_called()

    def test_repair_reinstalls_even_when_metadata_looks_ready(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run") as run:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--repair", "--setup-only"]), 0)
            self.assertIn("--force-reinstall", run.call_args_list[0].args[0])

    def test_voice_install_is_separate(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run") as run:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--voice"]), 0)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertTrue(any(command[-1] == bootstrap.ROOT / "requirements-voice.txt" for command in commands))
            self.assertTrue(any(bootstrap.ROOT / "voice_assets.py" in command for command in commands))
            self.assertFalse(any(command[-1] == bootstrap.ROOT / "requirements.txt" for command in commands))

    def test_failed_install_reports_nonzero(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run", side_effect=subprocess.CalledProcessError(1, "pip")):
            check.return_value.returncode = 1
            self.assertEqual(bootstrap.main(["--setup-only"]), 1)

    def test_missing_models_do_not_reinstall_packages(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run") as run, \
                patch("voice_assets.assets_ready", return_value=False):
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--setup-only"]), 0)
            self.assertEqual(len(run.call_args_list), 1)
            self.assertIn(bootstrap.ROOT / "voice_assets.py", run.call_args.args[0])

    def test_voice_failure_launches_keyboard_mode(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.setup_voice", side_effect=OSError("offline")), \
                patch("bootstrap.subprocess.Popen") as launch:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main([]), 0)
            self.assertIn("--no-voice", launch.call_args.args[0])

    def test_explicit_voice_failure_is_reported(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.setup_voice", side_effect=OSError("offline")):
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--voice"]), 1)

    def test_text_setup_skips_all_voice_downloads(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.setup_voice") as voice:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--text", "--setup-only"]), 0)
            voice.assert_not_called()

    def test_diagnostics_never_install_or_launch(self):
        with patch("bootstrap.subprocess.run") as check, patch("bootstrap.run") as run, \
                patch("bootstrap.subprocess.Popen") as launch:
            check.return_value.returncode = 0
            self.assertEqual(bootstrap.main(["--diagnose"]), 0)
            self.assertEqual(check.call_count, 1)
            self.assertIn("--diagnose", check.call_args.args[0])
            run.assert_not_called()
            launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
