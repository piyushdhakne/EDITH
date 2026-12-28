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
        self.assertEqual(len(code), 10)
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
        wrong = "Z" * 10 if code != "Z" * 10 else "Y" * 10
        for _ in range(4):
            with self.assertRaisesRegex(PairingError, "incorrect"):
                self.auth.pair(wrong, "phone-1", "My phone", now=101)
        with self.assertRaisesRegex(PairingError, "too many"):
            self.auth.pair(wrong, "phone-1", "My phone", now=101)
        with self.assertRaises(PairingError):
            self.auth.pair(code, "phone-1", "My phone", now=102)

    def test_revoke_invalidates_token_without_disclosing_device_id(self):
        code = self.auth.begin_pairing()
        token = self.auth.pair(code, "phone-1", "My phone")
        self.assertTrue(self.auth.revoke("phone-1"))
        self.assertEqual(self.auth.authenticate("Bearer " + token), (False, None))
        self.assertFalse(self.auth.revoke("phone-1"))
        self.assertFalse(self.auth.revoke("missing"))

    def test_plaintext_token_is_not_persisted(self):
        code = self.auth.begin_pairing()
        token = self.auth.pair(code, "phone-1", "My phone")
        stored = self.db.get("device_credentials")["phone-1"]
        self.assertNotIn(token, str(stored))
        self.assertEqual(self.auth.authenticate("Bearer not-a-token"), (False, None))

    def test_duplicate_device_id_cannot_replace_existing_credential(self):
        first_code = self.auth.begin_pairing()
        first_token = self.auth.pair(first_code, "phone-1", "My phone")
        second_code = self.auth.begin_pairing()
        with self.assertRaisesRegex(PairingError, "already paired"):
            self.auth.pair(second_code, "phone-1", "Imposter")
        self.assertEqual(self.auth.authenticate("Bearer " + first_token), (True, "phone-1"))

    def test_malformed_pairing_code_is_rejected(self):
        self.auth.begin_pairing()
        with self.assertRaisesRegex(PairingError, "invalid"):
            self.auth.pair("12345678", "phone-1", "My phone")


if __name__ == "__main__":
    unittest.main()
