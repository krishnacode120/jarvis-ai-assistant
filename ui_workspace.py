"""Desktop workspace with bounded background jobs and persistent productivity tools."""
from __future__ import annotations

import datetime as dt
import html
import logging
import math
import os
import threading
import time
from pathlib import Path
from dataclasses import replace

from native_runtime import prepare_native_runtime
prepare_native_runtime()  # Must precede all Qt imports on Windows.

from PyQt5.QtCore import Qt, QEvent, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMenu, QMessageBox, QProgressBar, QPushButton, QScrollArea,
    QLayout, QSizePolicy, QShortcut, QSpinBox, QTabBar, QStackedWidget, QSystemTrayIcon, QTableWidget,
    QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)
from command_catalog import COMMANDS
from command_text import prepare_command
from spoken_commands import normalize_spoken_command
from conversation import answer, CONFIRM_SECONDS
from command_processor import CONFIRM
from window_target import foreground
import re
from voice_engine import VoiceUnavailable
from handsfree import VoiceWorker, SpeechSignals
from subtitles import SubtitlePanel
from voice_assets import RECOGNITION_PROFILES
from reactor_ui import Reactor, SignalStrip

logger = logging.getLogger(__name__)
STYLE = """
QWidget { background: #040b12; color: #d3e7f2; font-family: 'Segoe UI'; font-size: 10pt; }
QFrame#card { background: #07121e; border: 1px solid #153246; border-radius: 5px; }
QFrame#card QLabel { background: transparent; }
QLabel#muted { color: #688da3; }
QLabel#eyebrow { color: #32d9ff; font: 9pt 'Consolas'; }
QLabel#heading { color: #e0f7ff; font: bold 25pt 'Consolas'; }
QLabel#subheading { color: #82c4df; font: bold 10pt 'Consolas'; }
QPushButton { background: #081c2a; color: #a5d7ec; border: 1px solid #1b4760; border-radius: 4px; padding: 9px 13px; }
QPushButton:hover { color: #e1faff; background: #103346; border-color: #31d8ff; }
QPushButton:disabled { color: #395666; background: #07121b; border-color: #152934; }
QPushButton#primary { background: #06364a; color: #62e3ff; border: 1px solid #22badd; font: bold 10pt 'Consolas'; }
QPushButton#primary:hover { background: #0b526a; }
QLineEdit, QComboBox, QSpinBox { background: #030b13; border: 1px solid #1b3c50; border-radius: 3px; padding: 9px; selection-background-color: #14516a; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #30d9ff; }
QTextBrowser, QListWidget, QTableWidget { background: #040e18; border: 1px solid #133145; border-radius: 3px; padding: 6px; alternate-background-color: #091b29; selection-background-color: #123f53; }
QTabBar::tab { color: #57798e; background: transparent; padding: 14px 22px; border-bottom: 2px solid #102432; font: bold 9pt 'Consolas'; }
QTabBar::tab:selected { color: #45e0ff; background: #071a27; border-bottom: 2px solid #34d8ff; }
QTabBar::tab:hover { color: #c6f4ff; }
QHeaderView::section { background: #0b2231; color: #73acc6; padding: 10px; border: 0; font-weight: 600; }
QTableWidget { gridline-color: #102e40; }
QProgressBar { border: 0; border-radius: 1px; background: #102c3c; height: 4px; }
QProgressBar::chunk { background: #31d6ff; border-radius: 1px; }
QScrollArea { border: 0; }
QScrollBar:vertical { background: #040b12; width: 7px; margin: 2px; }
QScrollBar::handle:vertical { background: #20475d; min-height: 25px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QCheckBox { spacing: 10px; padding: 6px 0; }
QCheckBox::indicator { width: 18px; height: 18px; }
"""


def label(text, style=None, wrap=False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setWordWrap(wrap)
    if style:
        widget.setObjectName(style)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(text)
    if primary:
        widget.setObjectName("primary")
    widget.clicked.connect(callback)
    return widget


def card(title):
    widget = QFrame()
    widget.setObjectName("card")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(12)
    if title:
        layout.addWidget(label(title, "subheading", True))
    return widget, layout


def app_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor("#101720"))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor("#32d9ff"), 3))
    painter.drawEllipse(8, 8, 48, 48)
    painter.setFont(QFont("Segoe UI", 25, QFont.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignCenter, "J")
    painter.end()
    return QIcon(pixmap)


class Worker(QThread):
    result = pyqtSignal(object)

    def __init__(self, callback, parent=None):
        super().__init__(parent)
        self.callback = callback
        self.cancelled = threading.Event()

    def run(self):
        try:
            result = self.callback(self.cancelled)
            if not self.cancelled.is_set():
                self.result.emit(result)
        except VoiceUnavailable as exc:
            if not self.cancelled.is_set():
                self.result.emit(("notice", str(exc)))
        except Exception:
            logger.exception("Background operation failed")
            if not self.cancelled.is_set():
                self.result.emit(("notice", "That operation failed. See the diagnostic log in Settings."))


class PageStack(QStackedWidget):
    """Only the visible page sets scroll-area size; settings cannot stretch the reactor."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout().setSizeConstraint(QLayout.SetNoConstraint)
        self.currentChanged.connect(lambda _: self.updateGeometry())

    def sizeHint(self):
        page = self.currentWidget()
        return page.sizeHint() if page is not None else super().sizeHint()

    def heightForWidth(self, width):
        page = self.currentWidget()
        if page is None or page.layout() is None:
            return -1
        return max(page.minimumSizeHint().height(), page.layout().minimumHeightForWidth(width))

    def hasHeightForWidth(self):
        page = self.currentWidget()
        return page.hasHeightForWidth() if page is not None else False

    def minimumSizeHint(self):
        page = self.currentWidget()
        return page.minimumSizeHint() if page is not None else super().minimumSizeHint()


class JARVISWindow(QMainWindow):
    def __init__(self, voice_engine, command_processor, system_monitor, *, enable_voice=True):
        super().__init__()
        self.ve, self.cp, self.sm = voice_engine, command_processor, system_monitor
        self.store = self.cp.store
        self.settings = self.store.settings()
        if not enable_voice:
            self.settings = replace(self.settings, auto_listen=False, speak_responses=False)
        self.ve.settings = self.settings
        self.worker = None
        self.voice_worker = None
        self._closing = self._force_quit = False
        self._voice_error = ""
        self._last_speech_error = ""
        self._voice_mode = "muted"
        self._voice_hint = "Microphone is off"
        self._restart_voice = False
        self._history_dirty = self._productivity_dirty = True
        self._next_stats_refresh = self._next_reminder_poll = 0.0
        self._upcoming_reminder = None
        self._last_external_window = None
        self.setWindowTitle("J.A.R.V.I.S — Voice Command Centre")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(940, 650)
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen is not None else None
        self.resize(min(1220, available.width() - 24) if available else 1220,
                    min(860, available.height() - 24) if available else 860)
        self.setStyleSheet(STYLE)
        self._build()
        self.speech_signals = SpeechSignals(self)
        self.speech_signals.caption.connect(self._speech_caption)
        self.ve.caption_callback = self.speech_signals.caption.emit
        self._build_tray()
        self._refresh_productivity()
        self._refresh_history()
        self._append("JARVIS", 'Voice interface ready. Say "Hey Jarvis, what is the time?" or say "Hey Jarvis" and wait for my reply.')
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(500)
        self._tick()
        if not enable_voice:
            self._focus_command()
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._focus_command)
        QShortcut(QKeySequence("F8"), self, activated=self._listen)
        QShortcut(QKeySequence("Escape"), self, activated=self._cancel)
        QShortcut(QKeySequence("F11"), self, activated=self._toggle_fullscreen)
        if self.settings.auto_listen:
            QTimer.singleShot(600, self._start_voice)

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 20, 24, 14)
        outer.setSpacing(14)
        header = QHBoxLayout()
        logo = label("J . A . R . V . I . S", "heading")
        logo.setStyleSheet("font: bold 21pt 'Consolas';")
        header.addWidget(logo)
        header.addSpacing(20)
        self.brand_detail = label("PERSONAL INTELLIGENCE SYSTEM\nVOICE COMMAND CENTRE", "eyebrow")
        self.brand_detail.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header.addWidget(self.brand_detail, 1)
        self.clock_label = label("", "eyebrow")
        header.addWidget(self.clock_label)
        header.addSpacing(12)
        self.subtitle_button = QPushButton("CC SUBTITLES")
        self.subtitle_button.setCheckable(True)
        self.subtitle_button.setChecked(self.settings.subtitles_enabled)
        self.subtitle_button.setToolTip("Show or hide live subtitles")
        self.subtitle_button.toggled.connect(self._toggle_subtitles)
        header.addWidget(self.subtitle_button)
        header.addWidget(button("FULLSCREEN", self._toggle_fullscreen))
        outer.addLayout(header)
        self.nav = QTabBar()
        self.nav.setExpanding(False)
        self.nav.setDrawBase(False)
        for title in ("NEURAL CORE", "MISSIONS & NOTES", "PROTOCOLS", "ACTIVITY", "CONFIGURATION"):
            self.nav.addTab(title)
        outer.addWidget(self.nav)
        status_row = QHBoxLayout()
        self.page_title = label("NEURAL CORE", "eyebrow")
        status_row.addWidget(self.page_title)
        status_row.addStretch()
        self.status = label("INITIALIZING VOICE SYSTEM", "eyebrow")
        status_row.addWidget(self.status)
        outer.addLayout(status_row)
        self.pages = PageStack()
        page_scroll = QScrollArea()
        page_scroll.setWidgetResizable(True)
        page_scroll.setWidget(self.pages)
        outer.addWidget(page_scroll, 1)
        for page in (self._assistant_page(), self._productivity_page(), self._commands_page(),
                     self._history_page(), self._settings_page()):
            self.pages.addWidget(page)
        self.nav.currentChanged.connect(self._navigate)
        self.nav.setCurrentIndex(0)
        self.subtitles = SubtitlePanel()
        self.subtitles.setVisible(self.settings.subtitles_enabled)
        outer.addWidget(self.subtitles)
        footer = QHBoxLayout()
        footer.addWidget(label("JARVIS / MARK III", "eyebrow"))
        footer.addStretch()
        footer.addWidget(label("LOCAL VOICE PROCESSING  /  F8 SPEAK  /  F11 FULLSCREEN", "muted"))
        outer.addLayout(footer)

    def _assistant_page(self):
        page = QWidget()
        columns = QHBoxLayout(page)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(16)
        rail_widget = QWidget()
        rail = QVBoxLayout(rail_widget)
        rail.setContentsMargins(0, 0, 0, 0)
        rail.setSpacing(14)
        rail.setSizeConstraint(QLayout.SetMinimumSize)
        telemetry, layout = card("SYSTEM TELEMETRY")
        telemetry.setFixedWidth(180)
        self.metrics = {}
        for name in ("CPU", "Memory", "Disk", "Battery"):
            row = QHBoxLayout()
            row.addWidget(label(name.upper(), "muted"))
            value = label("--", "eyebrow")
            row.addStretch()
            row.addWidget(value)
            layout.addLayout(row)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setTextVisible(False)
            bar.setFixedHeight(4)
            layout.addWidget(bar)
            layout.addSpacing(10)
            self.metrics[name] = (value, bar)
        rail.addWidget(telemetry)
        protocol, protocol_layout = card("VOICE PROTOCOL")
        protocol.setFixedWidth(180)
        for heading, text in [("ACTIVATION", "Hey JARVIS"), ("VOICE", "Alan / British English"),
                              ("RECOGNITION", "English / on-device")]:
            protocol_layout.addWidget(label(heading, "eyebrow"))
            value_label = label(text, "muted", True)
            protocol_layout.addWidget(value_label)
            if heading == "VOICE":
                self.output_voice_label = value_label
            elif heading == "RECOGNITION":
                self.recognition_label = value_label
        self.mic_quality_label = label("Waiting for microphone", "muted", True)
        protocol_layout.addWidget(self.mic_quality_label)
        self.next_reminder = label("No reminders queued.", "muted", True)
        protocol_layout.addWidget(self.next_reminder)
        rail.addWidget(protocol)
        rail.addStretch()
        rail_scroll = QScrollArea()
        rail_scroll.setWidgetResizable(True)
        rail_scroll.setFixedWidth(198)
        rail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rail_scroll.setWidget(rail_widget)
        columns.addWidget(rail_scroll)
        core = self.core_layout = QVBoxLayout()
        core.setSpacing(12)
        self.reactor = Reactor()
        core.addWidget(self.reactor, 1)
        self.live_hint = label('SAY "HEY JARVIS"', "subheading", True)
        self.live_hint.setAlignment(Qt.AlignCenter)
        core.addWidget(self.live_hint)
        self.heard_label = label("Your voice is the command.", "muted", True)
        self.heard_label.setMinimumHeight(36)
        self.heard_label.setAlignment(Qt.AlignCenter)
        self.heard_label.hide()  # Persistent subtitles carry the live transcript.
        self.signal_strip = SignalStrip()
        core.addWidget(self.signal_strip)
        control = QHBoxLayout()
        self.listen_button = button("ENABLE MICROPHONE", self._toggle_voice, True)
        control.addWidget(self.listen_button, 1)
        self.stop_button = button("STOP REPLY", self.ve.stop_speech)
        control.addWidget(self.stop_button)
        core.addLayout(control)
        secondary = QHBoxLayout()
        secondary.addWidget(button("SPEAK NOW", self._listen))
        secondary.addWidget(button("KEYBOARD BACKUP", self._toggle_keyboard))
        core.addLayout(secondary)
        self.keyboard_panel = QWidget()
        keyboard = QHBoxLayout(self.keyboard_panel)
        keyboard.setContentsMargins(0, 0, 0, 0)
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Optional command backup")
        self.command_input.setMaxLength(4000)
        self.command_input.returnPressed.connect(self._submit_input)
        keyboard.addWidget(self.command_input, 1)
        self.send_button = button("SEND", self._submit_input)
        keyboard.addWidget(self.send_button)
        core.addWidget(self.keyboard_panel)
        self.keyboard_panel.hide()
        columns.addLayout(core, 1)
        transmissions, log_layout = card("LIVE TRANSMISSION")
        transmissions.setFixedWidth(290)
        log_layout.addWidget(label("YOU SPEAK. JARVIS RESPONDS.", "eyebrow"))
        self.chat = QTextBrowser()
        self.chat.setOpenExternalLinks(False)
        self.chat.setOpenLinks(False)
        self.chat.document().setMaximumBlockCount(500)
        log_layout.addWidget(self.chat, 1)
        self.confirm_bar = QWidget()
        confirm_layout = QVBoxLayout(self.confirm_bar)
        confirm_layout.setContentsMargins(0, 0, 0, 0)
        confirm_layout.addWidget(label('Say "yes" or "no".', "eyebrow", True))
        confirm_buttons = QHBoxLayout()
        confirm_buttons.addWidget(button("YES / CONFIRM", lambda: self._submit("yes")))
        confirm_buttons.addWidget(button("NO / CANCEL", lambda: self._submit("no")))
        confirm_layout.addLayout(confirm_buttons)
        log_layout.addWidget(self.confirm_bar)
        self.confirm_bar.hide()
        self.voice_examples = label('TRY SAYING\n\n"Hey Jarvis, open Chrome"\n\n"Hey Jarvis, set a timer for five minutes"\n\n"Hey Jarvis, take a note…"', "muted", True)
        log_layout.addWidget(self.voice_examples)
        columns.addWidget(transmissions)
        return page

    def _productivity_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        tools = QHBoxLayout()
        tools.addWidget(button("Daily briefing", lambda: self._submit("Daily briefing"), True))
        self.saved_search = QLineEdit()
        self.saved_search.setPlaceholderText("Search your tasks and notes...")
        self.saved_search.setClearButtonEnabled(True)
        self.saved_search.setMaxLength(200)
        tools.addWidget(self.saved_search, 1)
        layout.addLayout(tools)
        layout.addWidget(label("Up to 200 items per list. Search to find older items.", "muted"))
        self.saved_search_timer = QTimer(self)
        self.saved_search_timer.setSingleShot(True)
        self.saved_search_timer.setInterval(250)
        self.saved_search_timer.timeout.connect(self._refresh_saved_items)
        self.saved_search.textChanged.connect(lambda _: self.saved_search_timer.start())
        columns = QHBoxLayout()
        tasks, task_layout = card("Tasks")
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("What needs doing?")
        self.task_input.returnPressed.connect(self._add_task)
        task_layout.addWidget(self.task_input)
        task_layout.addWidget(button("Add task", self._add_task, True))
        self.task_list = QListWidget()
        self.task_list.setWordWrap(True)
        self.task_list.itemChanged.connect(self._task_changed)
        task_layout.addWidget(self.task_list, 1)
        columns.addWidget(tasks, 1)
        notes, note_layout = card("Notes")
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Capture an idea…")
        self.note_input.returnPressed.connect(self._add_note)
        note_layout.addWidget(self.note_input)
        note_layout.addWidget(button("Save note", self._add_note, True))
        self.note_list = QListWidget()
        self.note_list.setWordWrap(True)
        note_layout.addWidget(self.note_list, 1)
        note_layout.addWidget(button("Import a text file…", self._import_notes))
        columns.addWidget(notes, 1)
        layout.addLayout(columns, 1)
        reminders, reminder_layout = card("Timers & reminders")
        reminder_layout.addWidget(label("Keep JARVIS running for alerts. Missed reminders appear when you reopen it.", "muted", True))
        self.reminder_list = QListWidget()
        self.reminder_list.setMaximumHeight(130)
        reminder_layout.addWidget(self.reminder_list)
        row = QHBoxLayout()
        row.addWidget(button("New reminder", lambda: self._fill_command("Remind me in 10 minutes to ")))
        row.addWidget(button("25-minute focus", lambda: self._submit("Start focus session")))
        row.addWidget(button("Snooze selected / 5 min", self._snooze_selected))
        row.addWidget(button("Cancel selected", self._cancel_reminder))
        reminder_layout.addLayout(row)
        layout.addWidget(reminders)
        return page

    @staticmethod
    def _table(headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(44)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setAlternatingRowColors(True)
        return table

    def _commands_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label("Choose an example to edit before running. Window shortcuts minimize JARVIS to act on your previous window.", "muted", True))
        search = QLineEdit()
        search.setPlaceholderText("Search commands, e.g. music, timer, files…")
        search.textChanged.connect(self._filter_commands)
        layout.addWidget(search)
        self.command_table = self._table(["Category", "Try saying or typing", "What it does"])
        self.command_table.setRowCount(len(COMMANDS))
        for row, entry in enumerate(COMMANDS):
            for col, value in enumerate(entry):
                self.command_table.setItem(row, col, QTableWidgetItem(value))
        self.command_table.cellDoubleClicked.connect(lambda row, col: self._fill_command(COMMANDS[row][1]))
        self.command_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        layout.addWidget(self.command_table, 1)
        layout.addWidget(button("Use selected command", self._use_selected_command, True))
        return page

    def _history_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label("Your latest 1,000 commands stay here. Export them or clear them anytime.", "muted", True))
        self.history_table = self._table(["Time", "Command", "Response"])
        self.history_table.setWordWrap(False)
        layout.addWidget(self.history_table, 1)
        row = QHBoxLayout()
        row.addWidget(button("Export CSV…", self._export_history, True))
        row.addWidget(button("Clear history…", self._clear_history))
        row.addStretch()
        layout.addLayout(row)
        return page

    def _settings_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 8, 0)
        voice, voice_layout = card("Make it yours")
        form = QFormLayout()
        form.setSpacing(12)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.auto_listen_check = QCheckBox("Activate voice automatically when JARVIS opens")
        self.auto_listen_check.setChecked(self.settings.auto_listen)
        form.addRow("Hands-free startup", self.auto_listen_check)
        self.direct_check = QCheckBox("Accept commands without Hey Jarvis while this window is active")
        self.direct_check.setChecked(self.settings.direct_listening)
        form.addRow("Direct commands", self.direct_check)
        self.gap_spin = QSpinBox()
        self.gap_spin.setRange(1, 10)
        self.gap_spin.setSuffix(" seconds")
        self.gap_spin.setValue(self.settings.command_gap_seconds)
        form.addRow("Pause between commands", self.gap_spin)
        self.speak_check = QCheckBox("Respond aloud with the downloaded Alan voice")
        self.speak_check.setChecked(self.settings.speak_responses)
        form.addRow("Voice output", self.speak_check)
        self.rate_spin = QSpinBox()
        self.rate_spin.setRange(100, 250)
        self.rate_spin.setValue(self.settings.speech_rate)
        form.addRow("Speech speed", self.rate_spin)
        self.profile_combo = QComboBox()
        for key, (name, _) in RECOGNITION_PROFILES.items():
            self.profile_combo.addItem(name, key)
        self.profile_combo.setCurrentIndex(max(0, self.profile_combo.findData(self.settings.recognition_profile)))
        form.addRow("Live preview accent", self.profile_combo)
        self.vocabulary_input = QLineEdit(self.settings.speech_vocabulary)
        self.vocabulary_input.setMaxLength(300)
        self.vocabulary_input.setPlaceholderText("Song or artist names, separated by commas")
        form.addRow("Names to recognize", self.vocabulary_input)
        form.addRow("", label("Up to eight names help with music requests. Full commands use local multilingual Whisper.", "muted", True))
        self.subtitle_check = QCheckBox("Show live speech and JARVIS reply subtitles")
        self.subtitle_check.setChecked(self.settings.subtitles_enabled)
        form.addRow("Subtitles", self.subtitle_check)
        self.mic_combo = QComboBox()
        self._refresh_microphones(initial=True)
        microphone_row = QHBoxLayout()
        microphone_row.addWidget(self.mic_combo, 1)
        microphone_row.addWidget(button("Refresh", lambda: self._refresh_microphones()))
        form.addRow("Microphone", microphone_row)
        self.gain_spin = QSpinBox()
        self.gain_spin.setRange(50, 300)
        self.gain_spin.setSingleStep(25)
        self.gain_spin.setSuffix("%")
        self.gain_spin.setValue(self.settings.microphone_gain)
        form.addRow("Microphone boost", self.gain_spin)
        form.addRow("", label("Start at 100%. Increase only if speech is quiet; boost also amplifies background noise.", "muted", True))
        self.city_input = QLineEdit(self.settings.weather_city)
        form.addRow("Default weather city", self.city_input)
        self.tray_check = QCheckBox("Keep running when the window closes")
        self.tray_check.setChecked(self.settings.minimize_to_tray)
        form.addRow("Background reminders", self.tray_check)
        self.model_input = QLineEdit(self.settings.ollama_model)
        self.model_input.setPlaceholderText("Installed model name; blank disables AI")
        form.addRow("Ollama model (optional)", self.model_input)
        voice_layout.addLayout(form)
        voice_layout.addWidget(label("Speak one command, then wait for Ready before the next. Say Hey JARVIS first when this window is in the background. Speech recognition and the Alan voice run on this computer. No microphone audio is uploaded.", "muted", True))
        voice_layout.addWidget(label("For 'Ask …', run Ollama on this computer and enter an installed model name. Only your question is sent to that server. AI answers cannot run commands. Ollama cloud models may use a cloud service.", "muted", True))
        voice_layout.addWidget(button("Save preferences", self._save_settings, True))
        layout.addWidget(voice)
        startup, startup_layout = card("One click to get going")
        startup_layout.addWidget(label("Alt+J opens JARVIS or shows its existing window after creating the desktop shortcut. Start JARVIS.cmd sets up the app. Close JARVIS and use Repair JARVIS.cmd to repair it.", "muted", True))
        row = QHBoxLayout()
        row.addWidget(button("Desktop shortcut", lambda: self._shortcut("desktop")))
        row.addWidget(button("Enable at sign-in", lambda: self._shortcut("startup")))
        row.addWidget(button("Disable at sign-in", lambda: self._shortcut("remove-startup")))
        startup_layout.addLayout(row)
        layout.addWidget(startup)
        data, data_layout = card("Local data & diagnostics")
        data_layout.addWidget(label("Voice input: installed" if self.ve.available() else "Voice input: optional packages not installed", "muted"))
        data_layout.addWidget(label(str(self.store.directory), "muted", True))
        data_layout.addWidget(button("Open data and logs folder", self._open_data))
        layout.addWidget(data)
        layout.addStretch()
        scroll.setWidget(page)
        return scroll

    def _refresh_microphones(self, initial=False):
        selected = self.settings.microphone_index if initial else self.mic_combo.currentData()
        self.mic_combo.clear()
        self.mic_combo.addItem("System default microphone", None)
        try:
            import sounddevice as sd
            apis = sd.query_hostapis()
            for index, device in enumerate(sd.query_devices()):
                if device["max_input_channels"] > 0:
                    api = apis[device["hostapi"]]["name"]
                    self.mic_combo.addItem(f"{device['name']} ({api})", index)
        except Exception:
            logger.debug("Microphone list unavailable", exc_info=True)
        chosen = self.mic_combo.findData(selected)
        if selected is not None and chosen < 0:
            self.mic_combo.addItem(f"Unavailable microphone #{selected} - choose another input", selected)
            chosen = self.mic_combo.count() - 1
        self.mic_combo.setCurrentIndex(max(0, chosen))

    def _toggle_subtitles(self, enabled):
        self.subtitles.setVisible(enabled)
        self.subtitle_check.setChecked(enabled)
        updated = replace(self.settings, subtitles_enabled=enabled)
        try:
            self.store.save_settings(updated)
            self.settings = self.ve.settings = updated
        except Exception as exc:
            self._notice(f"Could not save subtitle preference: {exc}")

    def _speech_caption(self, state, text):
        if self._closing:
            return
        if text:
            self.subtitles.show_caption("jarvis", text, state)
        else:
            self.subtitles.set_status("jarvis", state)

    def _voice_transcript(self, text, final):
        if not self._closing and text:
            self.subtitles.show_caption("you", text, "Recognized" if final else "Preview")

    def _voice_quality(self, text):
        if not self._closing:
            self.mic_quality_label.setText(text)

    def _navigate(self, index):
        self.pages.setCurrentIndex(index)
        self.page_title.setText(self.nav.tabText(index))
        if index == 1 and self._productivity_dirty:
            self._refresh_productivity()
        elif index == 3:
            self._refresh_history()

    def _focus_command(self):
        self.nav.setCurrentIndex(0)
        self.keyboard_panel.show()
        self.command_input.setFocus()

    def _fill_command(self, text):
        self._focus_command()
        self.command_input.setText(text)
        self.command_input.setCursorPosition(len(text))

    def _use_selected_command(self):
        row = self.command_table.currentRow()
        if row >= 0:
            self._fill_command(COMMANDS[row][1])

    def _filter_commands(self, query):
        for row, entry in enumerate(COMMANDS):
            self.command_table.setRowHidden(row, query.casefold() not in " ".join(entry).casefold())

    def _submit_input(self):
        text = self.command_input.text().strip()
        if text and self.worker is None:
            self.command_input.clear()
            self._submit(text)

    def _submit(self, text, received_at=None):
        if self.worker is not None or self._closing:
            return
        self.ve.disarm()
        self.nav.setCurrentIndex(0)
        self._append("YOU", text)
        self.confirm_bar.hide()
        prepared = normalize_spoken_command(prepare_command(text))
        key = prepared.casefold().strip().rstrip("?!.")
        is_confirmation = answer(prepared) is True and self.cp.pending is not None
        target = foreground() or self._last_external_window
        self.cp.window_target = target
        try:
            action_name = self.cp.pending[0].name if is_confirmation else self.cp.resolve(prepared, key).name
        except (ValueError, OverflowError):
            action_name = ""
        received_at = time.monotonic() if received_at is None else received_at
        focus_actions = {
            "minimize_window", "maximize_window", "close_window", "switch_window", "show_desktop",
            "snap_window_left", "snap_window_right", "zoom_in", "zoom_out", "zoom_reset",
            "scroll_up", "scroll_down", "press_enter", "press_escape", "select_all",
            "copy_selection", "paste_clipboard", "undo_action", "redo_action", "save_file",
            "new_tab", "close_tab", "reopen_tab", "refresh_page", "open_new_window",
            "find_in_page", "go_back", "go_forward",
        }
        transfer_focus = action_name in focus_actions or key.startswith("type ")
        if action_name in CONFIRM and not is_confirmation:
            transfer_focus = False
        if transfer_focus:
            self.showMinimized()

        def execute(cancel):
            if transfer_focus and cancel.wait(0.3):
                return ("notice", "Action cancelled before it started.")
            return ("command", self.cp.process(text, received_at=received_at))
        self._start_work(execute, "WORKING…")

    def _start_work(self, callback, status):
        if self.worker is not None or self._closing:
            return
        self.status.setText(status)
        self.ve.set_busy(True)
        self.reactor.set_mode("processing")
        self.send_button.setEnabled(False)
        self.worker = Worker(callback, self)
        self.worker.result.connect(self._on_result)
        self.worker.finished.connect(self._work_finished)
        self.worker.start()

    def _listen(self):
        if self._closing:
            return
        if self.worker is not None:
            self._notice("Wait for the current command to finish.")
            return
        if self.voice_worker is not None and self.voice_worker.stopped.is_set():
            self._notice("The microphone is reconnecting. Press Speak now when it is ready.")
            return
        self.nav.setCurrentIndex(0)
        self._greet_on_ready = False
        if self.voice_worker is None:
            self._start_voice(greet=False)
        self.ve.stop_speech()
        self.ve.arm_command()

    def _cancel(self):
        self.ve.stop_speech()
        self.ve.disarm()
        if self.worker is None and (self.cp.pending or self.cp.media_followup):
            self._submit("cancel")
        else:
            self.heard_label.setText('Standing by for "Hey JARVIS".')

    def _on_result(self, result):
        if self._closing:
            return
        kind, value = result
        if kind == "command":
            response, action = value
            self._append("JARVIS", response)
            outcome = {
                "unknown": "Command not supported - see the reply",
                "invalid": "Command needs a correction - see the reply",
                "error": "Command failed - see the reply",
                "confirmation_required": "Say yes or no after Ready",
                "media_question": "Say the song or video name after Ready",
            }.get(action, "Command handled - see the reply")
            self.statusBar().showMessage(outcome, 15000)
            self.ve.speak(response)
            self.confirm_bar.setVisible(action == "confirmation_required")
            if action in {"confirmation_required", "media_question"}:
                self.cp.defer_reply_window()
                self.ve.arm_command(
                    seconds=CONFIRM_SECONDS if action == "confirmation_required" else 20,
                    confirmation=action == "confirmation_required", media=action == "media_question")
            if action in {
                "take_note", "add_task", "complete_task", "set_timer", "set_named_timer",
                "set_reminder", "set_alarm", "focus", "cancel_reminder", "cancel_timer", "snooze_reminder",
            }:
                self._refresh_productivity()
            self._history_dirty = True
            self._refresh_history()
            if action == "exit":
                self._force_quit = self._closing = True
        else:
            self._append("JARVIS", value)

    def _work_finished(self):
        worker, self.worker = self.worker, None
        if worker is not None:
            worker.deleteLater()
        self.ve.set_busy(False)
        self.send_button.setEnabled(True)
        if self._closing:
            self.close()

    def _append(self, speaker, text):
        if speaker == "JARVIS":
            self.subtitles.show_caption("jarvis", str(text), "Reply")
        color = "#32d9ff" if speaker == "JARVIS" else "#bdcce0"
        safe = html.escape(str(text)).replace("\n", "<br>")
        self.chat.append(f'<p style="margin-top:14px;"><span style="color:{color}; font-weight:600; font-size:9pt;">'
                         f'{speaker} · {dt.datetime.now():%H:%M}</span><br>'
                         f'<span style="color:#e8eef5; font-size:11pt;">{safe}</span></p>')
        self.chat.verticalScrollBar().setValue(self.chat.verticalScrollBar().maximum())

    def _notice(self, message):
        self._append("JARVIS", message)
        self.statusBar().showMessage(message, 10000)

    def _refresh_saved_items(self):
        if self._closing:
            return
        if self.nav.currentIndex() != 1:
            self._productivity_dirty = True
            return
        query = self.saved_search.text().strip()
        try:
            tasks = self.store.tasks(limit=200, query=query)
            notes = self.store.notes(limit=200, query=query)
        except Exception:
            logger.exception("Could not load saved items")
            self._productivity_dirty = True
            self.statusBar().showMessage("Could not load saved items. Try searching again.", 10000)
            return
        self.task_list.blockSignals(True)
        try:
            self.task_list.clear()
            for row in tasks:
                item = QListWidgetItem(f"#{row['id']}  {row['text']}")
                item.setData(Qt.UserRole, row["id"])
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked if row["done"] else Qt.Unchecked)
                item.setToolTip(row["text"])
                self.task_list.addItem(item)
            if not tasks:
                item = QListWidgetItem("No matching tasks." if query else "No tasks yet. Add your first one above.")
                item.setFlags(Qt.NoItemFlags)
                self.task_list.addItem(item)
        finally:
            self.task_list.blockSignals(False)
        self.note_list.clear()
        for row in notes:
            stamp = dt.datetime.fromtimestamp(row["created"]).strftime("%d %b")
            item = QListWidgetItem(f"#{row['id']} · {stamp}\n{row['text']}")
            item.setToolTip(row["text"])
            self.note_list.addItem(item)
        if not notes:
            self.note_list.addItem("No matching notes." if query else "A place for your next idea. Save a note above.")

    def _refresh_productivity(self):
        self._next_reminder_poll = 0.0
        if self.nav.currentIndex() != 1:
            self._productivity_dirty = True
            return
        try:
            reminders = self.store.reminders()
        except Exception:
            logger.exception("Could not load reminders")
            self._productivity_dirty = True
            self.statusBar().showMessage("Could not load reminders. Open this page again to retry.", 10000)
            return
        self._productivity_dirty = False
        self._refresh_saved_items()
        self.reminder_list.clear()
        for row in reminders:
            stamp = dt.datetime.fromtimestamp(row["due"]).strftime("%d %b, %H:%M:%S")
            item = QListWidgetItem(f"#{row['id']} · {stamp} · {row['label']}")
            item.setData(Qt.UserRole, row["id"])
            self.reminder_list.addItem(item)
        if not self.reminder_list.count():
            item = QListWidgetItem("No reminders queued. Set a timer or plan a focus session.")
            item.setFlags(Qt.NoItemFlags)
            self.reminder_list.addItem(item)

    def _add_task(self):
        text = self.task_input.text().strip()
        if text:
            try:
                self.store.add_task(text)
                self.task_input.clear()
                self._refresh_productivity()
            except Exception as exc:
                self._notice(f"Could not save task: {exc}")

    def _add_note(self):
        text = self.note_input.text().strip()
        if text:
            try:
                self.store.add_note(text)
                self.note_input.clear()
                self._refresh_productivity()
            except Exception as exc:
                self._notice(f"Could not save note: {exc}")

    def _task_changed(self, item):
        try:
            self.store.complete_task(item.data(Qt.UserRole), item.checkState() == Qt.Checked)
        except Exception as exc:
            self._notice(f"Could not update task: {exc}")

    def _cancel_reminder(self):
        item = self.reminder_list.currentItem()
        if item and item.data(Qt.UserRole) is not None:
            self.store.cancel_reminders(item.data(Qt.UserRole))
            self._refresh_productivity()

    def _snooze_selected(self):
        if self.worker is not None:
            self._notice("Wait for the current command to finish.")
            return
        item = self.reminder_list.currentItem()
        if item is None or item.data(Qt.UserRole) is None:
            self._notice("Select a reminder to snooze.")
            return
        self._submit(f"Snooze reminder {item.data(Qt.UserRole)} for 5 minutes")

    def _import_notes(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import notes", "", "Text files (*.txt)")
        if path:
            try:
                if Path(path).stat().st_size > 100000:
                    raise ValueError("Choose a text file smaller than 100 KB.")
                self.store.add_note(Path(path).read_text(encoding="utf-8-sig"))
                self._refresh_productivity()
            except Exception as exc:
                self._notice(f"Could not import notes: {exc}")

    def _refresh_history(self):
        if self.nav.currentIndex() != 3 or not self._history_dirty:
            return
        try:
            rows = self.store.history(1000)
        except Exception:
            logger.exception("Could not load history")
            self.statusBar().showMessage("Could not load history. Open Activity again to retry.", 10000)
            return
        self._history_dirty = False
        self.history_table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            stamp = dt.datetime.fromtimestamp(row["created"]).strftime("%d %b %H:%M")
            for col, text in enumerate((stamp, row["command"], row["response"])):
                item = QTableWidgetItem(text.replace("\n", "  "))
                item.setToolTip(text)
                self.history_table.setItem(index, col, item)

    def _export_history(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export history", "jarvis-history.csv", "CSV files (*.csv)")
        if path:
            try:
                self.store.export_history(path)
                self._notice("History exported.")
            except Exception as exc:
                self._notice(f"Export failed: {exc}")

    def _clear_history(self):
        if QMessageBox.question(self, "Clear history", "Clear saved history? Notes, tasks and reminders are kept.",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.store.clear_history()
            self.chat.clear()
            self._history_dirty = True
            self._refresh_history()
            self._append("JARVIS", "History cleared.")

    def _save_settings(self):
        if self.worker:
            self._notice("Wait for the current command to finish before saving preferences.")
            return
        updated = replace(
            self.settings,
            speak_responses=self.speak_check.isChecked(),
            speech_rate=self.rate_spin.value(),
            auto_listen=self.auto_listen_check.isChecked(),
            direct_listening=self.direct_check.isChecked(),
            command_gap_seconds=self.gap_spin.value(),
            language="en-IN" if self.profile_combo.currentData() == "en-in" else "en-US",
            recognition_profile=self.profile_combo.currentData(),
            speech_vocabulary=self.vocabulary_input.text().strip(),
            subtitles_enabled=self.subtitle_check.isChecked(),
            microphone_gain=self.gain_spin.value(),
            microphone_index=self.mic_combo.currentData(),
            weather_city=self.city_input.text().strip() or "London",
            minimize_to_tray=self.tray_check.isChecked(),
            ollama_model=self.model_input.text().strip(),
        )
        try:
            self.store.save_settings(updated)
        except Exception as exc:
            self._notice(f"Could not save preferences: {exc}")
            return
        microphone_changed = (updated.microphone_index != self.settings.microphone_index
                              or updated.recognition_profile != self.settings.recognition_profile)
        startup_enabled = updated.auto_listen and not self.settings.auto_listen
        self.settings = self.ve.settings = updated
        self._update_direct_listening()
        self.subtitles.setVisible(updated.subtitles_enabled)
        self.subtitle_button.blockSignals(True)
        self.subtitle_button.setChecked(updated.subtitles_enabled)
        self.subtitle_button.blockSignals(False)
        if not updated.speak_responses:
            self.ve.stop_speech()
        self._notice("Preferences saved.")
        if microphone_changed and self.voice_worker is not None:
            self._restart_voice = True
            self.ve.disarm()
            self.voice_worker.stop()
            self.listen_button.setEnabled(False)
            self.live_hint.setText("Reconnecting microphone...")
        elif startup_enabled and self.voice_worker is None:
            self._start_voice()

    def _shortcut(self, kind):
        from shortcuts import configure_shortcut
        self._start_work(lambda cancel: ("notice", configure_shortcut(kind)), "UPDATING SHORTCUT…")

    def _open_data(self):
        try:
            os.startfile(str(self.store.directory))
        except OSError as exc:
            self._notice(f"Could not open folder: {exc}")

    def _tick(self):
        if self._closing:
            return
        self.output_voice_label.setText(self.ve.voice_name if self.settings.speak_responses else "Spoken replies off")
        self.recognition_label.setText(self.ve.recognition_name)
        self._update_direct_listening()
        target = foreground()
        if target:
            self._last_external_window = target
        mode, hint = self._voice_mode, self._voice_hint
        if self.ve.is_speaking:
            mode, hint = "speaking", "Microphone paused while JARVIS replies"
        elif self.worker:
            mode, hint = "processing", "Command accepted - microphone paused while working"
        elif self.ve.is_transcribing:
            mode, hint = "processing", "Understanding one command - microphone paused"
        elif self.voice_worker is not None and self.ve.pause_remaining > 0:
            seconds = math.ceil(self.ve.pause_remaining)
            mode, hint = "paused", f"Paused - ready in {seconds} seconds"
        elif mode in ("listening", "standby"):
            hint = self._voice_hint
        self.reactor.set_mode(mode)
        self.status.setText("VOICE LINK / " + mode.upper())
        self.live_hint.setText(hint)
        if mode in ("speaking", "processing", "paused"):
            self.subtitles.set_status("you", "Paused")
            self._voice_level(0)
        elif mode in ("listening", "standby"):
            self.subtitles.set_status("you", "Ready")
        self.clock_label.setText(dt.datetime.now().strftime("%H:%M:%S\n%d %b %Y"))
        try:
            now = time.monotonic()
            if self.isVisible() and not self.isMinimized() and now >= self._next_stats_refresh:
                self._next_stats_refresh = now + 2.0
                stats = self.sm.get_stats()
                values = {"CPU": stats.cpu_percent, "Memory": stats.ram_percent,
                          "Disk": stats.disk_percent, "Battery": stats.battery_percent}
                for name, value in values.items():
                    text, bar = self.metrics[name]
                    text.setText("No battery" if value is None else f"{value:.0f}%")
                    bar.setValue(0 if value is None else round(value))
            if now >= self._next_reminder_poll:
                self._next_reminder_poll = now + 1.0
                delivered, self._upcoming_reminder = self.store.poll_reminders()
                if delivered:
                    messages = [f"Reminder #{row['id']}: {row['label']}" for row in delivered]
                    for message in messages:
                        self._append("JARVIS", message)
                    QApplication.beep()
                    spoken = "\n".join(message[:220] for message in messages[:3])
                    if len(messages) > 3:
                        spoken += f"\n{len(messages) - 3} more reminders are listed in the conversation."
                    if self.tray.isVisible():
                        self.tray.showMessage("JARVIS reminder", spoken, QSystemTrayIcon.Information, 10000)
                    else:
                        self.showNormal()
                        self.raise_()
                        QApplication.alert(self, 0)
                    self.ve.speak(spoken)
                    self._refresh_productivity()
            reminder = self._upcoming_reminder
            if reminder is not None:
                seconds = max(0, int(reminder["due"] - time.time()))
                minutes, seconds = divmod(seconds, 60)
                self.next_reminder.setText(f"UP NEXT · {minutes}m {seconds:02d}s\n#{reminder['id']} · {reminder['label']}")
            else:
                self.next_reminder.setText("No reminders queued.\nMake room for a little focus.")
            if not self.worker and not self.ve.is_busy and not self.ve.is_speaking and self.ve.pause_remaining <= 0:
                self.cp.start_reply_window()
                if not self.ve.is_capturing and not self.ve.is_transcribing:
                    if self.cp.pending and self.cp.pending[1] is not None and time.monotonic() > self.cp.pending[1]:
                        self.cp.pending = None
                        self.confirm_bar.hide()
                        self.ve.disarm()
                        self.statusBar().showMessage("No answer received. Action cancelled.", 10000)
                    if (self.cp.media_followup and self.cp.media_followup[1] is not None
                            and time.monotonic() > self.cp.media_followup[1]):
                        self.cp.media_followup = None
                        self.ve.disarm()
            if self.ve.last_error and self.ve.last_error != self._last_speech_error:
                self._notice(self.ve.last_error)
            self._last_speech_error = self.ve.last_error
        except Exception:
            logger.exception("Dashboard update failed")

    def _build_tray(self):
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("JARVIS — desktop assistant")
        menu = QMenu(self)
        menu.addAction("Open JARVIS", self._show_window)
        menu.addAction("Quit JARVIS", self._quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self._show_window() if reason == QSystemTrayIcon.DoubleClick else None)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def nativeEvent(self, event_type, message):
        if os.name == "nt":
            from ctypes import wintypes
            from window_activation import ACTIVATE_MESSAGE
            native = wintypes.MSG.from_address(int(message))
            if native.message == ACTIVATE_MESSAGE:
                self._show_window()
                return True, 0
        return super().nativeEvent(event_type, message)

    def _show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit(self):
        self._force_quit = True
        self.close()

    def closeEvent(self, event):
        if self.settings.minimize_to_tray and self.tray.isVisible() and not self._force_quit:
            self.hide()
            event.ignore()
            return
        self._closing = True
        self.ve.allow_direct_commands(False)
        self._restart_voice = False
        self.timer.stop()
        self.saved_search_timer.stop()
        self.ve.stop_speech()
        self.ve.disarm()
        if self.voice_worker is not None:
            self.voice_worker.stop()
        if self.worker is not None:
            self.worker.cancelled.set()
        if self.voice_worker is not None or self.worker is not None:
            self.status.setText("CLOSING VOICE SYSTEM")
            event.ignore()
            return
        self.timer.stop()
        self.ve.caption_callback = None
        self.ve.close()
        self.tray.hide()
        event.accept()


    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "brand_detail"):
            self.brand_detail.setVisible(self.width() >= 1150)
        if hasattr(self, "voice_examples"):
            compact = self.height() < 760
            self.reactor.setMinimumSize(160, 140) if compact else self.reactor.setMinimumSize(220, 220)
            self.signal_strip.setVisible(not compact)
            self.voice_examples.setVisible(not compact)
            self.core_layout.setSpacing(6 if compact else 12)
            self.pages.updateGeometry()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.ActivationChange, QEvent.WindowStateChange) and hasattr(self, "settings"):
            self._update_direct_listening()

    def _update_direct_listening(self):
        self.ve.allow_direct_commands(
            not self._closing and self.isActiveWindow() and not self.isMinimized()
            and self.settings.direct_listening
        )

    def _toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def _toggle_keyboard(self):
        self.keyboard_panel.setVisible(not self.keyboard_panel.isVisible())
        if self.keyboard_panel.isVisible():
            self.command_input.setFocus()

    def _start_voice(self, greet=True):
        if self._closing or self.voice_worker is not None:
            return
        self._voice_error = ""
        self._greet_on_ready = greet and not getattr(self, "_greeted", False)
        self.ve.disarm()
        self._update_direct_listening()
        self._voice_mode = "loading"
        self.live_hint.setText("Connecting microphone...")
        self.voice_worker = VoiceWorker(self.ve, self)
        self.voice_worker.command.connect(self._voice_command)
        self.voice_worker.state.connect(self._voice_state)
        self.voice_worker.partial.connect(self._voice_partial)
        self.voice_worker.level.connect(self._voice_level)
        self.voice_worker.transcript.connect(self._voice_transcript)
        self.voice_worker.quality.connect(self._voice_quality)
        self.voice_worker.problem.connect(self._voice_problem)
        self.voice_worker.finished.connect(self._voice_finished)
        self.voice_worker.start()
        self.listen_button.setEnabled(True)
        self.listen_button.setText("MUTE MICROPHONE")

    def _toggle_voice(self):
        if self.voice_worker is None:
            self._start_voice()
            return
        self._restart_voice = False
        self.voice_worker.stop()
        self.ve.disarm()
        self.listen_button.setEnabled(False)
        self.live_hint.setText("Disconnecting microphone…")

    def _voice_command(self, command, generation=None, received_at=None):
        if (self._closing or self.voice_worker is None or self.voice_worker.stopped.is_set()
                or (generation is not None and generation != self.ve.listen_generation)):
            if self.worker is None:
                self.ve.set_busy(False)
            return
        if self.worker is not None:
            return
        self.heard_label.setText(command)
        self.subtitles.set_status("you", "Command accepted")
        self.statusBar().showMessage("Command accepted - working", 15000)
        self._submit(command, received_at=received_at)

    def _voice_state(self, mode, hint):
        if self._closing or (self.voice_worker is not None and self.voice_worker.stopped.is_set()):
            return
        if mode in ("standby", "listening") and getattr(self, "_greet_on_ready", False):
            self._greet_on_ready = False
            self._greeted = True
            self.ve.speak("Systems online. Wait for Ready, then speak one command.")
        self._voice_mode, self._voice_hint = mode, hint
        self.subtitles.set_status("you", "Say Hey Jarvis" if mode == "standby" else mode)
        self.live_hint.setText(hint)
        if not self.ve.is_speaking and self.worker is None and not self.ve.pause_remaining:
            self.reactor.set_mode(mode)
            self.status.setText("VOICE LINK / " + mode.upper())

    def _voice_partial(self, text):
        if not self._closing:
            self.heard_label.setText(text or "Your voice is the command.")

    def _voice_level(self, level):
        self.reactor.set_level(level)
        self.signal_strip.set_level(level)

    def _voice_problem(self, message):
        self._voice_error = message
        self._greet_on_ready = False
        self._voice_mode = "error"
        self._voice_hint = message
        self.live_hint.setText(message)
        self._notice(message)
        self._focus_command()

    def _voice_finished(self):
        worker, self.voice_worker = self.voice_worker, None
        if worker:
            worker.deleteLater()
        self.listen_button.setEnabled(True)
        self.listen_button.setText("ENABLE MICROPHONE")
        self._voice_level(0)
        self.mic_quality_label.setText("Microphone is off")
        if not self._voice_error:
            self._voice_state("muted", "Microphone is off")
        if self._closing:
            self.close()
        elif self._restart_voice:
            self._restart_voice = False
            QTimer.singleShot(0, self._start_voice)


def launch_gui(voice_engine, command_processor, system_monitor):
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("JARVIS")
    window = JARVISWindow(voice_engine, command_processor, system_monitor)
    window.show()
    return app.exec_()
