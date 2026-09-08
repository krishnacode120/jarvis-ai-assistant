"""Small, local productivity commands with bounded spoken results."""
import datetime as dt
import re
import time


def _preview(text, limit=140):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def briefing(store):
    overview = store.overview()
    count = overview["task_count"]
    noun = "task" if count == 1 else "tasks"
    lines = [f"Today is {dt.datetime.now():%A, %d %B}. You have {count} unfinished {noun}."]
    if overview["tasks"]:
        lines.append("Your latest tasks: " + "; ".join(
            f"number {row['id']}, {_preview(row['text'], 90)}" for row in overview["tasks"]) + ".")
    if overview["reminders"]:
        lines.append("Upcoming reminders: " + "; ".join(
            f"number {row['id']}, {_preview(row['label'], 90)}, "
            f"{dt.datetime.fromtimestamp(row['due']):%d %b at %I:%M %p}"
            for row in overview["reminders"]) + ".")
    else:
        lines.append("No reminders are pending.")
    return "\n".join(lines)


def search_saved(store, kind, query):
    rows = (store.notes(limit=5, query=query) if kind == "notes"
            else store.tasks(include_done=False, limit=5, query=query))
    if not rows:
        return f"No {'unfinished tasks' if kind == 'tasks' else 'notes'} match {_preview(query, 60)}."
    return f"Latest matching {kind}, up to five:\n" + "\n".join(
        f"#{row['id']}: {_preview(row['text'])}" for row in rows)


def named_timer(store, label, seconds):
    number = store.schedule(label, seconds, "timer")
    due = dt.datetime.fromtimestamp(time.time() + seconds)
    return f"Timer #{number}, {_preview(label)}. Due {due:%d %b at %I:%M:%S %p}."


def snooze(store, reminder_id, seconds):
    reminder = store.snooze_reminder(reminder_id, seconds)
    if reminder is None:
        return f"Reminder #{reminder_id} was not found or was cancelled."
    due = dt.datetime.fromtimestamp(reminder["due"])
    return f"Snoozed reminder #{reminder_id}, {_preview(reminder['label'])}, until {due:%d %b at %I:%M:%S %p}."


def resolve(text, key, store, parse_duration):
    """Return an action name and callback, or None for another command family."""
    if key in {"daily briefing", "morning briefing", "brief me", "my day", "today's briefing",
               "give me a daily briefing", "give me my daily briefing"}:
        return "daily_briefing", lambda: briefing(store)
    match = re.fullmatch(r"(?:find|search)(?: my)? (notes|tasks)(?: (?:about|for|containing))?\s+(.+)", text, re.I)
    if match:
        kind, query = match[1].casefold(), match[2].strip().rstrip(".!?").strip()
        if not query:
            raise ValueError("Include a word or phrase to search for.")
        return "search_" + kind, lambda: search_saved(store, kind, query)
    match = re.fullmatch(r"(?:set (?:a )?)?(?:timer|countdown)(?: for)?\s+(.+?)\s+(?:called|named)\s+(.+)", text, re.I)
    if match:
        seconds, label = parse_duration(match[1]), match[2].strip()
        if len(label) > 120:
            raise ValueError("Use a timer name of 120 characters or fewer.")
        return "set_named_timer", lambda: named_timer(store, label, seconds)
    match = re.fullmatch(r"snooze (?:reminder |timer |alarm )?(?:number |#)?(\d+)\s+(?:for |by )?(.+)", text, re.I)
    if match:
        reminder_id, seconds = int(match[1]), parse_duration(match[2])
        return "snooze_reminder", lambda: snooze(store, reminder_id, seconds)
    return None
