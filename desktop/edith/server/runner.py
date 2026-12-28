import threading
import time

import uvicorn

from edith.server import config
from edith.server.app import create_app
from edith.server.pairing import PairingManager
from edith.server.tls import ensure_certificate


class ServerThread:
    def __init__(self, submit, pairing: PairingManager | None = None,
                 data_dir=None):
        options = {}
        host = config.HOST if pairing is not None else "127.0.0.1"
        if pairing is not None:
            cert, key, _fingerprint = ensure_certificate(data_dir)
            options = {"ssl_certfile": str(cert), "ssl_keyfile": str(key)}
        self.server = uvicorn.Server(uvicorn.Config(
            create_app(submit, pairing=pairing), host=host, port=config.PORT,
            ws_max_size=config.MAX_BYTES, log_config=None,
            timeout_graceful_shutdown=3, **options))
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self, pump=lambda: None):
        self.server.should_exit = True
        deadline = time.monotonic() + 6
        while self.thread.is_alive() and time.monotonic() < deadline:
            pump()
            self.thread.join(0.05)
