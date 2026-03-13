"""
JARVIS - Command Processor Module  (v2 — fully expanded)
=========================================================
Interprets recognized voice text and dispatches to the correct action.

Categories handled:
  Greetings & personality · Time / Date · Wikipedia
  App open/close · Window control · Virtual desktops
  Keyboard shortcuts (save, undo, copy, paste, tabs, zoom, scroll…)
  Spotify control · Media control · Volume
  Web search (Google, YouTube, Maps, Translate, direct URL)
  File & folder management (open, create, write, delete, rename, move)
  Disk space · Screenshots · Clipboard
  Notes & speech-to-text · Timers · Reminders · Alarms · Calendar
  System commands (shutdown, restart, lock, sleep, IP, battery, CPU, RAM)
  System info (uptime, resolution, processes, internet check)
  Calculations & unit conversions
  Weather · Fun (jokes, facts, riddles, coin, dice, 8-ball, compliment)
  WhatsApp & Gmail · Exit
"""

import re
import random
import logging
import wikipedia

from automation_tasks import (
    # ── Apps & windows ────────────────────────────────────────────────────────
    open_application, close_application,
    minimize_window, maximize_window, close_window,
    switch_window, show_desktop, snap_window_left, snap_window_right,
    open_task_view, virtual_desktop_new, virtual_desktop_next, virtual_desktop_prev,
    get_open_windows,
    # ── Keyboard shortcuts ────────────────────────────────────────────────────
    zoom_in, zoom_out, zoom_reset,
    scroll_up, scroll_down,
    press_enter, press_escape,
    select_all, copy_selection, paste_clipboard,
    undo_action, redo_action, save_file,
    new_tab, close_tab, reopen_tab, refresh_page,
    open_new_window, find_in_page,
    go_back, go_forward,
    # ── Spotify ───────────────────────────────────────────────────────────────
    spotify_open, spotify_play_song,
    spotify_play_pause, spotify_next, spotify_previous,
    spotify_volume_up, spotify_volume_down,
    # ── Media & volume ────────────────────────────────────────────────────────
    media_play_pause, media_next, media_previous, media_stop,
    increase_volume, decrease_volume, mute_volume,
    play_on_youtube,
    # ── Web ───────────────────────────────────────────────────────────────────
    search_google, search_youtube, open_website, search_maps, translate_text,
    # ── Files & folders — open ────────────────────────────────────────────────
    open_downloads, open_documents, open_pictures,
    open_desktop_folder, open_screenshots_folder, open_folder,
    # ── Files & folders — create ─────────────────────────────────────────────
    create_folder, create_notes_file,
    # ── Files & folders — speech-to-text writing ─────────────────────────────
    write_to_notes, write_to_folder_file, read_notes_file,
    # ── Files & folders — manage ─────────────────────────────────────────────
    delete_file, rename_file, move_file_to_downloads, move_file,
    list_desktop_files,
    # ── Disk, screenshot, clipboard ───────────────────────────────────────────
    show_disk_space, show_all_drives_space,
    take_screenshot, copy_to_clipboard, read_clipboard,
    # ── Productivity ─────────────────────────────────────────────────────────
    take_note, show_notes, set_timer, cancel_timer,
    set_reminder, set_alarm_time,
    open_calendar, type_text,
    # ── System ───────────────────────────────────────────────────────────────
    get_time, get_date, get_day,
    shutdown_computer, restart_computer, lock_computer, sleep_computer,
    cancel_shutdown, get_ip_address, get_battery_status,
    get_cpu_usage, get_ram_usage, get_uptime,
    check_internet_connection, list_running_processes,
    get_screen_resolution, open_magnifier, open_on_screen_keyboard,
    # ── Math ─────────────────────────────────────────────────────────────────
    calculate, convert_units, square_root, percentage,
    # ── Weather ──────────────────────────────────────────────────────────────
    get_weather,
    # ── Fun ──────────────────────────────────────────────────────────────────
    tell_joke, tell_interesting_fact, tell_riddle,
    flip_coin, roll_dice, magic_8ball,
    motivate_me, say_compliment, random_number,
    get_greeting_response, get_farewell_response, get_how_are_you_response,
    # ── Messaging ─────────────────────────────────────────────────────────────
    send_whatsapp, send_email_via_gmail,
)

logger = logging.getLogger(__name__)
WIKI_SENTENCES = 2


class CommandProcessor:
    """
    Parses a voice command string, returns (response_text, action_label).
    Rules are evaluated top-to-bottom; first match wins.
    """

    def process(self, command: str) -> tuple:
        if not command:
            return "I didn't catch that. Please try again.", "no_input"

        cmd = command.lower().strip()
        logger.info(f"Processing: '{cmd}'")

        # ════════════════════════════════════════════════════════════════════
        #  GREETINGS & PERSONALITY
        # ════════════════════════════════════════════════════════════════════
        if any(w in cmd for w in [
            "hello jarvis", "hey jarvis", "hi jarvis",
            "good morning", "good evening", "good afternoon", "good night",
            "hello", "hi there", "hey",
        ]):
            return get_greeting_response(), "greeting"

        if any(w in cmd for w in [
            "who are you", "what are you", "what is your name",
            "introduce yourself", "tell me about yourself",
        ]):
            return (
                "I am JARVIS — Just A Rather Very Intelligent System. "
                "Your personal AI desktop assistant, built with Python. "
                "I can open apps, search the web, manage files, set timers, "
                "tell jokes, check the weather, and much more!", "identity"
            )

        if any(w in cmd for w in ["how are you", "how do you feel", "are you okay", "how's it going"]):
            return get_how_are_you_response(), "status"

        if any(w in cmd for w in ["thank you", "thanks", "thank you jarvis", "cheers"]):
            return "You're very welcome! Always happy to help.", "thanks"

        if any(w in cmd for w in ["you're amazing", "you're great", "well done", "good job", "nice work"]):
            return "Thank you! That means a lot. Now, how else can I assist you?", "compliment_received"

        if "what can you do" in cmd or "help me" in cmd or "list commands" in cmd:
            return (
                "I can open and close apps, search Google and YouTube, "
                "manage your files and folders, take screenshots, set timers, "
                "check the weather, do calculations, tell jokes, play Spotify, "
                "control your windows, send WhatsApp messages, and much more. "
                "Just speak naturally and I'll do my best!", "help"
            )

        # ════════════════════════════════════════════════════════════════════
        #  TIME, DATE & CALENDAR
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["what time", "current time", "tell me the time", "what's the time"]):
            return get_time(), "get_time"

        if any(p in cmd for p in ["what date", "today's date", "current date", "what is the date"]):
            return get_date(), "get_date"

        if any(p in cmd for p in ["what day", "which day", "day is it", "day today"]):
            if "birth" not in cmd:
                return get_day(), "get_day"

        # ════════════════════════════════════════════════════════════════════
        #  WIKIPEDIA
        # ════════════════════════════════════════════════════════════════════
        if "wikipedia" in cmd or cmd.startswith("wiki ") or "tell me about" in cmd:
            query = (cmd.replace("wikipedia", "").replace("wiki", "")
                       .replace("tell me about", "").strip())
            return self._wikipedia_search(query), "wikipedia"

        # ════════════════════════════════════════════════════════════════════
        #  CLOSE APPLICATION  (must come before generic "open" catch-all)
        # ════════════════════════════════════════════════════════════════════
        if cmd.startswith("close ") and "window" not in cmd and "tab" not in cmd:
            app = cmd.replace("close ", "", 1)
            return close_application(app), f"close_{app}"

        # ════════════════════════════════════════════════════════════════════
        #  OPEN APPLICATION  (generic catch-all — must stay near top)
        # ════════════════════════════════════════════════════════════════════
        if cmd.startswith("open "):
            target = cmd.replace("open ", "", 1)
            # Let specific folder routes below handle folder names
            folder_keywords = [
                "downloads", "documents", "pictures", "desktop folder",
                "screenshot folder", "screenshots folder", "my downloads",
                "my documents", "my pictures",
            ]
            if not any(k in target for k in folder_keywords):
                return open_application(target), f"open_{target.replace(' ','_')}"

        if cmd.startswith("go to ") or cmd.startswith("visit "):
            url = cmd.replace("go to ", "").replace("visit ", "")
            return open_website(url), "open_website"

        # ════════════════════════════════════════════════════════════════════
        #  KEYBOARD SHORTCUTS
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["zoom in", "make it bigger", "increase zoom"]):
            return zoom_in(), "zoom_in"
        if any(p in cmd for p in ["zoom out", "make it smaller", "decrease zoom"]):
            return zoom_out(), "zoom_out"
        if any(p in cmd for p in ["reset zoom", "default zoom", "zoom reset"]):
            return zoom_reset(), "zoom_reset"

        if any(p in cmd for p in ["scroll up", "go up", "page up"]):
            return scroll_up(), "scroll_up"
        if any(p in cmd for p in ["scroll down", "go down", "page down"]):
            return scroll_down(), "scroll_down"

        if any(p in cmd for p in ["press enter", "hit enter", "confirm"]):
            return press_enter(), "enter"
        if any(p in cmd for p in ["press escape", "hit escape", "cancel"]) and "don't" not in cmd:
            return press_escape(), "escape"

        if any(p in cmd for p in ["select all", "ctrl a"]):
            return select_all(), "select_all"
        if any(p in cmd for p in ["copy that", "copy selection", "ctrl c"]):
            return copy_selection(), "copy"
        if any(p in cmd for p in ["paste that", "paste it", "ctrl v"]) and "clipboard" not in cmd:
            return paste_clipboard(), "paste"
        if any(p in cmd for p in ["undo", "ctrl z", "undo that"]):
            return undo_action(), "undo"
        if any(p in cmd for p in ["redo", "ctrl y", "redo that"]):
            return redo_action(), "redo"
        if any(p in cmd for p in ["save file", "save document", "ctrl s", "save this"]):
            return save_file(), "save"

        if any(p in cmd for p in ["new tab", "open tab", "open new tab"]):
            return new_tab(), "new_tab"
        if any(p in cmd for p in ["close tab", "close this tab"]):
            return close_tab(), "close_tab"
        if any(p in cmd for p in ["reopen tab", "restore tab", "reopen last tab"]):
            return reopen_tab(), "reopen_tab"
        if any(p in cmd for p in ["refresh", "reload", "f5"]):
            return refresh_page(), "refresh"
        if any(p in cmd for p in ["new window", "open new window"]):
            return open_new_window(), "new_window"
        if any(p in cmd for p in ["find in page", "search in page", "ctrl f"]):
            return find_in_page(), "find"
        if any(p in cmd for p in ["go back", "browser back"]) and "previous" not in cmd:
            return go_back(), "back"
        if any(p in cmd for p in ["go forward", "browser forward"]):
            return go_forward(), "forward"

        # ════════════════════════════════════════════════════════════════════
        #  WINDOW CONTROL
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["minimize", "minimise"]):
            return minimize_window(), "minimize"
        if any(p in cmd for p in ["maximize", "maximise", "fullscreen", "full screen"]):
            return maximize_window(), "maximize"
        if any(p in cmd for p in ["close window", "close this window"]):
            return close_window(), "close_window"
        if any(p in cmd for p in ["switch window", "alt tab", "next window", "switch app"]):
            return switch_window(), "switch_window"
        if any(p in cmd for p in ["show desktop", "hide windows", "minimise all"]):
            return show_desktop(), "show_desktop"
        if "snap left" in cmd or "move window left" in cmd:
            return snap_window_left(), "snap_left"
        if "snap right" in cmd or "move window right" in cmd:
            return snap_window_right(), "snap_right"
        if any(p in cmd for p in ["task view", "open task view", "win tab"]):
            return open_task_view(), "task_view"
        if any(p in cmd for p in ["new virtual desktop", "new desktop", "create desktop"]):
            return virtual_desktop_new(), "vd_new"
        if any(p in cmd for p in ["next desktop", "switch desktop right"]):
            return virtual_desktop_next(), "vd_next"
        if any(p in cmd for p in ["previous desktop", "switch desktop left"]):
            return virtual_desktop_prev(), "vd_prev"
        if any(p in cmd for p in ["list windows", "what windows are open", "show open windows"]):
            return get_open_windows(), "list_windows"

        # ════════════════════════════════════════════════════════════════════
        #  SPOTIFY
        # ════════════════════════════════════════════════════════════════════
        if "open spotify" in cmd or "launch spotify" in cmd or "start spotify" in cmd:
            return spotify_open(), "spotify_open"

        if "spotify" in cmd and any(p in cmd for p in ["play", "search", "find"]):
            query = (cmd.replace("spotify", "").replace("play", "")
                       .replace("search", "").replace("find", "").strip())
            if query:
                return spotify_play_song(query), "spotify_search"
            return spotify_play_pause(), "spotify_play_pause"

        if "spotify" in cmd and any(p in cmd for p in ["pause", "stop"]):
            return spotify_play_pause(), "spotify_pause"
        if "spotify" in cmd and "next" in cmd:
            return spotify_next(), "spotify_next"
        if "spotify" in cmd and any(p in cmd for p in ["previous", "back", "last"]):
            return spotify_previous(), "spotify_prev"
        if "spotify" in cmd and any(p in cmd for p in ["louder", "volume up"]):
            return spotify_volume_up(), "spotify_vol_up"
        if "spotify" in cmd and any(p in cmd for p in ["quieter", "volume down"]):
            return spotify_volume_down(), "spotify_vol_down"

        # ════════════════════════════════════════════════════════════════════
        #  MEDIA CONTROL (generic, non-Spotify)
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["pause music", "play music", "play pause", "resume music", "resume"]):
            return media_play_pause(), "play_pause"
        if any(p in cmd for p in ["next song", "next track", "skip song", "skip track"]):
            return media_next(), "media_next"
        if any(p in cmd for p in ["previous song", "previous track", "last song"]):
            return media_previous(), "media_previous"
        if any(p in cmd for p in ["stop music", "stop playing"]):
            return media_stop(), "media_stop"

        # ════════════════════════════════════════════════════════════════════
        #  VOLUME
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["increase volume", "volume up", "louder", "turn volume up", "turn up volume"]):
            return increase_volume(), "volume_up"
        if any(p in cmd for p in ["decrease volume", "volume down", "quieter", "turn volume down", "turn down volume"]):
            return decrease_volume(), "volume_down"
        if any(p in cmd for p in ["mute", "silence", "mute volume"]):
            return mute_volume(), "mute"

        # ════════════════════════════════════════════════════════════════════
        #  YOUTUBE PLAY
        # ════════════════════════════════════════════════════════════════════
        if "play" in cmd and any(p in cmd for p in ["youtube", "song", "music", "video"]):
            query = (cmd.replace("play", "").replace("on youtube", "").replace("youtube", "")
                       .replace("song", "").replace("music", "").replace("video", "").strip())
            return play_on_youtube(query), "play_youtube"

        # ════════════════════════════════════════════════════════════════════
        #  WEB SEARCH & BROWSING
        # ════════════════════════════════════════════════════════════════════
        if "search youtube" in cmd or "youtube search" in cmd:
            query = cmd.replace("search youtube", "").replace("youtube search", "").strip()
            return search_youtube(query), "youtube_search"

        if "search google" in cmd or "google search" in cmd:
            query = cmd.replace("search google", "").replace("google search", "").strip()
            return search_google(query), "google_search"

        if any(p in cmd for p in ["find on maps", "directions to", "navigate to", "where is", "location of"]):
            location = (cmd.replace("find on maps", "").replace("directions to", "")
                          .replace("navigate to", "").replace("where is", "")
                          .replace("location of", "").strip())
            return search_maps(location), "maps_search"

        if "translate" in cmd:
            query = cmd.replace("translate", "").strip()
            return translate_text(query), "translate"

        if cmd.startswith("search ") or (cmd.startswith("google ") and "open" not in cmd):
            query = cmd.replace("search", "").replace("google", "").strip()
            return search_google(query), "google_search"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Open specific folders
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["open downloads", "open my downloads", "go to downloads", "show downloads"]):
            return open_downloads(), "open_downloads"

        if any(p in cmd for p in ["open documents", "open my documents", "go to documents", "show documents"]):
            return open_documents(), "open_documents"

        if any(p in cmd for p in ["open pictures", "open my pictures", "open photos", "go to pictures", "show pictures"]):
            return open_pictures(), "open_pictures"

        if any(p in cmd for p in ["open desktop folder", "open my desktop", "go to desktop folder"]):
            return open_desktop_folder(), "open_desktop_folder"

        if any(p in cmd for p in ["open screenshots folder", "open screenshot folder",
                                   "show screenshots", "go to screenshots"]):
            return open_screenshots_folder(), "open_screenshots_folder"

        if any(p in cmd for p in ["open folder", "open my folder"]):
            folder = cmd.replace("open folder", "").replace("open my folder", "").strip()
            return open_folder(folder), "open_folder"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Create
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["create new folder", "make new folder", "new folder",
                                   "create folder", "make folder", "create a folder"]):
            raw = (cmd.replace("create new folder", "").replace("make new folder", "")
                      .replace("new folder", "").replace("create folder", "")
                      .replace("make folder", "").replace("create a folder", "").strip())
            location = "desktop"
            name = raw
            for loc in ["documents", "downloads", "pictures", "desktop", "videos", "music"]:
                if f"in {loc}" in raw:
                    location = loc
                    name = raw.replace(f"in {loc}", "").strip()
                    break
            return create_folder(name or "New Folder", location), "create_folder"

        if any(p in cmd for p in ["create notes file", "new notes file", "make notes file",
                                   "create a notes file", "make a notes file"]):
            name = (cmd.replace("create notes file", "").replace("new notes file", "")
                       .replace("make notes file", "").replace("create a notes file", "")
                       .replace("make a notes file", "").strip())
            return create_notes_file(name or "jarvis_notes"), "create_notes_file"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Speech-to-text writing
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["write in notes", "add to notes", "note this down",
                                   "write this down", "dictate to notes", "save to notes"]):
            text = (cmd.replace("write in notes", "").replace("add to notes", "")
                      .replace("note this down", "").replace("write this down", "")
                      .replace("dictate to notes", "").replace("save to notes", "").strip())
            return write_to_notes(text or "..."), "write_notes"

        # "write in documents ideas.txt hello world"
        write_folder_m = self._parse_write_to_folder(cmd)
        if write_folder_m:
            folder, filename, text = write_folder_m
            return write_to_folder_file(folder, filename, text), "write_folder"

        if any(p in cmd for p in ["read my notes", "read notes", "what are my notes",
                                   "read back my notes", "what did i note"]):
            return read_notes_file(), "read_notes"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Delete
        # ════════════════════════════════════════════════════════════════════
        delete_m = self._parse_delete(cmd)
        if delete_m:
            filename, location = delete_m
            return delete_file(filename, location), "delete_file"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Rename
        # ════════════════════════════════════════════════════════════════════
        rename_m = self._parse_rename(cmd)
        if rename_m:
            old_name, new_name, loc = rename_m
            return rename_file(old_name, new_name, loc), "rename_file"

        # ════════════════════════════════════════════════════════════════════
        #  FILES & FOLDERS — Move
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["move to downloads", "move file to downloads", "send to downloads"]):
            filename = (cmd.replace("move to downloads", "").replace("move file to downloads", "")
                          .replace("send to downloads", "").replace("move", "").strip())
            return move_file_to_downloads(filename), "move_downloads"

        move_m = self._parse_move(cmd)
        if move_m:
            filename, src, dest = move_m
            return move_file(filename, src, dest), "move_file"

        # ════════════════════════════════════════════════════════════════════
        #  DISK SPACE
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["disk space", "storage space", "hard drive space",
                                   "how much space", "check storage", "free space",
                                   "check disk", "storage info"]):
            drive_m = re.search(r"\b([c-z])\s*(?:drive|:)\b", cmd)
            if drive_m:
                return show_disk_space(drive_m.group(1)), "disk_space"
            if any(p in cmd for p in ["all drives", "all disks", "every drive"]):
                return show_all_drives_space(), "disk_all"
            return show_disk_space("C"), "disk_space"

        if any(p in cmd for p in ["list desktop", "what's on desktop", "show desktop files"]):
            return list_desktop_files(), "list_desktop"

        # ════════════════════════════════════════════════════════════════════
        #  SCREENSHOT & CLIPBOARD
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["take a screenshot", "take screenshot", "capture screen",
                                   "capture the screen", "screenshot"]):
            return take_screenshot(), "screenshot"

        if "copy to clipboard" in cmd:
            text = cmd.replace("copy to clipboard", "").strip()
            return copy_to_clipboard(text), "clipboard_copy"

        if any(p in cmd for p in ["read clipboard", "what is in clipboard", "clipboard content"]):
            return read_clipboard(), "clipboard_read"

        # ════════════════════════════════════════════════════════════════════
        #  NOTES (simple shorthand)
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["take a note", "note down", "remember that",
                                   "write a note", "jot this down"]):
            note = (cmd.replace("take a note", "").replace("note down", "")
                      .replace("remember that", "").replace("write a note", "")
                      .replace("jot this down", "").strip())
            return write_to_notes(note or "..."), "take_note"

        if any(p in cmd for p in ["show notes", "open notes", "my notes"]):
            return read_notes_file(), "show_notes"

        # ════════════════════════════════════════════════════════════════════
        #  TIMERS
        # ════════════════════════════════════════════════════════════════════
        timer_match = self._parse_timer(cmd)
        if timer_match:
            seconds, label = timer_match
            return set_timer(seconds, label), "set_timer"

        if any(p in cmd for p in ["cancel timer", "stop timer", "remove timer"]):
            return cancel_timer(), "cancel_timer"

        # ════════════════════════════════════════════════════════════════════
        #  REMINDERS
        # ════════════════════════════════════════════════════════════════════
        # "remind me in 10 minutes to call John"
        reminder_m = self._parse_reminder(cmd)
        if reminder_m:
            mins, message = reminder_m
            return set_reminder(mins, message), "set_reminder"

        # ════════════════════════════════════════════════════════════════════
        #  ALARMS
        # ════════════════════════════════════════════════════════════════════
        # "set alarm for 7:30" / "set alarm at 8 am"
        alarm_m = self._parse_alarm(cmd)
        if alarm_m:
            hour, minute = alarm_m
            return set_alarm_time(hour, minute), "set_alarm"

        # ════════════════════════════════════════════════════════════════════
        #  CALENDAR
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["open calendar", "show calendar", "my schedule", "my calendar"]):
            return open_calendar(), "open_calendar"

        # ════════════════════════════════════════════════════════════════════
        #  TYPE TEXT
        # ════════════════════════════════════════════════════════════════════
        if cmd.startswith("type "):
            text = cmd.replace("type ", "", 1)
            return type_text(text), "type_text"

        # ════════════════════════════════════════════════════════════════════
        #  SYSTEM COMMANDS
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["shutdown", "shut down", "turn off the computer", "power off"]):
            return shutdown_computer(), "shutdown"
        if any(p in cmd for p in ["restart", "reboot", "restart the computer"]):
            return restart_computer(), "restart"
        if any(p in cmd for p in ["lock computer", "lock screen", "lock the computer"]):
            return lock_computer(), "lock"
        if any(p in cmd for p in ["sleep computer", "sleep mode", "put computer to sleep"]):
            return sleep_computer(), "sleep"
        if any(p in cmd for p in ["cancel shutdown", "abort shutdown", "stop shutdown"]):
            return cancel_shutdown(), "cancel_shutdown"

        if any(p in cmd for p in ["ip address", "my ip", "what is my ip", "local ip"]):
            return get_ip_address(), "ip_address"
        if any(p in cmd for p in ["battery", "battery level", "how much battery"]):
            return get_battery_status(), "battery"
        if any(p in cmd for p in ["cpu usage", "processor usage", "cpu load"]):
            return get_cpu_usage(), "cpu"
        if any(p in cmd for p in ["ram usage", "memory usage", "how much ram"]):
            return get_ram_usage(), "ram"
        if any(p in cmd for p in ["uptime", "how long has my computer been on", "system uptime"]):
            return get_uptime(), "uptime"
        if any(p in cmd for p in ["check internet", "am i online", "internet connection", "is my internet working"]):
            return check_internet_connection(), "internet_check"
        if any(p in cmd for p in ["running processes", "top processes", "what's using cpu"]):
            return list_running_processes(), "processes"
        if any(p in cmd for p in ["screen resolution", "display resolution", "what is my resolution"]):
            return get_screen_resolution(), "resolution"
        if any(p in cmd for p in ["open magnifier", "magnifier"]):
            return open_magnifier(), "magnifier"
        if any(p in cmd for p in ["on screen keyboard", "virtual keyboard", "open keyboard"]):
            return open_on_screen_keyboard(), "osk"

        # ════════════════════════════════════════════════════════════════════
        #  CALCULATIONS & UNIT CONVERSIONS
        # ════════════════════════════════════════════════════════════════════
        calc_match = self._parse_calculation(cmd)
        if calc_match:
            return calculate(calc_match), "calculate"

        if any(p in cmd for p in ["square root", "sqrt"]):
            nums = re.findall(r"[\d.]+", cmd)
            if nums:
                return square_root(float(nums[0])), "sqrt"

        if any(p in cmd for p in ["percent of", "percentage of"]):
            nums = re.findall(r"[\d.]+", cmd)
            if len(nums) >= 2:
                return percentage(float(nums[0]), float(nums[1])), "percentage"

        convert_match = self._parse_conversion(cmd)
        if convert_match:
            val, from_u, to_u = convert_match
            return convert_units(val, from_u, to_u), "convert"

        # ════════════════════════════════════════════════════════════════════
        #  WEATHER
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["weather", "temperature", "forecast", "is it raining",
                                   "will it rain", "what's the weather"]):
            city = (cmd.replace("weather in", "").replace("weather for", "")
                      .replace("weather", "").replace("temperature in", "")
                      .replace("forecast for", "").replace("forecast", "")
                      .replace("what's the", "").replace("is it raining in", "").strip())
            return get_weather(city), "weather"

        # ════════════════════════════════════════════════════════════════════
        #  FUN — JOKES, FACTS, RIDDLES, GAMES
        # ════════════════════════════════════════════════════════════════════
        if any(p in cmd for p in ["tell me a joke", "joke", "make me laugh", "say something funny"]):
            return tell_joke(), "joke"

        if any(p in cmd for p in ["tell me something interesting", "interesting fact",
                                   "give me a fact", "fun fact", "did you know"]):
            return tell_interesting_fact(), "fact"

        if any(p in cmd for p in ["riddle", "give me a riddle", "tell me a riddle"]):
            return tell_riddle(), "riddle"

        if any(p in cmd for p in ["flip a coin", "heads or tails", "coin flip"]):
            return flip_coin(), "flip_coin"

        if any(p in cmd for p in ["roll dice", "roll a dice", "roll a die", "roll the dice"]):
            sides_m = re.search(r"(\d+)\s*sided", cmd)
            sides = int(sides_m.group(1)) if sides_m else 6
            return roll_dice(sides), "roll_dice"

        if any(p in cmd for p in ["magic 8", "8 ball", "ask the 8 ball"]):
            return magic_8ball(cmd), "8ball"

        if any(p in cmd for p in ["motivate me", "inspire me", "motivational quote",
                                   "give me a quote", "i need motivation"]):
            return motivate_me(), "motivate"

        if any(p in cmd for p in ["compliment me", "say something nice", "cheer me up"]):
            return say_compliment(), "compliment"

        # "give me a random number between 1 and 50"
        rng_m = re.search(r"random number.*?(\d+).*?(\d+)", cmd)
        if rng_m or "random number" in cmd:
            if rng_m:
                return random_number(int(rng_m.group(1)), int(rng_m.group(2))), "rng"
            return random_number(), "rng"

        # ════════════════════════════════════════════════════════════════════
        #  MESSAGING — WHATSAPP & EMAIL
        # ════════════════════════════════════════════════════════════════════
        # "send whatsapp to +919876543210 hello there"
        wa_m = re.search(r"send whatsapp (?:to )?(\+?[\d\s]+)\s+(.+)", cmd)
        if wa_m:
            phone   = wa_m.group(1).replace(" ", "")
            message = wa_m.group(2)
            return send_whatsapp(phone, message), "whatsapp"

        # "send email to user@example.com subject Hi body Hello there"
        em_m = re.search(r"send email to ([\w.@]+)\s+subject (.+?)\s+body (.+)", cmd)
        if em_m:
            to, subject, body = em_m.groups()
            return send_email_via_gmail(to, subject, body), "email"

        if any(p in cmd for p in ["send email", "compose email", "write email", "new email"]):
            return send_email_via_gmail("", "", ""), "email_open"

        # ════════════════════════════════════════════════════════════════════
        #  EXIT
        # ════════════════════════════════════════════════════════════════════
        if any(w in cmd for w in ["exit", "quit", "goodbye", "bye", "farewell",
                                   "shut yourself down", "stop jarvis", "turn yourself off"]):
            return get_farewell_response(), "exit"

        # ════════════════════════════════════════════════════════════════════
        #  UNKNOWN
        # ════════════════════════════════════════════════════════════════════
        return (
            f"I'm not sure how to handle that command. "
            f"You can say things like: 'open Chrome', 'search Python', "
            f"'set a timer for 5 minutes', 'weather in Tokyo', "
            f"'tell me a joke', 'play music on Spotify', "
            f"'create folder Projects', or 'what is 25 times 4'.",
            "unknown"
        )

    # ════════════════════════════════════════════════════════════════════════
    #  PRIVATE PARSERS
    # ════════════════════════════════════════════════════════════════════════

    def _wikipedia_search(self, query: str) -> str:
        if not query:
            return "Please specify a topic to search on Wikipedia."
        try:
            summary = wikipedia.summary(query, sentences=WIKI_SENTENCES, auto_suggest=True)
            return summary
        except wikipedia.exceptions.DisambiguationError as e:
            return f"That topic is ambiguous. Did you mean: {', '.join(e.options[:3])}?"
        except wikipedia.exceptions.PageError:
            return f"I couldn't find a Wikipedia page for '{query}'."
        except Exception as e:
            logger.error(f"Wikipedia error: {e}")
            return "Sorry, I had trouble searching Wikipedia."

    def _parse_timer(self, cmd: str):
        """
        Match: 'set a timer for 5 minutes', 'timer 30 seconds', '2 hour timer'
        Returns (total_seconds, label) or None.
        """
        if "timer" not in cmd and "countdown" not in cmd:
            return None
        total = 0
        h = re.search(r"(\d+)\s*hour", cmd)
        m = re.search(r"(\d+)\s*min", cmd)
        s = re.search(r"(\d+)\s*sec", cmd)
        if h: total += int(h.group(1)) * 3600
        if m: total += int(m.group(1)) * 60
        if s: total += int(s.group(1))
        if total == 0:
            nums = re.findall(r"\d+", cmd)
            if nums:
                total = int(nums[0]) * 60   # assume minutes
        return (total, "JARVIS Timer") if total > 0 else None

    def _parse_reminder(self, cmd: str):
        """
        Match: 'remind me in 10 minutes to call John'
                'remind me in 2 hours to take medicine'
        Returns (minutes: int, message: str) or None.
        """
        m = re.search(
            r"remind(?:er)?\s+(?:me\s+)?in\s+(\d+)\s*(minute|hour|second)s?\s+(?:to\s+)?(.+)",
            cmd
        )
        if not m:
            return None
        value   = int(m.group(1))
        unit    = m.group(2)
        message = m.group(3).strip()
        if unit == "hour":
            minutes = value * 60
        elif unit == "second":
            minutes = max(1, value // 60)
        else:
            minutes = value
        return minutes, message

    def _parse_alarm(self, cmd: str):
        """
        Match: 'set alarm for 7:30', 'alarm at 8 am', 'wake me up at 6:45 am'
        Returns (hour: int, minute: int) or None.
        """
        if not any(p in cmd for p in ["alarm", "wake me up at", "wake me at"]):
            return None
        # HH:MM with optional am/pm
        m = re.search(r"(\d{1,2}):(\d{2})\s*(am|pm)?", cmd)
        if m:
            hour   = int(m.group(1))
            minute = int(m.group(2))
            period = m.group(3)
            if period == "pm" and hour != 12:
                hour += 12
            if period == "am" and hour == 12:
                hour = 0
            return hour, minute
        # "8 am" / "10 pm"
        m = re.search(r"(\d{1,2})\s*(am|pm)", cmd)
        if m:
            hour   = int(m.group(1))
            period = m.group(2)
            if period == "pm" and hour != 12:
                hour += 12
            if period == "am" and hour == 12:
                hour = 0
            return hour, 0
        return None

    def _parse_calculation(self, cmd: str):
        """Detect: 'calculate 5 plus 3', 'what is 12 times 4', 'compute 100 / 5'"""
        triggers = ["calculate", "compute", "what is", "what's", "how much is", "evaluate"]
        for t in triggers:
            if t in cmd:
                expr = cmd.replace(t, "").strip()
                expr = (expr.replace("plus", "+").replace("minus", "-")
                           .replace("times", "*").replace("multiplied by", "*")
                           .replace("divided by", "/").replace("over", "/")
                           .replace("power of", "**").replace("squared", "**2")
                           .replace("cubed", "**3").replace("x", "*"))
                if re.search(r"[\d+\-*/]", expr):
                    return expr
        return None

    def _parse_conversion(self, cmd: str):
        """Match: 'convert 100 km to miles', '5 kg to pounds'"""
        pattern = r"(?:convert\s+)?(\d+(?:\.\d+)?)\s+([\w\s]+?)\s+to\s+([\w\s]+)"
        m = re.search(pattern, cmd)
        if m:
            return float(m.group(1)), m.group(2).strip(), m.group(3).strip()
        return None

    def _parse_delete(self, cmd: str):
        """
        Match: 'delete file notes.txt', 'delete notes.txt from downloads',
               'remove report.pdf from desktop'
        Returns (filename, location) or None.
        """
        if not any(p in cmd for p in ["delete", "remove file", "erase"]):
            return None
        m = re.search(r"(?:delete|remove|erase)\s+(?:file\s+)?([\w.\-\s]+?)\s+from\s+(\w+)", cmd)
        if m:
            return m.group(1).strip(), m.group(2).strip()
        m = re.search(r"(?:delete|remove|erase)\s+(?:file\s+)?([\w.\-]+)", cmd)
        if m:
            return m.group(1).strip(), "desktop"
        return None

    def _parse_rename(self, cmd: str):
        """
        Match: 'rename notes.txt to journal.txt',
               'rename notes to journal in documents'
        Returns (old_name, new_name, location) or None.
        """
        if "rename" not in cmd:
            return None
        m = re.search(
            r"rename\s+(?:file\s+)?([\w.\-\s]+?)\s+to\s+([\w.\-\s]+?)\s+in\s+(\w+)", cmd
        )
        if m:
            return m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        m = re.search(r"rename\s+(?:file\s+)?([\w.\-\s]+?)\s+to\s+([\w.\-\s]+)", cmd)
        if m:
            return m.group(1).strip(), m.group(2).strip(), "desktop"
        return None

    def _parse_move(self, cmd: str):
        """
        Match: 'move notes.txt from desktop to documents',
               'move report.pdf to pictures'
        Returns (filename, source, destination) or None.
        """
        if "move" not in cmd:
            return None
        m = re.search(r"move\s+([\w.\-]+)\s+from\s+(\w+)\s+to\s+(\w+)", cmd)
        if m:
            return m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        m = re.search(r"move\s+([\w.\-]+)\s+to\s+(\w+)", cmd)
        if m:
            return m.group(1).strip(), "desktop", m.group(2).strip()
        return None

    def _parse_write_to_folder(self, cmd: str):
        """
        Match: 'write in documents ideas.txt hello world'
               'add to downloads todo.txt buy milk'
        Returns (folder, filename, text) or None.
        """
        m = re.search(
            r"(?:write in|write to|add to|dictate to)\s+(\w+)\s+([\w.\-]+\.txt)\s+(.+)",
            cmd
        )
        if m:
            return m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        return None
