import asyncio
import json
import unittest

from edith.core.database import Database
from edith.server.ingest import Ingestor
from edith.server.session import Session
from tools import fake_phone as phone


class Stage2Tests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.db.set("allow_device_status", True)
        self.db.set("allow_app_activity", True)
        self.ing = Ingestor(self.db)

        async def submit(*args):
            return self.ing.handle(*args)

        self.session = Session(submit)

    def send(self, raw):
        return asyncio.run(self.session.handle(raw))

    def status(self, seq, **data):
        return phone.message("status", seq, data)

    def test_flow_storage_duplicate_disconnect(self):
        self.assertEqual(self.send(phone.hello())["type"], "ack")
        self.send(self.status(1, battery_percent=56))
        update = self.status(2, battery_percent=55)
        self.send(update)
        self.assertEqual(self.send(update)["result"], "duplicate")
        self.assertEqual(self.send(self.status(1, battery_percent=90))["result"], "stale")
        asyncio.run(self.session.close())
        self.assertEqual((self.ing.state.battery_percent, self.ing.state.connected),
                         (55, False))
        self.assertEqual(self.db.get("phone_state")["battery_percent"], 55)
        self.assertIn("sim-phone-1", self.db.get("devices"))
        self.assertEqual(sum(r[3] == "55" for r in self.db.events()), 1)

    def test_invalid_messages(self):
        self.assertEqual(self.send(self.status(1))["type"], "error")  # before hello
        self.send(phone.hello())
        bad = ["nope", "[]", self.status(1, battery_percent=101),
               self.status(1, battery_temp_c=10**400), json.dumps({"v": 2})]
        for raw in bad:
            self.assertEqual(self.send(raw)["type"], "error", raw)

    def test_permission_off_drops_data(self):
        self.db.set("allow_app_activity", False)
        self.send(phone.hello())
        self.send(self.status(1, foreground_app="x", battery_percent=1))
        self.assertIsNone(self.ing.state.foreground_app)
        self.assertEqual(self.ing.state.battery_percent, 1)

    def test_new_and_unknown_fields(self):
        self.send(phone.hello())
        reply = self.send(self.status(1, battery_temp_c=31.5, future_field=1))
        self.assertEqual((reply["type"], self.ing.state.battery_temp_c), ("ack", 31.5))

    def test_revoke_clears_and_reset_forces_reconnect(self):
        self.send(phone.hello())
        self.send(self.status(1, foreground_app="x"))
        self.db.set("allow_app_activity", False)
        self.ing.apply_permissions()
        self.assertIsNone(self.ing.state.foreground_app)
        self.ing.reset()
        self.assertTrue(self.send(self.status(2))["close"])

    def test_device_id_must_match_credentials(self):
        self.session.device_id = "other"
        self.assertEqual(self.send(phone.hello())["type"], "error")

    def test_simulator_commands(self):
        phone.command("b 55")
        phone.command("b 500")
        self.assertEqual(phone.values["battery_percent"], 55)
