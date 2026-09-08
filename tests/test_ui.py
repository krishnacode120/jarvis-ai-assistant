import tempfile
import time
import threading
from dataclasses import replace
import unittest
from unittest.mock import MagicMock, patch

from native_runtime import prepare_native_runtime
prepare_native_runtime()

from PyQt5.QtCore import Qt, QPoint, QRect
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

from app_state import Store
from command_processor import CommandProcessor
from system_monitor import SystemMonitor
from ui_workspace import JARVISWindow


class UITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(self.temp.name)
        self.store.save_settings(replace(self.store.settings(), auto_listen=False, speak_responses=False))
        self.voice = MagicMock()
        self.voice.available.return_value = False
        self.voice.is_speaking = False
        self.voice.last_error = ""
        self.voice.listen_generation = 0
        self.voice.voice_name = "Test voice"
        self.voice.recognition_name = "Test recognition"
        self.voice.listen_forever.side_effect = lambda stopped, *_: stopped.wait(4)
        self.actions = MagicMock()
        self.actions.new_tab.return_value = "Opened a tab"
        self.window = JARVISWindow(self.voice, CommandProcessor(self.store, self.actions), SystemMonitor())
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window._force_quit = True
        self.window.close()
        self.wait_idle(voice=True)
        self.window.deleteLater()
        self.app.processEvents()
        self.temp.cleanup()

    def wait_idle(self, voice=False):
        deadline = time.monotonic() + 4
        while (self.window.worker is not None or (voice and self.window.voice_worker is not None)) and time.monotonic() < deadline:
            QTest.qWait(20)
        self.assertIsNone(self.window.worker, "Worker did not finish")
        if voice:
            self.assertIsNone(self.window.voice_worker, "Microphone worker did not finish")

    def test_typed_command_and_safe_html(self):
        self.window.command_input.setText("Take a note <b>Hello World</b>")
        QTest.keyClick(self.window.command_input, Qt.Key_Return)
        self.wait_idle()
        self.assertEqual(self.store.notes()[0]["text"], "<b>Hello World</b>")
        self.assertIn("<b>Hello World</b>", self.window.chat.toPlainText())
        self.assertTrue(self.window.send_button.isEnabled())

    def test_tasks_notes_and_settings_controls(self):
        self.window.nav.setCurrentIndex(1)
        self.window.task_input.setText("Review launch checklist")
        self.window._add_task()
        self.window.task_list.item(0).setCheckState(Qt.Checked)
        self.assertEqual(self.store.tasks()[0]["done"], 1)
        self.window.note_input.setText("A fresh idea")
        self.window._add_note()
        self.assertEqual(len(self.store.notes()), 1)
        self.window.nav.setCurrentIndex(4)
        self.window.city_input.setText("Mumbai")
        self.window._save_settings()
        self.assertEqual(self.store.settings().weather_city, "Mumbai")

    def test_catalog_filters_and_inserts_without_execution(self):
        self.window._filter_commands("timer")
        visible = [r for r in range(self.window.command_table.rowCount()) if not self.window.command_table.isRowHidden(r)]
        self.assertGreater(len(visible), 0)
        self.assertLess(len(visible), self.window.command_table.rowCount())
        self.window.command_table.selectRow(visible[0])
        self.window._use_selected_command()
        self.assertIn("timer", self.window.command_input.text().lower())
        self.assertEqual(self.store.history(), [])

    def test_voice_result_runs_as_a_command(self):
        self.window._listen()
        self.voice.arm_command.assert_called()
        self.window._voice_command("Add task Test microphone flow")
        self.wait_idle()
        self.assertEqual(self.store.tasks()[0]["text"], "Test microphone flow")

    def test_muted_voice_never_executes_late_result(self):
        self.window._listen()
        self.window._toggle_voice()
        self.window._voice_command("shutdown computer")
        self.wait_idle(voice=True)
        self.assertIsNone(self.window.cp.pending)
        self.assertEqual(self.store.history(), [])

    def test_close_during_voice_keeps_worker_alive_until_finished(self):
        self.window._listen()
        worker = self.window.voice_worker
        self.window.close()
        self.assertTrue(worker.stopped.is_set())
        self.window._voice_command("open Chrome")
        self.wait_idle(voice=True)
        self.actions.open_application.assert_not_called()
        self.assertFalse(self.window.isVisible())

    def test_cancelled_queued_transcript_never_executes(self):
        self.window._listen()
        self.window._cancel()
        self.voice.listen_generation = 2
        self.window._voice_command("shutdown computer", 1)
        self.assertEqual(self.store.history(), [])
        self.assertIsNone(self.window.cp.pending)

    def test_escape_disarms_voice(self):
        self.window._cancel()
        self.voice.disarm.assert_called()
        self.voice.stop_speech.assert_called()

    def test_voice_preferences_and_focus_gate(self):
        self.window.direct_check.setChecked(False)
        self.window.gap_spin.setValue(5)
        self.window._save_settings()
        self.assertFalse(self.store.settings().direct_listening)
        self.assertEqual(self.store.settings().command_gap_seconds, 5)
        self.voice.allow_direct_commands.assert_called_with(False)
        self.window.direct_check.setChecked(True)
        with patch.object(self.window, "isActiveWindow", return_value=True):
            self.window._save_settings()
        self.voice.allow_direct_commands.assert_called_with(True)
        with patch.object(self.window, "isActiveWindow", return_value=False):
            self.window._update_direct_listening()
        self.voice.allow_direct_commands.assert_called_with(False)

    def test_voice_error_exposes_keyboard_backup(self):
        self.window._voice_problem("Test microphone unavailable")
        self.assertFalse(self.window.keyboard_panel.isHidden())
        self.assertIn("Test microphone unavailable", self.window.chat.toPlainText())

    def test_subtitles_are_plain_text_and_persist_across_tabs(self):
        self.window._voice_transcript("<b>Hello</b>", True)
        self.window.nav.setCurrentIndex(1)
        self.assertEqual(self.window.subtitles.bodies["you"].toPlainText(), "<b>Hello</b>")
        self.window._toggle_subtitles(False)
        self.assertFalse(self.store.settings().subtitles_enabled)
        self.assertTrue(self.window.subtitles.isHidden())

    def test_polite_window_action_transfers_focus(self):
        with patch.object(self.window, "showMinimized") as minimize:
            self.window._submit("Could you open new tab please?")
            self.wait_idle()
        minimize.assert_called_once()
        self.actions.new_tab.assert_called_once()

    def test_confirmation_ui(self):
        self.window._submit("shutdown computer")
        self.wait_idle()
        self.assertFalse(self.window.confirm_bar.isHidden())
        self.actions.shutdown_computer.assert_not_called()
        self.window._submit("cancel")
        self.wait_idle()
        self.assertTrue(self.window.confirm_bar.isHidden())

    def test_reminder_delivery_updates_ui_without_external_effects(self):
        self.store.schedule("Stretch now", 1)
        with self.store.connect() as db:
            db.execute("UPDATE reminders SET due=0")
        with patch.object(QApplication, "beep"), patch.object(self.window.tray, "showMessage"):
            self.window._tick()
        self.assertIn("Reminder: Stretch now", self.window.chat.toPlainText())
        self.assertEqual(self.store.reminders(), [])

    def test_primary_controls_fit_normal_and_compact_windows(self):
        self.window._focus_command()
        for width, height in ((1220, 860), (980, 680)):
            self.window.resize(width, height)
            self.app.processEvents()
            self.app.processEvents()
            viewport = self.window.pages.parentWidget()
            for control in (self.window.listen_button, self.window.send_button):
                bounds = QRect(control.mapTo(viewport, QPoint(0, 0)), control.size())
                self.assertTrue(viewport.rect().contains(bounds),
                                f"{control.text()} outside viewport at {width}x{height}: {bounds}")

    def test_pages_fit_supported_window_sizes(self):
        for width, height in ((1220, 820), (980, 680)):
            self.window.resize(width, height)
            for index in range(5):
                self.window.nav.setCurrentIndex(index)
                self.app.processEvents()
                self.assertFalse(self.window.grab().isNull())
                self.assertLessEqual(self.window.width(), width)


if __name__ == "__main__":
    unittest.main()
