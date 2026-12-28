"""Applies validated messages to state and database (database's thread only)."""
import logging
import time
from collections import OrderedDict

from edith.core.state import PhoneState

log = logging.getLogger("edith.ingest")
PERMISSION = {"foreground_app": "allow_app_activity", "screen_on": "allow_app_activity"}
NAMES = {"battery_percent": "Battery", "charging": "Charging", "network": "Network",
         "foreground_app": "Current app", "screen_on": "Screen on", "model": "Model",
         "android_version": "Android", "battery_temp_c": "Battery temperature",
         "free_storage_gb": "Free storage"}


class Ingestor:
    def __init__(self, db, on_change=lambda: None):
        self.db, self.on_change = db, on_change
        self.state = PhoneState.from_dict(db.get("phone_state", {}))
        self.owner = None  # (session_id, device_id)
        self.seen = OrderedDict()

    def handle(self, action, session_id, msg) -> str:
        if action == "hello":
            result = self._hello(session_id, msg["data"])
        elif not self.owner or self.owner[0] != session_id:
            return "ignored"
        elif action == "disconnect":
            self.owner = None
            self.state.mark_offline()
            self._event("Device offline")
            result = "ok"
        else:
            result = self._status(msg)
        if result == "ok":
            self._save()
        return result

    def _save(self):
        self.db.set("phone_state", self.state.to_dict())
        self.on_change()

    def _allowed(self, field):
        return self.db.get(PERMISSION.get(field, "allow_device_status"), False)

    def apply_permissions(self):
        for field in NAMES:
            if not self._allowed(field):
                setattr(self.state, field, None)
        self._save()

    def _hello(self, session_id, data):
        device = data["device_id"]
        if self.owner and self.owner[1] != device:
            return "rejected"
        self.owner = (session_id, device)
        if self.state.device_id != device:
            self.state = PhoneState(device_id=device)  # never mix two devices
        self.state.simulated = data["simulated"]
        self.state.connected, self.state.source_ts = True, None
        devices = self.db.get("devices", {})
        devices[device] = {"name": data["name"], "last_seen": time.time()}
        self.db.set("devices", devices)
        self._event("Device online", data["name"])
        return "ok"

    def _status(self, msg):
        if msg["id"] in self.seen:
            return "duplicate"
        self.seen[msg["id"]] = None
        if len(self.seen) > 1000:
            self.seen.popitem(last=False)
        data = {k: v for k, v in msg["data"].items()
                if self._allowed(k)}
        before = self.state.to_dict()
        if not self.state.update(data, msg["seq"], time.time()):
            return "stale"
        # Heartbeats refresh the paired device's last-seen time even when no
        # visible field changed. Keep this tied to the authenticated owner.
        if self.owner:
            devices = self.db.get("devices", {})
            record = devices.get(self.owner[1], {})
            record["last_seen"] = time.time()
            devices[self.owner[1]] = record
            self.db.set("devices", devices)
        for key, value in data.items():
            if before[key] != value:
                self._event(NAMES[key], "Unavailable" if value is None else str(value),
                            f"{msg['id']}:{key}")
        return "ok"

    def _event(self, title, detail="", event_id=None):
        if self.state.simulated:
            title = "[SIMULATED] " + title
        self.db.add_event("phone", title, detail, event_id=event_id)
        log.info("%s", title)

    def reset(self):
        """After 'delete history'. A connected device must reconnect."""
        self.state, self.owner = PhoneState(), None
        self.seen.clear()
        self.on_change()
