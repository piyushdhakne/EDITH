from PySide6.QtCore import QProcess, QProcessEnvironment, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QTextEdit, QVBoxLayout, QWidget)

from edith.ai.freefall import (build_doctor_args, build_task_args,
                                find_freefall_executable, is_windows_preview_client)
from edith.ui.widgets import Card, label


class FreefallPanel(QWidget):
    """Compact in-dashboard Freefall chat connected to the official CLI."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.executable = find_freefall_executable()
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self._read_stdout)
        self.process.readyReadStandardError.connect(self._read_stderr)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._error)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)
        heading = QHBoxLayout()
        heading.addWidget(label("✦  FREEFALL ASSISTANT", "cardHeading"))
        heading.addStretch(1)
        self.status = QLabel("CLI AVAILABLE" if self.executable else "FREEFALL NOT INSTALLED")
        self.status.setObjectName("statusOnline" if self.executable else "statusOffline")
        heading.addWidget(self.status)
        self.doctor = QPushButton("CLI help" if is_windows_preview_client(self.executable) else "Readiness")
        self.doctor.setEnabled(bool(self.executable))
        self.doctor.clicked.connect(self.run_doctor)
        heading.addWidget(self.doctor)
        root.addLayout(heading)

        self.transcript = QTextEdit()
        self.transcript.setObjectName("assistantTranscript")
        self.transcript.setReadOnly(True)
        self.transcript.setMinimumHeight(190)
        self.transcript.setPlaceholderText(
            "Freefall conversation appears here. Configure and start the official Freefall brain first.")
        root.addWidget(self.transcript, 1)

        self.mode_row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItem("Dry-run  ·  preview only", "dry-run")
        self.mode.addItem("Guide  ·  point and explain", "guide")
        self.mode.addItem("Background  ·  control one app", "background")
        self.mode.setVisible(is_windows_preview_client(self.executable))
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self.mode_row.addWidget(QLabel("MODE"))
        self.mode_row.addWidget(self.mode)
        self.target_app = QLineEdit()
        self.target_app.setPlaceholderText("Target app executable (e.g. notepad.exe)")
        self.target_app.setVisible(False)
        self.mode_row.addWidget(self.target_app, 1)
        self.background_confirm = QCheckBox("Allow actions only in this app")
        self.background_confirm.setVisible(False)
        self.mode_row.addWidget(self.background_confirm)
        root.addLayout(self.mode_row)

        composer = QHBoxLayout()
        composer.setSpacing(8)
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Ask Freefall anything about your PC…")
        self.prompt.returnPressed.connect(self.send_prompt)
        composer.addWidget(self.prompt, 1)
        self.send = QPushButton("➤  Send")
        self.send.setEnabled(bool(self.executable))
        self.send.clicked.connect(self.send_prompt)
        composer.addWidget(self.send)
        self.approve = QPushButton("Approve sharing")
        self.approve.setEnabled(False)
        self.approve.setToolTip("Only approve after reviewing the provider and data-sharing notice in the conversation.")
        self.approve.clicked.connect(self.approve_consent)
        composer.addWidget(self.approve)
        self.stop = QPushButton("Stop")
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_process)
        composer.addWidget(self.stop)
        root.addLayout(composer)
        root.addWidget(label(
            "Dry-run is the default. Background mode is app-scoped and requires explicit approval; Freefall's own safety prompts remain active.",
            "muted"))

    def _mode_changed(self, _index):
        background = self.mode.currentData() == "background"
        self.target_app.setVisible(background)
        self.background_confirm.setVisible(background)

    def _append(self, text):
        self.transcript.moveCursor(QTextCursor.End)
        self.transcript.insertPlainText(text)
        self.transcript.moveCursor(QTextCursor.End)

    def _start(self, args):
        if not self.executable:
            self._append("Freefall CLI was not found. Install the official Windows MSI or Python CLI.\n")
            return
        if self.process.state() != QProcess.NotRunning:
            self._append("A Freefall request is already running.\n")
            return
        self.send.setEnabled(False)
        self.doctor.setEnabled(False)
        self.stop.setEnabled(True)
        self.approve.setEnabled(False)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUNBUFFERED", "1")
        self.process.setProcessEnvironment(env)
        self._append("\n")
        self.process.start(self.executable, args)

    def run_doctor(self):
        self._append("EDITH  ·  Checking Freefall readiness\n")
        self._start(build_doctor_args(self.executable))

    def send_prompt(self):
        text = self.prompt.text().strip()
        try:
            mode = self.mode.currentData() if is_windows_preview_client(self.executable) else "dry-run"
            args = build_task_args(
                text, executable=self.executable, mode=mode,
                private_app=self.target_app.text(),
                allow_background=self.background_confirm.isChecked())
        except ValueError as exc:
            self._append(f"EDITH  ·  {exc}\n")
            return
        self.prompt.clear()
        self._append(f"YOU  ·  {text}\n\nFREEFALL  ·  ")
        self._start(args)

    def _read_stdout(self):
        chunk = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        if chunk:
            self._append(chunk)
            lower = chunk.casefold()
            if ("consent" in lower or "share" in lower or "press enter" in lower
                    or "hit enter" in lower):
                self.approve.setEnabled(True)

    def _read_stderr(self):
        chunk = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
        if chunk:
            self._append("\n" + chunk)

    def approve_consent(self):
        if self.process.state() == QProcess.Running:
            self.process.write(b"\n")
            self.approve.setEnabled(False)

    def stop_process(self):
        if self.process.state() != QProcess.NotRunning:
            self.process.terminate()
            if not self.process.waitForFinished(1500):
                self.process.kill()

    def _finished(self, code, _status):
        self._read_stdout()
        self._read_stderr()
        self._append(f"\n\nEDITH  ·  Freefall finished (exit {code})\n")
        self.send.setEnabled(bool(self.executable))
        self.doctor.setEnabled(bool(self.executable))
        self.stop.setEnabled(False)
        self.approve.setEnabled(False)
        self.status.setText("CLI AVAILABLE" if code == 0 else f"LAST TASK EXITED {code}")

    def _error(self, _error):
        self._append("\nEDITH  ·  Could not start Freefall. Check its installation and PATH.\n")
        self.send.setEnabled(bool(self.executable))
        self.doctor.setEnabled(bool(self.executable))
        self.stop.setEnabled(False)
        self.status.setText("FREEFALL START ERROR")
