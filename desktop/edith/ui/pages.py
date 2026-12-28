from datetime import datetime
import io
import json

import qrcode
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QMessageBox,
                               QPlainTextEdit, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from edith.freefall.adapter import build_command, find_client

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
    FIELDS = [
        ("Phone model", "model", ""),
        ("Android version", "android_version", ""),
        ("Battery", "battery_percent", "%"),
        ("Charging", "charging", ""),
        ("Network", "network", ""),
        ("Battery temperature", "battery_temp_c", " °C"),
        ("Free storage", "free_storage_gb", " GB"),
        ("Screen on", "screen_on", ""),
        ("Current app", "foreground_app", ""),
    ]

    def __init__(self):
        super().__init__("Connected phone")
        self.sync = label("Waiting for the first phone update.", "muted")
        self.box.addWidget(self.sync)
        grid = QGridLayout()
        self.cards = []
        for index, (heading, field, suffix) in enumerate(self.FIELDS):
            card = ValueCard(heading)
            grid.addWidget(card, index // 3, index % 3)
            self.cards.append((card, field, suffix))
        self.box.addLayout(grid)
        self.box.addWidget(label(
            "Unavailable fields are either not collected by Android or disabled in Privacy & data.",
            "muted"))
        self.box.addStretch()

    def refresh(self, state):
        for card, field, suffix in self.cards:
            card.value.setText(show(getattr(state, field), suffix))
        if state.last_sync:
            self.sync.setText(
                f'{"CONNECTED" if state.connected else "LAST KNOWN DATA"}  ·  '
                f'Last sync {datetime.fromtimestamp(state.last_sync).strftime("%d %b %Y, %H:%M:%S")}')
        else:
            self.sync.setText("Waiting for the first phone update.")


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


class Freefall(Page):
    """EDITH's UI for the official Freefall Windows computer-use client."""

    def __init__(self, db):
        super().__init__("Freefall — computer intelligence")
        self.db = db
        self.current_task_id = None
        self.stop_requested = False
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self.read_stdout)
        self.process.readyReadStandardError.connect(self.read_stderr)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.client = None

        intro = Card("Freefall engine")
        intro.box.addWidget(label(
            "Freefall is EDITH's screen-aware computer-use engine. It runs on this PC; "
            "the Android app only supplies phone telemetry. Freefall uses its own "
            "configured model and safety checks.", "muted"))
        self.engine_status = label("Checking for Freefall Windows client…", "status")
        intro.box.addWidget(self.engine_status)
        refresh = QPushButton("Check installation")
        refresh.clicked.connect(self.check_installation)
        intro.box.addWidget(refresh)
        self.box.addWidget(intro)

        task_card = Card("Give EDITH a task")
        self.task = QPlainTextEdit()
        self.task.setPlaceholderText(
            "Example: Open Calculator and calculate 125 multiplied by 48.")
        self.task.setFixedHeight(100)
        task_card.box.addWidget(self.task)

        row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem("Dry run — plan only", "dry-run")
        self.mode.addItem("Guide — explain, don't act", "guide")
        self.mode.addItem("Background — act in one selected app", "background")
        row.addWidget(label("Execution mode"))
        row.addWidget(self.mode, 1)
        task_card.box.addLayout(row)

        target_row = QHBoxLayout()
        target_row.addWidget(label("Target app executable"))
        self.target = QLineEdit()
        self.target.setPlaceholderText("Required only for Background, e.g. notepad.exe")
        target_row.addWidget(self.target, 1)
        task_card.box.addLayout(target_row)
        self.mode.currentIndexChanged.connect(self.update_target_state)
        self.update_target_state()

        actions = QHBoxLayout()
        self.run_button = QPushButton("Run with Freefall")
        self.run_button.clicked.connect(self.run_task)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_task)
        actions.addWidget(self.run_button)
        actions.addWidget(self.stop_button)
        task_card.box.addLayout(actions)
        self.box.addWidget(task_card)

        output_card = Card("Freefall activity")
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText("Task output and engine diagnostics will appear here.")
        self.output.setMinimumHeight(220)
        self.output.document().setMaximumBlockCount(1000)
        output_card.box.addWidget(self.output)
        self.box.addWidget(output_card, 1)
        self.check_installation()

    def check_installation(self):
        self.client = find_client()
        if self.client:
            self.engine_status.setText(
                f"CLIENT DETECTED  •  {self.client}  ·  Provider and model are configured in Freefall")
            self.run_button.setEnabled(self.process.state() == QProcess.NotRunning)
        else:
            self.engine_status.setText(
                "NOT INSTALLED  •  Install the official Freefall Windows MSI, then restart EDITH.")
            self.run_button.setEnabled(False)

    def update_target_state(self, *_):
        self.target.setEnabled(self.mode.currentData() == "background")

    def run_task(self):
        if self.process.state() != QProcess.NotRunning:
            return
        self.check_installation()
        if not self.client:
            self.output.appendPlainText(
                "Freefall Windows client was not found. Install it from "
                "https://github.com/walidboulanouar/freefall/releases/latest "
                "and restart EDITH.")
            return
        mode = self.mode.currentData()
        if mode == "background":
            answer = QMessageBox.question(
                self, "Confirm Freefall computer control",
                "Freefall will capture the selected app and may interact with it. "
                "Its own safety checks remain active. Continue?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        try:
            program, args = build_command(
                self.task.toPlainText(), mode, self.target.text(), self.client)
        except ValueError as error:
            QMessageBox.warning(self, "Freefall task", str(error))
            return
        self.db.add_event("freefall", "Freefall task started", f"Mode: {mode}")
        self.output.clear()
        self.output.appendPlainText(f"Starting Freefall in {mode} mode…")
        self.process.setProgram(program)
        self.process.setArguments(args)
        self.current_task_id = self.db.start_freefall_task(
            self.task.toPlainText().strip(), mode)
        self.stop_requested = False
        self.process.start()
        self.run_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.engine_status.setText("STARTING FREEFALL…")

    def read_stdout(self):
        data = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        if data:
            self.output.appendPlainText(data.rstrip())

    def read_stderr(self):
        data = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
        if data:
            self.output.appendPlainText("[Freefall] " + data.rstrip())

    def finished(self, exit_code, _exit_status):
        self.read_stdout()
        self.read_stderr()
        self.run_button.setEnabled(bool(self.client))
        self.stop_button.setEnabled(False)
        normal_exit = exit_status == QProcess.NormalExit
        self.engine_status.setText(
            "CLIENT IDLE" if normal_exit and exit_code == 0
            else f"FREEFALL EXITED  •  code {exit_code}")
        status = "stopped" if self.stop_requested else (
            "completed" if normal_exit and exit_code == 0 else "failed")
        if self.current_task_id:
            self.db.finish_freefall_task(self.current_task_id, status, exit_code)
            self.current_task_id = None
        self.db.add_event(
            "freefall", "Freefall task finished",
            f"{status.title()} · exit code: {exit_code}")

    def process_error(self, error):
        self.output.appendPlainText(f"Freefall process error: {error}")
        self.db.add_event("freefall", "Freefall launch error", str(error))
        if self.current_task_id and self.process.state() == QProcess.NotRunning:
            self.db.finish_freefall_task(self.current_task_id, "failed")
            self.current_task_id = None
        if self.process.state() == QProcess.NotRunning:
            self.run_button.setEnabled(bool(self.client))
            self.stop_button.setEnabled(False)
            self.engine_status.setText("FREEFALL COULD NOT START")

    def stop_task(self):
        if self.process.state() != QProcess.NotRunning:
            self.stop_requested = True
            self.db.add_event("freefall", "Freefall stop requested")
            self.process.terminate()
            QTimer.singleShot(2500, self.kill_if_running)

    def kill_if_running(self):
        if self.process.state() != QProcess.NotRunning:
            self.process.kill()


class FreefallHistory(Page):
    """Locally stored Freefall requests and their final execution status."""

    def __init__(self, db):
        super().__init__("Freefall task history")
        self.db = db
        self.list = EventList("No Freefall tasks have been run yet.")
        self.box.addWidget(label(
            "Task requests and status are stored locally. Screen captures and "
            "Freefall output are not saved in this history.", "muted"))
        self.box.addWidget(self.list, 1)

    def refresh(self, state):
        rows = [
            (created_at, mode, task,
             f"{status.upper()}" + (f" · exit code {exit_code}" if exit_code is not None else ""))
            for _task_id, created_at, _updated_at, task, mode, status, exit_code
            in self.db.freefall_tasks()
        ]
        self.list.load(rows)


class Connection(Page):
    def __init__(self, pairing, host, port, fingerprint):
        super().__init__("Secure phone connection")
        self.pairing, self.host, self.port = pairing, host, port
        self.fingerprint = fingerprint
        self.qr = QLabel("Generate a one-time code to begin pairing.")
        self.qr.setAlignment(Qt.AlignCenter)
        self.qr.setMinimumSize(260, 260)
        self.code = label("No active pairing code", "value")
        self.details = label(
            f"PC address: {host}:{port}\nTLS certificate fingerprint (SHA-256):\n{fingerprint}",
            "muted")
        generate = QPushButton("Generate pairing QR")
        generate.clicked.connect(self.generate)
        self.box.addWidget(label("1. Connect both devices to the same trusted Wi-Fi network."))
        self.box.addWidget(label("2. Scan this QR from the EDITH Android app. The code expires in 2 minutes."))
        self.box.addWidget(generate)
        self.box.addWidget(self.qr, alignment=Qt.AlignCenter)
        self.box.addWidget(self.code)
        self.box.addWidget(self.details)
        self.box.addWidget(label(
            "Only the QR code's one-time code can create a device credential. "
            "The Android app must verify the displayed TLS fingerprint before sending it.",
            "muted"))
        self.box.addWidget(label("Paired devices", "heading"))
        self.devices = QListWidget()
        self.devices.setMinimumHeight(100)
        self.box.addWidget(self.devices)
        controls = QHBoxLayout()
        refresh = QPushButton("Refresh paired devices")
        refresh.clicked.connect(self.refresh_devices)
        revoke = QPushButton("Revoke selected device")
        revoke.clicked.connect(self.revoke_selected)
        controls.addWidget(refresh)
        controls.addWidget(revoke)
        self.box.addLayout(controls)
        self.box.addStretch()
        self.refresh_devices()
        self.device_timer = QTimer(self)
        self.device_timer.timeout.connect(self.refresh_devices)
        self.device_timer.start(5000)

    def generate(self):
        code, ttl = self.pairing.issue_code()
        payload = json.dumps({
            "v": 1, "scheme": "https", "host": self.host, "port": self.port,
            "code": code, "fingerprint_sha256": self.fingerprint,
        }, separators=(",", ":"))
        image = qrcode.make(payload)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        pixmap = QPixmap()
        pixmap.loadFromData(buffer.getvalue(), "PNG")
        self.qr.setPixmap(pixmap.scaled(280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.code.setText(f"PAIRING CODE: {code}  •  Expires in {ttl} seconds")

    def refresh_devices(self):
        selected = (self.devices.currentItem().text()
                    if self.devices.currentItem() else None)
        self.devices.clear()
        for item in self.pairing.devices():
            state = "REVOKED" if item["revoked"] else "PAIRED"
            created = (datetime.fromtimestamp(item["created_at"]).strftime("%d %b %Y")
                       if item.get("created_at") else "unknown date")
            text = (f'{item["name"]}  ·  {item["device_id"]}  ·  '
                    f'{state}  ·  Paired {created}')
            self.devices.addItem(text)
            if text == selected:
                self.devices.setCurrentRow(self.devices.count() - 1)

    def revoke_selected(self):
        row = self.devices.currentRow()
        items = self.pairing.devices()
        if row < 0 or row >= len(items):
            return
        item = items[row]
        if QMessageBox.question(
                self, "Revoke device",
                f'Revoke access for {item["name"]}? It will need to pair again.',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.pairing.revoke(item["device_id"])
            self.refresh_devices()


class Privacy(Page):
    CATEGORIES = ["Device status", "App activity"]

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
        card.box.addWidget(label(
            "Only checked categories are accepted. Notifications and location are not collected in this release.",
            "muted"))
        self.box.addWidget(card)
        keep = Card("Keep history for")
        spin = QSpinBox()
        spin.setRange(1, 365)
        spin.setSuffix(" days")
        spin.setValue(db.get("retention_days", 30))
        spin.setKeyboardTracking(False)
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
