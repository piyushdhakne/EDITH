import asyncio
import logging

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from edith.server import config
from edith.server.pairing import PairingError, PairingManager
from edith.server.session import Session

log = logging.getLogger("edith.server")


class PairRequest(BaseModel):
    code: str = Field(min_length=8, max_length=8, pattern=r"^[0-9]{8}$")
    device_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=80)


def create_app(submit, token=config.TOKEN, timeout=config.TIMEOUT,
               authenticate=None, pairing: PairingManager | None = None) -> FastAPI:
    # The development token is retained only for isolated test/simulator apps.
    authenticate = authenticate or (
        pairing.authenticate if pairing is not None
        else lambda h: (h == f"Bearer {token}", None)
    )
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    if pairing is not None:
        @app.post("/pair")
        async def pair(body: PairRequest, request: Request):
            if request.url.scheme != "https":
                raise HTTPException(status_code=426, detail="TLS is required for pairing")
            try:
                device_token = pairing.pair(body.code, body.device_id, body.name)
            except PairingError as error:
                raise HTTPException(status_code=401, detail=str(error)) from error
            return {"device_id": body.device_id, "token": device_token}

    @app.websocket("/ws")
    async def ws(socket: WebSocket):
        if pairing is not None and socket.url.scheme != "wss":
            await socket.close(code=1008)
            return
        allowed, device_id = authenticate(socket.headers.get("authorization"))
        if not allowed:
            await socket.close(code=1008)
            return
        await socket.accept()
        session = Session(submit, device_id)
        try:
            while True:
                raw = await asyncio.wait_for(socket.receive_text(), timeout)
                reply = await session.handle(raw)
                await socket.send_json(reply)
                if reply.get("close"):
                    await socket.close(code=1008)
                    break
        except asyncio.TimeoutError:
            log.warning("device timed out")
            await socket.close()
        except WebSocketDisconnect:
            pass
        except Exception:
            log.exception("connection failed")
        finally:
            await session.close()

    return app
