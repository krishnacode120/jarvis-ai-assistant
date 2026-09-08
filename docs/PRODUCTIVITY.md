# Everyday productivity

All of these features use your local JARVIS data. They need no AI account or API key.
Say one command and wait for Ready before the next. Use Hey Jarvis first while
the window is in the background.

## Briefing

Say **Daily briefing**, **Brief me**, or **Give me my daily briefing**.
JARVIS reports today's date, the total unfinished task count, up to three recent
unfinished tasks, and up to three upcoming reminders. This covers JARVIS's saved
items; it does not connect to an external calendar.

A **Daily briefing** button is available in **Missions & Notes**.

## Find saved information

- **Find notes about project** searches saved notes.
- **Search my notes for shopping** searches by the supplied phrase.
- **Find tasks about meeting** searches unfinished tasks.

Voice searches return up to five recent matches with their IDs and short previews.
The search box in **Missions & Notes** searches both lists, including completed
tasks. Each list shows up to 200 matching items. Searching an older item's words
can bring it into the results. Search uses a literal substring; percent signs and
underscores are not wildcards.

Searching never changes the stored text. A short pause while typing avoids
querying the database on every keystroke.

## Named timers

Say **Set a timer for five minutes called Tea** or
**Set a timer for twenty minutes named Chapter One**.

The duration accepts spoken numbers. The timer name keeps its words and case;
Chapter One stays Chapter One. Names may contain up to 120 characters.
The reply gives the timer ID and due time. Named timers appear alongside other
timers and reminders, and **Cancel timer** cancels them too.

## Snooze

Say **Snooze reminder three for five minutes** or
**Snooze timer number three for ten minutes**.

Snoozing sets the new due time relative to now and keeps the same ID and label.
It works for pending or already delivered reminders, timers, and alarms.
Cancelled reminders are not restored.

In **Missions & Notes**, select a pending reminder and click
**Snooze selected / 5 min**. Alerts include their IDs so you can snooze them
after they leave the pending list.

If several alerts become due together, all appear in the conversation. JARVIS
speaks previews of the first three and announces how many others are listed.

Keep JARVIS running for alerts. Saved items survive restarting the app; JARVIS
does not wake a sleeping or powered-off computer.
