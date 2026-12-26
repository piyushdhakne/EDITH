import unittest

from edith.core.database import Database
from edith.server.security import DeviceAuthManager, PairingError


class DeviceAuthTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.auth = DeviceAuthManager(self.db)

    def tearDown(self):
        self.db.close()

    def test_pairing_issues_bound_token_and_consumes_code(self):
        code = self.auth.begin_pairing(now=100)
        token = self.auth.pair(code, "phone-1", "My phone", now=101)
        self.assertTrue(token)
        self.assertEqual(self.auth.authenticate("Bearer " + token), (True, "phone-1"))
        self.assertEqual(self.auth.list_devices()[0]["name"], "My phone")
        with self.assertRaises(PairingError):
            self.auth.pair(code, "phone-2", "Other phone", now=102)

    def test_pairing_expires(self):
        code = self.auth.begin_pairing(now=100)
        with self.assertRaisesRegex(PairingError, "expired"):
            self.auth.pair(code, "phone-1", "My phone", now=401)

    def test_pairing_locks_after_attempt_limit(self):
        code = self.auth.begin_pairing(now=100)
        for _ in range(4):
            with self.assertRaisesRegex(PairingError, "incorrect"):
                self.auth.pair("00000000" if code != "00000000" else "11111111",
                               "phone-1", "My phone", now=101)
        with self.assertRaisesRegex(PairingError, "too many"):
            self.auth.pair("00000000" if code != "00000000" else "11111111",
                           "phone-1", "My phone", now=101)
        with self.assertRaises(PairingError):
            self.auth.pair(code, "phone-1", "My phone", now=102)

    def test_revoke_invalidates_token(self):
        code = self.auth.begin_pairing()
        token = self.auth.pair(code, "phone-1", "My phone")
        self.assertTrue(self.auth.revoke("phone-1"))
        self.assertEqual(self.auth.authenticate("Bearer " + token), (False, "phone-1"))
        self.assertFalse(self.auth.revoke("missing"))

    def test_plaintext_token_is_not_persisted(self):
        code = self.auth.begin_pairing()
        token = self.auth.pair(code, "phone-1", "My phone")
        stored = self.db.get("device_credentials")["phone-1"]
        self.assertNotIn(token, str(stored))
        self.assertEqual(self.auth.authenticate("Bearer not-a-token"), (False, None))


if __name__ == "__main__":
    unittest.main()
