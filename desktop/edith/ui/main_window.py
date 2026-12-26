from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QMainWindow, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from edith.core.system_monitor import SystemMonitor
from edith.server.ingest import Ingestor
from edith.ui import pages


class MainWindow(QMainWindow):
    NAV_ITEMS = ["⌂   Dashboard", "◷   Activity", "▤   Notifications",
                 "▥   App usage", "◈   Device", "✦   AI Engines",
                 "⌁   Connection", "⚙   Privacy"]
    PAGE_NAMES = ["Dashboard", "Activity", "Notifications", "App usage",
                  "Device", "AI Engines", "Connection", "Privacy"]

    def __init__(self, db):
        super().__init__()
        self.setWindowTitle("EDITH  |  Personal Command Centre")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 720)
        self.db = db
        self.ingestor = Ingestor(db, self.refresh)
        self.system_monitor = SystemMonitor()

        screens = [
            pages.Dashboard(db),
            pages.Events(db, "Activity timeline", None, "No activity yet."),
            pages.Events(db, "Notifications", "notification",
                         "No notifications yet. Phone notification sync is a later module."),
            pages.AppUsage(),
            pages.Device(),
            pages.AIEngines(),
            pages.Connection(),
            pages.Privacy(db, lambda: self.ingestor.reset(),
                          lambda: self.ingestor.apply_permissions()),
        ]

        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(232)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(15, 25, 15, 18)
        side.setSpacing(8)

        brand = QLabel("EDITH")
        brand.setObjectName("brand")
        side.addWidget(brand)
        brand_sub = QLabel("PERSONAL COMMAND CENTRE")
        brand_sub.setObjectName("brandSub")
        side.addWidget(brand_sub)
        side.addSpacing(28)

        nav_label = QLabel("WORKSPACE")
        nav_label.setObjectName("eyebrow")
        nav_label.setContentsMargins(10, 0, 0, 5)
        side.addWidget(nav_label)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setSpacing(2)
        for item in self.NAV_ITEMS:
            self.nav.addItem(item)
        self.nav.currentRowChanged.connect(self.stack_index)
        side.addWidget(self.nav, 1)

        footer = QLabel("LOCAL-FIRST  ·  PRIVATE BY DESIGN\nDESKTOP NODE  /  01")
        footer.setObjectName("sideFooter")
        footer.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        side.addWidget(footer)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        topbar = QWidget()
        topbar.setObjectName("topbar")
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(26, 13, 26, 13)
        top_layout.setSpacing(16)

        self.section_label = QLabel("INTELLIGENCE  •  CONTROL  •  INTEGRATION")
        self.section_label.setObjectName("topbarSection")
        top_layout.addStretch(1)
        self.section_label.setAlignment(Qt.AlignCenter)
        top_layout.addWidget(self.section_label)
        top_layout.addStretch(1)

        self.module_search = QLineEdit()
        self.module_search.setObjectName("moduleSearch")
        self.module_search.setPlaceholderText("Jump to a module  ·  Enter a page name")
        self.module_search.setClearButtonEnabled(True)
        self.module_search.setFixedWidth(270)
        self.module_search.returnPressed.connect(self.jump_to_module)
        self.module_search.setVisible(False)

        self.clock = QLabel()
        self.clock.setObjectName("topbarClock")
        self.clock.setMinimumWidth(150)
        self.clock.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top_layout.addWidget(self.clock)

        local_badge = QLabel("●  LOCAL DESKTOP  |  PRIVATE")
        local_badge.setObjectName("localBadge")
        top_layout.addWidget(local_badge)

        self.stack = QStackedWidget()
        self.pages = []
        for page in screens:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages.append(page)

        content_layout.addWidget(topbar)
        content_layout.addWidget(self.stack, 1)
        layout.addWidget(sidebar)
        layout.addWidget(content, 1)
        self.setCentralWidget(root)

        self.nav.setCurrentRow(0)
        self.update_clock()
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.refresh()
        self.sample_system()
        self.system_timer = QTimer(self)
        self.system_timer.timeout.connect(self.sample_system)
        self.system_timer.start(2000)

        self.purge_timer = QTimer(self)
        self.purge_timer.timeout.connect(self.purge)
        self.purge_timer.start(60 * 60 * 1000)

    def update_clock(self):
        self.clock.setText(datetime.now().astimezone().strftime("%a  %d %b  ·  %H:%M:%S"))

    def jump_to_module(self):
        query = self.module_search.text().strip().casefold()
        if not query:
            return
        for index, name in enumerate(self.PAGE_NAMES):
            if query in name.casefold():
                self.nav.setCurrentRow(index)
                self.module_search.clear()
                return
        self.module_search.setToolTip("No matching module. Try Dashboard, Activity, Device or Privacy.")

    def stack_index(self, index):
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            self.section_label.setToolTip(self.PAGE_NAMES[index])

    def purge(self):
        self.db.purge()
        self.refresh()

    def refresh(self):
        for page in self.pages:
            page.refresh(self.ingestor.state)

    def sample_system(self):
        try:
            snapshot = self.system_monitor.sample()
            self.pages[0].set_system_snapshot(snapshot)
        except Exception:
            # Telemetry is non-critical: a failed sample must not crash the desktop UI.
            self.pages[0].pc_hint.setText("System telemetry temporarily unavailable.")
