"""Local persistence. Each operation owns its connection, so workers can share a Store."""
from __future__ import annotations

import csv
from contextlib import contextmanager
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
    speech_vocabulary: str = ""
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
                CREATE INDEX IF NOT EXISTS reminders_status_due ON reminders(status, due);
                CREATE INDEX IF NOT EXISTS tasks_done_id ON tasks(done, id DESC);
            """)

    @contextmanager
    def connect(self):
        # Commit or roll back, then always release the connection.
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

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
                if field.name == "speech_vocabulary":
                    valid = type(value) is str and len(value) <= 300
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

    def notes(self, limit=None, query=""):
        query = query.strip()
        limit = -1 if limit is None else max(1, min(int(limit), 1000))
        where = " WHERE instr(lower(text), lower(?)) > 0" if query else ""
        values = (query, limit) if query else (limit,)
        with self.connect() as db:
            return list(db.execute("SELECT * FROM notes" + where + " ORDER BY id DESC LIMIT ?", values))

    def tasks(self, include_done=True, limit=None, query=""):
        clauses, values = [], []
        if not include_done:
            clauses.append("done=0")
        if query.strip():
            clauses.append("instr(lower(text), lower(?)) > 0")
            values.append(query.strip())
        values.append(-1 if limit is None else max(1, min(int(limit), 1000)))
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self.connect() as db:
            return list(db.execute("SELECT * FROM tasks" + where + " ORDER BY done, id DESC LIMIT ?", values))

    def overview(self):
        """A consistent, bounded snapshot for the spoken daily briefing."""
        with self.connect() as db:
            db.execute("BEGIN")
            return {
                "task_count": db.execute("SELECT count(*) FROM tasks WHERE done=0").fetchone()[0],
                "tasks": list(db.execute("SELECT id, text FROM tasks WHERE done=0 ORDER BY id DESC LIMIT 3")),
                "reminders": list(db.execute(
                    "SELECT id, label, due FROM reminders WHERE status='pending' ORDER BY due LIMIT 3")),
            }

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

    def poll_reminders(self, now: float | None = None):
        """Return due alerts and the next reminder using one connection.

        Idle polls are reads. A writer lock is taken only when an alert is due,
        followed by a recheck so concurrent callers cannot deliver it twice.
        """
        now = time.time() if now is None else now
        next_query = "SELECT * FROM reminders WHERE status='pending' ORDER BY due LIMIT 1"
        with self.connect() as db:
            upcoming = db.execute(next_query).fetchone()
            if upcoming is None or upcoming["due"] > now:
                return [], upcoming
            db.execute("BEGIN IMMEDIATE")
            rows = list(db.execute(
                "SELECT * FROM reminders WHERE status='pending' AND due<=? ORDER BY due", (now,)))
            db.executemany("UPDATE reminders SET status='delivered' WHERE id=?", [(row["id"],) for row in rows])
            return rows, db.execute(next_query).fetchone()

    def take_due_reminders(self, now: float | None = None):
        return self.poll_reminders(now)[0]

    def snooze_reminder(self, reminder_id: int, seconds: float):
        if not 1 <= seconds <= 366 * 86400:
            raise ValueError("Choose a duration between one second and 366 days.")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT * FROM reminders WHERE id=? AND status IN ('pending', 'delivered')",
                (reminder_id,)).fetchone()
            if row is None:
                return None
            due = time.time() + seconds
            db.execute("UPDATE reminders SET due=?, status='pending' WHERE id=?", (due, reminder_id))
            return {"id": row["id"], "label": row["label"], "due": due}

    def record(self, command: str, response: str, action: str):
        with self.connect() as db:
            db.execute("INSERT INTO history (command, response, action, created) VALUES (?, ?, ?, ?)",
                       (command, response, action, time.time()))
            db.execute("DELETE FROM history WHERE id < "
                       "(SELECT id FROM history ORDER BY id DESC LIMIT 1 OFFSET 999)")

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
