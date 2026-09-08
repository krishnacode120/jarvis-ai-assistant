"""Readable, persistent captions for microphone input and spoken replies."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QTextBrowser, QVBoxLayout


class SubtitlePanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("subtitlePanel")
        self.setStyleSheet("""
            QFrame#subtitlePanel { background: #06141f; border: 1px solid #24566d; border-radius: 5px; }
            QLabel { background: transparent; color: #71dfff; font: 9pt 'Consolas'; border: 0; }
            QTextBrowser { background: #06141f; color: #effaff; border: 0; padding: 0; font: 14pt 'Segoe UI'; }
        """)
        columns = QHBoxLayout(self)
        columns.setContentsMargins(14, 10, 14, 8)
        columns.setSpacing(24)
        self.headers = {}
        self.bodies = {}
        for channel, title in (("you", "MICROPHONE"), ("jarvis", "JARVIS")):
            column = QVBoxLayout()
            column.setSpacing(4)
            heading = QLabel(title + " / SUBTITLES")
            heading.setTextFormat(Qt.PlainText)
            column.addWidget(heading)
            body = QTextBrowser()
            body.setOpenLinks(False)
            body.setOpenExternalLinks(False)
            body.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            body.setFixedHeight(72)
            body.setAccessibleName(title + " subtitles")
            body.setPlainText("Your speech appears here." if channel == "you" else "Spoken replies appear here.")
            column.addWidget(body)
            columns.addLayout(column, 1)
            self.headers[channel] = heading
            self.bodies[channel] = body

    def show_caption(self, channel, text, status=""):
        if channel not in self.bodies or not text.strip():
            return
        title = "MICROPHONE" if channel == "you" else "JARVIS"
        self.headers[channel].setText(title + (" / " + status.upper() if status else " / SUBTITLES"))
        self.bodies[channel].setPlainText(text)

    def set_status(self, channel, status):
        title = "MICROPHONE" if channel == "you" else "JARVIS"
        self.headers[channel].setText(title + " / " + status.upper())
