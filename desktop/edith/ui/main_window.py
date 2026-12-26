from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow, QScrollArea,
                               QStackedWidget, QWidget)

from edith.server.ingest import Ingestor
from edith.ui import pages


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.setWindowTitle("EDITH Desktop")
        self.resize(1200, 760)
        self.db = db
        self.ingestor = Ingestor(db, self.refresh)
        screens = [
            ("Dashboard", pages.Dashboard(db)),
            ("Activity", pages.Events(db, "Live activity", None, "No activity yet.")),
            ("Notifications", pages.Events(db, "Notifications", "notification",
                                           "No notifications. Phone sync comes in Stage 7.")),
            ("App usage", pages.Info("App usage", "Usage statistics arrive in Stage 8.")),
            ("Device", pages.Device()),
            ("Connection", pages.Info("Connection", "QR pairing arrives in Stage 3.",
                                      "Pair a phone")),
            ("Privacy", pages.Privacy(db, lambda: self.ingestor.reset(),
                                      lambda: self.ingestor.apply_permissions())),
        ]
        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        nav = QListWidget()
        nav.setObjectName("nav")
        nav.setFixedWidth(190)
        self.stack = QStackedWidget()
        self.pages = []
        for name, page in screens:
            nav.addItem(name)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages.append(page)
        nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        nav.setCurrentRow(0)
        layout.addWidget(nav)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.refresh()
        self.purge_timer = QTimer(self)
        self.purge_timer.timeout.connect(self.purge)
        self.purge_timer.start(60 * 60 * 1000)

    def purge(self):
        self.db.purge()
        self.refresh()

    def refresh(self):
        """Redraw every page from state and database."""
        for page in self.pages:
            page.refresh(self.ingestor.state)
