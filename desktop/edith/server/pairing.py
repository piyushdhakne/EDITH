"""One-time local pairing and per-device bearer credentials for EDITH.

Only SHA-256 digests of long-lived device tokens are persisted. Pairing codes
are short-lived, single-use, and rate-limited per manager instance.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
from pathlib import Path


class PairingError(ValueError):
    pass


class PairingManager:
    CODE_TTL = 120
    MAX_ATTEMPTS = 5

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._code_digest: str | None = None
        self._code_expires = 0.0
        self._attempts = 0
        self._devices = {}
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if data.get("version") != 1 or not isinstance(data.get("devices"), dict):
                    raise ValueError("unsupported pairing store")
                self._devices = data["devices"]
            except (OSError, ValueError, TypeError) as exc:
                raise PairingError("pairing store is unreadable; refusing to reset credentials") from exc

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _save(self) -> None:
        payload = json.dumps({"version": 1, "devices": self._devices},
                             indent=2, sort_keys=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(payload, encoding="utf-8")
        try:
            temp.replace(self.path)
        finally:
            if temp.exists():
                temp.unlink()

    def issue_code(self) -> tuple[str, int]:
        with self._lock:
            code = f"{secrets.randbelow(100_000_000):08d}"
            self._code_digest = self._digest(code)
            self._code_expires = time.monotonic() + self.CODE_TTL
            self._attempts = 0
            return code, self.CODE_TTL

    def pair(self, code: str, device_id: str, name: str) -> str:
        if not isinstance(code, str) or len(code) != 8 or not code.isdigit():
            raise PairingError("invalid or expired pairing code")
        if not isinstance(device_id, str) or not (1 <= len(device_id) <= 100):
            raise PairingError("invalid device id")
        if not isinstance(name, str) or not (1 <= len(name.strip()) <= 80):
            raise PairingError("invalid device name")
        with self._lock:
            if (self._code_digest is None or time.monotonic() > self._code_expires
                    or self._attempts >= self.MAX_ATTEMPTS):
                self._code_digest = None
                raise PairingError("invalid or expired pairing code")
            self._attempts += 1
            if not hmac.compare_digest(self._code_digest, self._digest(code)):
                raise PairingError("invalid or expired pairing code")
            token = secrets.token_urlsafe(32)
            self._devices[device_id] = {
                "name": name.strip(),
                "token_sha256": self._digest(token),
                "created_at": int(time.time()),
                "revoked": False,
            }
            self._code_digest = None
            self._code_expires = 0
            self._attempts = 0
            self._save()
            return token

    def authenticate(self, authorization: str | None) -> tuple[bool, str | None]:
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return False, None
        token = authorization[7:].strip()
        if not token or len(token) > 256:
            return False, None
        candidate = self._digest(token)
        with self._lock:
            for device_id, record in self._devices.items():
                stored = record.get("token_sha256", "")
                if not record.get("revoked", False) and hmac.compare_digest(stored, candidate):
                    return True, device_id
        return False, None

    def revoke(self, device_id: str) -> bool:
        with self._lock:
            record = self._devices.get(device_id)
            if not record or record.get("revoked", False):
                return False
            record["revoked"] = True
            self._save()
            return True

    def devices(self) -> list[dict]:
        with self._lock:
            return [
                {"device_id": device_id, "name": record.get("name", "Android device"),
                 "created_at": record.get("created_at"), "revoked": bool(record.get("revoked"))}
                for device_id, record in self._devices.items()
            ]
