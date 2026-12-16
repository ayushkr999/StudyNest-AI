"""Native FastAPI WebSocket ConnectionManager for collaborative study rooms."""

import logging
import re
from typing import Any
from fastapi import WebSocket

from app.dependencies.auth import authenticate_token
from app.services import study_room_service
from app.utils.exceptions import ApiError

logger = logging.getLogger("studynest.websockets")

AI_TRIGGER_PATTERN = re.compile(r"@ai|/ai", re.IGNORECASE)


def extract_ws_token(websocket: WebSocket) -> str | None:
    """Extract JWT from query parameter, HTTP-only cookie, or Authorization header."""
    query_token = websocket.query_params.get("token")
    if query_token:
        return query_token.strip()

    cookie_token = websocket.cookies.get("token")
    if cookie_token:
        return cookie_token.strip()

    auth_header = websocket.headers.get("authorization") or ""
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()

    return None


class RoomConnectionManager:
    """Manages authenticated room WebSocket connections, presence, and AI Tutor."""

    def __init__(self) -> None:
        # room_id -> { websocket: { userId, name, avatar } }
        self._rooms: dict[str, dict[WebSocket, dict[str, Any]]] = {}
        # websocket -> set of room_ids
        self._socket_rooms: dict[WebSocket, set[str]] = {}

    async def authenticate_connection(self, websocket: WebSocket) -> dict[str, Any] | None:
        """Validate JWT before accepting WebSocket connection."""
        token = extract_ws_token(websocket)
        if not token:
            await websocket.close(code=4001, reason="Authentication required.")
            return None
        try:
            user = await authenticate_token(token)
        except ApiError:
            await websocket.close(code=4001, reason="Invalid or expired token.")
            return None

        await websocket.accept()
        self._socket_rooms[websocket] = set()
        return user

    async def join_room(
        self, websocket: WebSocket, user: dict[str, Any], room_id: str
    ) -> None:
        """Verify room membership, register socket presence, and broadcast presence list."""
        await study_room_service.verify_room_membership(room_id, user["id"])

        room_conns = self._rooms.setdefault(room_id, {})
        room_conns[websocket] = {
            "userId": str(user["id"]),
            "name": user["name"],
            "avatar": user.get("avatar", ""),
        }
        self._socket_rooms.setdefault(websocket, set()).add(room_id)
        await self.broadcast_presence(room_id)

    async def leave_room(self, websocket: WebSocket, room_id: str) -> None:
        """Remove socket from a room and broadcast updated presence."""
        room_conns = self._rooms.get(room_id)
        if room_conns and websocket in room_conns:
            del room_conns[websocket]
            if not room_conns:
                self._rooms.pop(room_id, None)
            await self.broadcast_presence(room_id)

        if websocket in self._socket_rooms:
            self._socket_rooms[websocket].discard(room_id)

    async def disconnect(self, websocket: WebSocket) -> None:
        """Clean up all room memberships when a WebSocket disconnects."""
        joined = list(self._socket_rooms.pop(websocket, set()))
        for room_id in joined:
            room_conns = self._rooms.get(room_id)
            if room_conns and websocket in room_conns:
                del room_conns[websocket]
                if not room_conns:
                    self._rooms.pop(room_id, None)
                await self.broadcast_presence(room_id)

    def get_active_members(self, room_id: str) -> list[dict[str, Any]]:
        """Return deduplicated active online members in a room."""
        room_conns = self._rooms.get(room_id) or {}
        seen_users: dict[str, dict[str, Any]] = {}
        for info in room_conns.values():
            uid = info["userId"]
            if uid not in seen_users:
                seen_users[uid] = info
        return list(seen_users.values())

    async def broadcast_presence(self, room_id: str) -> None:
        """Broadcast active online members list to everyone in the room."""
        await self.broadcast(
            room_id,
            "room_presence",
            {
                "roomId": room_id,
                "activeMembers": self.get_active_members(room_id),
            },
        )

    async def broadcast(self, room_id: str, event: str, data: Any) -> None:
        """Send an event payload to all connected sockets in a room."""
        room_conns = list((self._rooms.get(room_id) or {}).keys())
        if not room_conns:
            return

        payload = {"event": event, "data": data}
        stale: list[WebSocket] = []
        for ws in room_conns:
            try:
                await ws.send_json(payload)
            except Exception:
                stale.append(ws)

        for ws in stale:
            await self.disconnect(ws)

    async def send_error(self, websocket: WebSocket, message: str) -> None:
        """Send an error frame to a single WebSocket client."""
        try:
            await websocket.send_json({"event": "error", "data": {"message": message}})
        except Exception:
            pass

    async def handle_send_message(
        self,
        websocket: WebSocket,
        user: dict[str, Any],
        room_id: str,
        content: str,
    ) -> None:
        """Persist user message, broadcast to room, and handle @ai / /ai commands."""
        trimmed = (content or "").strip()
        if not trimmed:
            return

        await study_room_service.verify_room_membership(room_id, user["id"])

        msg_payload = await study_room_service.save_user_room_message(
            room_id=room_id,
            user=user,
            content=trimmed,
        )
        await self.broadcast(room_id, "new_message", msg_payload)

        if AI_TRIGGER_PATTERN.search(trimmed):
            await self.broadcast(
                room_id, "ai_typing", {"roomId": room_id, "isTyping": True}
            )
            cleaned_query = AI_TRIGGER_PATTERN.sub("", trimmed).strip()
            ai_payload = await study_room_service.generate_and_save_ai_reply(
                room_id=room_id,
                student_name=user["name"],
                query=cleaned_query,
            )
            await self.broadcast(
                room_id, "ai_typing", {"roomId": room_id, "isTyping": False}
            )
            await self.broadcast(room_id, "new_message", ai_payload)


room_connection_manager = RoomConnectionManager()
