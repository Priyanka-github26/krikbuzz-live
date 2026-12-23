
import asyncio
import json
import websockets


async def test_reconnect():
    last_seq = 1938
    url = f"ws://127.0.0.1:8000/ws?matchId=demo&since={last_seq}"

    async with websockets.connect(url) as websocket:
        print(f"Reconnected after sequence {last_seq}")

        for _ in range(5):
            message = await asyncio.wait_for(
                websocket.recv(),
                timeout=10
            )
            data = json.loads(message)
            print(data)

            if data["seq"] <= last_seq:
                print("ERROR: Duplicate or old sequence!")
                return

            last_seq = data["seq"]


asyncio.run(test_reconnect())
