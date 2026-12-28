from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget,
                               QMainWindow, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from edith.server.ingest import Ingestor
from edith.ui import pages


class MainWindow(QMainWindow):
    def __init__(self, db, pairing=None, host="127.0.0.1", port=8765, fingerprint=""):
        super().__init__()
        self.setWindowTitle("EDITH Desktop")
        self.resize(1280, 820)
        self.setMinimumSize(980, 640)
        self.db = db
        self.pairing = pairing
        self.ingestor = Ingestor(db, self.refresh)

        connection = (pages.Connection(pairing, host, port, fingerprint) if pairing
                      else pages.Info("Connection", "Secure QR pairing is enabled in the desktop app."))
        screens = [
            ("Overview", pages.Dashboard(db)),
            ("Freefall", pages.Freefall(db)),
            ("Freefall history", pages.FreefallHistory(db)),
            ("Activity", pages.Events(db, "Live activity", None, "No activity yet.")),
            ("Devices", pages.Device()),
            ("Connection", connection),
            ("Privacy", pages.Privacy(db, lambda: self.ingestor.reset(),
                                      lambda: self.ingestor.apply_permissions())),
        ]

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(18, 14, 18, 10)
        root_layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("topbar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 10, 16, 10)
        header_layout.setSpacing(12)

        mark = QLabel("E.")
        mark.setObjectName("brandMark")
        brand = QVBoxLayout()
        brand_title = QLabel("EDITH")
        brand_title.setObjectName("brandTitle")
        brand_subtitle = QLabel("PERSONAL COMMAND CENTRE")
        brand_subtitle.setObjectName("brandSubtitle")
        brand.addWidget(brand_title)
        brand.addWidget(brand_subtitle)
        header_layout.addWidget(mark)
        header_layout.addLayout(brand)
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setObjectName("headerSeparator")
        header_layout.addWidget(separator)
        self.page_heading = QLabel("Overview")
        self.page_heading.setObjectName("pageHeading")
        header_layout.addWidget(self.page_heading, 1)
        self.connection_status = QLabel("PHONE OFFLINE")
        self.connection_status.setObjectName("connectionPill")
        header_layout.addWidget(self.connection_status)
        root_layout.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(12)
        nav_panel = QFrame()
        nav_panel.setObjectName("navPanel")
        nav_layout = QVBoxLayout(nav_panel)
        nav_layout.setContentsMargins(8, 12, 8, 12)
        nav_layout.setSpacing(8)
        nav_label = QLabel("WORKSPACE")
        nav_label.setObjectName("navLabel")
        nav_layout.addWidget(nav_label)

        nav = QListWidget()
        nav.setObjectName("nav")
        nav.setFixedWidth(205)
        nav.setSpacing(3)
        self.stack = QStackedWidget()
        self.stack.setObjectName("pageStack")
        self.pages = []
        for name, page in screens:
            nav.addItem(name)
            scroll = QScrollArea()
            scroll.setObjectName("pageScroll")
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages.append(page)
        nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        nav.currentRowChanged.connect(self.update_page_heading)
        nav_layout.addWidget(nav, 1)
        nav_footer = QLabel("LOCAL-FIRST  ·  WINDOWS")
        nav_footer.setObjectName("navFooter")
        nav_layout.addWidget(nav_footer)
        body.addWidget(nav_panel)
        body.addWidget(self.stack, 1)
        root_layout.addLayout(body, 1)
        self.setCentralWidget(root)

        nav.setCurrentRow(0)
        self.refresh()
        self.purge_timer = QTimer(self)
        self.purge_timer.timeout.connect(self.purge)
        self.purge_timer.start(60 * 60 * 1000)

    def update_page_heading(self, index):
        labels = ["Overview", "Freefall", "Freefall history", "Activity",
                  "Devices", "Phone connection", "Privacy & data"]
        if 0 <= index < len(labels):
            self.page_heading.setText(labels[index])

    def purge(self):
        self.db.purge()
        self.refresh()

    def refresh(self):
        state = self.ingestor.state
        connected = "PHONE CONNECTED" if state.connected else "PHONE OFFLINE"
        if state.connected and state.simulated:
            connected = "SIMULATOR CONNECTED"
        self.connection_status.setText(connected)
        self.connection_status.setProperty("online", bool(state.connected))
        self.connection_status.style().unpolish(self.connection_status)
        self.connection_status.style().polish(self.connection_status)
        for page in self.pages:
            page.refresh(state)
