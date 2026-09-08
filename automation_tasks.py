"""
JARVIS - Automation Tasks Module
Handles all desktop automation actions dispatched by the command processor.

Categories:
  - App launching & window control
  - Media / music control
  - File & folder management
  - Web search & browsing
  - System control (shutdown, restart, lock, volume)
  - Productivity (timers, reminders, notes, clipboard)
  - Calculations & unit conversions
  - Weather (OpenWeatherMap API)
  - Fun / jokes
  - WhatsApp & Gmail drafts
"""

import os
import re
import math
import time
import random
import subprocess
import datetime
import threading
import webbrowser
from pathlib import Path
from urllib.parse import urlencode, quote, urlparse
from app_state import data_directory
from safe_math import evaluate

class _DesktopProxy:
    def __getattr__(self, name):
        import pyautogui
        return getattr(pyautogui, name)

pyautogui = _DesktopProxy()
import psutil
import logging

logger = logging.getLogger(__name__)

# ── Optional imports (graceful fallback if not installed) ────────────────────
try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False

# ─── Constants ───────────────────────────────────────────────────────────────
SCREENSHOTS_DIR = str(data_directory() / "screenshots")
WEATHER_API_KEY = os.environ.get("OPENWEATHERMAP_API_KEY", "")
WEATHER_CITY     = "London"                         # Default city

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
VSCODE_PATH = (
    r"C:\Users\{username}\AppData\Local\Programs"
    r"\Microsoft VS Code\Code.exe"
)

# ═══════════════════════════════════════════════════════════════════════════════
#  APP LAUNCHING & WINDOW CONTROL
# ═══════════════════════════════════════════════════════════════════════════════

def open_application(app_name: str) -> str:
    """Open a named application. Returns a status message."""
    app_name = app_name.lower().strip()

    app_map = {
        "chrome":               _launch_chrome,
        "google chrome":        _launch_chrome,
        "firefox":              lambda: _run("firefox.exe"),
        "edge":                 lambda: _run("msedge.exe"),
        "microsoft edge":       lambda: _run("msedge.exe"),
        "youtube":              _open_youtube,
        "google":               lambda: webbrowser.open("https://www.google.com"),
        "gmail":                lambda: webbrowser.open("https://mail.google.com"),
        "github":               lambda: webbrowser.open("https://www.github.com"),
        "linkedin":             lambda: webbrowser.open("https://www.linkedin.com"),
        "twitter":              lambda: webbrowser.open("https://www.twitter.com"),
        "whatsapp":             lambda: webbrowser.open("https://web.whatsapp.com"),
        "chatgpt":              lambda: webbrowser.open("https://chatgpt.com"),
        "netflix":              lambda: webbrowser.open("https://www.netflix.com"),
        "spotify":              lambda: webbrowser.open("https://open.spotify.com"),
        "vs code":              _launch_vscode,
        "vscode":               _launch_vscode,
        "visual studio code":   _launch_vscode,
        "cmd":                  lambda: _run("cmd.exe"),
        "command prompt":       lambda: _run("cmd.exe"),
        "powershell":           lambda: _run("powershell.exe"),
        "terminal":             lambda: _run("wt.exe"),
        "word":                 lambda: _run("WINWORD.EXE"),
        "excel":                lambda: _run("EXCEL.EXE"),
        "powerpoint":           lambda: _run("POWERPNT.EXE"),
        "outlook":              lambda: _run("OUTLOOK.EXE"),
        "onenote":              lambda: _run("ONENOTE.EXE"),
        "notepad":              lambda: _run("notepad.exe"),
        "calculator":           lambda: _run("calc.exe"),
        "paint":                lambda: _run("mspaint.exe"),
        "file explorer":        lambda: _run("explorer.exe"),
        "explorer":             lambda: _run("explorer.exe"),
        "task manager":         lambda: _run("taskmgr.exe"),
        "settings":             lambda: os.startfile("ms-settings:"),
        "control panel":        lambda: _run("control.exe"),
        "snipping tool":        lambda: _run("snippingtool.exe"),
        "camera":               lambda: os.startfile("microsoft.windows.camera:"),
        "store":                lambda: os.startfile("ms-windows-store:"),
        "clock":                lambda: os.startfile("ms-clock:"),
        "maps":                 lambda: os.startfile("bingmaps:"),
        "calendar":             lambda: os.startfile("outlookcal:"),
    }

    for key, action in app_map.items():
        if key == app_name:
            try:
                outcome = action()
                if outcome is False:
                    return f"Could not open {key.title()}. Check your default browser in Windows Settings."
                return f"Opening {key.title()}"
            except Exception as e:
                logger.error(f"Failed to open {key}: {e}")
                return f"I couldn't open {key}. Check that it is installed and can open from the Windows Start menu."

    return f"I don't know how to open '{app_name}'."


def close_application(app_name: str) -> str:
    """Force-close a running process by name."""
    name_map = {
        "chrome":     "chrome.exe",
        "firefox":    "firefox.exe",
        "edge":       "msedge.exe",
        "notepad":    "notepad.exe",
        "word":       "WINWORD.EXE",
        "excel":      "EXCEL.EXE",
        "powerpoint": "POWERPNT.EXE",
        "vlc":        "vlc.exe",
        "spotify":    "Spotify.exe",
        "discord":    "Discord.exe",
        "steam":      "steam.exe",
        "zoom":       "Zoom.exe",
        "teams":      "Teams.exe",
        "skype":      "Skype.exe",
        "vs code":    "Code.exe",
        "vscode":     "Code.exe",
    }
    lower = app_name.lower()
    for key, proc in name_map.items():
        if key == lower.strip():
            try:
                subprocess.run(["taskkill", "/f", "/im", proc], check=True, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                return f"Closed {key.title()}."
            except Exception as e:
                return f"Couldn't close {key}: {e}"
    return f"I don't know the process name for '{app_name}'."


def minimize_window() -> str:
    pyautogui.hotkey("win", "down")
    return "Window minimized."

def maximize_window() -> str:
    pyautogui.hotkey("win", "up")
    return "Window maximized."

def close_window(target=None) -> str:
    from window_target import activate
    activate(target)
    pyautogui.hotkey("alt", "f4")
    return "Window closed."

def switch_window() -> str:
    pyautogui.hotkey("alt", "tab")
    return "Switched to the next window."

def show_desktop() -> str:
    pyautogui.hotkey("win", "d")
    return "Showing desktop."

def snap_window_left() -> str:
    pyautogui.hotkey("win", "left")
    return "Window snapped to the left."

def snap_window_right() -> str:
    pyautogui.hotkey("win", "right")
    return "Window snapped to the right."


# ═══════════════════════════════════════════════════════════════════════════════
#  MEDIA / MUSIC CONTROL
# ═══════════════════════════════════════════════════════════════════════════════

def media_play_pause() -> str:
    pyautogui.press("playpause")
    return "Play / Pause toggled."

def media_next() -> str:
    pyautogui.press("nexttrack")
    return "Skipped to the next track."

def media_previous() -> str:
    pyautogui.press("prevtrack")
    return "Going back to the previous track."

def media_stop() -> str:
    pyautogui.press("stop")
    return "Media stopped."

def increase_volume() -> str:
    for _ in range(5):
        pyautogui.press("volumeup")
    return "Volume increased."

def decrease_volume() -> str:
    for _ in range(5):
        pyautogui.press("volumedown")
    return "Volume decreased."

def mute_volume() -> str:
    pyautogui.press("volumemute")
    return "Volume muted."

def play_on_youtube(query: str) -> str:
    from youtube_player import play
    return play(query)


# ═══════════════════════════════════════════════════════════════════════════════
#  FILE & FOLDER MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════════

# Canonical named-folder paths used throughout this section
NAMED_FOLDERS = {
    "documents": os.path.expanduser("~/Documents"),
    "downloads": os.path.expanduser("~/Downloads"),
    "desktop":   os.path.expanduser("~/Desktop"),
    "pictures":  os.path.expanduser("~/Pictures"),
    "music":     os.path.expanduser("~/Music"),
    "videos":    os.path.expanduser("~/Videos"),
    "screenshots": SCREENSHOTS_DIR,
    "c drive":   "C:\\",
    "d drive":   "D:\\",
}

# The notes file JARVIS writes speech-to-text into
NOTES_FILE = str(data_directory() / "jarvis_notes.txt")


def _resolve_folder(name: str) -> str | None:
    key = name.lower().strip().removeprefix("my ")
    if key in NAMED_FOLDERS:
        # Follow redirected Windows known folders (including OneDrive).
        registry_names = {"desktop": "Desktop", "documents": "Personal", "pictures": "My Pictures",
                          "music": "My Music", "videos": "My Video",
                          "downloads": "{374DE290-123F-4565-9164-39C4925E467B}"}
        if os.name == "nt" and key in registry_names:
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as handle:
                    return os.path.expandvars(winreg.QueryValueEx(handle, registry_names[key])[0])
            except OSError:
                pass
        return NAMED_FOLDERS[key]
    candidate = Path(name).expanduser()
    return str(candidate.resolve()) if candidate.is_dir() else None


# ── Open folders ──────────────────────────────────────────────────────────────

def open_downloads() -> str:
    return open_folder("downloads")

def open_documents() -> str:
    return open_folder("documents")

def open_pictures() -> str:
    return open_folder("pictures")

def open_desktop_folder() -> str:
    return open_folder("desktop")

def open_screenshots_folder() -> str:
    return open_folder("screenshots")

def open_folder(path: str) -> str:
    target = _resolve_folder(path)
    if target:
        if path.lower().strip() == "screenshots":
            Path(target).mkdir(parents=True, exist_ok=True)
        if not Path(target).is_dir():
            return f"The folder {path} does not exist yet."
        os.startfile(target)
        return f"Opening {path}."
    return f"I couldn't find a folder called '{path}'."


# ── Create ────────────────────────────────────────────────────────────────────

def create_folder(name: str, location: str = "desktop") -> str:
    target = _file_path(location, name)
    target.mkdir(exist_ok=False)
    return f"Created folder '{name}' in {location}."

def create_notes_file(name: str = "jarvis_notes") -> str:
    if not name.lower().endswith(".txt"):
        name += ".txt"
    target = _file_path("desktop", name)
    try:
        with target.open("x", encoding="utf-8") as file:
            file.write("JARVIS Notes\n\n")
    except FileExistsError:
        return f"'{name}' already exists. Its contents were kept."
    return f"Created '{target}'."


# ── Speech-to-text writing ────────────────────────────────────────────────────

def write_to_notes(text: str, filename: str = "jarvis_notes.txt") -> str:
    from app_state import Store
    number = Store().add_note(text)
    return f"Saved note #{number}: {text}"

def write_to_folder_file(folder: str, filename: str, text: str) -> str:
    if not filename.lower().endswith(".txt"):
        filename += ".txt"
    target = _file_path(folder, filename)
    with target.open("a", encoding="utf-8") as file:
        file.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {text}\n")
    return f"Written to {filename} in {folder}: {text}"

def read_notes_file(filename: str = "jarvis_notes.txt") -> str:
    from app_state import Store
    return "\n".join(row["text"] for row in Store().notes()[:10]) or "No notes saved yet."


# ── Delete ────────────────────────────────────────────────────────────────────

def delete_file(filename: str, location: str = "desktop") -> str:
    """Recycle one file. Never fall back to permanent deletion or another folder."""
    target = _file_path(location, filename)
    if not target.is_file():
        return f"No file named '{filename}' in {location}."
    try:
        from send2trash import send2trash
    except ImportError:
        return "Recycle Bin support is missing. Run Start JARVIS.cmd to repair dependencies."
    send2trash(str(target))
    return f"Moved '{filename}' to the Recycle Bin."


# ── Rename ────────────────────────────────────────────────────────────────────

def rename_file(old_name: str, new_name: str, location: str = "desktop") -> str:
    old, new = _file_path(location, old_name), _file_path(location, new_name)
    if not old.is_file():
        return f"No file named '{old_name}' in {location}."
    if new.exists():
        return f"'{new_name}' already exists. Nothing was replaced."
    old.rename(new)
    return f"Renamed '{old_name}' to '{new_name}'."


# ── Move ──────────────────────────────────────────────────────────────────────

def move_file_to_downloads(filename: str, source: str = "desktop") -> str:
    return move_file(filename, source, "downloads")

def move_file(filename: str, source: str, destination: str) -> str:
    import shutil
    old, new = _file_path(source, filename), _file_path(destination, filename)
    if not old.is_file():
        return f"No file named '{filename}' in {source}."
    if new.exists():
        return f"'{filename}' already exists in {destination}. Nothing was replaced."
    shutil.move(str(old), str(new))
    return f"Moved '{filename}' from {source} to {destination}."


# ── Disk space ────────────────────────────────────────────────────────────────

def show_disk_space(drive: str = "C") -> str:
    """
    Show total, used, and free disk space for a drive.
    Example: show_disk_space("C")
    """
    path = f"{drive.upper()}:\\"
    if not os.path.exists(path):
        return f"Drive {drive.upper()} not found."
    try:
        usage = psutil.disk_usage(path)
        total = usage.total / (1024 ** 3)
        used  = usage.used  / (1024 ** 3)
        free  = usage.free  / (1024 ** 3)
        pct   = usage.percent
        return (
            f"Drive {drive.upper()}: "
            f"Total {total:.1f} GB, "
            f"Used {used:.1f} GB ({pct:.0f}%), "
            f"Free {free:.1f} GB."
        )
    except Exception as e:
        return f"Couldn't read disk space: {e}"

def show_all_drives_space() -> str:
    """List space info for all available drives."""
    lines = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            free  = usage.free  / (1024 ** 3)
            total = usage.total / (1024 ** 3)
            pct   = usage.percent
            lines.append(
                f"{part.device}: {total:.0f} GB total, "
                f"{free:.1f} GB free ({pct:.0f}% used)"
            )
        except PermissionError:
            continue
    return ". ".join(lines) if lines else "No drives found."


# ── Screenshot ────────────────────────────────────────────────────────────────

def take_screenshot() -> str:
    """Take a screenshot, save to /screenshots, and announce the filename."""
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filepath = os.path.join(SCREENSHOTS_DIR, f"screenshot_{ts}.png")
    try:
        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)
        return f"Screenshot saved as screenshot_{ts}.png"
    except Exception as e:
        return f"Screenshot failed: {e}"


# ── Clipboard ─────────────────────────────────────────────────────────────────

def copy_to_clipboard(text: str) -> str:
    try:
        proc = subprocess.Popen(["clip"], stdin=subprocess.PIPE, close_fds=True)
        proc.communicate(input=text.encode("utf-16"))
        return f"Copied to clipboard: '{text}'"
    except Exception as e:
        return f"Clipboard error: {e}"

def read_clipboard() -> str:
    result = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                            capture_output=True, text=True, check=True, timeout=5,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return result.stdout.strip() or "Clipboard is empty."

def list_desktop_files() -> str:
    desktop = _resolve_folder("desktop")
    try:
        items = os.listdir(desktop)
        if not items:
            return "Your Desktop is empty."
        names = ", ".join(items[:10])
        more = f" and {len(items)-10} more" if len(items) > 10 else ""
        return f"Desktop contains: {names}{more}."
    except Exception as e:
        return f"Couldn't list Desktop files: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
#  WEB SEARCH & BROWSING
# ═══════════════════════════════════════════════════════════════════════════════

def search_google(query: str) -> str:
    webbrowser.open("https://www.google.com/search?" + urlencode({"q": query}))
    return f"Searching Google for: {query}"

def search_youtube(query: str) -> str:
    webbrowser.open("https://www.youtube.com/results?" + urlencode({"search_query": query}))
    return f"Searching YouTube for: {query}"

def open_website(url: str) -> str:
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or re.search(r"\s", url):
        raise ValueError("Use an http or https website address.")
    webbrowser.open(url)
    return f"Opening {url}"

def search_maps(location: str) -> str:
    webbrowser.open("https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": location}))
    return f"Opening Google Maps for: {location}"

def translate_text(query: str) -> str:
    webbrowser.open("https://translate.google.com/?" + urlencode({"text": query, "op": "translate"}))
    return f"Opening Google Translate for: {query}"


# ═══════════════════════════════════════════════════════════════════════════════
#  TIME, DATE & SYSTEM INFO
# ═══════════════════════════════════════════════════════════════════════════════

def get_time() -> str:
    return f"The current time is {datetime.datetime.now().strftime('%I:%M %p')}"

def get_date() -> str:
    return f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')}"

def get_day() -> str:
    return f"Today is {datetime.datetime.now().strftime('%A')}."

def shutdown_computer() -> str:
    subprocess.run(["shutdown", "/s", "/t", "30"], check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "Shutting down in 30 seconds. Say cancel shutdown to abort."

def restart_computer() -> str:
    subprocess.run(["shutdown", "/r", "/t", "30"], check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "Restarting in 30 seconds. Say cancel shutdown to abort."

def lock_computer() -> str:
    subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "Computer locked."

def sleep_computer() -> str:
    subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "Sleep requested."

def cancel_shutdown() -> str:
    subprocess.run(["shutdown", "/a"], check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "Shutdown cancelled."

def get_ip_address() -> str:
    try:
        import socket
        ip = socket.gethostbyname(socket.gethostname())
        return f"Your local IP address is {ip}"
    except Exception:
        return "Couldn't retrieve IP address."

def get_battery_status() -> str:
    battery = psutil.sensors_battery()
    if battery:
        status = "plugged in" if battery.power_plugged else "on battery"
        return f"Battery is at {battery.percent:.0f}%, {status}."
    return "No battery detected."

def get_cpu_usage() -> str:
    cpu = psutil.cpu_percent(interval=0.5)
    return f"CPU usage is {cpu:.0f} percent."

def get_ram_usage() -> str:
    mem = psutil.virtual_memory()
    used  = mem.used  / (1024 ** 3)
    total = mem.total / (1024 ** 3)
    return f"RAM usage is {mem.percent:.0f}%, that's {used:.1f} of {total:.1f} gigabytes used."


# ═══════════════════════════════════════════════════════════════════════════════
#  PRODUCTIVITY — TIMERS, REMINDERS, NOTES
# ═══════════════════════════════════════════════════════════════════════════════

_active_timers: dict = {}

def set_timer(seconds: int, label: str = "Timer") -> str:
    from app_state import Store
    number = Store().schedule(label, seconds, "timer")
    return f"Timer #{number} saved. Keep JARVIS running for alerts."

def cancel_timer(label: str = "Timer") -> str:
    from app_state import Store
    return f"Cancelled {Store().cancel_reminders(kind='timer')} timer(s)."

def open_calendar() -> str:
    os.startfile("outlookcal:")
    return "Opening Calendar."

def take_note(text: str) -> str:
    return write_to_notes(text)

def show_notes() -> str:
    return read_notes_file()

def type_text(text: str) -> str:
    try:
        time.sleep(0.5)
        pyautogui.typewrite(text, interval=0.04)
        return f"Typed: '{text}'"
    except Exception as e:
        return f"Couldn't type text: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
#  CALCULATIONS & UNIT CONVERSIONS
# ═══════════════════════════════════════════════════════════════════════════════

def calculate(expression: str) -> str:
    return f"The result is {evaluate(expression):g}."

def convert_units(value: float, from_unit: str, to_unit: str) -> str:
    conversions = {
        ("km",  "miles"): 0.621371, ("miles", "km"): 1.60934,
        ("meters", "feet"): 3.28084, ("feet", "meters"): 0.3048,
        ("inches", "cm"): 2.54,     ("cm", "inches"): 0.393701,
        ("kg", "pounds"): 2.20462,  ("pounds", "kg"): 0.453592,
        ("grams", "ounces"): 0.035274, ("ounces", "grams"): 28.3495,
        ("liters", "gallons"): 0.264172, ("gallons", "liters"): 3.78541,
        ("ml", "floz"): 0.033814,  ("floz", "ml"): 29.5735,
        ("kmh", "mph"): 0.621371,   ("mph", "kmh"): 1.60934,
    }
    f = from_unit.lower().replace(" ", "")
    t = to_unit.lower().replace(" ", "")
    # Temperature
    if f in ("c", "celsius") and t in ("f", "fahrenheit"):
        return f"{value}°C = {(value * 9/5) + 32:.2f}°F"
    if f in ("f", "fahrenheit") and t in ("c", "celsius"):
        return f"{value}°F = {(value - 32) * 5/9:.2f}°C"
    if f in ("c", "celsius") and t in ("k", "kelvin"):
        return f"{value}°C = {value + 273.15:.2f} K"
    if f in ("k", "kelvin") and t in ("c", "celsius"):
        return f"{value} K = {value - 273.15:.2f}°C"
    factor = conversions.get((f, t))
    if factor:
        return f"{value} {from_unit} = {value * factor:.4f} {to_unit}"
    return f"I don't know how to convert {from_unit} to {to_unit}."

def square_root(n: float) -> str:
    if n < 0:
        return "Square root of a negative number is not real."
    return f"The square root of {n} is {math.sqrt(n):.4f}"

def percentage(value: float, total: float) -> str:
    return f"{value:g}% of {total:g} is {value * total / 100:g}."


# ═══════════════════════════════════════════════════════════════════════════════
#  WEATHER
# ═══════════════════════════════════════════════════════════════════════════════

def get_weather(city: str = "") -> str:
    target = city.strip() or WEATHER_CITY
    key = os.environ.get("OPENWEATHERMAP_API_KEY", "")
    if not key:
        webbrowser.open("https://wttr.in/" + quote(target, safe=""))
        return f"Opening current weather for {target}. Set OPENWEATHERMAP_API_KEY for an in-app report."
    if not REQUESTS_OK:
        return "Weather reports require requests. Run Start JARVIS.cmd to repair dependencies."
    try:
        response = requests.get("https://api.openweathermap.org/data/2.5/weather",
                                params={"q": target, "appid": key, "units": "metric"}, timeout=10)
    except requests.RequestException:
        return "Weather is unavailable right now. Check your connection and try again."
    if response.status_code != 200:
        return f"Weather request failed ({response.status_code}). Check your city and API key."
    data = response.json()
    return (f"Current weather in {data['name']}: {data['weather'][0]['description']}. "
            f"Temperature {data['main']['temp']:.0f} C, feels like {data['main']['feels_like']:.0f} C. "
            f"Humidity {data['main']['humidity']}%.")


# ═══════════════════════════════════════════════════════════════════════════════
#  JOKES & FUN
# ═══════════════════════════════════════════════════════════════════════════════

_JOKES = [
    ("Why do programmers prefer dark mode?", "Because light attracts bugs!"),
    ("Why was the JavaScript developer sad?", "Because he didn't know how to null his feelings."),
    ("How many programmers does it take to change a light bulb?", "None — that's a hardware problem."),
    ("Why do Python programmers wear glasses?", "Because they can't C sharp."),
    ("What do you call a sleeping dinosaur?", "A dino-snore!"),
    ("Why don't scientists trust atoms?", "Because they make up everything."),
    ("I told my computer I needed a break.", "Now it won't stop sending me Kit-Kat ads."),
    ("What is a computer's favourite snack?", "Microchips."),
    ("Why was the robot so bad at soccer?", "Because it kept getting booted."),
    ("Why did the developer go broke?", "Because he used up all his cache."),
    ("What does a baby computer call its father?", "Data."),
    ("Why couldn't the bicycle stand on its own?", "Because it was two-tired."),
    ("I'm reading a book on anti-gravity.", "It's impossible to put down."),
]

def tell_joke() -> str:
    setup, punchline = random.choice(_JOKES)
    return f"{setup} ... {punchline}"

def flip_coin() -> str:
    return f"I flipped a coin... it's {random.choice(['Heads', 'Tails'])}!"

def roll_dice(sides: int = 6) -> str:
    return f"Rolling a {sides}-sided die... you got {random.randint(1, sides)}!"

def magic_8ball(question: str = "") -> str:
    responses = [
        "It is certain.", "Without a doubt.", "Yes, definitely.",
        "You may rely on it.", "As I see it, yes.", "Most likely.",
        "Outlook good.", "Reply hazy, try again.", "Ask again later.",
        "Don't count on it.", "My reply is no.", "Very doubtful.",
    ]
    return f"Magic 8-ball says: {random.choice(responses)}"

def motivate_me() -> str:
    quotes = [
        "The only way to do great work is to love what you do. — Steve Jobs",
        "It does not matter how slowly you go as long as you do not stop. — Confucius",
        "Success is not final, failure is not fatal: it is the courage to continue that counts. — Churchill",
        "Believe you can and you're halfway there. — Theodore Roosevelt",
        "Push yourself, because no one else is going to do it for you.",
        "Dream it. Believe it. Build it.",
    ]
    return random.choice(quotes)


# ═══════════════════════════════════════════════════════════════════════════════
#  WHATSAPP & EMAIL DRAFTS
# ═══════════════════════════════════════════════════════════════════════════════

def send_whatsapp(phone: str, message: str) -> str:
    number = phone.removeprefix("+")
    if not number.isdigit() or not 7 <= len(number) <= 15:
        raise ValueError("Use a phone number with country code.")
    webbrowser.open(f"https://wa.me/{number}?" + urlencode({"text": message}))
    return f"Opened a WhatsApp draft for {phone}. Review it and press Send in WhatsApp."

def send_email_via_gmail(to: str, subject: str, body: str) -> str:
    import urllib.parse
    params = urllib.parse.urlencode({"to": to, "su": subject, "body": body})
    webbrowser.open(f"https://mail.google.com/mail/?view=cm&fs=1&{params}")
    return f"Opening Gmail compose to {to}."


# ═══════════════════════════════════════════════════════════════════════════════
#  PRIVATE HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _launch_chrome():
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"),
                 os.environ.get("LOCALAPPDATA")):
        if base:
            path = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
            if path.is_file():
                return subprocess.Popen([str(path)])
    return _run("chrome.exe")


def _open_youtube():
    return webbrowser.open("https://www.youtube.com")


def _launch_vscode():
    path = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe"
    if path.is_file():
        subprocess.Popen([str(path)])
    else:
        _run("Code.exe")

def _run(command: str):
    """Launch a known executable without interpreting shell metacharacters."""
    import shutil
    resolved = shutil.which(command)
    if not resolved and os.name == "nt":
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\" + command) as key:
                    resolved = winreg.QueryValue(key, None)
                    break
            except OSError:
                continue
    return subprocess.Popen([resolved or command])


# ═══════════════════════════════════════════════════════════════════════════════
#  SPOTIFY CONTROL  (opens Spotify Web or uses keyboard media keys)
# ═══════════════════════════════════════════════════════════════════════════════

def spotify_open() -> str:
    """Open Spotify desktop app or Spotify Web."""
    try:
        _run("Spotify.exe")
        return "Opening Spotify."
    except Exception:
        webbrowser.open("https://open.spotify.com")
        return "Opening Spotify in your browser."

def spotify_play_song(query: str) -> str:
    """Search for a song on Spotify Web."""
    url = "https://open.spotify.com/search/" + quote(query, safe="")
    webbrowser.open(url)
    return f"Searching Spotify for: {query}"

def spotify_play_pause() -> str:
    pyautogui.press("playpause")
    return "Spotify play/pause toggled."

def spotify_next() -> str:
    pyautogui.press("nexttrack")
    return "Skipped to next track on Spotify."

def spotify_previous() -> str:
    pyautogui.press("prevtrack")
    return "Going back to previous track on Spotify."

def spotify_volume_up() -> str:
    for _ in range(3):
        pyautogui.press("volumeup")
    return "Spotify volume increased."

def spotify_volume_down() -> str:
    for _ in range(3):
        pyautogui.press("volumedown")
    return "Spotify volume decreased."


# ═══════════════════════════════════════════════════════════════════════════════
#  ADVANCED WINDOW CONTROL
# ═══════════════════════════════════════════════════════════════════════════════

def get_open_windows() -> str:
    """Return a list of currently running visible application windows."""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process | Where-Object {$_.MainWindowTitle} | Select-Object -ExpandProperty MainWindowTitle"],
            capture_output=True, text=True, timeout=5, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        titles = [t.strip() for t in result.stdout.strip().splitlines() if t.strip()]
        if not titles:
            return "I couldn't detect any open windows."
        display = ", ".join(titles[:8])
        more = f" and {len(titles)-8} more" if len(titles) > 8 else ""
        return f"Open windows: {display}{more}."
    except Exception as e:
        return f"Couldn't list windows: {e}"

def open_task_view() -> str:
    """Open Windows Task View (Win+Tab)."""
    pyautogui.hotkey("win", "tab")
    return "Opening Task View."

def virtual_desktop_new() -> str:
    """Create a new virtual desktop (Win+Ctrl+D)."""
    pyautogui.hotkey("win", "ctrl", "d")
    return "New virtual desktop created."

def virtual_desktop_next() -> str:
    """Switch to next virtual desktop (Win+Ctrl+Right)."""
    pyautogui.hotkey("win", "ctrl", "right")
    return "Switched to next virtual desktop."

def virtual_desktop_prev() -> str:
    """Switch to previous virtual desktop (Win+Ctrl+Left)."""
    pyautogui.hotkey("win", "ctrl", "left")
    return "Switched to previous virtual desktop."

def zoom_in() -> str:
    """Zoom in using Ctrl++."""
    pyautogui.hotkey("ctrl", "+")
    return "Zoomed in."

def zoom_out() -> str:
    """Zoom out using Ctrl+-."""
    pyautogui.hotkey("ctrl", "-")
    return "Zoomed out."

def zoom_reset() -> str:
    """Reset zoom using Ctrl+0."""
    pyautogui.hotkey("ctrl", "0")
    return "Zoom reset to default."

def scroll_up() -> str:
    pyautogui.scroll(5)
    return "Scrolled up."

def scroll_down() -> str:
    pyautogui.scroll(-5)
    return "Scrolled down."

def press_enter() -> str:
    pyautogui.press("enter")
    return "Pressed Enter."

def press_escape() -> str:
    pyautogui.press("escape")
    return "Pressed Escape."

def select_all() -> str:
    pyautogui.hotkey("ctrl", "a")
    return "Selected all."

def copy_selection() -> str:
    pyautogui.hotkey("ctrl", "c")
    return "Copied selection."

def paste_clipboard() -> str:
    pyautogui.hotkey("ctrl", "v")
    return "Pasted from clipboard."

def undo_action() -> str:
    pyautogui.hotkey("ctrl", "z")
    return "Undone last action."

def redo_action() -> str:
    pyautogui.hotkey("ctrl", "y")
    return "Redone last action."

def save_file() -> str:
    pyautogui.hotkey("ctrl", "s")
    return "File saved."

def new_tab() -> str:
    pyautogui.hotkey("ctrl", "t")
    return "Opened a new tab."

def close_tab(target=None) -> str:
    from window_target import activate
    activate(target)
    pyautogui.hotkey("ctrl", "w")
    return "Closed the current tab."

def reopen_tab() -> str:
    pyautogui.hotkey("ctrl", "shift", "t")
    return "Reopened the last closed tab."

def refresh_page() -> str:
    pyautogui.press("f5")
    return "Page refreshed."

def open_new_window() -> str:
    pyautogui.hotkey("ctrl", "n")
    return "Opened a new window."

def find_in_page() -> str:
    pyautogui.hotkey("ctrl", "f")
    return "Opened find in page."

def go_back() -> str:
    pyautogui.hotkey("alt", "left")
    return "Going back."

def go_forward() -> str:
    pyautogui.hotkey("alt", "right")
    return "Going forward."


# ═══════════════════════════════════════════════════════════════════════════════
#  PRODUCTIVITY — REMINDERS & ALARMS
# ═══════════════════════════════════════════════════════════════════════════════

def set_reminder(minutes: int, message: str) -> str:
    from app_state import Store
    number = Store().schedule(message, minutes * 60)
    return f"Reminder #{number} saved. Keep JARVIS running for alerts."

def set_alarm_time(hour: int, minute: int) -> str:
    """Set an alarm for a specific HH:MM time today (or tomorrow if past)."""
    now = datetime.datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += datetime.timedelta(days=1)
    delay = int((target - now).total_seconds())
    label = f"Alarm at {hour:02d}:{minute:02d}"
    return set_timer(delay, label)

def get_uptime() -> str:
    """Return how long the system has been running."""
    try:
        boot_time = datetime.datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.datetime.now() - boot_time
        hours, rem = divmod(int(uptime.total_seconds()), 3600)
        mins = rem // 60
        return f"Your computer has been running for {hours} hours and {mins} minutes."
    except Exception as e:
        return f"Couldn't get uptime: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
#  FUN — EXTENDED  (facts, trivia, greetings variety)
# ═══════════════════════════════════════════════════════════════════════════════

_INTERESTING_FACTS = [
    "Honey never spoils. Archaeologists have found 3,000-year-old honey in Egyptian tombs that was still perfectly edible.",
    "A group of flamingos is called a flamboyance.",
    "Cleopatra lived closer in time to the Moon landing than to the construction of the Great Pyramid.",
    "Octopuses have three hearts, nine brains, and blue blood.",
    "The human brain generates about 20 watts of power — enough to power a dim light bulb.",
    "Bananas are slightly radioactive because they contain potassium-40.",
    "The shortest war in history lasted only 38 to 45 minutes — it was between Britain and Zanzibar in 1896.",
    "A single strand of spaghetti is called a spaghetto.",
    "Oxford University is older than the Aztec Empire.",
    "Sharks are older than trees. Sharks have existed for about 450 million years, trees for only 350 million.",
    "The total weight of all ants on Earth is comparable to the total weight of all humans.",
    "There are more possible iterations of a chess game than there are atoms in the observable universe.",
    "The word 'nerd' was first coined by Dr. Seuss in 1950, in 'If I Ran the Zoo'.",
    "A bolt of lightning is five times hotter than the surface of the sun.",
    "Crows can recognize and remember human faces, and will hold grudges.",
    "The inventor of the Frisbee was turned into a Frisbee after he died — his ashes were pressed into one.",
    "Wombat droppings are cube-shaped — the only animal known to produce cube-shaped feces.",
    "In space, astronauts cannot cry because there is no gravity to make tears flow.",
    "The average person walks about 100,000 miles in their lifetime — roughly four times the circumference of the Earth.",
    "Python is named after Monty Python's Flying Circus, not the snake.",
    "The first computer bug was a real bug — a moth found trapped in a Harvard Mark II computer in 1947.",
    "JavaScript was created in just 10 days by Brendan Eich in 1995.",
    "There are more stars in the universe than grains of sand on all of Earth's beaches.",
    "A day on Venus is longer than a year on Venus.",
    "Cats have a specialized collarbone that allows them to always land on their feet.",
]

_GREETINGS_RESPONSES = [
    "Hello! All systems online. I'm ready to assist you.",
    "Hi there! JARVIS at your service. What can I do for you today?",
    "Hey! Good to hear from you. How can I assist?",
    "Greetings! I'm fully operational. What's your command?",
    "Hello! I've been waiting. What would you like me to do?",
]

_FAREWELL_RESPONSES = [
    "Goodbye! Have a productive day. JARVIS signing off.",
    "Farewell! Stay awesome. Shutting down voice systems.",
    "See you later! JARVIS going into standby mode.",
    "Goodbye! Call me anytime you need assistance.",
    "Take care! JARVIS offline.",
]

_HOW_ARE_YOU_RESPONSES = [
    "I'm operating at full capacity. All systems nominal!",
    "Running perfectly — no bugs detected. How about you?",
    "All circuits are green. I'm doing great, thank you!",
    "Excellent! My processors are humming along nicely.",
    "Better than ever! What can I help you with?",
]

def tell_interesting_fact() -> str:
    """Return a random interesting fact."""
    return random.choice(_INTERESTING_FACTS)

def get_greeting_response() -> str:
    return random.choice(_GREETINGS_RESPONSES)

def get_farewell_response() -> str:
    return random.choice(_FAREWELL_RESPONSES)

def get_how_are_you_response() -> str:
    return random.choice(_HOW_ARE_YOU_RESPONSES)

def tell_riddle() -> str:
    """Return a random riddle with a pause before the answer."""
    riddles = [
        ("I have cities but no houses live there. I have mountains but no trees grow there. I have water but no fish swim there. What am I?", "A map!"),
        ("The more you take, the more you leave behind. What am I?", "Footsteps!"),
        ("I speak without a mouth and hear without ears. I have no body but I come alive with wind. What am I?", "An echo!"),
        ("What has hands but can't clap?", "A clock!"),
        ("What gets wetter as it dries?", "A towel!"),
        ("I have keys but no locks. I have space but no room. You can enter but can't go inside. What am I?", "A keyboard!"),
        ("What can run but never walks, has a mouth but never talks?", "A river!"),
    ]
    question, answer = random.choice(riddles)
    return f"Here's a riddle: {question} ... Give up? The answer is: {answer}"

def random_number(low: int = 1, high: int = 100) -> str:
    return f"Your random number between {low} and {high} is: {random.randint(low, high)}."

def say_compliment() -> str:
    compliments = [
        "You're doing an amazing job! Keep it up.",
        "You're one of the smartest people I interact with.",
        "Whatever you're working on, I believe in you!",
        "You have excellent taste — you chose JARVIS after all.",
        "Your curiosity and drive are truly impressive.",
    ]
    return random.choice(compliments)


# ═══════════════════════════════════════════════════════════════════════════════
#  SYSTEM — NETWORK & PROCESS INFO
# ═══════════════════════════════════════════════════════════════════════════════

def check_internet_connection() -> str:
    """Ping Google to check internet connectivity."""
    if not REQUESTS_OK:
        return "requests library not installed."
    try:
        requests.get("https://www.google.com", timeout=3)
        return "Internet connection is active. You're online!"
    except Exception:
        return "Internet connection appears to be offline."

def list_running_processes(top: int = 5) -> str:
    """Return top N CPU-consuming processes."""
    try:
        procs = sorted(
            psutil.process_iter(["name", "cpu_percent"]),
            key=lambda p: p.info["cpu_percent"] or 0,
            reverse=True,
        )[:top]
        items = [f"{p.info['name']} ({p.info['cpu_percent']:.1f}%)" for p in procs]
        return "Top processes by CPU: " + ", ".join(items)
    except Exception as e:
        return f"Couldn't list processes: {e}"

def get_screen_resolution() -> str:
    """Return the current screen resolution."""
    try:
        size = pyautogui.size()
        return f"Your screen resolution is {size.width} by {size.height} pixels."
    except Exception as e:
        return f"Couldn't get resolution: {e}"

def open_magnifier() -> str:
    """Open Windows Magnifier."""
    _run("magnify.exe")
    return "Opening Magnifier."

def open_on_screen_keyboard() -> str:
    """Open the on-screen keyboard."""
    _run("osk.exe")
    return "Opening on-screen keyboard."

def open_narrator() -> str:
    """Open Windows Narrator (screen reader)."""
    _run("narrator.exe")
    return "Opening Narrator."



def _file_path(location: str, name: str) -> Path:
    """Constrain file commands to one direct child of the chosen folder."""
    base = _resolve_folder(location)
    if not base:
        raise ValueError(f"Unknown folder: {location}")
    if not name or name != name.strip() or re.search(r'[<>:"/\\\\|?*\x00-\x1f]', name):
        raise ValueError("Use a plain file name without path separators or reserved characters.")
    if name in (".", "..") or name.endswith((".", " ")):
        raise ValueError("Use a valid file name.")
    if re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", name.split(".")[0], re.I):
        raise ValueError("That name is reserved by Windows.")
    root = Path(base).resolve()
    target = root / name
    if target.is_symlink() or target.resolve().parent != root:
        raise ValueError("The file must be directly inside the selected folder.")
    return target
