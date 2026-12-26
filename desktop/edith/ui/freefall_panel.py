from PySide6.QtCore import QProcess, QProcessEnvironment
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget
)

from edith.ai.freefall import build_doctor_args, build_task_args, find_freefall_executable
from edith.ui.widgets import Card, label


class FreefallPanel(QWidget):
    """EDITH control surface for Freefall. Requests stay in dry-run mode."""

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
        root.setSpacing(14)

        overview = Card("FREEFALL  ·  SCREEN AND VOICE AGENT",
                        "Official Freefall CLI integration. Windows support is preview software.")
        status_row = QHBoxLayout()
        self.status = QLabel(
            ("AVAILABLE  ·  " + self.executable) if self.executable
            else "NOT DETECTED  ·  Install Freefall and add its CLI to PATH"
        )
        self.status.setObjectName("statusOnline" if self.executable else "statusOffline")
        status_row.addWidget(self.status, 1)
        self.doctor = QPushButton("Run readiness check")
        self.doctor.setEnabled(bool(self.executable))
        self.doctor.clicked.connect(self.run_doctor)
        status_row.addWidget(self.doctor)
        overview.box.addLayout(status_row)
        overview.box.addWidget(label(
            "EDITH preserves Freefall's own safety and consent controls. Requests start in Dry-run: "
            "they can plan and explain, but do not click or type. Screen data is not sent until "
            "you explicitly approve Freefall's provider-sharing prompt.", "muted"))
        root.addWidget(overview)

        ask = Card("ASK FREEFALL", "Submit a task from inside EDITH.")
        self.provider = QComboBox()
        self.provider.setEditable(True)
        self.provider.addItems(["", "ollama:qwen2.5vl:7b", "ollama:llava"])
        self.provider.setToolTip("Optional provider in vendor:model format.")
        ask.box.addWidget(label("Optional provider · leave blank for Freefall's configured default", "cardHeading"))
        ask.box.addWidget(self.provider)
        self.prompt = QLineEdit()
        self.prompt.setPlaceholderText("Ask Freefall to explain what is on screen…")
        self.prompt.returnPressed.connect(self.run_task)
        ask.box.addWidget(self.prompt)

        controls = QHBoxLayout()
        self.run = QPushButton("Run dry-run")
        self.run.setEnabled(bool(self.executable))
        self.run.clicked.connect(self.run_task)
        controls.addWidget(self.run)
        self.approve = QPushButton("Approve sharing prompt")
        self.approve.setEnabled(False)
        self.approve.setToolTip("Only click after reading Freefall's displayed consent request.")
        self.approve.clicked.connect(self.approve_consent)
        controls.addWidget(self.approve)
        self.stop = QPushButton("Stop")
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_process)
        controls.addWidget(self.stop)
        ask.box.addLayout(controls)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(260)
        self.output.setPlaceholderText("Freefall readiness and task output appear here.")
        ask.box.addWidget(self.output)
        root.addWidget(ask, 1)

        info = Card("ENGINE SAFETY")
        info.box.addWidget(label(
            "This first integration exposes readiness checks and dry-run tasks. It never adds "
            "the --live flag or automatically accepts data-sharing consent. Live control will "
            "remain a separate, explicit feature.", "muted"))
        root.addWidget(info)

    def _start(self, args):
        if not self.executable:
            self.output.append("Freefall CLI not found. Install the official Windows build and make its CLI available on PATH.")
            return
        if self.process.state() != QProcess.NotRunning:
            self.output.append("A Freefall command is already running.")
            return
        self.run.setEnabled(False)
        self.doctor.setEnabled(False)
        self.stop.setEnabled(True)
        self.approve.setEnabled(args[:1] == ["run"])
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUNBUFFERED", "1")
        self.process.setProcessEnvironment(env)
        self.output.append("\n> freefall " + " ".join(args))
        self.process.start(self.executable, args)

    def run_doctor(self):
        self._start(build_doctor_args())

    def run_task(self):
        try:
            args = build_task_args(self.prompt.text(), self.provider.currentText())
        except ValueError as exc:
            self.output.append(str(exc))
            return
        self.prompt.clear()
        self._start(args)

    def _read_stdout(self):
        chunk = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        if chunk:
            self.output.moveCursor(QTextCursor.End)
            self.output.insertPlainText(chunk)
            lower = chunk.lower()
            if ("consent" in lower or "share" in lower or "service" in lower) and "enter" in lower:
                self.approve.setEnabled(True)

    def _read_stderr(self):
        chunk = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
        if chunk:
            self.output.append(chunk.rstrip())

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
        self.run.setEnabled(bool(self.executable))
        self.doctor.setEnabled(bool(self.executable))
        self.stop.setEnabled(False)
        self.approve.setEnabled(False)
        self.status.setText("FREEFALL AVAILABLE" if code == 0 else f"COMMAND FINISHED · EXIT {code}")

    def _error(self, _error):
        self.output.append("Could not start Freefall. Check its installation and PATH.")
        self.run.setEnabled(bool(self.executable))
        self.doctor.setEnabled(bool(self.executable))
        self.stop.setEnabled(False)
