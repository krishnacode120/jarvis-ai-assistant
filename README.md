# J.A.R.V.I.S — Voice Command Centre

A Windows assistant with automatic **Hey JARVIS** activation, local speech
recognition, a downloaded neural voice, and a reactor-style interface.

## Turn it on and speak

Press **Alt+J** after creating the desktop shortcut, or double-click
**JARVIS Desktop Assistant** / **Start JARVIS.cmd**. Alt+J starts JARVIS when closed
and restores its existing window when it is open or minimized. Create or refresh
the shortcut under **Configuration → Desktop shortcut**.
The desktop shortcut runs the setup launcher first, installing any missing model
files before opening the app. The microphone starts automatically unless disabled
in Configuration. JARVIS uses
the downloaded **Alan British English neural voice**, with Windows speech as a fallback.

Say **“Hey Jarvis, open Chrome”**, or say **“Hey Jarvis”**, wait for its reply, and
then speak your command. **Wait for Ready before each new command.** JARVIS pauses
the microphone while understanding, executing, and speaking, then shows a
**three-second countdown** before it listens again. Audio during the pause is
discarded. Change the gap under **Configuration → Pause between commands**
(1–10 seconds). Typing is available under **Keyboard backup**.

**Start JARVIS.cmd** creates the private Python environment and installs voice
packages and models on first use. For another computer, install Python 3.11–3.13
from [python.org](https://www.python.org/downloads/windows/) first, with PATH enabled.
The first installation requires internet access; voice activation, recognition,
and spoken responses run locally after the downloads. If voice setup fails, the
app opens with keyboard input. **Start JARVIS.cmd --text** skips voice installation
and opens with the microphone and spoken replies off.

**Enable Voice.cmd** installs or repairs the voice system. In **Configuration**,
choose the microphone by name, adjust speech speed, and control automatic activation.
**Direct commands** lets you omit the wake phrase while the JARVIS window is active;
turn it off to require Hey JARVIS. **Pause between commands** controls the quiet gap
after a command or spoken reply.
The **Mute microphone** button releases the microphone. **Speak now / F8** accepts
a command without its wake phrase. **Stop reply / Escape** stops neural playback.

## Mark III interface

The voice interface now centres on an animated cyan reactor, live microphone
activity, system telemetry, and a spoken-command transcript. Top navigation opens
missions and notes, command protocols, activity history, and configuration.
**F11** toggles fullscreen.

Tasks, notes, reminders, alarms, focus timers, history export, and optional Ollama
questions remain available. [Read the voice guide](docs/VOICE.md) for details and
model sources. The latest productivity and performance changes were reviewed from
source only; tests, benchmarks, and live microphone checks were not run for this update.
Earlier validation results are recorded separately in [the review](docs/REVIEW.md).

## Natural speech and YouTube

Say **Play Pavalamalli on YouTube**, **I want to listen to the song Pavalamalli**,
or **Open YouTube and play Pavalamalli**. JARVIS opens the first matching video's
watch page. Browser autoplay rules may still require pressing Play. If YouTube
lookup fails, it opens search results with an explanation. No media is downloaded.
Say **Play a song** and then the title when asked; no command prefix is needed
for that reply. **Search for Pavalamalli on YouTube** keeps the search-results view.

**Close the current tab** now asks **yes or no**. Say **Yes, confirm** or **No, cancel**.
The 10-second answer window starts after the spoken question and a short echo pause.
It executes as soon as an answer is recognized. Closing targets the original window;
a changed or closed target is rejected.

Final recognition now uses local multilingual Whisper, with bounded audio
normalization and a short endpoint grace period to retain the end of a request.
**Configuration → Names to recognize** accepts up to eight comma-separated song
or artist names. These hints apply to music requests. Live preview captions may
still change before the final recognized text appears.

These changes received source review only. No tests or live microphone checks
were run. [Read the voice guide](docs/VOICE.md).

## New productivity features

Say **Daily briefing** for today's date, your unfinished task count, recent tasks,
and upcoming reminders. **Find notes about project** and **Find tasks about meeting**
search local saved items. In **Missions & Notes**, the search box filters your lists
and the Daily briefing button gives the same overview.

Name a timer with **Set a timer for five minutes called Tea**. Alerts include their
ID, so **Snooze reminder three for five minutes** can move a pending or delivered
reminder. The selected-reminder button snoozes a pending reminder for five minutes.
See [the productivity guide](docs/PRODUCTIVITY.md) for examples and limits.

Background work has been reduced: history and productivity tables refresh when
needed, reminder polls avoid idle write locks, sensors update at separate intervals,
and hidden reactor animation stops. These changes have not been benchmarked.

## Try these commands

| Command | Result |
| --- | --- |
| Hey JARVIS, open Chrome | Open Chrome |
| Daily briefing | Date, task overview, and upcoming reminders |
| Find notes about project | Search saved notes |
| Find tasks about meeting | Search unfinished tasks |
| Set a timer for five minutes called Tea | Named timer |
| Snooze reminder three for five minutes | Move reminder #3 to five minutes from now |
| Please launch the Chrome browser | Open Chrome using a natural phrase |
| What is the time now in Japan | Local time and date in Japan |
| What's the weather like in Tokyo | Weather for Tokyo |
| Open my Documents | Open a Windows folder |
| Search Python tutorials | Search Google |
| Search YouTube lo-fi music | YouTube results |
| Wikipedia Python | Online summary |
| Take a note Build a reading app | Save a note with original capitalization |
| Add task Review the project | Create a task |
| Complete task 1 | Check off a task by ID |
| Show my notes / Show tasks | Read saved items |
| Set a timer for 1 hour 30 minutes | Save a countdown |
| Remind me in 30 seconds to Stretch | Save a reminder |
| Set alarm for 7:30 am | Next occurrence of that local time |
| Start focus session | Start a 25-minute timer |
| Cancel timer | Cancel countdown timers, including focus sessions |
| Cancel reminder 2 | Cancel a specific reminder/timer/alarm |
| Calculate (25 plus 5) times 4 | 120 |
| What is 15 percent of 200 | 30 |
| Convert -10 celsius to fahrenheit | Temperature conversion |
| Take a screenshot | Save an image in the local data folder |
| Create folder Projects in documents | Create a folder |
| Create file Ideas | Create Ideas.txt on Desktop without overwriting |
| Delete file Plans.txt from downloads | Confirm before moving to Recycle Bin |
| CPU usage / Battery status / Disk space | System information |
| Pause music / Increase volume | Media controls |
| Open new tab / Snap left | Act on the previous window after minimizing JARVIS |
| Shutdown computer | Confirm, then schedule shutdown in 30 seconds |
| Cancel shutdown | Abort scheduled shutdown/restart |
| Send WhatsApp to +919876543210 Hello | Open a draft; you press Send |
| Send email to user@example.com subject Hi body Hello | Open Gmail compose |
| Goodbye | Exit JARVIS |

The **Alt+J** desktop hotkey works from other applications through Windows Explorer.
**Ctrl+K** opens the keyboard backup. **F8** arms voice input without a wake phrase.
These shortcuts work while JARVIS is focused; Hey JARVIS works while the app is running
in the background too.

Say **Confirm** / **Cancel**, or use the on-screen buttons, when requested. Confirmations
accept yes/no and expire 10 seconds after the question and echo pause; another supported command clears them. Force-closing an application
can discard unsaved changes. Keyboard/window actions minimize JARVIS to act on the
previous window.

### Reminders and existing notes

Keep JARVIS running for alerts. Enable **Keep running when the window closes** to
leave it in the tray. Use the tray menu to reopen or quit. Reminders survive
restarts, and missed reminders appear when you reopen the app. JARVIS does not
wake a sleeping or powered-off computer. Windows notification settings can affect
the visibility of alerts.

Existing jarvis_notes.txt files stay in place. **Missions & notes → Import a text
file** copies a UTF-8 text file into the new notebook.

### Optional weather and AI

The saved city is used by **Weather**; **Weather in Tokyo** overrides it for one
request. Weather opens in a browser by default. For an in-app report, set the
**OPENWEATHERMAP_API_KEY** environment variable to your own
[OpenWeatherMap key](https://openweathermap.org/api), then restart. Do not commit
a real key. The forecast alias currently shows current weather, not a multi-day forecast.

For AI, run [Ollama](https://ollama.com/) on this computer and install a model of your
choice. Enter its exact installed model name in Settings, save, then try
**Ask Explain how a rainbow forms**.

Requests use [Ollama's chat API](https://docs.ollama.com/api/chat) at 127.0.0.1:11434.
Only the current question is sent; files, notes, and history are not attached.
Local models run locally; cloud models configured in Ollama may use its cloud
service. Answers are text only and never execute desktop commands. Leave the
model field blank to disable AI.

## Data and troubleshooting

Settings has a button to open **%LOCALAPPDATA%/Jarvis**, containing:

- **jarvis.db**: settings, notes, tasks, reminders, and history.
- **jarvis.log**: rotating diagnostic log.
- **screenshots/**: captured images.

Set **JARVIS_DATA_DIR** before launch for another local profile. Each profile is
limited to one running app instance. Back up its folder with JARVIS closed.

| Problem | Next step |
| --- | --- |
| Python not found | Install supported Python with PATH enabled |
| Setup interrupted / packages missing | Run Start JARVIS.cmd --repair |
| Voice installation fails | Use typed commands; retry Enable Voice.cmd on Python 3.11–3.13 |
| Microphone unavailable | Check Windows permissions, input device, and saved microphone index |
| Nothing recognized | Speak after Ready; check microphone input, boost, and model status |
| Correct subtitles but no action | Use the final recognized caption; read the command result below. In the background, begin with Hey Jarvis |
| Commands overlap | Wait through the Paused countdown; increase Pause between commands in Configuration |
| Recognition produces repeated words | Repetitive or implausibly long transcripts are discarded; repeat a short command after Ready |
| An app does not open | Verify it is installed; some installations need their executable on PATH |
| Already running | Open the existing window or double-click the JARVIS tray icon |
| Ollama unavailable | Start your local server and verify the model name |
| Shortcut broken after moving the project | Run the launcher and recreate the shortcut |

Run **Start JARVIS.cmd --diagnose** from the project folder for diagnostics.
This reports package, model, and runtime status without downloading or reinstalling anything.

## Development

~~~powershell
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe main.py
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe scripts/check_voice.py  # Requires installed voice packages and models
.venv/Scripts/python.exe scripts/render_ui.py   # Saves all pages under .test-data/screens
~~~

Desktop packages are in requirements.txt. Local voice activation and neural speech
packages are in requirements-voice.txt; the launcher installs both. Speech models
are downloaded by voice_assets.py into the local data folder. Windows 10/11 is
the desktop target; automation is Windows-specific.

| Module | Responsibility |
| --- | --- |
| main.py / bootstrap.py | Startup, checks, diagnostics, instance lock |
| ui_workspace.py | Qt dashboard and worker lifecycle |
| gui_interface.py | Compatibility exports |
| command_catalog.py / command_processor.py / productivity_commands.py | Examples, dispatch, confirmation, and local productivity |
| automation_tasks.py | Desktop and web actions |
| app_state.py | SQLite persistence and preferences |
| voice_engine.py / handsfree.py / voice_assets.py | Continuous local recognition and neural speech |
| reactor_ui.py | Animated reactor and microphone activity |
| ai_client.py | Optional AI questions |
| system_monitor.py | Nonblocking system metrics |
| shortcuts.py / scripts/ / window_activation.py | Windows launchers, Alt+J, and existing-window activation |

See [the review](docs/REVIEW.md) for fixed issues and validation scope. CI is
configured for Python 3.11–3.13 on Windows. Hardware and external services require
separate live testing.

## License

The original project declares the MIT License. Downloaded voice models and third-party
speech engines retain their own licenses; see [voice model notices](docs/VOICE.md).

### Repairing voice startup

Close JARVIS and double-click **Repair JARVIS.cmd**. This reinstalls dependencies
and downloads fresh voice models while keeping saved notes, tasks, and settings.
The application loads its speech runtime before Qt to avoid the Windows DLL
conflict. The voice panel identifies Alan or the Windows speech fallback.
See [the voice guide](docs/VOICE.md) for microphone controls and recovery.

### Indian English and live subtitles

Indian-English recognition is selected by default. Configuration includes a
speech accent selector, microphone refresh, and input boost. Live captions show
what the microphone heard, while JARVIS subtitles follow spoken reply segments.
Toggle the caption panel with **CC Subtitles**; it stays available across tabs.
All speech processing remains local. See [the voice guide](docs/VOICE.md).
