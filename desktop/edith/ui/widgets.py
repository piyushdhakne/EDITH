from datetime import datetime

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QListWidget, QVBoxLayout, QWidget

from edith.ui.theme import BLUE, CYAN, MUTED


def label(text, name=""):
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


class Card(QFrame):
    def __init__(self, heading):
        super().__init__()
        self.setObjectName("card")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(16, 14, 16, 14)
        self.box.addWidget(label(heading, "heading"))


class ValueCard(Card):
    def __init__(self, heading):
        super().__init__(heading)
        self.value = label("Unavailable", "value")
        self.box.addWidget(self.value)


class Reactor(QWidget):
    """Rings spin only while the phone is connected."""

    def __init__(self):
        super().__init__()
        self.angle, self.online = 0, False
        self.setFixedSize(130, 130)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def set_online(self, online):
        self.online = online
        if online:
            self.timer.start(30)
        else:
            self.timer.stop()
        self.update()

    def tick(self):
        self.angle = (self.angle + 2) % 360
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        main = QColor(CYAN if self.online else MUTED)
        for margin, width, color, direction in (
                (8, 3, main, 1), (22, 6, QColor(BLUE), -1), (40, 2, main, 1)):
            p.setPen(QPen(color, width))
            rect = QRectF(self.rect()).adjusted(margin, margin, -margin, -margin)
            for start in (0, 120, 240):
                p.drawArc(rect, (start + direction * self.angle) * 16, 80 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(main)
        p.drawEllipse(QRectF(self.rect()).center(), 9, 9)


class EventList(QListWidget):
    def __init__(self, empty_text):
        super().__init__()
        self.empty_text = empty_text
        self.setWordWrap(True)

    def load(self, rows):
        self.clear()
        for ts, _kind, title, detail in rows:
            when = datetime.fromtimestamp(ts).strftime("%d %b  %H:%M:%S")
            self.addItem(f"{when}   {title}  {detail}")
        if not rows:
            self.addItem(self.empty_text)
