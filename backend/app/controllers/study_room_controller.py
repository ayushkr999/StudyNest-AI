"""Controller for Collaborative Study Rooms REST endpoints."""

from typing import Any
from fastapi.responses import JSONResponse

from app.schemas.study_room_schema import CreateRoomRequest, JoinRoomRequest
from app.services import study_room_service
from app.utils.api_response import ApiResponse


async def create_room(
    current_user: dict[str, Any], payload: CreateRoomRequest
) -> JSONResponse:
    """Create a study room with a unique 6-character code."""
    room = await study_room_service.create_study_room(current_user["id"], payload)
    return ApiResponse.created(room, "Study room created successfully.")


async def join_room(
    current_user: dict[str, Any], payload: JoinRoomRequest
) -> JSONResponse:
    """Join an existing active study room by code."""
    room = await study_room_service.join_study_room_by_code(current_user["id"], payload)
    return ApiResponse.success(room, "Joined study room successfully.")


async def get_my_rooms(current_user: dict[str, Any]) -> JSONResponse:
    """List active study rooms the user belongs to."""
    rooms = await study_room_service.get_my_rooms(current_user["id"])
    return ApiResponse.success(rooms, "Study rooms retrieved.")


async def get_room_by_code(current_user: dict[str, Any], code: str) -> JSONResponse:
    """Retrieve room details and populated members by room code."""
    room = await study_room_service.get_room_by_code(current_user["id"], code)
    return ApiResponse.success(room, "Room details retrieved.")


async def get_messages(current_user: dict[str, Any], room_id: str) -> JSONResponse:
    """Retrieve recent room chat history."""
    messages = await study_room_service.get_room_messages(current_user["id"], room_id)
    return ApiResponse.success(messages, "Room messages retrieved.")
