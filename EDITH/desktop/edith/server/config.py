import os

HOST = "127.0.0.1"  # loopback only until Stage 3 adds pairing and TLS
PORT = int(os.environ.get("EDITH_PORT", "8765"))
TOKEN = os.environ.get("EDITH_DEV_TOKEN", "edith-dev-token")
TIMEOUT = 20  # seconds of silence before a device is offline
MAX_BYTES = 16_384
