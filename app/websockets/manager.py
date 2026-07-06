import asyncio
from collections import defaultdict
from uuid import UUID

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder


class ConnectionManager:
    def __init__(self):
        # Maps board_id -> { user_id: {websocket1, websocket2} }
        self.active_connections: dict[UUID, dict[str, set[WebSocket]]] = defaultdict(
            lambda: defaultdict(set)
        )

    async def connect(self, board_id: UUID, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[board_id][user_id].add(websocket)
        # Broadcast the updated list of online users to everyone on the board
        await self.broadcast_online_users(board_id)

    async def disconnect(self, board_id: UUID, user_id: str, websocket: WebSocket):
        if (
            board_id in self.active_connections
            and user_id in self.active_connections[board_id]
        ):
            self.active_connections[board_id][user_id].discard(websocket)

            # Clean up user if they have no more active tabs/connections
            if not self.active_connections[board_id][user_id]:
                self.active_connections[board_id].pop(user_id)

        # Clean up board if no one is left
        if not self.active_connections[board_id]:
            self.active_connections.pop(board_id, None)

        # Broadcast the updated list since someone left
        await self.broadcast_online_users(board_id)

    def get_online_users(self, board_id: UUID) -> list[str]:
        """Returns a list of user_ids currently viewing the board."""
        if board_id in self.active_connections:
            return list(self.active_connections[board_id].keys())
        return []

    async def broadcast_online_users(self, board_id: UUID):
        """Sends the current list of online users to everyone on the board."""
        online_users = self.get_online_users(board_id)
        message = {"event": "presence_update", "online_users": online_users}
        await self.broadcast(board_id, message)

    async def broadcast(self, board_id: UUID, message):
        board_presence = self.active_connections.get(board_id)
        if not board_presence:
            return

        payload = jsonable_encoder(message)

        # Gather all sockets across all users on this board
        all_sockets = [ws for ws_set in board_presence.values() for ws in ws_set]

        await asyncio.gather(*(self._send(ws, board_id, payload) for ws in all_sockets))

    async def _send(self, ws: WebSocket, board_id: UUID, payload):
        try:
            await ws.send_json(payload)
        except Exception:
            pass


manager = ConnectionManager()
