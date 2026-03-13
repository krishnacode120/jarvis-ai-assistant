# J.A.R.V.I.S — AI Voice Controlled Desktop Assistant

> **Just A Rather Very Intelligent System**  
> A JARVIS-style AI assistant for Windows 10/11, built entirely with Python and PyQt5.

---

## Features

- 🎤 **Voice recognition** — speak naturally, JARVIS listens via Google Speech API
- 🔊 **Voice responses** — pyttsx3 text-to-speech with configurable voice/speed
- 🖥️ **Futuristic GUI** — animated dark dashboard with real-time system stats
- ⚙️ **Desktop automation** — open/close apps, window snapping, screenshots
- 🎵 **Media control** — play/pause, next/previous track, volume control
- 📂 **File management** — create folders/files, open system folders
- 📊 **System monitoring** — live CPU, RAM, battery, disk usage
- 📖 **Wikipedia search** — instant spoken knowledge summaries
- ⏱️ **Timers & notes** — voice-activated timers and note-taking
- 🌦️ **Weather** — current weather via OpenWeatherMap API
- 🧮 **Math** — calculations, unit conversions, square roots, percentages
- 🎲 **Fun** — jokes, coin flip, dice roll, magic 8-ball, motivational quotes
- 📨 **Messaging** — WhatsApp messages, Gmail compose via pywhatkit

---

## Folder Structure

```
jarvis_ai_assistant/
├── main.py                 # Entry point
├── voice_engine.py         # Speech-to-text + text-to-speech
├── command_processor.py    # Command parsing and dispatch
├── automation_tasks.py     # All automation actions
├── gui_interface.py        # PyQt5 GUI dashboard
├── system_monitor.py       # psutil system metrics
│
├── assets/
├── screenshots/            # Auto-saved screenshots
├── requirements.txt
└── README.md
```

---

## Installation

### 1. Install Python 3.9+
Download from [python.org](https://www.python.org/downloads/)

### 2. Install PyAudio first (Windows needs special handling)
```bash
pip install pyaudio
```
> If it fails, download the matching `.whl` from https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio  
> Then: `pip install PyAudio‑0.2.14‑cp39‑cp39‑win_amd64.whl`

### 3. Install all dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Enable weather voice responses
- Sign up free at [openweathermap.org](https://openweathermap.org/api)
- Open `automation_tasks.py` and replace:  
  `WEATHER_API_KEY = "YOUR_OPENWEATHERMAP_API_KEY"`  
  with your actual key, and set `WEATHER_CITY` to your default city.

---

## Running JARVIS

```bash
python main.py
```

---

## Full Voice Command Reference

### 🗣️ Greetings & Identity
| Say | Response |
|---|---|
| `"Hello"` / `"Hey JARVIS"` | Greeting |
| `"Who are you?"` | Self-introduction |
| `"How are you?"` | Status report |
| `"Thank you"` | Acknowledgement |

### 🕐 Time & Date
| Say | Response |
|---|---|
| `"What is the time"` | Current time |
| `"What is the date"` | Current date |
| `"What day is it"` | Current day of week |

### 📖 Wikipedia
| Say | Response |
|---|---|
| `"Wikipedia Python"` | Wikipedia summary of Python |
| `"Wiki Machine Learning"` | Wikipedia summary of ML |

### 💻 Open Applications
| Say | Opens |
|---|---|
| `"Open Chrome"` | Google Chrome |
| `"Open Firefox"` | Firefox |
| `"Open Edge"` | Microsoft Edge |
| `"Open YouTube"` | YouTube in browser |
| `"Open Gmail"` | Gmail in browser |
| `"Open GitHub"` | GitHub in browser |
| `"Open WhatsApp"` | WhatsApp Web |
| `"Open Netflix"` | Netflix in browser |
| `"Open Spotify"` | Spotify Web |
| `"Open ChatGPT"` | ChatGPT in browser |
| `"Open Notepad"` | Notepad |
| `"Open Calculator"` | Calculator |
| `"Open VS Code"` | Visual Studio Code |
| `"Open Paint"` | MS Paint |
| `"Open File Explorer"` | File Explorer |
| `"Open Task Manager"` | Task Manager |
| `"Open Settings"` | Windows Settings |
| `"Open Control Panel"` | Control Panel |
| `"Open Snipping Tool"` | Snipping Tool |
| `"Open PowerShell"` | PowerShell |
| `"Open Terminal"` | Windows Terminal |
| `"Open Word"` | Microsoft Word |
| `"Open Excel"` | Microsoft Excel |
| `"Open PowerPoint"` | Microsoft PowerPoint |
| `"Open Calendar"` | Calendar app |

### ❌ Close Applications
| Say | Action |
|---|---|
| `"Close Chrome"` | Force-closes Chrome |
| `"Close Notepad"` | Force-closes Notepad |
| `"Close Spotify"` | Force-closes Spotify |
| `"Close Discord"` | Force-closes Discord |
| `"Close VS Code"` | Force-closes VS Code |

### 🪟 Window Control
| Say | Action |
|---|---|
| `"Minimize window"` | Minimize active window |
| `"Maximize window"` | Maximize active window |
| `"Close window"` | Close active window (Alt+F4) |
| `"Switch window"` | Alt+Tab |
| `"Show desktop"` | Win+D |
| `"Snap left"` | Snap window to left half |
| `"Snap right"` | Snap window to right half |

### 🎵 Media Control
| Say | Action |
|---|---|
| `"Play music"` / `"Pause music"` | Toggle play/pause |
| `"Next song"` / `"Skip song"` | Next track |
| `"Previous song"` / `"Go back"` | Previous track |
| `"Stop music"` | Stop media |
| `"Play Shape of You on YouTube"` | Search & play on YouTube |

### 🔊 Volume
| Say | Action |
|---|---|
| `"Increase volume"` / `"Louder"` | Volume up |
| `"Decrease volume"` / `"Quieter"` | Volume down |
| `"Mute"` | Toggle mute |

### 🔍 Web Search
| Say | Action |
|---|---|
| `"Search Python tutorials"` | Google search |
| `"Google artificial intelligence"` | Google search |
| `"Search YouTube lo-fi music"` | YouTube search |
| `"Find on maps New York"` | Google Maps |
| `"Translate hello to Spanish"` | Google Translate |
| `"Go to github.com"` | Open website directly |

### 📂 Files & Folders
| Say | Action |
|---|---|
| `"Open my Documents"` | Opens Documents folder |
| `"Open my Downloads"` | Opens Downloads folder |
| `"Open Desktop"` | Opens Desktop folder |
| `"Open Pictures"` | Opens Pictures folder |
| `"Create folder Projects"` | Creates folder on Desktop |
| `"Create file notes"` | Creates notes.txt on Desktop |
| `"List desktop files"` | Lists Desktop contents |
| `"Take a screenshot"` | Saves screenshot to /screenshots |
| `"Copy to clipboard Hello world"` | Copies text to clipboard |
| `"Read clipboard"` | Reads clipboard contents |

### 📝 Notes & Productivity
| Say | Action |
|---|---|
| `"Take a note buy groceries"` | Appends to jarvis_notes.txt |
| `"Show my notes"` | Opens notes file in Notepad |
| `"Set a timer for 5 minutes"` | 5-minute countdown |
| `"Set a timer for 1 hour 30 minutes"` | 90-minute countdown |
| `"Cancel timer"` | Cancels active timer |
| `"Open my calendar"` | Opens Calendar app |
| `"Type hello world"` | Types text into focused window |

### ⚙️ System Commands
| Say | Action |
|---|---|
| `"Shutdown computer"` | Shuts down in 5 seconds |
| `"Restart computer"` | Restarts in 5 seconds |
| `"Cancel shutdown"` | Cancels pending shutdown |
| `"Lock computer"` | Locks Windows session |
| `"Sleep computer"` | Puts PC to sleep |
| `"What is my IP address"` | Returns local IP |
| `"Battery status"` | Battery % and charge status |
| `"CPU usage"` | Current CPU % |
| `"RAM usage"` | Current RAM usage |

### 🧮 Math & Conversions
| Say | Result |
|---|---|
| `"Calculate 25 times 4"` | 100 |
| `"What is 15 plus 37"` | 52 |
| `"Compute 144 divided by 12"` | 12 |
| `"Square root of 81"` | 9 |
| `"What is 45 percentage of 200"` | 22.5% |
| `"Convert 100 km to miles"` | 62.1371 miles |
| `"Convert 70 kg to pounds"` | 154.324 pounds |
| `"Convert 100 celsius to fahrenheit"` | 212°F |
| `"Convert 5 liters to gallons"` | 1.3209 gallons |

### 🌦️ Weather
| Say | Action |
|---|---|
| `"Weather"` | Weather for default city |
| `"Weather in Tokyo"` | Weather for Tokyo |
| `"Temperature in Paris"` | Temperature in Paris |
| `"Forecast for London"` | Forecast for London |

### 🎲 Fun & Extras
| Say | Response |
|---|---|
| `"Tell me a joke"` | Random programmer joke |
| `"Flip a coin"` | Heads or Tails |
| `"Roll a dice"` | 1–6 |
| `"Roll a 20-sided dice"` | 1–20 |
| `"Magic 8 ball will I succeed"` | Random answer |
| `"Motivate me"` | Inspirational quote |

### 📨 Messaging
| Say | Action |
|---|---|
| `"Send WhatsApp to +919876543210 hello there"` | Sends WhatsApp message |
| `"Send email to user@example.com subject Hi body Hello"` | Opens Gmail compose |
| `"Compose email"` | Opens blank Gmail compose |

### 🚪 Exit
| Say | Action |
|---|---|
| `"Exit"` / `"Goodbye"` / `"Stop JARVIS"` | Shuts down the assistant |

---

## VS Code Setup

1. Open the `jarvis_ai_assistant` folder in VS Code
2. Select Python 3.9+ interpreter (`Ctrl+Shift+P` → "Python: Select Interpreter")
3. Open integrated terminal (`Ctrl+\``)
4. Run: `pip install -r requirements.txt`
5. Press `F5` or run `python main.py`

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `pyaudio` install error | Use prebuilt `.whl` from Gohlke's page |
| Microphone not detected | Check Windows microphone permissions (Settings → Privacy → Microphone) |
| "Could not understand audio" | Speak clearly; reduce background noise |
| Chrome not opening | Verify Chrome is at default install path |
| Weather says "no API key" | Add your OpenWeatherMap key in `automation_tasks.py` |
| WhatsApp send fails | Ensure you're logged in to WhatsApp Web in Chrome |

---

## Future Improvements

- [ ] Wake word detection ("Hey JARVIS")
- [ ] Face recognition login via OpenCV
- [ ] Spotify API integration (full playback control)
- [ ] ChatGPT / Claude AI for open-ended questions
- [ ] Command history export (CSV/PDF)
- [ ] Custom hotkey to toggle listening
- [ ] IoT device control via MQTT
- [ ] Multi-language support

---

## License

MIT License — free for personal and educational use.
