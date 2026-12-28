import os

# The desktop app exposes only its authenticated TLS endpoint on the local LAN.
# Headless test/simulator entry points may override EDITH_HOST to loopback.
HOST = os.environ.get("EDITH_HOST", "0.0.0.0")
PORT = int(os.environ.get("EDITH_PORT", "8765"))
TOKEN = os.environ.get("EDITH_DEV_TOKEN", "edith-dev-token")
TIMEOUT = 45  # tolerate mobile scheduling jitter between 15-second telemetry updates
MAX_BYTES = 16_384
