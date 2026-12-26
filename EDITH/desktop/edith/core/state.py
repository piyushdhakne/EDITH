"""Phone state. None means unavailable, which is different from 0."""
from dataclasses import asdict, dataclass, fields


TYPES = {
    "model": (str,), "android_version": (str,), "network": (str,),
    "foreground_app": (str,), "charging": (bool,), "screen_on": (bool,),
    "battery_percent": (int,), "battery_temp_c": (int, float),
    "free_storage_gb": (int, float),
}


@dataclass
class PhoneState:
    model: str | None = None
    android_version: str | None = None
    battery_percent: int | None = None
    charging: bool | None = None
    battery_temp_c: float | None = None
    network: str | None = None
    foreground_app: str | None = None
    free_storage_gb: float | None = None
    screen_on: bool | None = None
    last_sync: float | None = None
    connected: bool = False
    device_id: str | None = None
    simulated: bool = False
    source_ts: float | None = None  # phone's own clock, only for ordering

    def update(self, data: dict, ts: float, received: float | None = None) -> bool:
        """Apply a phone update. Returns False for a delayed (older) one.
        Fields with the wrong type are ignored; None means unavailable."""
        if self.source_ts is not None and ts < self.source_ts:
            return False
        for key, value in data.items():
            kinds = TYPES.get(key)
            if kinds and (value is None or type(value) in kinds):
                setattr(self, key, value)
        self.source_ts = ts
        self.last_sync = ts if received is None else received
        self.connected = True
        return True

    def mark_offline(self) -> None:
        self.connected = False  # last known values stay
        self.source_ts = None  # phone clock may change before reconnect

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PhoneState":
        names = {f.name for f in fields(cls)}
        state = cls(**{k: v for k, v in data.items() if k in names})
        state.connected, state.source_ts = False, None
        return state


def show(value, suffix: str = "") -> str:
    if value is None:
        return "Unavailable"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return f"{value}{suffix}"
