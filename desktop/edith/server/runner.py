import threading
import time

import uvicorn

from edith.server import config
from edith.server.app import create_app


class ServerThread:
    def __init__(self, submit):
        self.server = uvicorn.Server(uvicorn.Config(
            create_app(submit), host=config.HOST, port=config.PORT,
            ws_max_size=config.MAX_BYTES, log_config=None,
            timeout_graceful_shutdown=3))
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self, pump=lambda: None):
        self.server.should_exit = True
        deadline = time.monotonic() + 6
        while self.thread.is_alive() and time.monotonic() < deadline:
            pump()
            self.thread.join(0.05)
