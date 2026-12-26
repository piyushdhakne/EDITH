from datetime import datetime

from PySide6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QMessageBox,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from edith.core.state import show
from edith.ui.widgets import Card, EventList, Reactor, ValueCard, label


class Page(QWidget):
    def __init__(self, title):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(24, 20, 24, 20)
        self.box.setSpacing(14)
        self.box.addWidget(label(title, "title"))

    def refresh(self, state):
        pass


class Dashboard(Page):
    FIELDS = [("Battery", "battery_percent", "%"), ("Charging", "charging", ""),
              ("Battery temperature", "battery_temp_c", " °C"),
              ("Network", "network", ""), ("Phone model", "model", ""), ("Current app", "foreground_app", ""),
              ("Free storage", "free_storage_gb", " GB")]

    def __init__(self, db):
        super().__init__("Command centre")
        self.db = db
        top = QHBoxLayout()
        self.reactor = Reactor()
        self.status = label("", "status")
        top.addWidget(self.reactor)
        top.addWidget(self.status, 1)
        self.box.addLayout(top)
        grid = QGridLayout()
        self.cards = []
        for i, (heading, field, suffix) in enumerate(self.FIELDS):
            card = ValueCard(heading)
            grid.addWidget(card, i // 3, i % 3)
            self.cards.append((card, field, suffix))
        self.box.addLayout(grid)
        self.box.addWidget(label("Recent activity", "heading"))
        self.recent = EventList("No activity yet.")
        self.box.addWidget(self.recent, 1)

    def refresh(self, state):
        self.reactor.set_online(state.connected)
        sync = (datetime.fromtimestamp(state.last_sync).strftime("%d %b %H:%M:%S")
                if state.last_sync else "never")
        name = "ONLINE" if state.connected else "OFFLINE"
        if state.simulated:
            name += " (SIMULATED DATA)"
        self.status.setText(f"{name}\nLast sync: {sync}")
        for card, field, suffix in self.cards:
            card.value.setText(show(getattr(state, field), suffix))
        self.recent.load(self.db.events(limit=20))


class Events(Page):
    def __init__(self, db, title, kind, empty):
        super().__init__(title)
        self.db, self.kind = db, kind
        self.list = EventList(empty)
        self.box.addWidget(self.list, 1)

    def refresh(self, state):
        self.list.load(self.db.events(self.kind))


class Device(Page):
    FIELDS = [("Phone model", "model"), ("Android version", "android_version"),
              ("Screen on", "screen_on")]

    def __init__(self):
        super().__init__("Device")
        self.cards = []
        for heading, field in self.FIELDS:
            card = ValueCard(heading)
            self.box.addWidget(card)
            self.cards.append((card, field))
        self.box.addStretch()

    def refresh(self, state):
        for card, field in self.cards:
            card.value.setText(show(getattr(state, field)))


class Info(Page):
    def __init__(self, title, text, button=None):
        super().__init__(title)
        card = Card("Not available yet")
        card.box.addWidget(label(text))
        if button:
            btn = QPushButton(button)
            btn.setEnabled(False)
            card.box.addWidget(btn)
        self.box.addWidget(card)
        self.box.addStretch()


class Privacy(Page):
    CATEGORIES = ["Device status", "App activity", "Notifications",
                  "Location"]

    def __init__(self, db, on_cleared, on_permission=lambda: None):
        super().__init__("Privacy and data")
        self.db, self.on_cleared = db, on_cleared
        card = Card("Accept from phone")
        for name in self.CATEGORIES:
            key = "allow_" + name.lower().replace(" ", "_")
            check = QCheckBox(name)
            check.setChecked(db.get(key, False))
            check.toggled.connect(
                lambda on, k=key: (db.set(k, on), on_permission()))
            card.box.addWidget(check)
        card.box.addWidget(label("Saved now, enforced once the phone connects.", "muted"))
        self.box.addWidget(card)
        keep = Card("Keep history for")
        spin = QSpinBox()
        spin.setRange(1, 365)
        spin.setSuffix(" days")
        spin.setValue(db.get("retention_days", 30))
        spin.setKeyboardTracking(False)  # don't save half-typed numbers
        spin.valueChanged.connect(lambda v: db.set("retention_days", v))
        keep.box.addWidget(spin)
        keep.box.addWidget(label("Older events are deleted at start and every hour.", "muted"))
        delete = QPushButton("Delete all history")
        delete.clicked.connect(self.delete)
        keep.box.addWidget(delete)
        self.box.addWidget(keep)
        self.box.addStretch()

    def delete(self):
        answer = QMessageBox.question(self, "Delete history",
                                      "Delete all stored events and phone status? This cannot be undone.",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.db.clear_events()
            self.on_cleared()
