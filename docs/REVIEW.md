# Project review — 8 September 2026

The Windows desktop app includes continuous local voice input, neural
speech, captions, typed commands, a five-page workspace, persistent tasks and
notes, timers and reminders, desktop automation, command history, and optional
Ollama questions. Existing user data and the earlier project changes were kept.

## Natural speech and confirmation repair

The reported failures involve both transcription and action routing. The previous
YouTube play action opened results but never selected a video; confirmations only
accepted confirm/cancel, and close-tab did not require confirmation.

This update installs pinned multilingual Whisper small, adds bounded audio
normalization, preserves audio briefly beyond candidate endpoints, and supplies
limited user name hints for music requests. Ordinary pause/echo suppression and
repetitive-transcript rejection remain. A confident short yes/no may skip Whisper.

Natural media and browser phrasing routes to explicit supported actions. Song-name
questions accept a bare title. YouTube metadata search opens the first video's
watch URL, with search fallback and an honest autoplay limitation. No media or
microphone recordings are downloaded/uploaded by this flow.

Confirmations accept exact short yes/no phrases, start a 10-second reply window
after the spoken question and echo gap, and retain a timely response during decoding.
No affirmative substring or silence can approve an action. Window handles, owner
processes, and titles are remembered across confirmation and checked before closing.

Validation for this update is source review and installation only. No automated
tests, simulated commands, live microphone trials, or playback trials were run at
the user's request. No measured recognition improvement is claimed. Earlier
validation sections below describe older revisions.

## Productivity and performance update

Added a local daily briefing, note and unfinished-task search, named timers, and
snoozing by reminder ID. Missions & Notes now has a debounced search box, briefing
button, and five-minute snooze control. Voice searches return bounded previews;
stored note text and timer names are preserved.

Optimizations made from source review:

- Reminder polls use one indexed connection and take a writer lock only when
  delivery is due, with an atomic recheck to avoid duplicate delivery.
- The GUI polls reminders about once a second. CPU/RAM update at most once every
  two seconds while visible; battery data is cached for ten seconds and disk
  data for thirty seconds.
- History is rebuilt only when the Activity page needs it. Productivity lists
  are refreshed after relevant changes and when opened, with at most 200 items
  per list; searching can retrieve older matches.
- Hidden reactor animation stops. Idle/background animation uses a slower timer,
  unchanged microphone levels avoid redraws, and fixed trigonometry is precomputed.
- Connection cleanup is centralized, common task/reminder lookups are indexed,
  and history retention avoids constructing a 1,000-item NOT IN set.
- Due alerts are displayed together and spoken in a bounded summary.

Existing data is retained. The startup schema change adds indexes, without replacing
tables. This update received source review only: no tests, benchmarks, rendered UI
checks, or live speech trials were run. No measured performance gain is claimed.

## Repeated speech and Alt+J

The repetition report was traced to long repeated-word recognition output being
included verbatim in an unsupported-command reply. Final transcription now drops
decoder loops, high-compression segments, low-confidence segments, and text that is
implausibly long for the captured audio. The fixed app-name hint was removed and
generation is capped at 128 new tokens. Unsupported-command replies are short and
do not read the transcript back. Wake matching accepts a comma after “Hey”.

The desktop shortcut now assigns Alt+J through Windows Explorer. A normal launch
first checks for an existing window belonging to this data profile. It validates
the stored window handle against its process, grants foreground permission, and
posts a show request handled by Qt. A running app is restored without loading a
second speech runtime; a closed app starts through the setup launcher.

This update received source review and shortcut-property inspection only.
No automated tests, simulated hotkey presses, or speech tests were run.

## Missing-model startup recovery

The desktop shortcut previously launched main.py directly and skipped the setup
launcher. It now opens Start JARVIS.cmd, which installs missing dependencies and
models before starting the interface. The microphone worker also recovers missing
recognition and command models, including after a profile change. Download failures
remain visible on the dashboard and log the exact model location.

The reported missing-model screen was reviewed alongside local files and shortcut
configuration. The selected Indian English model files were present during this
review, so the exact cause of the earlier missing-file result was not established.
No tests or live microphone checks were run for this repair.

## Latest pause and command fixes

The microphone discards audio while transcribing, executing, replying, and waiting
through the configured gap. The UI now shows an amber Paused state and a countdown
(default three seconds) followed by Ready. It distinguishes preliminary subtitles,
the final transcript, an accepted command, and the command result. Direct-listening
readiness also updates when window focus changes.

Idle silence is kept to a short pre-roll instead of consuming the 30-second command
limit. The quiet gap is also applied when speech output fails to initialize.

Typed and spoken input now share spoken-number normalization. Natural app-launch,
weather, and world-time phrases are supported, including “please launch Chrome”
and “what is the time now in Japan”. Chrome is found in system or per-user
installations or through Windows App Paths; a failed launch reports a problem.
Unsupported commands report failure separately from the recognized transcript.

These changes received source review only. No automated tests, generated-audio
checks, UI rendering, or live microphone checks were run for this update.
The results below describe the earlier baseline, commit f0af004, and do not
validate this follow-up.

## Earlier baseline fixes

- Corrected the Whisper download manifest from `vocabulary.json` to the upstream
  `vocabulary.txt`. The missing vocabulary was installed and the real model loaded.
- Separated package installation from model downloads. Missing model files no
  longer trigger unnecessary package reinstallations.
- Added `Start JARVIS.cmd --text` and keyboard fallback when automatic voice setup
  fails. Explicit repair failures still return a failure status.
- Made launcher diagnostics report package, model, and native runtime availability
  without initiating setup. Smoke rendering disables microphone and speech.
- Connected direct listening and the pause between commands to Configuration.
  Direct listening is allowed only while the window is active; background speech
  requires the wake phrase or a previously armed command window.
- Added generation checks so cancellation also rejects recognition results already
  queued for the GUI. Microphone workers stay alive until shutdown completes.
- Fixed Windows fallback speech cancellation to stop its underlying speech engine.
- Unified typed and spoken command cleanup while keeping dictated payloads and
  filenames intact. Polite window commands now transfer focus consistently.
- Followed the redirected Windows Desktop folder when listing its contents.
- Fixed page sizing so hidden tabs cannot stretch the main reactor. Primary
  microphone and keyboard controls fit at 1220 × 860 and 980 × 680.
- Updated stale one-shot voice tests and documentation for the continuous workflow.

## Earlier baseline validation

On this Windows machine, using the project Python 3.12.7 environment:

- **76 automated tests passed**. Coverage includes routing, confirmation expiry,
  persistence and concurrency, file protection, captions, real Qt controls, model
  download failure handling, wake/direct recognition, and cancellation.
- **`pip check` passed** with the installed core and voice packages.
- **Real speech models passed** `scripts/check_voice.py`: Alan synthesized two
  phrases, Vosk produced captions, and Whisper transcribed the phrases into the
  expected normalized commands. The script uses generated audio in memory.
- **Launcher setup and diagnostics succeeded**; models and native runtime report ready.
- **All five screens rendered** with the Windows Qt backend at normal and compact
  sizes. Screenshots are generated by `scripts/render_ui.py` into `.test-data/screens`.

The automated suite mocks external effects. It does not delete user files,
shut down the computer, send messages, record the microphone, or open websites.
The generated-audio check does not exercise physical microphone or speaker hardware.
Live weather, Wikipedia, installed external applications, and optional Ollama depend
on the user's environment. The Windows CI matrix is configured for Python
3.11–3.13; remote CI execution has not been claimed.

## Repeat the checks

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe bootstrap.py --diagnose
.venv/Scripts/python.exe scripts/check_voice.py
.venv/Scripts/python.exe scripts/render_ui.py
```

Keep JARVIS running for reminder delivery. It does not wake a sleeping or powered-off
computer. Speech commands remain English. Local recognition is not speaker identity
verification, and another voice or audio source can say the wake phrase.
