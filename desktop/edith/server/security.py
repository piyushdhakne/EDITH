"""Per-device credentials and one-time local pairing codes.

Transport must be HTTPS before this manager is exposed on a LAN.
"""
import hashlib
import hmac
import secrets
import threading
import time


class PairingError(ValueError):
    pass


class DeviceAuthManager:
    def __init__(self, db, code_ttl=300, max_attempts=5):
        self.db = db
        self.code_ttl = code_ttl
        self.max_attempts = max_attempts
        self._lock = threading.Lock()
        self._pair_hash = None
        self._pair_expires = 0.0
        self._pair_attempts = 0

    @staticmethod
    def _digest(value):
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def begin_pairing(self, now=None):
        """Create an eight-digit, single-use code valid for five minutes."""
        with self._lock:
            code = f"{secrets.randbelow(100_000_000):08d}"
            self._pair_hash = self._digest(code)
            self._pair_expires = (time.time() if now is None else now) + self.code_ttl
            self._pair_attempts = 0
            return code

    def pair(self, code, device_id, name, now=None):
        if (not isinstance(code, str) or len(code) != 8 or not code.isdigit()
                or not isinstance(device_id, str) or not 1 <= len(device_id) <= 100
                or not isinstance(name, str) or not 1 <= len(name) <= 100):
            raise PairingError("invalid pairing request")
        current = time.time() if now is None else now
        with self._lock:
            if self._pair_hash is None or current > self._pair_expires:
                self._pair_hash = None
                raise PairingError("pairing code expired")
            self._pair_attempts += 1
            valid = hmac.compare_digest(self._pair_hash, self._digest(code))
            if not valid:
                if self._pair_attempts >= self.max_attempts:
                    self._pair_hash = None
                    raise PairingError("too many pairing attempts")
                raise PairingError("incorrect pairing code")
            self._pair_hash = None
            token = secrets.token_urlsafe(32)
            devices = self.db.get("device_credentials", {})
            devices[device_id] = {
                "token_hash": self._digest(token),
                "name": name,
                "created_at": current,
                "revoked": False,
            }
            self.db.set("device_credentials", devices)
            return token

    def authenticate(self, authorization):
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return False, None
        token = authorization[7:]
        if not token or len(token) > 256:
            return False, None
        candidate = self._digest(token)
        devices = self.db.get("device_credentials", {})
        for device_id, record in devices.items():
            stored = record.get("token_hash", "")
            if hmac.compare_digest(candidate, stored):
                return (not record.get("revoked", False)), device_id
        return False, None

    def revoke(self, device_id):
        devices = self.db.get("device_credentials", {})
        record = devices.get(device_id)
        if not record:
            return False
        record["revoked"] = True
        devices[device_id] = record
        self.db.set("device_credentials", devices)
        return True

    def list_devices(self):
        devices = self.db.get("device_credentials", {})
        return [
            {"device_id": device_id, "name": record.get("name", "Unknown"),
             "created_at": record.get("created_at"), "revoked": record.get("revoked", False)}
            for device_id, record in devices.items()
        ]
