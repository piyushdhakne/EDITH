import unittest

from edith.core.database import Database
from edith.core.state import PhoneState, show


class CoreTests(unittest.TestCase):
    def test_unavailable_is_not_zero(self):
        self.assertEqual(show(None, "%"), "Unavailable")
        self.assertEqual(show(0, "%"), "0%")

    def test_offline_keeps_values_and_rejects_old(self):
        s = PhoneState()
        self.assertTrue(s.update({"battery_percent": 50}, 100))
        self.assertFalse(s.update({"battery_percent": 90}, 99))
        s.mark_offline()
        self.assertEqual((s.battery_percent, s.connected), (50, False))

    def test_bad_types_ignored(self):
        s = PhoneState()
        s.update({"battery_percent": "80", "charging": 1, "connected": False}, 1)
        self.assertEqual((s.battery_percent, s.charging, s.connected), (None, None, True))

    def test_reconnect_after_phone_clock_change(self):
        s = PhoneState()
        s.update({}, 500)
        s.mark_offline()
        self.assertTrue(s.update({"battery_percent": 10}, 100, received=900))
        self.assertEqual(s.last_sync, 900)

    def test_clear_removes_phone_state(self):
        db = Database(":memory:")
        db.set("phone_state", {"model": "x"})
        db.clear_events()
        self.assertIsNone(db.get("phone_state"))
        db.close()

    def test_duplicate_event(self):
        db = Database(":memory:")
        self.assertTrue(db.add_event("x", "a", event_id="1"))
        self.assertFalse(db.add_event("x", "a", event_id="1"))
        db.close()


if __name__ == "__main__":
    unittest.main()
