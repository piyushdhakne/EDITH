import json

from edith.server.config import MAX_BYTES


class ProtocolError(ValueError):
    pass


def text_ok(value, limit=100):
    return isinstance(value, str) and 0 < len(value) <= limit


def number_ok(value, low, high):
    return type(value) in (int, float) and low <= value <= high


CHECKS = {
    "android_version": text_ok,
    "battery_temp_c": lambda v: number_ok(v, -40, 120),
    "free_storage_gb": lambda v: number_ok(v, 0, 100_000),
    "model": text_ok, "network": text_ok, "foreground_app": text_ok,
    "charging": lambda v: type(v) is bool, "screen_on": lambda v: type(v) is bool,
    "battery_percent": lambda v: type(v) is int and 0 <= v <= 100,
}


def parse(raw: str) -> dict:
    if len(raw.encode()) > MAX_BYTES:
        raise ProtocolError("message too large")
    try:
        msg = json.loads(raw)
    except (ValueError, RecursionError):
        raise ProtocolError("invalid JSON")
    if not isinstance(msg, dict) or msg.get("v") != 1:
        raise ProtocolError("unsupported version")
    if not (text_ok(msg.get("id")) and type(msg.get("seq")) is int
            and number_ok(msg.get("ts"), 0, 4e9) and isinstance(msg.get("data"), dict)):
        raise ProtocolError("bad envelope")
    data = msg["data"]
    if msg.get("type") == "hello":
        if not (text_ok(data.get("device_id")) and text_ok(data.get("name"))
                and type(data.get("simulated")) is bool):
            raise ProtocolError("bad hello")
    elif msg.get("type") == "status":
        msg["data"] = data = {k: v for k, v in data.items() if k in CHECKS}
        for key, value in data.items():
            if not (value is None or CHECKS[key](value)):
                raise ProtocolError(f"bad field: {key[:40]}")
    else:
        raise ProtocolError("unknown type")
    return msg
