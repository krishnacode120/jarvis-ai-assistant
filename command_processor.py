"""Case-preserving command routing. No action runs from a substring match."""
from __future__ import annotations

import datetime as dt
import importlib
import logging
import re
import time
from dataclasses import dataclass
from typing import Callable

from app_state import Store
from command_catalog import EXACT, COMMANDS
from safe_math import evaluate
from command_text import prepare_command
from spoken_commands import normalize_spoken_command
from productivity_commands import resolve as resolve_productivity
from conversation import answer, CONFIRM_SECONDS
from natural_commands import media_request, desktop_request

logger = logging.getLogger(__name__)
CONFIRM = {"shutdown_computer", "restart_computer", "sleep_computer", "lock_computer",
           "close_application", "close_window", "close_tab", "delete_file"}
FOLDERS = "desktop|documents|downloads|pictures|music|videos|screenshots"


@dataclass
class Action:
    name: str
    execute: Callable[[], str]
    description: str = ""


def duration(text: str) -> float:
    units = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600, "day": 86400}
    pattern = r"(\d+(?:\.\d+)?)\s*(seconds?|secs?|minutes?|mins?|hours?|days?)\b"
    parts = re.findall(pattern, text, re.I)
    rest = re.sub(pattern, "", text, flags=re.I)
    if not parts or re.sub(r"\band\b|[ ,]", "", rest, flags=re.I):
        raise ValueError("Use a duration such as '30 seconds' or '1 hour 30 minutes'.")
    seconds = sum(float(value) * units[unit.lower().rstrip("s")] for value, unit in parts)
    if not 1 <= seconds <= 366 * 86400:
        raise ValueError("Choose a duration between one second and 366 days.")
    return seconds


class CommandProcessor:
    def __init__(self, store: Store | None = None, actions=None):
        self.store = store or Store()
        self._actions = actions
        self.window_target = None
        self.pending: tuple[Action, float | None] | None = None
        self.media_followup: tuple[str, float | None] | None = None

    def action(self, name, *args):
        if name in {"close_tab", "close_window"} and self.window_target is not None:
            args = (dict(self.window_target),)
        def call():
            if self._actions is None:
                self._actions = importlib.import_module("automation_tasks")
            return getattr(self._actions, name)(*args)
        description = ""
        if name in {"close_tab", "close_window"} and args and isinstance(args[0], dict):
            title = " ".join(args[0]["title"].split())[:85]
            description = f"Close {'the tab in' if name == 'close_tab' else 'the window'} {title}?"
        return Action(name, call, description)

    def defer_reply_window(self):
        if self.pending:
            self.pending = (self.pending[0], None)
        if self.media_followup:
            self.media_followup = (self.media_followup[0], None)

    def start_reply_window(self):
        now = time.monotonic()
        if self.pending and self.pending[1] is None:
            self.pending = (self.pending[0], now + CONFIRM_SECONDS)
        if self.media_followup and self.media_followup[1] is None:
            self.media_followup = (self.media_followup[0], now + 20)

    def _request_confirmation(self, action):
        self.pending = (action, time.monotonic() + CONFIRM_SECONDS)
        question = action.description or {"close_tab": "Close the current tab?", "close_window": "Close the current window?"}.get(
            action.name, "Do you want me to " + action.name.replace("_", " ") + "?")
        return question + " Say yes or no.", "confirmation_required"

    def _ask_song(self, platform):
        self.media_followup = (platform, time.monotonic() + 20)
        return "Which song or video? Say its name.", "media_question"

    def process(self, command: str, received_at=None) -> tuple[str, str]:
        raw = command.strip()
        if not raw:
            return "Say Hey Jarvis followed by your command.", "no_input"
        text = normalize_spoken_command(prepare_command(raw))
        key = text.casefold().rstrip("?!.").strip()
        received_at = time.monotonic() if received_at is None else received_at
        reply = answer(text)
        try:
            if reply is not None:
                pending, self.pending = self.pending, None
                self.media_followup = None
                if not reply:
                    result = ("Cancelled.", "cancelled")
                elif pending is None or (pending[1] is not None and received_at > pending[1]):
                    result = ("No active confirmation. Tell me what you want to do.", "no_pending")
                else:
                    result = (pending[0].execute(), pending[0].name)
            else:
                followup, self.media_followup = self.media_followup, None
                action = self.resolve(text, key)
                if (followup and (followup[1] is None or received_at <= followup[1])
                        and action.name == "unknown"):
                    media = media_request("play " + text)
                    action = self.action(followup[0], media[1]) if media and media[1] else Action(
                        "media_question", lambda: followup[0])
                if action.name == "unknown" and self.pending:
                    if self.pending[1] is None or received_at <= self.pending[1]:
                        result = self._request_confirmation(self.pending[0])
                    else:
                        self.pending = None
                        result = ("That confirmation expired. Tell me what you want to do.", "no_pending")
                elif action.name in CONFIRM:
                    result = self._request_confirmation(action)
                else:
                    self.pending = None
                    if action.name == "media_question":
                        result = self._ask_song(action.execute())
                    else:
                        result = (action.execute(), action.name)
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            self.pending = self.media_followup = None
            result = (f"Please check the command: {exc}", "invalid")
        except Exception:
            self.pending = self.media_followup = None
            logger.exception("Command failed")
            result = ("That action could not finish. Check that the app, folder, or connection is available. "
                      "Details are in the local diagnostic log.", "error")
        try:
            self.store.record(raw, *result)
        except Exception:
            logger.exception("Could not save history")
            result = (result[0] + " (History could not be saved.)", result[1])
        return result

    def resolve(self, text: str, key: str) -> Action:
        def match(pattern):
            return re.fullmatch(pattern, text, re.I)

        if key in EXACT:
            return self.action(EXACT[key])
        desktop = desktop_request(text)
        if desktop and not desktop[1]:
            return self.action(desktop[0])
        media = media_request(text)
        if media:
            name, query = media
            return self.action(name, query) if query else Action("media_question", lambda: name)
        productivity = resolve_productivity(text, key, self.store, duration)
        if productivity is not None:
            return Action(*productivity)
        if key in ("exit", "quit", "goodbye", "bye", "stop jarvis", "turn yourself off"):
            return Action("exit", lambda: "Goodbye. Your notes, tasks, and reminders are saved.")
        if key in ("help", "help me", "what can you do", "list commands"):
            return Action("help", lambda: "Open the Protocols tab to search examples. Try 'add task Buy milk', "
                          "'take a note My idea', 'set a timer for 5 minutes', or 'open Chrome'.")
        if key in ("who are you", "what are you", "what is your name", "introduce yourself"):
            return Action("identity", lambda: "I'm JARVIS, your desktop assistant. Built-in commands work "
                          "without an AI account. Configure an Ollama model in Configuration for 'ask' questions.")
        if key in ("thanks", "thank you", "cheers", "good job", "well done"):
            return Action("thanks", lambda: "You're welcome. Ready when you are.")

        m = match(
            r"(?:what(?: is|'s) (?:the )?(?:current )?time(?: is it)?|what time is it|"
            r"tell me (?:the )?(?:current )?time|(?:current )?time)"
            r"(?: right now| now)?(?: (?:in|at|for) (.+))?")
        if m:
            return Action("get_time", lambda: self._time_at(m[1])) if m[1] else self.action("get_time")
        m = match(
            r"(?:(?:what(?: is|'s)|how is|how's) (?:the )?|tell me (?:the )?)?"
            r"(?:weather|temperature|forecast)(?: like)?(?: right now| now| today)?"
            r"(?: (?:in|for|at) (.+?))?(?: right now| now| today)?")
        if m:
            return self.action("get_weather", m[1] or self.store.settings().weather_city)

        # Payload routes precede generic commands, preserving notes, paths and names.
        m = match(r"(?:take a note|note down|remember that|write a note|jot this down|write in notes|add to notes|note this down|write this down|dictate to notes|save to notes)\s+(.+)")
        if m:
            return Action("take_note", lambda: f"Saved note #{self.store.add_note(m[1])}: {m[1]}")
        if key in ("show notes", "show my notes", "open notes", "my notes", "read notes", "read my notes", "what are my notes"):
            return Action("show_notes", lambda: "\n".join(f"#{r['id']}  {r['text']}" for r in self.store.notes(limit=10)) or "No notes yet. Try 'take a note My idea'.")
        m = match(r"(?:add task|new task|todo|add todo)\s+(.+)")
        if m:
            return Action("add_task", lambda: f"Added task #{self.store.add_task(m[1])}: {m[1]}")
        m = match(r"(?:complete|finish|done) task\s+(?:number |#)?(\d+)")
        if m:
            return Action("complete_task", lambda: f"Task #{m[1]} completed." if self.store.complete_task(int(m[1])) else f"Task #{m[1]} was not found.")
        if key in ("show tasks", "list tasks", "my tasks", "show todos"):
            return Action("show_tasks", self._show_tasks)
        if key in ("cancel timer", "stop timer", "remove timer", "cancel all timers"):
            return Action("cancel_timer", lambda: f"Cancelled {self.store.cancel_reminders(kind='timer')} timer(s).")
        m = match(r"cancel (?:reminder|alarm|timer)\s+(?:number |#)?(\d+)")
        if m:
            return Action("cancel_reminder", lambda: "Reminder cancelled." if self.store.cancel_reminders(int(m[1])) else "No pending reminder with that ID.")
        if key in ("show reminders", "list reminders", "show timers", "my reminders"):
            return Action("show_reminders", self._list_reminders)
        if key in ("start focus session", "focus mode", "pomodoro"):
            return Action("focus", lambda: self._schedule("Focus session finished. Take a short break.", 1500, "timer"))
        m = match(r"(?:set (?:a )?)?(?:timer|countdown)(?: for)?\s+(.+)") or match(r"(.+?)\s+timer")
        if m:
            seconds = duration(m[1])
            return Action("set_timer", lambda: self._schedule("Timer finished", seconds, "timer"))
        m = match(r"remind me in\s+(.+?)\s+to\s+(.+)")
        if m:
            seconds = duration(m[1])
            return Action("set_reminder", lambda: self._schedule(m[2], seconds, "reminder"))
        m = match(r"(?:(?:set (?:an? )?)?alarm (?:for|at)|wake me (?:up )?at)\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?")
        if m:
            hour, minute, period = int(m[1]), int(m[2] or 0), (m[3] or "").lower()
            if not 0 <= minute <= 59 or not (1 <= hour <= 12 if period else 0 <= hour <= 23):
                raise ValueError("Use a valid time, such as '7:30 am' or '19:30'.")
            if period:
                hour = hour % 12 + (12 if period == "pm" else 0)
            now = dt.datetime.now()
            target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if target <= now:
                target += dt.timedelta(days=1)
            return Action("set_alarm", lambda: self._schedule(f"Alarm for {target:%H:%M}", (target - now).total_seconds(), "alarm"))

        m = match(r"(?:what is |what's )?(-?\d+(?:\.\d+)?)\s+(?:percent|percentage|%)\s+of\s+(-?\d+(?:\.\d+)?)[?]?")
        if m:
            return Action("percentage", lambda: f"{m[1]}% of {m[2]} is {float(m[1]) * float(m[2]) / 100:g}.")
        m = match(r"(?:what is (?:the )?)?(?:square root of|sqrt)\s+(-?\d+(?:\.\d+)?)[?]?")
        if m:
            return self.action("square_root", float(m[1]))
        m = match(r"(?:convert\s+)?(-?\d+(?:\.\d+)?)\s+([\w ]+?)\s+to\s+([\w ]+)")
        if m:
            return self.action("convert_units", float(m[1]), m[2], m[3])
        m = match(r"(?:calculate|compute|what is|what's|how much is|evaluate)\s+(.+?)[?]?")
        if m and re.search(r"\d", m[1]):
            return Action("calculate", lambda: f"The result is {evaluate(m[1]):g}.")

        patterns = [
            (r"(?:search youtube|youtube search)\s+(.+)", "search_youtube"),
            (r"(?:search google|google search|search|google)\s+(.+)", "search_google"),
            (r"(?:find on maps|directions to|navigate to|where is|location of)\s+(.+)", "search_maps"),
            (r"translate\s+(.+)", "translate_text"),
            (r"play\s+(.+?)\s+on spotify", "spotify_play_song"),
            (r"play\s+(.+?)(?:\s+on youtube)?", "play_on_youtube"),
            (r"copy to clipboard\s+(.+)", "copy_to_clipboard"),
            (r"type\s+(.+)", "type_text"),
            (r"(?:create|make|new) (?:a )?(?:notes )?file(?:\s+(.+))?", "create_notes_file"),
            (r"(?:magic 8 ball|ask the 8 ball)\s*(.*)", "magic_8ball"),
        ]
        for pattern, name in patterns:
            m = match(pattern)
            if m:
                return self.action(name, m[1] or "jarvis_notes")
        m = match(r"(?:wikipedia|wiki|tell me about)\s+(.+)")
        if m:
            return Action("wikipedia", lambda: self._wiki(m[1]))
        m = match(r"(?:ask ai|ask)\s+(.+)")
        if m:
            return Action("ask_ai", lambda: self._ask(m[1]))
        m = match(r"roll (?:a |the )?(?:(\d+)[ -]sided )?(?:dice|die)")
        if m:
            sides = int(m[1] or 6)
            if not 2 <= sides <= 1000000:
                raise ValueError("Dice need between 2 and 1,000,000 sides.")
            return self.action("roll_dice", sides)
        m = match(r"(?:give me a )?random number(?: between (\d+) and (\d+))?")
        if m:
            low, high = int(m[1] or 1), int(m[2] or 100)
            if low > high:
                raise ValueError("The lower number must come first.")
            return self.action("random_number", low, high)

        m = match(r"(?:create|make) (?:a |new )?folder\s+(.+?)(?: in (" + FOLDERS + r"))?")
        if m:
            return self.action("create_folder", m[1], m[2] or "desktop")
        m = match(r"(?:write in|write to|add to|dictate to)\s+(" + FOLDERS + r")\s+(\S+\.txt)\s+(.+)")
        if m:
            return self.action("write_to_folder_file", *m.groups())
        m = match(r"(?:delete|remove|erase) (?:file )?(.+?)(?: from (" + FOLDERS + r"))?")
        if m:
            return self.action("delete_file", m[1], m[2] or "desktop")
        m = match(r"rename (?:file )?(.+?) to (.+?)(?: in (" + FOLDERS + r"))?")
        if m:
            return self.action("rename_file", m[1], m[2], m[3] or "desktop")
        m = match(r"move (?:file )?(.+?)(?: from (" + FOLDERS + r"))? to (" + FOLDERS + r")")
        if m:
            return self.action("move_file", m[1], m[2] or "desktop", m[3])
        m = match(r"(?:open|show|go to) (?:my )?(" + FOLDERS + r")(?: folder)?")
        if m:
            return self.action("open_folder", m[1])
        m = match(r"open (?:my )?folder\s+(.+)")
        if m:
            return self.action("open_folder", m[1])
        m = match(r"(?:disk space|free space) (?:on |for )?([a-z])(?::| drive)?")
        if m:
            return self.action("show_disk_space", m[1])
        m = match(r"send whatsapp (?:to )?(\+?\d{7,15})\s+(.+)")
        if m:
            return self.action("send_whatsapp", *m.groups())
        m = match(r"send email to (\S+@\S+) subject (.+?) body (.+)")
        if m:
            return self.action("send_email_via_gmail", *m.groups())
        if key in ("send email", "compose email", "write email", "new email"):
            return self.action("send_email_via_gmail", "", "", "")
        m = match(r"(?:go to|visit)\s+(.+)")
        if m:
            return self.action("open_website", m[1])
        if desktop:
            name, args = desktop
            return self.action(name, *args)
        m = match(r"close\s+(.+)")
        if m:
            return self.action("close_application", m[1])
        m = match(r"(?:open|launch|start)\s+(?:the\s+)?(.+?)(?:\s+(?:app|application|browser))?")
        if m:
            return self.action("open_application", m[1])
        return Action("unknown", lambda: "I couldn't match that request. Tell me the action and what it is for, or say help.")

    @staticmethod
    def _time_at(place):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        zones = {
            "japan": "Asia/Tokyo", "tokyo": "Asia/Tokyo", "osaka": "Asia/Tokyo",
            "india": "Asia/Kolkata", "kolkata": "Asia/Kolkata", "calcutta": "Asia/Kolkata",
            "delhi": "Asia/Kolkata", "new delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
            "chennai": "Asia/Kolkata", "bangalore": "Asia/Kolkata", "bengaluru": "Asia/Kolkata",
            "london": "Europe/London", "uk": "Europe/London", "united kingdom": "Europe/London",
            "paris": "Europe/Paris", "berlin": "Europe/Berlin", "rome": "Europe/Rome",
            "dubai": "Asia/Dubai", "uae": "Asia/Dubai", "singapore": "Asia/Singapore",
            "nepal": "Asia/Kathmandu", "kathmandu": "Asia/Kathmandu",
            "sri lanka": "Asia/Colombo", "colombo": "Asia/Colombo",
            "beijing": "Asia/Shanghai", "shanghai": "Asia/Shanghai",
            "seoul": "Asia/Seoul", "hong kong": "Asia/Hong_Kong",
            "new york": "America/New_York", "los angeles": "America/Los_Angeles",
            "san francisco": "America/Los_Angeles", "chicago": "America/Chicago",
            "toronto": "America/Toronto", "vancouver": "America/Vancouver",
            "sydney": "Australia/Sydney", "melbourne": "Australia/Melbourne",
            "perth": "Australia/Perth", "auckland": "Pacific/Auckland",
            "utc": "UTC", "gmt": "Etc/GMT",
        }
        zone = zones.get(place.casefold().strip())
        if zone is None and "/" in place:
            zone = place
        if zone is None:
            raise ValueError("Name a supported city, such as Tokyo, Delhi, London, New York, or Sydney.")
        try:
            now = dt.datetime.now(ZoneInfo(zone))
        except ZoneInfoNotFoundError as exc:
            raise ValueError("That time zone is unavailable. Run Start JARVIS.cmd to install time-zone data.") from exc
        return f"In {place.title()}, it is {now:%I:%M %p} on {now:%A, %d %B} ({now:%Z})."

    def _show_tasks(self):
        rows = self.store.tasks(False, limit=10)
        if not rows:
            return "All clear. No unfinished tasks."
        return "Latest unfinished tasks, up to ten:\n" + "\n".join(
            f"#{row['id']}  {row['text']}" for row in rows)

    def _schedule(self, label, seconds, kind):
        number = self.store.schedule(label, seconds, kind)
        due = dt.datetime.fromtimestamp(time.time() + seconds)
        return f"Saved {kind} #{number} for {due:%d %b, %H:%M:%S}: {label}. Keep JARVIS running for alerts."

    def _list_reminders(self):
        return "\n".join(f"#{r['id']}  {dt.datetime.fromtimestamp(r['due']):%d %b %H:%M:%S}  {r['label']}"
                         for r in self.store.reminders()) or "No pending reminders or timers."

    def _wiki(self, query):
        import requests
        response = requests.get("https://en.wikipedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search", "gsrsearch": query,
            "gsrlimit": 1, "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": 3},
            headers={"User-Agent": "JarvisDesktop/2.0 (https://github.com/krishnacode120/jarvis-ai-assistant)"}, timeout=10)
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        return next((p["extract"] for p in pages.values() if p.get("extract")), "No summary found. Try a more specific topic.")

    def _ask(self, prompt):
        from ai_client import ask_local
        return ask_local(prompt, self.store.settings().ollama_model)
