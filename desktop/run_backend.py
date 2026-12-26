"""Headless backend for testing without the GUI. Do not run beside run.py."""
import logging

import uvicorn

from edith.core.database import Database
from edith.server import config
from edith.server.app import create_app
from edith.server.ingest import Ingestor

logging.basicConfig(level=logging.INFO)
# Temporary database: uvicorn runs on this same thread.
db = Database(":memory:")
db.set("allow_device_status", True)
db.set("allow_app_activity", True)
ingestor = Ingestor(db)


async def submit(*args):
    result = ingestor.handle(*args)
    logging.info("battery=%s app=%s online=%s", ingestor.state.battery_percent,
                 ingestor.state.foreground_app, ingestor.state.connected)
    return result


uvicorn.run(create_app(submit), host=config.HOST, port=config.PORT,
            ws_max_size=config.MAX_BYTES)
