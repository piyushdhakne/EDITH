"""Moves work from the server thread to the UI thread."""
import asyncio
from concurrent.futures import Future

from PySide6.QtCore import QObject, Qt, Signal, Slot


class Bridge(QObject):
    request = Signal(object, object)

    def __init__(self, handler):
        super().__init__()
        self.handler = handler
        self.request.connect(self.run, Qt.QueuedConnection)

    @Slot(object, object)
    def run(self, args, future):
        if not future.set_running_or_notify_cancel():
            return
        try:
            future.set_result(self.handler(*args))
        except Exception as error:
            future.set_exception(error)

    async def submit(self, *args):
        future = Future()
        self.request.emit(args, future)
        return await asyncio.wait_for(asyncio.wrap_future(future), 5)
