import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from edith.server.app import create_app
from edith.server.pairing import PairingManager
from edith.server.tls import ensure_certificate


class PairingApiTests(unittest.TestCase):
    def test_pairing_requires_tls_and_issues_device_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = PairingManager(Path(tmp) / "pairing.json")
            code, _ = manager.issue_code()

            async def submit(*_args):
                return "ok"

            with TestClient(create_app(submit, pairing=manager)) as client:
                response = client.post("/pair", json={
                    "code": code, "device_id": "phone-1", "name": "My phone"})
                self.assertEqual(response.status_code, 426)

            with TestClient(create_app(submit, pairing=manager),
                            base_url="https://testserver") as client:
                response = client.post("/pair", json={
                    "code": code, "device_id": "phone-1", "name": "My phone"})
                self.assertEqual(response.status_code, 200)
                token = response.json()["token"]
                self.assertEqual(manager.authenticate("Bearer " + token), (True, "phone-1"))


class TlsTests(unittest.TestCase):
    def test_certificate_and_stable_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            cert, key, fingerprint = ensure_certificate(tmp)
            cert2, key2, fingerprint2 = ensure_certificate(tmp)
            self.assertTrue(cert.is_file() and key.is_file())
            self.assertEqual((cert, key), (cert2, key2))
            self.assertEqual(fingerprint, fingerprint2)
            self.assertEqual(len(fingerprint), 64)


if __name__ == "__main__":
    unittest.main()
