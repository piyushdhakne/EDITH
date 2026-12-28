import tempfile
import unittest
from pathlib import Path

from edith.server.pairing import PairingError, PairingManager


class PairingManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "pairing.json"
        self.manager = PairingManager(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_code_is_single_use_and_token_is_persisted_as_digest(self):
        code, _ = self.manager.issue_code()
        token = self.manager.pair(code, "phone-1", "My phone")
        self.assertEqual(self.manager.authenticate("Bearer " + token), (True, "phone-1"))
        stored = self.path.read_text(encoding="utf-8")
        self.assertNotIn(token, stored)
        with self.assertRaises(PairingError):
            self.manager.pair(code, "phone-2", "Other phone")

    def test_wrong_code_does_not_pair(self):
        code, _ = self.manager.issue_code()
        with self.assertRaises(PairingError):
            self.manager.pair("00000000" if code != "00000000" else "00000001",
                              "phone-1", "My phone")
        self.assertEqual(self.manager.devices(), [])

    def test_revoke_invalidates_token_and_survives_restart(self):
        code, _ = self.manager.issue_code()
        token = self.manager.pair(code, "phone-1", "My phone")
        self.assertTrue(self.manager.revoke("phone-1"))
        self.assertEqual(self.manager.authenticate("Bearer " + token), (False, None))
        self.assertEqual(PairingManager(self.path).devices()[0]["revoked"], True)

    def test_corrupt_store_fails_closed(self):
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(PairingError):
            PairingManager(self.path)


if __name__ == "__main__":
    unittest.main()
