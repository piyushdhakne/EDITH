"""SIMULATED phone. None of this is real phone data; loopback development only."""
import asyncio
import json
import threading
import time
import uuid

from edith.server import config

values = {"model": "SIMULATED Phone", "battery_percent": 56, "charging": False,
          "network": "Wi-Fi", "foreground_app": "SIMULATED YouTube", "screen_on": True}
quit_flag = threading.Event()


def message(kind, seq, data):
    return json.dumps({"v": 1, "type": kind, "id": uuid.uuid4().hex, "seq": seq,
                       "ts": time.time(), "data": data})


def hello():
    return message("hello", 0, {"device_id": "sim-phone-1", "name": "SIMULATED Phone",
                                "simulated": True})


def command(line):
    key, _, arg = line.strip().partition(" ")
    if key == "b" and arg.isdigit() and int(arg) <= 100:
        values["battery_percent"] = int(arg)
    elif key == "a" and arg:
        values["foreground_app"] = f"SIMULATED {arg}"[:100]
    elif key in ("c", "s"):
        field = "charging" if key == "c" else "screen_on"
        values[field] = not values[field]
    elif key == "w":
        values["network"] = "Disconnected" if values["network"] == "Wi-Fi" else "Wi-Fi"
    elif key == "q":
        quit_flag.set()
    else:
        print("b 55 | a Chrome | c charging | s screen | w wifi label | q quit")


def read_input():
    while not quit_flag.is_set():
        try:
            command(input("> "))
        except EOFError:
            quit_flag.set()


async def exchange(socket, raw):
    await socket.send(raw)
    reply = json.loads(await asyncio.wait_for(socket.recv(), 8))
    if reply["type"] != "ack":
        raise RuntimeError(reply.get("reason"))


async def main():
    from websockets.asyncio.client import connect

    threading.Thread(target=read_input, daemon=True).start()
    delay = 1
    while not quit_flag.is_set():
        try:
            async with connect(f"ws://127.0.0.1:{config.PORT}/ws", proxy=None,
                               additional_headers={"Authorization": f"Bearer {config.TOKEN}"}
                               ) as socket:
                await exchange(socket, hello())
                print("Connected (SIMULATED)")
                delay, seq, sent, last = 1, 0, None, 0.0
                while not quit_flag.is_set():
                    if values != sent or time.time() - last > 5:
                        seq, sent, last = seq + 1, dict(values), time.time()
                        await exchange(socket, message("status", seq, sent))
                    await asyncio.sleep(0.2)
        except Exception as error:
            print(f"Disconnected: {error!r}. Retrying in {delay}s")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)


if __name__ == "__main__":
    asyncio.run(main())
