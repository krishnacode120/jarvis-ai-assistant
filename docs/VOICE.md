# JARVIS voice guide

Press **Alt+J** after creating the desktop shortcut, or open **Start JARVIS.cmd**.
The desktop hotkey also restores the existing window without starting a second
microphone. Refresh the shortcut in **Configuration → Desktop shortcut** to add
the key combination to an older installation. The first run installs core and voice packages and
speech models. Subsequent runs reuse them. Downloads require internet; recognition,
command transcription, and spoken replies run locally afterward.

Say **Hey Jarvis, open Chrome**, or say **Hey Jarvis**, wait for the reply and the
Ready indication, then speak a command. **Speak now / F8** arms one command without
the wake phrase. **Mute microphone** releases the input device; **Enable microphone**
reconnects it. The microphone listens in the background while enabled, with a pause for every command.

Give one command, then stop speaking. JARVIS shows **Understanding** while it
transcribes, **Processing** while it acts, **Speaking** during its reply, and
**Paused — ready in 3 seconds** afterward. Speak again when **Ready** appears.
Audio during processing, replies, and the countdown is discarded instead of
being queued. The pause still applies with spoken replies disabled.

**Direct commands** in Configuration accepts speech without the wake phrase while
JARVIS is the active window. Disable it to require Hey JARVIS. Background commands
still require the wake phrase or a command window armed with F8 or a wake reply.
Say **Hey Jarvis, go to sleep** to require the wake phrase again until rearmed.
Recognition is not speaker identification: another person's voice or audio source
can say the wake phrase.

**Stop reply** stops speech. **Escape** also disarms the next command and cancels
an outstanding confirmation. Say **confirm** or **cancel** for actions that request
confirmation. Confirmations expire after 30 seconds.

## Recognition and replies

Vosk produces live microphone captions and detects the end of each utterance.
A local CPU Whisper model transcribes the final audio and supplies the text used
for command processing and wake-phrase matching. Indian English is the default
Vosk profile; the final Whisper model recognizes English. Decoding uses no fixed
app-name hint, has a bounded output length, and rejects repetitive, low-confidence,
or implausibly long transcripts before command handling. Unsupported commands get
one short reply rather than having the entire transcript spoken back. Wake matching
also accepts punctuation such as “Hey, Jarvis”.

Piper synthesizes the downloaded **Alan British English** voice. Windows speech
is used if it cannot load, and the dashboard identifies the active voice.
The Windows native speech runtime is prepared before importing Qt.

Audio stays in memory and is not uploaded or saved by the application. Captions
can display background speech without executing it. Only accepted commands enter
history. Capture data is discarded while JARVIS is processing, replying, or waiting
through the configured pause. Speak one command under 30 seconds, pause, and wait
for Ready before the next command.

Web searches, weather, Wikipedia, and cloud-backed Ollama models use their usual
network services. See the README for the optional AI connection and data handling.

## Configuration and captions

Configuration provides automatic microphone startup, direct commands, speech speed,
the pause between commands (default 3 seconds, adjustable from 1–10 seconds), microphone selection and refresh, input
boost (50–300%), recognition profile, and subtitle visibility. Start with 100% boost;
raise it only for quiet speech. Lower it if the dashboard reports clipping.

The desktop shortcut runs **Start JARVIS.cmd** so missing packages and models are
installed before the app opens. If a selected speech profile or the command model
is missing inside the app, the microphone worker downloads it and continues loading.
The dashboard shows setup progress; a failed download explains how to retry with
**Enable microphone**. Changes to the microphone or profile reconnect an active
voice worker after it stops.

The caption panel stays available across all five tabs. Microphone captions update
while speaking. **Preview** is the preliminary text; **Recognized** is the final
Whisper transcript. **Command accepted** and the status-bar result distinguish
recognized speech from a supported action. Reply captions follow each synthesized
sentence or short segment.
**CC Subtitles** hides or restores the panel. **Keyboard backup / Ctrl+K** opens
text input. The keyboard is exposed automatically when the microphone fails.
**F11** toggles fullscreen.

## Everyday voice commands

Try **Daily briefing**, **Find notes about project**,
**Set a timer for five minutes called Tea**, and
**Snooze reminder three for five minutes**. These features work locally and
accept spoken numbers. [Read the productivity guide](PRODUCTIVITY.md).

## Install and repair

- **Start JARVIS.cmd** sets up packages and missing models, then opens the app.
- **Start JARVIS.cmd --text** skips voice installation and opens with voice off.
- **Enable Voice.cmd** reinstalls voice packages and downloads fresh model files.
- **Repair JARVIS.cmd** reinstalls core and voice packages and models, then opens.
- **Start JARVIS.cmd --diagnose** reports readiness without running installation.

Close JARVIS before repairing. Saved notes, tasks, preferences, and history remain
in `%LOCALAPPDATA%/Jarvis`. Models are in its `models` subfolder. `JARVIS_DATA_DIR`
selects a different profile and model directory. If voice setup fails during a
normal launch, keyboard commands remain usable. Retry Enable Voice when connected.

If recognition fails, check Windows microphone permissions, choose the intended
input device, inspect its signal level, and run diagnostics. If Alan cannot load,
inspect `jarvis.log` and check the
[ONNX Runtime installation requirements](https://onnxruntime.ai/docs/install/).

## Models and notices

- [Vosk models](https://alphacephei.com/vosk/models): Indian English
  `vosk-model-small-en-in-0.4`, enhanced English `vosk-model-en-us-0.22-lgraph`,
  and lightweight English `vosk-model-small-en-us-0.15`. Only the selected profile
  is required; there is no separate wake model download.
- [Systran faster-whisper-small.en](https://huggingface.co/Systran/faster-whisper-small.en/tree/main):
  the final English transcription model. Its required files include `vocabulary.txt`.
- [Alan voice and model card](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/alan/medium):
  `en_GB-alan-medium`; its model card is downloaded alongside the voice.
- [Piper runtime](https://github.com/OHF-Voice/piper1-gpl) and
  [faster-whisper runtime](https://github.com/SYSTRAN/faster-whisper).

Downloaded models and third-party speech engines retain their own licenses and
are not covered by the application's original license declaration.

## Verification

The latest productivity, performance, repetition, and shortcut changes have not been run
through tests or live microphone checks, at the user's request. The commands below
are optional development instructions, not validation performed for this update.

Run `.venv/Scripts/python.exe scripts/check_voice.py` after installation to test
Alan synthesis, Vosk captions, and Whisper transcription using generated audio.
It neither records the microphone nor plays audio or executes desktop commands.
The automated suite additionally checks wake/direct command gating, cancellation,
caption controls, and model installation failures. See [the review](REVIEW.md)
for the current validation results and remaining hardware checks.
