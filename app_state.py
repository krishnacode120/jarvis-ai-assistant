"""Local persistence. Each operation owns its connection, so workers can share a Store."""
from __future__ import annotations

import csv
import json
import os
import sqlite3
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path


def data_directory() -> Path:
    override = os.environ.get("JARVIS_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local" / "share")))
    return base / "Jarvis"


@dataclass
class Settings:
    speak_responses: bool = True
    auto_listen: bool = True
    speech_rate: int = 175
    language: str = "en-IN"
    recognition_profile: str = "en-in"
    microphone_gain: int = 100
    subtitles_enabled: bool = True
    direct_listening: bool = True
    command_gap_seconds: int = 3
    microphone_index: int | None = None
    weather_city: str = "London"
    minimize_to_tray: bool = False
    ollama_model: str = ""


class Store:
    def __init__(self, directory: Path | str | None = None):
        self.directory = Path(directory) if directory is not None else data_directory()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "jarvis.db"
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY, text TEXT NOT NULL, created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY, text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0,
                    created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY, label TEXT NOT NULL, due REAL NOT NULL,
                    kind TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending');
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY, command TEXT NOT NULL, response TEXT NOT NULL,
                    action TEXT NOT NULL, created REAL NOT NULL);
            """)

    def connect(self):
        # sqlite's context manager commits but does not close; wrap both explicitly.
        from contextlib import contextmanager

        @contextmanager
        def connection():
            db = sqlite3.connect(self.path, timeout=5)
            db.row_factory = sqlite3.Row
            try:
                with db:
                    yield db
            finally:
                db.close()
        return connection()

    def settings(self) -> Settings:
        defaults = Settings()
        with self.connect() as db:
            saved = {r["key"]: r["value"] for r in db.execute("SELECT * FROM settings")}
        for field in fields(defaults):
            try:
                value = json.loads(saved[field.name])
                current = getattr(defaults, field.name)
                valid = type(value) is type(current)
                if field.name == "microphone_index":
                    valid = value is None or (type(value) is int and value >= 0)
                if field.name == "recognition_profile":
                    valid = value in ("en-in", "en-us", "en-us-light") if type(value) is str else False
                if field.name == "microphone_gain":
                    valid = type(value) is int and 50 <= value <= 300
                if field.name == "command_gap_seconds":
                    valid = type(value) is int and 1 <= value <= 10
                if field.name == "speech_rate":
                    valid = type(value) is int and 100 <= value <= 250
                if valid:
                    setattr(defaults, field.name, value)
            except (KeyError, ValueError, TypeError):
                pass
        return defaults

    def save_settings(self, settings: Settings):
        with self.connect() as db:
            db.executemany("INSERT OR REPLACE INTO settings VALUES (?, ?)",
                           [(k, json.dumps(v)) for k, v in asdict(settings).items()])

    def add_note(self, text: str) -> int:
        return self._add_text("notes", text)

    def add_task(self, text: str) -> int:
        return self._add_text("tasks", text)

    def _add_text(self, table: str, text: str) -> int:
        if not text.strip():
            raise ValueError("Please include some text.")
        with self.connect() as db:
            return db.execute(f"INSERT INTO {table} (text, created) VALUES (?, ?)",
                              (text.strip(), time.time())).lastrowid

    def notes(self):
        with self.connect() as db:
            return list(db.execute("SELECT * FROM notes ORDER BY id DESC"))

    def tasks(self, include_done=True):
        with self.connect() as db:
            return list(db.execute("SELECT * FROM tasks WHERE (? OR done=0) ORDER BY done, id DESC",
                                   (include_done,)))

    def complete_task(self, task_id: int, done=True) -> bool:
        with self.connect() as db:
            return bool(db.execute("UPDATE tasks SET done=? WHERE id=?", (int(done), task_id)).rowcount)

    def schedule(self, label: str, seconds: float, kind="reminder") -> int:
        if not 0 < seconds <= 366 * 86400:
            raise ValueError("Choose a duration between one second and 366 days.")
        with self.connect() as db:
            return db.execute("INSERT INTO reminders (label, due, kind) VALUES (?, ?, ?)",
                              (label, time.time() + seconds, kind)).lastrowid

    def reminders(self):
        with self.connect() as db:
            return list(db.execute("SELECT * FROM reminders WHERE status='pending' ORDER BY due"))

    def cancel_reminders(self, reminder_id: int | None = None, kind: str | None = None) -> int:
        with self.connect() as db:
            return db.execute("""UPDATE reminders SET status='cancelled' WHERE status='pending'
                              AND (? IS NULL OR id=?) AND (? IS NULL OR kind=?)""",
                              (reminder_id, reminder_id, kind, kind)).rowcount

    def take_due_reminders(self, now: float | None = None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = list(db.execute("SELECT * FROM reminders WHERE status='pending' AND due<=? ORDER BY due",
                                   (time.time() if now is None else now,)))
            db.executemany("UPDATE reminders SET status='delivered' WHERE id=?", [(r["id"],) for r in rows])
            return rows

    def record(self, command: str, response: str, action: str):
        with self.connect() as db:
            db.execute("INSERT INTO history (command, response, action, created) VALUES (?, ?, ?, ?)",
                       (command, response, action, time.time()))
            db.execute("DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT 1000)")

    def history(self, limit=100):
        with self.connect() as db:
            return list(db.execute("SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)))

    def clear_history(self):
        with self.connect() as db:
            db.execute("DELETE FROM history")

    def export_history(self, path: str | Path):
        def safe(value):
            text = str(value)
            return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text

        with Path(path).open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Time", "Command", "Response", "Action"])
            for row in reversed(self.history(1000)):
                stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(row["created"]))
                writer.writerow([stamp, safe(row["command"]), safe(row["response"]), row["action"]])
