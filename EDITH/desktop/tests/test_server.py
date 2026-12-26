import importlib.util
import time
import unittest

from edith.core.database import Database
from edith.server.ingest import Ingestor
from tools import fake_phone as phone

READY = all(importlib.util.find_spec(m) for m in ("fastapi", "httpx"))


@unittest.skipUnless(READY, "fastapi/httpx not installed")
class ServerTests(unittest.TestCase):
    def test_startup_auth_websocket_disconnect(self):
        from fastapi.testclient import TestClient
        from starlette.websockets import WebSocketDisconnect
        from edith.server.app import create_app

        ing = Ingestor(Database(":memory:", check_same_thread=False))

        async def submit(*args):
            return ing.handle(*args)

        with TestClient(create_app(submit, token="t")) as client:
            self.assertEqual(client.get("/health").json(), {"status": "ok"})
            with self.assertRaises(WebSocketDisconnect):
                with client.websocket_connect("/ws"):
                    pass
            with client.websocket_connect(
                    "/ws", headers={"Authorization": "Bearer t"}) as ws:
                ws.send_text(phone.hello())
                self.assertEqual(ws.receive_json()["type"], "ack")
                self.assertTrue(ing.state.connected)
        self.assertFalse(ing.state.connected)

    def test_silent_device_times_out(self):
        from fastapi.testclient import TestClient
        from edith.server.app import create_app

        ing = Ingestor(Database(":memory:", check_same_thread=False))

        async def submit(*args):
            return ing.handle(*args)

        with TestClient(create_app(submit, token="t", timeout=1)) as client:
            with client.websocket_connect(
                    "/ws", headers={"Authorization": "Bearer t"}) as ws:
                ws.send_text(phone.hello())
                ws.receive_json()
                time.sleep(2)
                self.assertFalse(ing.state.connected)
