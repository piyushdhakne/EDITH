"""One connection's rules, independent of FastAPI and Qt."""
import uuid

from edith.server.protocol import ProtocolError, parse


class Session:
    def __init__(self, submit, device_id=None):
        self.device_id = device_id  # set by authentication (None = dev token)
        self.submit = submit  # async (action, session_id, message) -> str
        self.id = uuid.uuid4().hex
        self.registered = False

    async def handle(self, raw: str) -> dict:
        try:
            msg = parse(raw)
            if (msg["type"] == "hello") == self.registered:
                raise ProtocolError("send exactly one hello, first")
            if (msg["type"] == "hello" and self.device_id
                    and msg["data"]["device_id"] != self.device_id):
                raise ProtocolError("device id does not match credentials")
        except ProtocolError as error:
            return {"type": "error", "reason": str(error), "close": not self.registered}
        result = await self.submit(msg["type"], self.id, msg)
        if result == "rejected":
            return {"type": "error", "reason": "another device is connected", "close": True}
        if result == "ignored":
            return {"type": "error", "reason": "session expired, reconnect", "close": True}
        self.registered = True
        return {"type": "ack", "id": msg["id"], "result": result}

    async def close(self):
        if self.registered:
            await self.submit("disconnect", self.id, None)
