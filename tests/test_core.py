import csv
import datetime as dt
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import MagicMock, patch

from app_state import Settings, Store
from command_catalog import COMMANDS, EXACT
from command_processor import CommandProcessor, duration
from safe_math import evaluate


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(self.temp.name)


class CommandTests(StoreCase):
    def setUp(self):
        super().setUp()
        self.actions = MagicMock()
        for name in set(EXACT.values()) | {"open_application", "open_folder", "search_google", "delete_file",
                                          "search_youtube", "close_application", "copy_to_clipboard",
                                          "send_whatsapp", "send_email_via_gmail", "roll_dice", "convert_units"}:
            getattr(self.actions, name).return_value = "Done"
        self.cp = CommandProcessor(self.store, self.actions)

    def test_cancel_shutdown_never_schedules_shutdown(self):
        self.assertEqual(self.cp.process("cancel shutdown")[1], "cancel_shutdown")
        self.actions.cancel_shutdown.assert_called_once_with()
        self.actions.shutdown_computer.assert_not_called()

    def test_cancel_timer_targets_persistent_timer(self):
        self.cp.process("set a timer for 5 minutes")
        self.cp.process("remind me in 10 minutes to Stretch")
        self.assertEqual(self.cp.process("cancel timer")[1], "cancel_timer")
        self.assertEqual([r["kind"] for r in self.store.reminders()], ["reminder"])
        self.actions.press_escape.assert_not_called()

    def test_payload_case_and_keywords_do_not_trigger_actions(self):
        for command, expected in [("Take a note Hello John, cancel shutdown tomorrow", "Hello John, cancel shutdown tomorrow"),
                                  ("Hey JARVIS, take a note GitHub AI Ideas", "GitHub AI Ideas")]:
            with self.subTest(command=command):
                self.assertEqual(self.cp.process(command)[1], "take_note")
                self.assertEqual(self.store.notes()[0]["text"], expected)
        self.actions.assert_not_called()
        self.actions.shutdown_computer.assert_not_called()
        self.cp.process("Search Hello World shutdown")
        self.actions.search_google.assert_called_once_with("Hello World shutdown")

    def test_specific_open_routes_before_app_fallback(self):
        self.cp.process("open new tab")
        self.actions.new_tab.assert_called_once_with()
        self.cp.process("open my Documents")
        self.actions.open_folder.assert_called_once_with("Documents")
        self.cp.process("open my calendar")
        self.actions.open_calendar.assert_called_once_with()
        self.actions.open_application.assert_not_called()

    def test_confirmation_executes_only_once(self):
        self.assertEqual(self.cp.process("Shutdown computer")[1], "confirmation_required")
        self.actions.shutdown_computer.assert_not_called()
        self.assertEqual(self.cp.process("confirm")[1], "shutdown_computer")
        self.actions.shutdown_computer.assert_called_once_with()
        self.assertEqual(self.cp.process("confirm")[1], "no_pending")

    def test_expired_or_cancelled_confirmation_never_executes(self):
        self.cp.process("restart computer")
        action, _ = self.cp.pending
        self.cp.pending = (action, time.monotonic() - 1)
        self.cp.process("confirm")
        self.actions.restart_computer.assert_not_called()
        self.cp.process("shutdown computer")
        self.cp.process("cancel")
        self.cp.process("confirm")
        self.actions.shutdown_computer.assert_not_called()

    def test_another_command_invalidates_confirmation(self):
        self.cp.process("delete file Plans.txt from downloads")
        self.cp.process("what is the time")
        self.cp.process("confirm")
        self.actions.delete_file.assert_not_called()

    def test_delete_uses_exact_original_file_and_folder(self):
        self.cp.process("Delete file Plans.txt from downloads")
        self.cp.process("confirm")
        self.actions.delete_file.assert_called_once_with("Plans.txt", "downloads")

    def test_arithmetic_and_percentage(self):
        for command, expected in [("Calculate (25 plus 5) times 4", "120"),
                                  ("What is 15 percent of 200", "30"),
                                  ("What is 15 plus 37?", "52")]:
            with self.subTest(command=command):
                response, action = self.cp.process(command)
                self.assertIn(expected, response)
                self.assertNotIn(action, ("unknown", "error", "invalid"))

    def test_seconds_and_compound_reminders(self):
        before = time.time()
        self.cp.process("Remind me in 30 seconds to Call John")
        reminder = self.store.reminders()[0]
        self.assertEqual(reminder["label"], "Call John")
        self.assertAlmostEqual(reminder["due"] - before, 30, delta=2)
        self.assertEqual(duration("1 hour and 30 minutes"), 5400)

    def test_invalid_duration_and_alarm_never_schedule(self):
        for command in ("set timer for 0 seconds", "set timer for -5 minutes", "set timer for 9999 days",
                        "set alarm at 29:99", "set alarm for 0 am", "set timer for 30 bananas"):
            with self.subTest(command=command):
                self.assertEqual(self.cp.process(command)[1], "invalid")
        self.assertEqual(self.store.reminders(), [])

    def test_alarm_at_midnight(self):
        self.assertEqual(self.cp.process("set alarm for 12:00 am")[1], "set_alarm")
        due = dt.datetime.fromtimestamp(self.store.reminders()[0]["due"])
        self.assertEqual((due.hour, due.minute), (0, 0))

    def test_tasks_can_be_completed(self):
        self.cp.process("Add task Review UI")
        self.cp.process("Complete task 1")
        self.assertTrue(self.store.tasks()[0]["done"])
        self.assertIn("No unfinished", self.cp.process("show tasks")[0])

    def test_no_exit_substring(self):
        self.assertEqual(self.cp.process("exiting is difficult")[1], "unknown")
        self.assertEqual(self.cp.process("Take a note Goodbye party")[1], "take_note")

    def test_exceptions_become_responses(self):
        self.actions.open_application.side_effect = OSError("missing")
        with self.assertLogs("command_processor", level="ERROR"):
            self.assertEqual(self.cp.process("open Chrome")[1], "error")
        self.assertEqual(self.store.history()[0]["action"], "error")

    def test_every_catalog_example_resolves(self):
        # Resolve only: examples never open windows, send requests, or modify files.
        for _, command, _ in COMMANDS:
            with self.subTest(command=command):
                action = self.cp.resolve(command, command.casefold())
                self.assertNotEqual(action.name, "unknown")

    def test_polite_commands_and_punctuation(self):
        response, action = self.cp.process("Okay Jarvis, could you please open Chrome?")
        self.assertEqual(action, "open_application")
        self.actions.open_application.assert_called_with("Chrome")
        self.assertEqual(self.cp.process("Set a timer for 5 minutes.")[1], "set_timer")

    def test_payload_punctuation_is_preserved(self):
        self.cp.process("Please take a note One, two, three. Thanks!")
        self.assertEqual(self.store.notes()[0]["text"], "One, two, three. Thanks!")
        self.actions.type_text.return_value = "Typed Hello, World!"
        self.cp.process("Type Hello, World!")
        self.actions.type_text.assert_called_with("Hello, World!")
        self.cp.process("Delete file report.txt")
        self.cp.process("confirm")
        self.actions.delete_file.assert_called_with("report.txt", "desktop")


class PersistenceTests(StoreCase):
    def test_data_and_settings_survive_restart(self):
        self.store.add_note("Keep My Case")
        self.store.add_task("Ship UI")
        self.store.schedule("Stretch", 60)
        self.store.save_settings(Settings(weather_city="Delhi", speech_rate=200))
        reopened = Store(self.temp.name)
        self.assertEqual(reopened.notes()[0]["text"], "Keep My Case")
        self.assertEqual(len(reopened.tasks()), 1)
        self.assertEqual(len(reopened.reminders()), 1)
        self.assertEqual(reopened.settings().weather_city, "Delhi")

    def test_due_reminders_are_delivered_once_including_overdue(self):
        self.store.schedule("A", 1)
        self.store.schedule("B", 2)
        self.assertEqual(len(self.store.take_due_reminders(time.time() + 5)), 2)
        self.assertEqual(self.store.take_due_reminders(time.time() + 5), [])

    def test_concurrent_writes_and_reminder_claims(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda i: self.store.add_note(f"Note {i}"), range(20)))
        self.assertEqual(len(self.store.notes()), 20)
        self.store.schedule("Only once", 1)
        with ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda _: self.store.take_due_reminders(time.time() + 5), range(4)))
        self.assertEqual(sum(map(len, claims)), 1)

    def test_csv_is_unicode_and_formula_safe(self):
        self.store.record("=HYPERLINK(x)", "नमस्ते, World", "test")
        path = Path(self.temp.name) / "history.csv"
        self.store.export_history(path)
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file))
        self.assertEqual(rows[1][1], "'=HYPERLINK(x)")
        self.assertEqual(rows[1][2], "नमस्ते, World")

    def test_invalid_settings_fall_back(self):
        with self.store.connect() as db:
            db.executemany("INSERT INTO settings VALUES (?, ?)",
                           [("speech_rate", "900"), ("minimize_to_tray", '"false"'), ("language", "not-json")])
        self.assertEqual(self.store.settings(), Settings())

    def test_clear_history_keeps_notes(self):
        self.store.add_note("Keep")
        self.store.record("hello", "hi", "greeting")
        self.store.clear_history()
        self.assertEqual(self.store.history(), [])
        self.assertEqual(len(self.store.notes()), 1)


class MathTests(unittest.TestCase):
    def test_supported_arithmetic(self):
        for expression, expected in [("2 + 3 * 4", 14), ("(2 + 3) * 4", 20),
                                     ("-10 / 2", -5), ("2 power of 8", 256), ("9 squared", 81)]:
            self.assertEqual(evaluate(expression), expected)

    def test_code_and_resource_exhaustion_rejected(self):
        for expression in ("__import__('os')", "True", "[1]", "2**10000000", "9**9**9", "1e999", "1" * 201):
            with self.subTest(expression=expression), self.assertRaises((ValueError, OverflowError)):
                evaluate(expression)
        with self.assertRaises(ZeroDivisionError):
            evaluate("1/0")


if __name__ == "__main__":
    unittest.main()
