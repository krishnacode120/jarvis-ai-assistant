"""Vector-drawn JARVIS reactor and live microphone activity."""
import math

from PyQt5.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PyQt5.QtWidgets import QWidget

TICKS = tuple((math.cos(math.radians(tick * 5)), math.sin(math.radians(tick * 5)),
               10 if tick % 6 == 0 else 4) for tick in range(72))
SIGNAL_SHAPE = tuple(0.3 + 0.7 * abs(math.sin(index * 1.7)) for index in range(44))


class Reactor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 220)
        self.phase = 0.0
        self.level = 0.0
        self.mode = "loading"
        self.animation = QTimer(self)
        self.animation.timeout.connect(self._animate)
        self.animation.start(33)

    def _animate(self):
        active = self.window().isActiveWindow() and self.mode in ("listening", "speaking", "processing")
        interval = 33 if active else 100
        if self.animation.interval() != interval:
            self.animation.setInterval(interval)
        self.phase = (self.phase + (1.1 if self.mode != "muted" else 0.15)) % 360
        self.update()

    def showEvent(self, event):
        super().showEvent(event)
        self.animation.start(33)

    def hideEvent(self, event):
        self.animation.stop()
        super().hideEvent(event)

    def set_level(self, level):
        self.level = self.level * 0.35 + level * 0.65

    def set_mode(self, mode):
        if self.mode != mode:
            self.mode = mode
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#040b12"))
        painter.translate(self.width() / 2, self.height() / 2)
        radius = min(self.width(), self.height()) / 2 - 30
        active = self.mode in ("listening", "speaking", "processing")
        color = QColor("#33d9ff" if self.mode not in ("muted", "error") else "#526777")
        if self.mode in ("processing", "paused"):
            color = QColor("#ffbc63")
        pulse = self.level if self.mode == "listening" else (0.5 + 0.5 * math.sin(self.phase / 7)) if self.mode == "speaking" else 0.12
        glow = QRadialGradient(0, 0, radius * 1.18)
        glow.setColorAt(0, QColor(0, 173, 240, 30 + int(pulse * 30)))
        glow.setColorAt(0.65, QColor(0, 173, 240, 10))
        glow.setColorAt(1, QColor(0, 173, 240, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(0, 0), radius * 1.18, radius * 1.18)
        painter.setBrush(Qt.NoBrush)
        for scale in (1.0, 0.91, 0.71, 0.63):
            painter.setPen(QPen(QColor("#133342"), 1))
            painter.drawEllipse(QPointF(0, 0), radius * scale, radius * scale)
        for cosine, sine, length in TICKS:
            painter.setPen(QPen(color if length == 10 else QColor("#1a4b5c"), 1.5))
            painter.drawLine(QPointF(cosine * (radius - length), sine * (radius - length)),
                             QPointF(cosine * radius, sine * radius))
        for scale, width, speed in ((0.83, 5, 1), (0.75, 2, -1), (0.57, 2, 0.5)):
            r = radius * scale + (pulse * 3 if active else 0)
            painter.setPen(QPen(color, width, Qt.SolidLine, Qt.FlatCap))
            for offset in (0, 120, 240):
                painter.drawArc(QRectF(-r, -r, 2*r, 2*r), int((self.phase * speed + offset) * 16), 65 * 16)
        painter.setPen(QColor("#dffaff"))
        painter.setFont(QFont("Consolas", max(14, min(24, int(radius * 0.16))), QFont.Bold))
        painter.drawText(QRectF(-140, -30, 280, 50), Qt.AlignCenter, "JARVIS" if radius < 75 else "J.A.R.V.I.S")
        painter.setFont(QFont("Consolas", 9))
        painter.setPen(color)
        painter.drawText(QRectF(-130, 22, 260, 25), Qt.AlignCenter, self.mode.upper())
        painter.end()


class SignalStrip(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.level = 0.0
        self.setFixedHeight(38)

    def set_level(self, level):
        if self.level != level:
            self.level = level
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        count = 44
        step = self.width() / count
        painter.setPen(Qt.NoPen)
        for index in range(count):
            height = 2 + 30 * self.level * SIGNAL_SHAPE[index]
            painter.setBrush(QColor("#2bdbff" if self.level > 0.025 else "#174054"))
            painter.drawRoundedRect(QRectF(index * step + 1, (38-height)/2, max(2, step-3), height), 1, 1)
        painter.end()
