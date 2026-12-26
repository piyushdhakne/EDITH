from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QMessageBox,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from edith.core.state import show
from edith.ui.freefall_panel import FreefallPanel
from edith.ui.widgets import Card, EventList, Reactor, ValueCard, label


class Page(QWidget):
    def __init__(self, title, subtitle="EDITH PERSONAL COMMAND CENTRE"):
        super().__init__()
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(28, 25, 28, 26)
        self.box.setSpacing(16)
        self.box.addWidget(label(title, "pageTitle"))
        self.box.addWidget(label(subtitle, "pageSubtitle"))

    def refresh(self, state):
        pass


class Dashboard(Page):
    FIELDS = [
        ("BATTERY", "battery_percent", "%"),
        ("CHARGING", "charging", ""),
        ("NETWORK", "network", ""),
        ("CURRENT APP", "foreground_app", ""),
        ("PHONE MODEL", "model", ""),
        ("FREE STORAGE", "free_storage_gb", " GB"),
        ("BATTERY TEMP", "battery_temp_c", " °C"),
    ]

    def __init__(self, db):
        super().__init__("Command centre", "YOUR DEVICES. YOUR DATA. ONE PLACE.")
        self.db = db
        hero = Card("EDITH SYSTEM CORE", "Live connection status and latest phone sync")
        hero_row = QHBoxLayout()
        self.reactor = Reactor()
        hero_row.addWidget(self.reactor)
        info = QVBoxLayout()
        info.setSpacing(7)
        self.status = label("OFFLINE", "statusOffline")
        info.addWidget(label("DEVICE LINK", "eyebrow"))
        info.addWidget(self.status)
        self.sync = label("Last sync  ·  Never", "muted")
        info.addWidget(self.sync)
        info.addWidget(label("Your phone's permitted status appears here when connected.",
                             "pageSubtitle"))
        hero_row.addLayout(info, 1)
        hero.box.addLayout(hero_row)
        self.box.addWidget(hero)

        self.box.addWidget(label("PC STATUS  ·  LIVE LOCAL TELEMETRY", "eyebrow"))
        pc_grid = QGridLayout()
        pc_grid.setHorizontalSpacing(12)
        pc_grid.setVerticalSpacing(12)
        self.pc_cards = {}
        for i, heading in enumerate(("CPU", "MEMORY", "GPU", "STORAGE")):
            card = ValueCard(heading)
            pc_grid.addWidget(card, 0, i)
            self.pc_cards[heading] = card
        self.pc_hint = label("Collecting system metrics…", "muted")
        pc_wrap = Card("WINDOWS DESKTOP", "Metrics are sampled directly from this PC.")
        pc_wrap.box.addLayout(pc_grid)
        pc_wrap.box.addWidget(self.pc_hint)
        self.box.addWidget(pc_wrap)

        self.freefall_panel = FreefallPanel()
        self.box.addWidget(self.freefall_panel)

        self.box.addWidget(label("DEVICE TELEMETRY", "eyebrow"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self.cards = []
        for i, (heading, field, suffix) in enumerate(self.FIELDS):
            card = ValueCard(heading)
            grid.addWidget(card, i // 4, i % 4)
            self.cards.append((card, field, suffix))
        self.box.addLayout(grid)

        recent = Card("RECENT ACTIVITY", "Latest events received and stored on this desktop")
        self.recent = EventList("No activity yet  ·  Connect your phone to see events.")
        self.recent.setMinimumHeight(170)
        recent.box.addWidget(self.recent)
        self.box.addWidget(recent, 1)

    def set_system_snapshot(self, snapshot):
        self.pc_cards["CPU"].value.setText(
            f"{snapshot.cpu_percent:.0f}%" if snapshot.cpu_percent is not None else "Unavailable")
        if snapshot.memory_percent is not None:
            self.pc_cards["MEMORY"].value.setText(
                f"{snapshot.memory_percent:.0f}%  ·  {snapshot.memory_used_gb:.1f}/{snapshot.memory_total_gb:.1f} GB")
        else:
            self.pc_cards["MEMORY"].value.setText("Unavailable")
        gpu = snapshot.gpu_name or "GPU telemetry unavailable"
        if snapshot.gpu_percent is not None:
            gpu += f"  ·  {snapshot.gpu_percent:.0f}%"
        self.pc_cards["GPU"].value.setText(gpu)
        self.pc_cards["STORAGE"].value.setText(
            f"{snapshot.disk_free_gb:.1f} GB free  ·  {snapshot.disk_percent:.0f}% used"
            if snapshot.disk_free_gb is not None else "Unavailable")
        hours = int(snapshot.uptime_seconds // 3600)
        self.pc_hint.setText(
            f"System uptime  ·  {hours // 24}d {hours % 24}h  ·  Updated {datetime.fromtimestamp(snapshot.sampled_at).strftime('%H:%M:%S')}")

    def refresh(self, state):
        self.reactor.set_online(state.connected)
        sync = (datetime.fromtimestamp(state.last_sync).strftime("%d %b %Y  ·  %H:%M:%S")
                if state.last_sync else "Never")
        if state.connected:
            text = "CONNECTED"
            self.status.setObjectName("statusOnline")
        else:
            text = "OFFLINE"
            self.status.setObjectName("statusOffline")
        if state.simulated:
            text += "  ·  SIMULATOR"
        self.status.setText(text)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.sync.setText(f"Last sync  ·  {sync}")
        for card, field, suffix in self.cards:
            card.value.setText(show(getattr(state, field), suffix))
        self.recent.load(self.db.events(limit=12))


class Events(Page):
    def __init__(self, db, title, kind, empty):
        super().__init__(title, "TIMELINE FROM YOUR CONNECTED DEVICES")
        self.db, self.kind = db, kind
        card = Card("EVENT TIMELINE", empty)
        self.list = EventList(empty)
        card.box.addWidget(self.list, 1)
        self.box.addWidget(card, 1)

    def refresh(self, state):
        self.list.load(self.db.events(self.kind))


class Device(Page):
    FIELDS = [("PHONE MODEL", "model"), ("ANDROID VERSION", "android_version"),
              ("SCREEN ON", "screen_on"), ("BATTERY", "battery_percent")]

    def __init__(self):
        super().__init__("Device profile", "HARDWARE AND LIVE DEVICE INFORMATION")
        grid = QGridLayout()
        self.cards = []
        for i, (heading, field) in enumerate(self.FIELDS):
            card = ValueCard(heading)
            grid.addWidget(card, i // 2, i % 2)
            self.cards.append((card, field))
        self.box.addLayout(grid)
        self.box.addStretch()

    def refresh(self, state):
        for card, field in self.cards:
            suffix = "%" if field == "battery_percent" else ""
            card.value.setText(show(getattr(state, field), suffix))


class AppUsage(Page):
    def __init__(self):
        super().__init__("App usage", "YOUR PHONE ACTIVITY, SUMMARISED ON YOUR DESKTOP")
        grid = QGridLayout()
        self.cards = []
        for i, title in enumerate(("SCREEN TIME", "MOST USED APP", "APPS TRACKED")):
            card = ValueCard(title)
            card.value.setText("Not available")
            grid.addWidget(card, 0, i)
            self.cards.append(card)
        self.box.addLayout(grid)
        note = Card("USAGE ANALYTICS MODULE",
                    "This section will show daily app activity, time trends and per-app history after EDITH Connect is implemented.")
        note.box.addWidget(label("No usage data is being collected in this build.", "pageSubtitle"))
        self.box.addWidget(note)
        self.box.addStretch()


class Connection(Page):
    def __init__(self):
        super().__init__("Phone connection", "A SIMPLE LOCAL LINK BETWEEN YOUR ANDROID PHONE AND EDITH")
        row = QHBoxLayout()
        row.setSpacing(14)

        pairing = Card("PAIR YOUR PHONE", "One-time local pairing · No cloud account")
        pairing.setMinimumWidth(340)
        pairing.setMinimumHeight(290)
        pairing_frame = Card("PAIRING CODE NOT YET AVAILABLE")
        pairing_frame.box.addWidget(label(
            "The QR / one-time code will appear here when the pairing service is connected.",
            "pageSubtitle"))
        pairing_frame.box.addStretch()
        pairing.box.addWidget(pairing_frame, 1)
        self.pair_button = QPushButton("Generate pairing code")
        self.pair_button.setEnabled(False)
        pairing.box.addWidget(self.pair_button)
        row.addWidget(pairing, 1)

        details = QVBoxLayout()
        details.setSpacing(12)
        for heading, description in (
            ("01  ·  OPEN EDITH CONNECT", "Install the companion app on your personal Android phone."),
            ("02  ·  SCAN OR ENTER CODE", "Pair once using the local code shown by the desktop."),
            ("03  ·  CHOOSE PERMISSIONS", "Select which device information EDITH is allowed to receive."),
        ):
            step = Card(heading)
            step.box.addWidget(label(description, "pageSubtitle"))
            details.addWidget(step)
        details.addStretch()
        row.addLayout(details, 1)
        self.box.addLayout(row)

        status = Card("CONNECTION STATUS", "Current build state")
        status.box.addWidget(label("PAIRING SERVICE  ·  NOT CONNECTED", "statusOffline"))
        status.box.addWidget(label(
            "The desktop remains local-only. No network pairing or phone data transfer is enabled yet.",
            "muted"))
        self.box.addWidget(status)
        self.box.addStretch()


class Info(Page):
    def __init__(self, title, text, button=None):
        super().__init__(title, "FEATURE MODULE")
        card = Card("COMING ONLINE IN A LATER BUILD")
        card.box.addWidget(label(text, "pageSubtitle"))
        if button:
            btn = QPushButton(button)
            btn.setEnabled(False)
            card.box.addWidget(btn)
        self.box.addWidget(card)
        self.box.addStretch()


class Privacy(Page):
    CATEGORIES = ["Device status", "App activity", "Notifications", "Location"]

    def __init__(self, db, on_cleared, on_permission=lambda: None):
        super().__init__("Privacy controls", "YOU CONTROL WHAT EDITH RECEIVES AND RETAINS")
        self.db, self.on_cleared = db, on_cleared
        permissions = Card("PHONE DATA PERMISSIONS",
                           "Turn each category on or off. Disabled categories are not retained.")
        for name in self.CATEGORIES:
            key = "allow_" + name.lower().replace(" ", "_")
            check = QCheckBox(name)
            check.setChecked(db.get(key, False))
            check.toggled.connect(lambda on, k=key: (db.set(k, on), on_permission()))
            permissions.box.addWidget(check)
        self.box.addWidget(permissions)

        keep = Card("LOCAL DATA RETENTION", "History is stored on this computer.")
        spin = QSpinBox()
        spin.setRange(1, 365)
        spin.setSuffix(" days")
        spin.setValue(db.get("retention_days", 30))
        spin.setKeyboardTracking(False)
        spin.valueChanged.connect(lambda v: db.set("retention_days", v))
        keep.box.addWidget(label("Keep history for", "cardHeading"))
        keep.box.addWidget(spin)
        keep.box.addWidget(label("Older events are automatically removed.", "muted"))
        delete = QPushButton("Delete all history")
        delete.clicked.connect(self.delete)
        keep.box.addWidget(delete)
        self.box.addWidget(keep)
        self.box.addStretch()

    def delete(self):
        answer = QMessageBox.question(
            self, "Delete history",
            "Delete all stored events and phone status? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes:
            self.db.clear_events()
            self.on_cleared()


class AIEngines(Page):
    def __init__(self):
        super().__init__("AI engines", "FREEFALL INTEGRATION  ·  LOCAL-FIRST ENGINE CONTROL")
        self.box.addWidget(FreefallPanel(), 1)
