import logging
import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from edith.core.database import Database
from edith.server import config
from edith.server.runner import ServerThread
from edith.ui.bridge import Bridge
from edith.ui.main_window import MainWindow
from edith.ui.theme import STYLE


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    base = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "EDITH"
    base.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, filename=base / "edith.log",
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    # Persist the owner's actual EDITH data under the standard local app-data folder.
    db = Database(base / "edith.db")
    db.purge()
    db.add_event("system", "EDITH Desktop started")
    window = MainWindow(db)
    window.show()
    bridge = Bridge(window.ingestor.handle)
    server = ServerThread(bridge.submit)
    server.start()

    def report():
        text = (f"Backend listening on {config.HOST}:{config.PORT}" if server.server.started
                else "Backend failed to start. See edith.log")
        window.statusBar().showMessage(text)

    QTimer.singleShot(2000, report)
    code = app.exec()
    server.stop(app.processEvents)
    db.close()
    return code
