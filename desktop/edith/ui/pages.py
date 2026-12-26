from datetime import datetime

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QHBoxLayout, QMessageBox,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from edith.core.state import show
from edith.ai.freefall import is_windows_preview_client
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
    def __init__(self, db):
        super().__init__("Overview", "INTELLIGENCE  ·  CONTROL  ·  INTEGRATION")
        self.db = db
        # Keep the small legacy dashboard telemetry hooks used by integration tests.
        self.status = label("OFFLINE", "statusOffline")
        self.status.hide()
        self.compat_battery_card = ValueCard("BATTERY")
        self.compat_battery_card.hide()
        self.cards = [(self.compat_battery_card, "battery_percent", "%")]
        self.setObjectName("overviewPage")
        self.box.itemAt(0).widget().hide()
        self.box.itemAt(1).widget().hide()
        self.box.setContentsMargins(16, 12, 16, 16)
        self.box.setSpacing(12)

        workspace = QGridLayout()
        workspace.setContentsMargins(0, 0, 0, 0)
        workspace.setHorizontalSpacing(14)
        workspace.setVerticalSpacing(14)
        workspace.setColumnStretch(0, 7)
        workspace.setColumnStretch(1, 3)

        engine = Card("FREEFALL  ·  YOUR AI ASSISTANT", "Open-source screen and voice agent · model and permissions managed by Freefall")
        engine_row = QHBoxLayout()
        self.engine_status = label("●  CLI NOT DETECTED", "statusOffline")
        engine_row.addWidget(self.engine_status)
        engine_row.addStretch(1)
        self.engine_active = QPushButton("FREEFALL  ·  ACTIVE ENGINE")
        self.engine_active.setEnabled(False)
        engine_row.addWidget(self.engine_active)
        self.local_engine = QPushButton("LOCAL AI  ·  FUTURE")
        self.local_engine.setEnabled(False)
        engine_row.addWidget(self.local_engine)
        engine.box.addLayout(engine_row)
        workspace.addWidget(engine, 0, 0)

        pc = Card("▣  PC STATUS", "Live telemetry from this Windows desktop")
        self.pc_status = label("●  ONLINE", "statusOnline")
        pc.box.addWidget(self.pc_status)
        self.pc_cpu = ValueCard("CPU")
        self.pc_memory = ValueCard("MEMORY")
        self.pc_gpu = ValueCard("GPU")
        pc_grid = QGridLayout()
        pc_grid.addWidget(self.pc_cpu, 0, 0)
        pc_grid.addWidget(self.pc_memory, 0, 1)
        pc_grid.addWidget(self.pc_gpu, 1, 0, 1, 2)
        pc.box.addLayout(pc_grid)
        self.pc_hint = label("Sampling local system metrics…", "muted")
        pc.box.addWidget(self.pc_hint)
        workspace.addWidget(pc, 0, 1)

        assistant = Card("✦  FREEFALL ASSISTANT", "Ask about your screen, applications or a task on your PC")
        self.freefall_panel = FreefallPanel()
        assistant.box.addWidget(self.freefall_panel)
        workspace.addWidget(assistant, 1, 0)

        right_stack = QVBoxLayout()
        right_stack.setSpacing(12)
        phone = Card("▯  PHONE CONNECTION", "Android companion · local Wi-Fi link")
        self.phone_status = label("●  NOT CONNECTED", "statusOffline")
        phone.box.addWidget(self.phone_status)
        self.phone_model = label("Android phone  ·  waiting for pairing", "cardHeading")
        phone.box.addWidget(self.phone_model)
        self.phone_battery = label("Battery  ·  —", "muted")
        phone.box.addWidget(self.phone_battery)
        self.phone_app = label("Current app  ·  —", "muted")
        phone.box.addWidget(self.phone_app)
        right_stack.addWidget(phone)

        recent = Card("◷  RECENT ACTIVITY", "Latest events from connected devices")
        self.recent = EventList("No activity yet. Phone sync will populate this timeline.")
        self.recent.setMinimumHeight(130)
        recent.box.addWidget(self.recent)
        right_stack.addWidget(recent, 1)

        privacy = Card("⬡  PRIVACY & SECURITY")
        privacy.box.addWidget(label("✓  Local-first desktop data", "statusOnline"))
        privacy.box.addWidget(label("✓  No cloud account required", "statusOnline"))
        privacy.box.addWidget(label("✓  Freefall consent remains explicit", "statusOnline"))
        right_stack.addWidget(privacy)
        workspace.addLayout(right_stack, 1, 1, 2, 1)

        bottom = QHBoxLayout()
        screen = Card("◉  SCREEN AGENT", "Screen access is controlled by Freefall")
        self.screen_status = label("○  IDLE  ·  Waiting for a request", "statusOffline")
        screen.box.addWidget(self.screen_status)
        screen.box.addWidget(label("No screen frames are captured by EDITH in the background.", "muted"))
        bottom.addWidget(screen, 1)
        controls = Card("⌁  ENGINE CONTROL", "Quick controls for the embedded assistant")
        self.readiness_button = QPushButton("Freefall CLI help" if is_windows_preview_client(self.freefall_panel.executable) else "Run readiness check")
        self.readiness_button.clicked.connect(self.freefall_panel.run_doctor)
        self.readiness_button.setEnabled(bool(self.freefall_panel.executable))
        controls.box.addWidget(self.readiness_button)
        self.stop_button = QPushButton("Stop current task")
        self.stop_button.clicked.connect(self.freefall_panel.stop_process)
        self.stop_button.setEnabled(False)
        self.freefall_panel.process.stateChanged.connect(self._freefall_state_changed)
        controls.box.addWidget(self.stop_button)
        bottom.addWidget(controls, 1)
        workspace.addLayout(bottom, 2, 0)

        self.box.addLayout(workspace, 1)
        self.box.addStretch(0)
        self.engine_status.setText(
            "●  FREEFALL CLI AVAILABLE" if self.freefall_panel.executable else
            "●  INSTALL FREEFALL WINDOWS PREVIEW")
        if self.freefall_panel.executable:
            self.engine_status.setObjectName("statusOnline")

    def _freefall_state_changed(self, state):
        running = state != QProcess.NotRunning
        self.screen_status.setText(
            "●  TASK RUNNING  ·  SCREEN ACCESS IS CONTROLLED BY FREEFALL"
            if running else "○  IDLE  ·  Waiting for a request")
        self.screen_status.setObjectName("statusOnline" if running else "statusOffline")
        self.screen_status.style().unpolish(self.screen_status)
        self.screen_status.style().polish(self.screen_status)
        self.stop_button.setEnabled(running)

    def set_system_snapshot(self, snapshot):
        self.pc_cpu.value.setText(
            f"{snapshot.cpu_percent:.0f}%" if snapshot.cpu_percent is not None else "Unavailable")
        if snapshot.memory_percent is not None:
            self.pc_memory.value.setText(
                f"{snapshot.memory_percent:.0f}%  ·  {snapshot.memory_used_gb:.1f}/{snapshot.memory_total_gb:.1f} GB")
        else:
            self.pc_memory.value.setText("Unavailable")
        gpu = snapshot.gpu_name or "GPU unavailable"
        if snapshot.gpu_percent is not None:
            gpu += f"  ·  {snapshot.gpu_percent:.0f}%"
        self.pc_gpu.value.setText(gpu)
        self.pc_hint.setText(
            f"Storage free  ·  {snapshot.disk_free_gb:.1f} GB" if snapshot.disk_free_gb is not None
            else "Storage telemetry unavailable")

    def refresh(self, state):
        connected = bool(state.connected)
        self.phone_status.setText("●  CONNECTED" if connected else "●  NOT CONNECTED")
        self.status.setText("CONNECTED" if connected else "OFFLINE")
        self.compat_battery_card.value.setText(show(state.battery_percent, "%"))
        self.phone_status.setObjectName("statusOnline" if connected else "statusOffline")
        self.phone_status.style().unpolish(self.phone_status)
        self.phone_status.style().polish(self.phone_status)
        self.phone_model.setText(state.model or "Android phone  ·  waiting for pairing")
        battery = show(state.battery_percent, "%")
        charging = "  ·  Charging" if state.charging else ""
        self.phone_battery.setText(f"Battery  ·  {battery}{charging}")
        self.phone_app.setText(f"Current app  ·  {show(state.foreground_app)}")
        self.recent.load(self.db.events(limit=7))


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
