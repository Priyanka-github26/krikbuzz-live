
import asyncio
from collections import defaultdict
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active_connections = defaultdict(list)
        self.locks = defaultdict(asyncio.Lock)

    async def connect(self, websocket: WebSocket, match_id: str):
        await websocket.accept()
        self.active_connections[match_id].append(websocket)

    def disconnect(self, websocket: WebSocket, match_id: str):
        if websocket in self.active_connections[match_id]:
            self.active_connections[match_id].remove(websocket)

    async def broadcast_locked(self, match_id: str, message: dict):
        """Broadcast while the caller already holds the match lock."""
        connections = self.active_connections[match_id].copy()

        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection, match_id)

    async def broadcast(self, match_id: str, message: dict):
        async with self.locks[match_id]:
            await self.broadcast_locked(match_id, message)


manager = ConnectionManager()
