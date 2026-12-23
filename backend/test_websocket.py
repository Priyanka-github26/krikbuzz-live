import asyncio
import json
import websockets

async def test_connection():
    url = "ws://127.0.0.1:8000/ws?matchId=demo&since=0"

    async with websockets.connect(url) as websocket:
        print("WebSocket connected successfully!")
        print("Waiting for live cricket updates...\n")

        try:
            while True:
                message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=15
                )
                data = json.loads(message)
                print(data)

        except asyncio.TimeoutError:
            print("\nTest completed.")

asyncio.run(test_connection())