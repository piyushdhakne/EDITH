"""Real Uvicorn, real WebSockets, real simulator process, real widgets (offscreen)."""
import importlib.util
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

READY = all(importlib.util.find_spec(m) for m in ("PySide6", "fastapi", "uvicorn", "websockets"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def healthy(port):
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    try:
        return opener.open(f"https://127.0.0.1:{port}/health", timeout=1).status == 200
    except OSError:
        return False


@unittest.skipUnless(READY, "PySide6/FastAPI/Uvicorn/websockets not installed")
class IntegrationTests(unittest.TestCase):
    def test_run_py_launches_and_serves(self):
        port = free_port()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            env = dict(os.environ, QT_QPA_PLATFORM="offscreen",
                       LOCALAPPDATA=tmp, EDITH_PORT=str(port))
            app = subprocess.Popen([sys.executable, "run.py"], env=env)
            try:
                end = time.monotonic() + 30
                while not healthy(port):
                    self.assertIsNone(app.poll(), "run.py exited")
                    self.assertLess(time.monotonic(), end, "no HTTPS /health answer")
                    time.sleep(0.2)
            finally:
                app.kill()
                app.wait()
                log = os.path.join(tmp, "EDITH", "edith.log")
                if os.path.exists(log):
                    with open(log, encoding="utf-8", errors="replace") as f:
                        print("--- edith.log ---", f.read(), file=sys.__stdout__)

    def test_simulator_to_dashboard(self):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        from edith.core.database import Database
        from edith.server import config
        from edith.server.runner import ServerThread
        from edith.ui.bridge import Bridge
        from edith.ui.main_window import MainWindow
        from tools import fake_phone

        qt = QApplication.instance() or QApplication([])
        config.PORT = port = free_port()
        db = Database(":memory:")
        db.set("allow_device_status", True)
        db.set("allow_app_activity", True)
        window = MainWindow(db)
        window.show()
        dash = window.pages[0]
        bridge = Bridge(window.ingestor.handle)

        def wait(check, what, seconds=30):
            end = time.monotonic() + seconds
            while not check():
                self.assertLess(time.monotonic(), end, "timed out: " + what)
                qt.processEvents()
                time.sleep(0.01)

        def start():
            server = ServerThread(bridge.submit)
            server.start()
            wait(lambda: server.server.started, "server start")
            return server

        def card():
            return dash.cards[0][0].value.text()

        def online():
            return window.ingestor.state.connected

        server = start()
        phone = subprocess.Popen(
            [sys.executable, "-m", "tools.fake_phone"], stdin=subprocess.PIPE, text=True,
            env=dict(os.environ, EDITH_PORT=str(port)))

        def type_(line):
            phone.stdin.write(line + "\n")
            phone.stdin.flush()

        try:
            wait(lambda: card() == "56%", "56% on dashboard")
            self.assertIn("sim-phone-1", db.get("devices", {}))
            type_("b 55")
            wait(lambda: card() == "55%", "55% on dashboard")
            server.stop(qt.processEvents)
            wait(lambda: not online(), "offline after server stop")
            self.assertEqual(card(), "55%")
            server = start()
            wait(online, "simulator reconnect")
            type_("q")
            wait(lambda: not online(), "offline after quit")
            self.assertTrue(dash.status.text().startswith("OFFLINE"))
            self.assertEqual(card(), "55%")
            phone.wait(10)

            errors = []

            def flood():
                from websockets.sync.client import connect
                try:
                    with connect(f"ws://127.0.0.1:{port}/ws", proxy=None, additional_headers={
                            "Authorization": f"Bearer {config.TOKEN}"}) as ws:
                        ws.send(fake_phone.hello())
                        ws.recv(timeout=5)
                        for n in range(1, 201):
                            ws.send(fake_phone.message("status", n, {"battery_percent": n % 101}))
                            ws.recv(timeout=5)
                except Exception as error:
                    errors.append(repr(error))

            worker = threading.Thread(target=flood, daemon=True)
            worker.start()
            longest, end = 0.0, time.monotonic() + 60
            while worker.is_alive() and time.monotonic() < end:
                began = time.perf_counter()
                qt.processEvents()
                longest = max(longest, time.perf_counter() - began)
                time.sleep(0.005)
            self.assertFalse(worker.is_alive(), "flood did not finish")
            self.assertEqual(errors, [])
            wait(lambda: card() == "99%", "last flood value")
            print(f"\nLongest UI-thread stall: {longest * 1000:.0f} ms", file=sys.__stdout__)
            self.assertLess(longest, 1.0)
        finally:
            if phone.poll() is None:
                phone.kill()
            server.stop(qt.processEvents)
            window.close()
            db.close()
