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

    def test_freefall_task_lifecycle_is_persisted(self):
        db = Database(":memory:")
        task_id = db.start_freefall_task("Open Calculator", "dry-run")
        row = db.freefall_tasks()[0]
        self.assertEqual((row[0], row[3], row[4], row[5]),
                         (task_id, "Open Calculator", "dry-run", "running"))
        db.finish_freefall_task(task_id, "completed", 0)
        row = db.freefall_tasks()[0]
        self.assertEqual((row[5], row[6]), ("completed", 0))
        db.close()

    def test_freefall_task_status_is_validated_and_history_clears(self):
        db = Database(":memory:")
        task_id = db.start_freefall_task("Check status", "guide")
        with self.assertRaises(ValueError):
            db.finish_freefall_task(task_id, "unknown")
        db.clear_events()
        self.assertEqual(db.freefall_tasks(), [])
        db.close()

    def test_retention_purges_freefall_task_history(self):
        db = Database(":memory:")
        db.start_freefall_task("Old task", "dry-run")
        db.set("retention_days", 1)
        with db.conn:
            db.conn.execute("UPDATE freefall_tasks SET created_at=0")
        db.purge()
        self.assertEqual(db.freefall_tasks(), [])
        db.close()

    def test_duplicate_event(self):
        db = Database(":memory:")
        self.assertTrue(db.add_event("x", "a", event_id="1"))
        self.assertFalse(db.add_event("x", "a", event_id="1"))
        db.close()


if __name__ == "__main__":
    unittest.main()
