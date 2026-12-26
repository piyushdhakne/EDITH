import asyncio
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from edith.server import config
from edith.server.session import Session

log = logging.getLogger("edith.server")


def create_app(submit, token=config.TOKEN, timeout=config.TIMEOUT,
               authenticate=None) -> FastAPI:
    # authenticate(header) -> (allowed, device_id). Stage 3 supplies its own.
    authenticate = authenticate or (lambda h: (h == f"Bearer {token}", None))
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.websocket("/ws")
    async def ws(socket: WebSocket):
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
