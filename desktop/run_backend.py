"""Headless development backend for tests. Never expose its shared token to Wi-Fi."""
import logging

import uvicorn

from edith.core.database import Database
from edith.server import config
from edith.server.app import create_app
from edith.server.ingest import Ingestor

logging.basicConfig(level=logging.INFO)
db = Database(":memory:")
db.set("allow_device_status", True)
db.set("allow_app_activity", True)
ingestor = Ingestor(db)


async def submit(*args):
    result = ingestor.handle(*args)
    logging.info("battery=%s app=%s online=%s", ingestor.state.battery_percent,
                 ingestor.state.foreground_app, ingestor.state.connected)
    return result


uvicorn.run(create_app(submit), host="127.0.0.1", port=config.PORT,
            ws_max_size=config.MAX_BYTES)
