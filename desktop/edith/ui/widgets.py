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
    def __init__(self, heading, description=None):
        super().__init__()
        self.setObjectName("card")
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(17, 15, 17, 16)
        self.box.setSpacing(10)
        self.box.addWidget(label(heading, "cardHeading"))
        if description:
            self.box.addWidget(label(description, "muted"))


class ValueCard(Card):
    def __init__(self, heading, hint=None):
        super().__init__(heading)
        self.value = label("Unavailable", "value")
        self.box.addWidget(self.value)
        if hint:
            self.box.addWidget(label(hint, "muted"))


class Reactor(QWidget):
    """Animated status core; motion is active only while the phone is connected."""
    def __init__(self):
        super().__init__()
        self.angle, self.online = 0, False
        self.setFixedSize(142, 142)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def set_online(self, online):
        self.online = online
        if online:
            self.timer.start(35)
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
        rect = QRectF(self.rect())
        for margin, width, color, direction in (
                (7, 3, main, 1), (21, 5, QColor(BLUE), -1), (37, 2, main, 1)):
            p.setPen(QPen(color, width))
            ring = rect.adjusted(margin, margin, -margin, -margin)
            for start in (0, 120, 240):
                p.drawArc(ring, (start + direction * self.angle) * 16, 76 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(main)
        p.drawEllipse(rect.center(), 8, 8)


class EventList(QListWidget):
    def __init__(self, empty_text):
        super().__init__()
        self.empty_text = empty_text
        self.setWordWrap(True)

    def load(self, rows):
        self.clear()
        for ts, _kind, title, detail in rows:
            when = datetime.fromtimestamp(ts).strftime("%d %b  ·  %H:%M:%S")
            self.addItem(f"{when}     {title}   {detail}")
        if not rows:
            self.addItem(self.empty_text)
