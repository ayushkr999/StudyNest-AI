"""Collaborative Study Rooms REST routes (`/api/rooms`) and WebSocket (`/ws/rooms`)."""

import logging
from typing import Any
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.controllers import study_room_controller
from app.dependencies.auth import get_current_user
from app.schemas.study_room_schema import CreateRoomRequest, JoinRoomRequest
from app.utils.exceptions import ApiError
from app.websockets.connection_manager import room_connection_manager

logger = logging.getLogger("studynest.study_room_routes")

router = APIRouter(tags=["Study Rooms"])
ws_router = APIRouter(tags=["Study Rooms WebSocket"])


@router.post("")
@router.post("/", include_in_schema=False)
async def create_room(
    payload: CreateRoomRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await study_room_controller.create_room(current_user, payload)


@router.post("/join")
async def join_room(
    payload: JoinRoomRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await study_room_controller.join_room(current_user, payload)


@router.get("/my-rooms")
async def get_my_rooms(current_user: dict[str, Any] = Depends(get_current_user)):
    return await study_room_controller.get_my_rooms(current_user)


@router.get("/code/{code}")
async def get_room_by_code(
    code: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await study_room_controller.get_room_by_code(current_user, code)


@router.get("/{room_id}/messages")
async def get_messages(
    room_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await study_room_controller.get_messages(current_user, room_id)


@ws_router.websocket("/ws/rooms")
async def room_websocket_endpoint(websocket: WebSocket):
    """Authenticated native FastAPI WebSocket endpoint for study room collaboration."""
    user = await room_connection_manager.authenticate_connection(websocket)
    if user is None:
        return

    try:
        while True:
            payload = await websocket.receive_json()
            if not isinstance(payload, dict):
                await room_connection_manager.send_error(websocket, "Invalid message format.")
                continue

            event = payload.get("event")
            data = payload.get("data") or {}

            try:
                if event == "join_room":
                    room_id = str(data.get("roomId") or "").strip()
                    if not room_id:
                        await room_connection_manager.send_error(websocket, "roomId is required.")
                        continue
                    await room_connection_manager.join_room(websocket, user, room_id)

                elif event == "leave_room":
                    room_id = str(data.get("roomId") or "").strip()
                    if room_id:
                        await room_connection_manager.leave_room(websocket, room_id)

                elif event == "send_message":
                    room_id = str(data.get("roomId") or "").strip()
                    content = str(data.get("content") or "")
                    if not room_id:
                        await room_connection_manager.send_error(websocket, "roomId is required.")
                        continue
                    await room_connection_manager.handle_send_message(
                        websocket, user, room_id, content
                    )

                elif event == "ping":
                    await websocket.send_json({"event": "pong", "data": {}})

                else:
                    await room_connection_manager.send_error(
                        websocket, f"Unknown WebSocket event: {event}"
                    )
            except ApiError as exc:
                await room_connection_manager.send_error(websocket, exc.message)
            except Exception as exc:
                logger.error("[WS Event Error] %s: %s", event, exc)
                await room_connection_manager.send_error(websocket, "Failed to process event.")
    except WebSocketDisconnect:
        await room_connection_manager.disconnect(websocket)
    except Exception as exc:
        logger.error("[WS Connection Error]: %s", exc)
        await room_connection_manager.disconnect(websocket)
