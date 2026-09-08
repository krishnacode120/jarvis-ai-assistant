"""Exact aliases and searchable examples used by both the router and the UI."""
_ALIASES = """
get_time|time|what time is it|what is the time|what's the time|current time|tell me the time
get_date|date|what is the date|what date is it|today's date|current date
get_day|what day is it|which day is it|what day is today
get_greeting_response|hello|hi|hey|good morning|good afternoon|good evening|good night
get_how_are_you_response|how are you|how do you feel|are you okay
minimize_window|minimize window|minimise window|minimize|minimise
maximize_window|maximize window|maximise window|maximize|full screen|fullscreen
close_window|close window|close this window
switch_window|switch window|alt tab|next window|switch app
show_desktop|show desktop|hide windows|minimise all
snap_window_left|snap left|move window left
snap_window_right|snap right|move window right
open_task_view|task view|open task view
virtual_desktop_new|new virtual desktop|new desktop|create desktop
virtual_desktop_next|next desktop|switch desktop right
virtual_desktop_prev|previous desktop|switch desktop left
get_open_windows|list open windows|show open windows
zoom_in|zoom in|make it bigger|increase zoom
zoom_out|zoom out|make it smaller|decrease zoom
zoom_reset|reset zoom|default zoom|zoom reset
scroll_up|scroll up|page up|go up
scroll_down|scroll down|page down|go down
press_enter|press enter|hit enter
press_escape|press escape|hit escape
select_all|select all|ctrl a
copy_selection|copy that|copy selection|ctrl c
paste_clipboard|paste that|paste it|ctrl v
undo_action|undo|undo that|ctrl z
redo_action|redo|redo that|ctrl y
save_file|save file|save document|save this|ctrl s
new_tab|new tab|open tab|open new tab
close_tab|close tab|close this tab
reopen_tab|reopen tab|restore tab|reopen last tab
refresh_page|refresh|reload|f5
open_new_window|new window|open new window
find_in_page|find in page|search in page|ctrl f
go_back|go back|browser back
go_forward|go forward|browser forward
media_play_pause|pause music|play pause|pause|resume music
media_next|next song|next track|skip song
media_previous|previous song|previous track
media_stop|stop music|stop media
increase_volume|increase volume|volume up|louder|turn volume up
decrease_volume|decrease volume|volume down|quieter|turn volume down
mute_volume|mute|unmute|mute volume
spotify_open|open spotify|spotify
spotify_play_pause|pause spotify|resume spotify|play spotify
spotify_next|next on spotify|spotify next
spotify_previous|previous on spotify|spotify previous
take_screenshot|take a screenshot|take screenshot|capture screen|capture the screen|screenshot
read_clipboard|read clipboard|what is in clipboard|clipboard content
list_desktop_files|list desktop files|what's on desktop|show desktop files
show_all_drives_space|disk space|storage space|check storage|free space|all drives space
shutdown_computer|shutdown computer|shutdown|shut down|shut down computer|turn off the computer|power off
restart_computer|restart computer|restart|restart the computer|reboot
cancel_shutdown|cancel shutdown|abort shutdown|stop shutdown
lock_computer|lock computer|lock screen|lock the computer
sleep_computer|sleep computer|sleep mode|put computer to sleep
get_ip_address|what is my ip address|ip address|my ip|what is my ip|local ip
get_battery_status|battery status|battery|battery level|how much battery
get_cpu_usage|cpu usage|processor usage|cpu load
get_ram_usage|ram usage|memory usage|how much ram
get_uptime|uptime|system uptime|how long has my computer been on
check_internet_connection|check internet|am i online|internet connection|is my internet working
list_running_processes|running processes|top processes|what's using cpu
get_screen_resolution|screen resolution|display resolution|what is my resolution
open_magnifier|open magnifier|magnifier
open_on_screen_keyboard|on screen keyboard|virtual keyboard|open keyboard
open_narrator|open narrator
open_calendar|open calendar|open my calendar|show calendar|my calendar|my schedule
tell_joke|tell me a joke|joke|make me laugh|say something funny
tell_interesting_fact|tell me something interesting|interesting fact|give me a fact|fun fact
tell_riddle|give me a riddle|riddle|tell me a riddle
flip_coin|flip a coin|heads or tails|coin flip
motivate_me|motivate me|inspire me|motivational quote|give me a quote|i need motivation
say_compliment|compliment me|say something nice|cheer me up
"""
EXACT = {}
COMMANDS = []
for line in _ALIASES.strip().splitlines():
    name, *aliases = line.split("|")
    EXACT.update({alias: name for alias in aliases})
    COMMANDS.append(("Desktop", aliases[0].capitalize(), name.replace("_", " ").capitalize()))

COMMANDS[:0] = [
    ("Media", "Play Pavalamalli on YouTube", "Open the first matching video"),
    ("Media", "I want to listen to the song Pavalamalli", "Understand a natural song request"),
    ("Browser", "Close the current tab", "Ask yes or no before closing"),
    ("Conversation", "Yes, confirm", "Approve the action JARVIS just asked about"),
    ("Conversation", "No, cancel", "Cancel the pending action"),
    ("Productivity", "Daily briefing", "Today's date, unfinished tasks, and upcoming reminders"),
    ("Productivity", "Find notes about project", "Search your saved notes"),
    ("Productivity", "Find tasks about meeting", "Search unfinished tasks"),
    ("Productivity", "Set a timer for five minutes called Tea", "Name a timer"),
    ("Productivity", "Snooze reminder 1 for five minutes", "Reschedule a pending or delivered reminder"),
    ("Essentials", "Open Chrome", "Open an application or website"),
    ("Essentials", "Open my Documents", "Open a familiar folder"),
    ("Essentials", "Search Python tutorials", "Search Google"),
    ("Essentials", "Search YouTube lo-fi music", "Find a video"),
    ("Essentials", "Wikipedia Python", "Read an online summary"),
    ("Essentials", "Weather in Tokyo", "Current weather for a city"),
    ("Productivity", "Take a note Build a new app", "Save a note locally"),
    ("Productivity", "Show my notes", "Read recent notes"),
    ("Productivity", "Add task Review the project", "Add a task"),
    ("Productivity", "Complete task 1", "Complete a task by ID"),
    ("Productivity", "Show tasks", "List unfinished tasks"),
    ("Productivity", "Set a timer for 5 minutes", "Persistent countdown"),
    ("Productivity", "Cancel timer", "Cancel pending countdown timers"),
    ("Productivity", "Remind me in 30 seconds to Stretch", "Reminder with second precision"),
    ("Productivity", "Set alarm for 7:30 am", "Next occurrence of a local time"),
    ("Productivity", "Start focus session", "Start a 25-minute focus timer"),
    ("Productivity", "Show reminders", "List pending reminders and timers"),
    ("Productivity", "Cancel reminder 1", "Cancel a reminder by ID"),
    ("Tools", "Calculate (25 plus 5) times 4", "Arithmetic with parentheses"),
    ("Tools", "What is 15 percent of 200", "Calculate a percentage"),
    ("Tools", "Convert -10 celsius to fahrenheit", "Convert units"),
    ("Tools", "Copy to clipboard Hello World", "Copy text with its original case"),
    ("Tools", "Create folder Projects in documents", "Create a folder"),
    ("Tools", "Create file Ideas", "Create a text file without overwriting"),
    ("Tools", "Write in documents Ideas.txt Build a rocket", "Append to a text file"),
    ("Tools", "Rename Ideas.txt to Plans.txt in documents", "Rename a file"),
    ("Tools", "Move Plans.txt from documents to downloads", "Move a file without replacing another"),
    ("Tools", "Delete file Plans.txt from downloads", "Confirm before moving to Recycle Bin"),
    ("More", "Roll a 20-sided dice", "Custom dice"),
    ("More", "Ask Explain how a rainbow forms", "Optional AI through a local Ollama server"),
    ("More", "Send WhatsApp to +919876543210 Hello", "Open a draft for you to send"),
    ("More", "Send email to user@example.com subject Hi body Hello", "Open Gmail compose"),
]
