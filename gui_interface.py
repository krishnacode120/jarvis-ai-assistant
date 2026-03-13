"""
JARVIS - GUI Interface Module
A JARVIS-style dark futuristic dashboard built with PyQt5.
Features: animated listening ring, command log, system stats, start/stop button.
"""

import sys
import os
import math
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QProgressBar, QFrame, QSizePolicy,
)
from PyQt5.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, QPropertyAnimation,
    QEasingCurve, QRect, QSize, pyqtProperty,
)
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QFont, QFontDatabase,
    QLinearGradient, QPainterPath, QBrush, QIcon,
)

# ─── Color palette ───────────────────────────────────────────────────────────
C_BG       = "#050e1a"
C_PANEL    = "#071828"
C_BORDER   = "#0d3a5c"
C_ACCENT   = "#00d4ff"
C_ACCENT2  = "#0066ff"
C_TEXT     = "#c8e8ff"
C_DIM      = "#3a6080"
C_GREEN    = "#00ff88"
C_WARN     = "#ffaa00"
C_RED      = "#ff3355"


# ─── Animated arc widget (listening indicator) ───────────────────────────────
class PulseRing(QWidget):
    """Animated circular ring that pulses when listening."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(200, 200)
        self._angle = 0
        self._active = False
        self._pulse = 0.0
        self._pulse_dir = 1

        self._spin_timer = QTimer(self)
        self._spin_timer.timeout.connect(self._tick)
        self._spin_timer.start(16)   # ~60 fps

    def _tick(self):
        if self._active:
            self._angle = (self._angle + 3) % 360
            self._pulse += 0.04 * self._pulse_dir
            if self._pulse >= 1.0 or self._pulse <= 0.0:
                self._pulse_dir *= -1
        self.update()

    def set_active(self, active: bool):
        self._active = active
        if not active:
            self._pulse = 0.0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() // 2, self.height() // 2
        r = 80

        # Outer glow
        if self._active:
            alpha = int(60 + 60 * self._pulse)
            glow = QColor(0, 212, 255, alpha)
            pen = QPen(glow, 18)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Main ring
        color = QColor(C_ACCENT) if self._active else QColor(C_BORDER)
        pen = QPen(color, 3)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        span = int(270 * (0.5 + 0.5 * self._pulse)) if self._active else 360
        p.drawArc(cx - r, cy - r, r * 2, r * 2, self._angle * 16, span * 16)

        # Inner ring
        r2 = 60
        color2 = QColor(C_ACCENT2) if self._active else QColor(C_BORDER)
        pen2 = QPen(color2, 2)
        p.setPen(pen2)
        p.drawArc(cx - r2, cy - r2, r2 * 2, r2 * 2,
                  (-self._angle * 2) * 16, 200 * 16)

        # Center dot / mic icon
        dot_color = QColor(C_ACCENT) if self._active else QColor(C_DIM)
        p.setBrush(QBrush(dot_color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(cx - 8, cy - 8, 16, 16)

        # Status text
        font = QFont("Consolas", 8)
        p.setFont(font)
        p.setPen(QColor(C_DIM) if not self._active else QColor(C_ACCENT))
        label = "LISTENING" if self._active else "STANDBY"
        p.drawText(0, cy + r + 18, self.width(), 20, Qt.AlignCenter, label)
        p.end()


# ─── Metric bar ──────────────────────────────────────────────────────────────
class MetricBar(QWidget):
    """Labeled progress bar for CPU/RAM/Battery."""

    def __init__(self, label: str, color: str = C_ACCENT, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(2)

        header = QHBoxLayout()
        self.label = QLabel(label)
        self.label.setStyleSheet(f"color: {C_DIM}; font: 9pt Consolas;")
        self.value_lbl = QLabel("0%")
        self.value_lbl.setStyleSheet(f"color: {color}; font: bold 9pt Consolas;")
        header.addWidget(self.label)
        header.addStretch()
        header.addWidget(self.value_lbl)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet(f"""
            QProgressBar {{
                background: {C_BORDER};
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {color}, stop:1 {C_ACCENT2});
                border-radius: 3px;
            }}
        """)

        layout.addLayout(header)
        layout.addWidget(self.bar)

    def set_value(self, pct: float):
        v = int(min(max(pct, 0), 100))
        self.bar.setValue(v)
        self.value_lbl.setText(f"{v}%")


# ─── Worker thread (runs the assistant loop) ─────────────────────────────────
class AssistantWorker(QThread):
    """
    Runs the listen → process → speak loop in a background thread
    so the GUI stays responsive.
    """
    command_received  = pyqtSignal(str)
    response_ready    = pyqtSignal(str)
    listening_changed = pyqtSignal(bool)
    stop_requested    = pyqtSignal()

    def __init__(self, voice_engine, command_processor):
        super().__init__()
        self.ve  = voice_engine
        self.cp  = command_processor
        self._running = True

    def run(self):
        while self._running:
            self.listening_changed.emit(True)
            cmd = self.ve.listen()
            self.listening_changed.emit(False)

            if cmd is None:
                continue

            self.command_received.emit(cmd)
            response, action = self.cp.process(cmd)
            self.response_ready.emit(response)
            self.ve.speak(response)

            if action == "exit":
                self._running = False
                self.stop_requested.emit()
                break

    def stop(self):
        self._running = False


# ─── Main window ─────────────────────────────────────────────────────────────
class JARVISWindow(QMainWindow):
    """Main JARVIS GUI window."""

    def __init__(self, voice_engine, command_processor, system_monitor):
        super().__init__()
        self.ve  = voice_engine
        self.cp  = command_processor
        self.sm  = system_monitor
        self.worker: AssistantWorker | None = None

        self._build_ui()
        self._start_system_timer()
        self.setWindowTitle("JARVIS — AI Desktop Assistant")
        self.resize(900, 680)
        self.setStyleSheet(self._global_stylesheet())

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        root.addLayout(self._build_header())
        root.addLayout(self._build_body())
        root.addLayout(self._build_footer())

    def _build_header(self) -> QHBoxLayout:
        row = QHBoxLayout()

        title = QLabel("J.A.R.V.I.S")
        title.setStyleSheet(
            f"color: {C_ACCENT}; font: bold 26pt 'Courier New'; letter-spacing: 8px;"
        )
        subtitle = QLabel("Just A Rather Very Intelligent System")
        subtitle.setStyleSheet(f"color: {C_DIM}; font: 8pt Consolas; letter-spacing: 3px;")

        tleft = QVBoxLayout()
        tleft.addWidget(title)
        tleft.addWidget(subtitle)

        row.addLayout(tleft)
        row.addStretch()

        self.status_badge = QLabel("● OFFLINE")
        self.status_badge.setStyleSheet(
            f"color: {C_RED}; font: bold 9pt Consolas; padding: 4px 12px;"
            f"border: 1px solid {C_RED}; border-radius: 10px;"
        )
        row.addWidget(self.status_badge)
        return row

    def _build_body(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(12)

        # Left panel: pulse ring + controls
        left = self._build_left_panel()
        # Right panel: log + system stats
        right = self._build_right_panel()

        row.addWidget(left, 2)
        row.addWidget(right, 3)
        return row

    def _build_left_panel(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignHCenter)

        # Pulse ring
        self.pulse_ring = PulseRing()
        layout.addWidget(self.pulse_ring, alignment=Qt.AlignCenter)

        # Current command label
        self.cmd_label = QLabel("Say a command...")
        self.cmd_label.setAlignment(Qt.AlignCenter)
        self.cmd_label.setWordWrap(True)
        self.cmd_label.setStyleSheet(
            f"color: {C_TEXT}; font: 10pt Consolas; padding: 8px;"
            f"border: 1px solid {C_BORDER}; border-radius: 6px; background: #040d16;"
        )
        layout.addWidget(self.cmd_label)

        # Start / Stop button
        self.toggle_btn = QPushButton("⬤  ACTIVATE JARVIS")
        self.toggle_btn.setFixedHeight(44)
        self.toggle_btn.setStyleSheet(self._btn_style(C_ACCENT))
        self.toggle_btn.clicked.connect(self._toggle_assistant)
        layout.addWidget(self.toggle_btn)

        layout.addStretch()
        return frame

    def _build_right_panel(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # ── Command log ────────────────────────────────────────────────────
        log_hdr = QLabel("COMMAND LOG")
        log_hdr.setStyleSheet(f"color: {C_ACCENT}; font: bold 8pt Consolas; letter-spacing: 4px;")
        layout.addWidget(log_hdr)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(
            f"background: #030c16; color: {C_TEXT}; font: 9pt Consolas;"
            f"border: 1px solid {C_BORDER}; border-radius: 6px; padding: 6px;"
        )
        self.log_box.setMinimumHeight(200)
        layout.addWidget(self.log_box)

        # ── System stats ───────────────────────────────────────────────────
        stats_hdr = QLabel("SYSTEM STATUS")
        stats_hdr.setStyleSheet(f"color: {C_ACCENT}; font: bold 8pt Consolas; letter-spacing: 4px;")
        layout.addWidget(stats_hdr)

        self.cpu_bar  = MetricBar("CPU USAGE",     C_ACCENT)
        self.ram_bar  = MetricBar("RAM USAGE",     C_ACCENT2)
        self.bat_bar  = MetricBar("BATTERY",       C_GREEN)
        self.disk_bar = MetricBar("DISK USAGE",    C_WARN)

        for bar in [self.cpu_bar, self.ram_bar, self.bat_bar, self.disk_bar]:
            layout.addWidget(bar)

        return frame

    def _build_footer(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.footer_label = QLabel("JARVIS v1.0  |  Powered by Python & AI")
        self.footer_label.setStyleSheet(f"color: {C_DIM}; font: 8pt Consolas;")
        row.addWidget(self.footer_label)
        row.addStretch()
        quit_btn = QPushButton("✕  QUIT")
        quit_btn.setFixedSize(90, 28)
        quit_btn.setStyleSheet(self._btn_style(C_RED, small=True))
        quit_btn.clicked.connect(self._quit)
        row.addWidget(quit_btn)
        return row

    # ── System stats timer ────────────────────────────────────────────────────

    def _start_system_timer(self):
        self.sys_timer = QTimer(self)
        self.sys_timer.timeout.connect(self._update_stats)
        self.sys_timer.start(2000)   # refresh every 2 s
        self._update_stats()

    def _update_stats(self):
        stats = self.sm.get_stats()
        self.cpu_bar.set_value(stats.cpu_percent)
        self.ram_bar.set_value(stats.ram_percent)
        if stats.battery_percent is not None:
            self.bat_bar.set_value(stats.battery_percent)
        self.disk_bar.set_value(stats.disk_percent)

    # ── Assistant control ─────────────────────────────────────────────────────

    def _toggle_assistant(self):
        if self.worker and self.worker.isRunning():
            self._stop_assistant()
        else:
            self._start_assistant()

    def _start_assistant(self):
        self.worker = AssistantWorker(self.ve, self.cp)
        self.worker.command_received.connect(self._on_command)
        self.worker.response_ready.connect(self._on_response)
        self.worker.listening_changed.connect(self._on_listening)
        self.worker.stop_requested.connect(self._stop_assistant)
        self.worker.start()

        self.status_badge.setText("● ACTIVE")
        self.status_badge.setStyleSheet(
            f"color: {C_GREEN}; font: bold 9pt Consolas; padding: 4px 12px;"
            f"border: 1px solid {C_GREEN}; border-radius: 10px;"
        )
        self.toggle_btn.setText("⬛  DEACTIVATE")
        self.toggle_btn.setStyleSheet(self._btn_style(C_RED))
        self._append_log("SYSTEM", "JARVIS activated. Listening for commands...")
        self.ve.speak("Hello! JARVIS assistant activated. How can I help you?")

    def _stop_assistant(self):
        if self.worker:
            self.worker.stop()
            self.worker = None

        self.pulse_ring.set_active(False)
        self.status_badge.setText("● OFFLINE")
        self.status_badge.setStyleSheet(
            f"color: {C_RED}; font: bold 9pt Consolas; padding: 4px 12px;"
            f"border: 1px solid {C_RED}; border-radius: 10px;"
        )
        self.toggle_btn.setText("⬤  ACTIVATE JARVIS")
        self.toggle_btn.setStyleSheet(self._btn_style(C_ACCENT))
        self._append_log("SYSTEM", "JARVIS deactivated.")

    def _on_command(self, cmd: str):
        self.cmd_label.setText(f"🎤  {cmd}")
        self._append_log("YOU", cmd)

    def _on_response(self, resp: str):
        self._append_log("JARVIS", resp)

    def _on_listening(self, active: bool):
        self.pulse_ring.set_active(active)
        if active:
            self.cmd_label.setText("Listening...")

    def _append_log(self, speaker: str, text: str):
        colors = {"YOU": C_TEXT, "JARVIS": C_ACCENT, "SYSTEM": C_WARN}
        color = colors.get(speaker, C_TEXT)
        self.log_box.append(
            f'<span style="color:{C_DIM}; font-size:8pt;">▶ </span>'
            f'<span style="color:{color}; font-weight:bold;">[{speaker}]</span> '
            f'<span style="color:{C_TEXT};">{text}</span>'
        )

    # ── Quit ──────────────────────────────────────────────────────────────────

    def _quit(self):
        self._stop_assistant()
        QApplication.quit()

    # ── Styles ────────────────────────────────────────────────────────────────

    def _global_stylesheet(self) -> str:
        return f"""
            QMainWindow, QWidget {{
                background-color: {C_BG};
            }}
            QFrame#panel {{
                background-color: {C_PANEL};
                border: 1px solid {C_BORDER};
                border-radius: 10px;
            }}
            QScrollBar:vertical {{
                background: {C_BG};
                width: 6px;
                border-radius: 3px;
            }}
            QScrollBar::handle:vertical {{
                background: {C_BORDER};
                border-radius: 3px;
            }}
        """

    def _btn_style(self, color: str, small: bool = False) -> str:
        size = "9pt" if small else "10pt"
        return f"""
            QPushButton {{
                background: transparent;
                color: {color};
                border: 1px solid {color};
                border-radius: 6px;
                font: bold {size} Consolas;
                letter-spacing: 2px;
                padding: 4px 12px;
            }}
            QPushButton:hover {{
                background: {color}22;
            }}
            QPushButton:pressed {{
                background: {color}44;
            }}
        """


# ─── Launch helper ───────────────────────────────────────────────────────────

def launch_gui(voice_engine, command_processor, system_monitor):
    """Create QApplication and show the JARVIS window."""
    app = QApplication.instance() or QApplication(sys.argv)
    window = JARVISWindow(voice_engine, command_processor, system_monitor)
    window.show()
    sys.exit(app.exec_())
