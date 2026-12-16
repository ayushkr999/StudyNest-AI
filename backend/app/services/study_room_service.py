"""Business logic service for Collaborative Study Rooms and AI Tutor."""

import logging
import secrets
from typing import Any

from app.ai.llm import invoke_text_chain, is_groq_configured
from app.ai.prompts.study_prompts import ROOM_AI_TUTOR_PROMPT
from app.repositories.study_room_repository import study_room_repository
from app.schemas.study_room_schema import CreateRoomRequest, JoinRoomRequest
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc

logger = logging.getLogger("studynest.study_room_service")


def generate_room_code() -> str:
    """Generate a 6-character uppercase hexadecimal join code."""
    return secrets.token_hex(3).upper()


def _is_user_member(room: dict[str, Any], user_id: str) -> bool:
    """Check whether `user_id` is listed in `room['members']` (populated or ObjectId)."""
    target = str(user_id)
    for member in room.get("members") or []:
        user_ref = member.get("user")
        if isinstance(user_ref, dict):
            if str(user_ref.get("_id", "")) == target:
                return True
        elif str(user_ref) == target:
            return True
    return False


async def create_study_room(user_id: str, payload: CreateRoomRequest) -> dict[str, Any]:
    """Create a study room with a unique 6-character code."""
    code = generate_room_code()
    while await study_room_repository.find_by_code_raw(code):
        code = generate_room_code()

    room = await study_room_repository.create_room(
        name=payload.name,
        description=payload.description or "",
        code=code,
        owner_id=user_id,
        is_private=bool(payload.isPrivate),
    )
    return serialize_doc(room)


async def join_study_room_by_code(
    user_id: str, payload: JoinRoomRequest
) -> dict[str, Any]:
    """Join an active study room using its 6-character code."""
    code = payload.code.strip().upper()
    room = await study_room_repository.find_active_by_code_populated(code)
    if not room:
        raise ApiError(404, "Study room not found with this code.")

    if not _is_user_member(room, user_id):
        max_members = int(room.get("maxMembers", 50))
        if len(room.get("members") or []) >= max_members:
            raise ApiError(400, "Study room has reached maximum capacity.")

        await study_room_repository.add_member(str(room["_id"]), user_id)
        room = await study_room_repository.find_active_by_code_populated(code)

    return serialize_doc(room)


async def get_my_rooms(user_id: str) -> list[dict[str, Any]]:
    """List active study rooms where user is a member."""
    rooms = await study_room_repository.find_rooms_by_member(user_id)
    return serialize_doc(rooms)


async def get_room_by_code(user_id: str, code: str) -> dict[str, Any]:
    """Retrieve room details if the user is a member."""
    room = await study_room_repository.find_active_by_code_populated(
        code, populate_members=True
    )
    if not room:
        raise ApiError(404, "Study room not found.")

    if not _is_user_member(room, user_id):
        raise ApiError(403, "You must join this room before accessing messages.")

    return serialize_doc(room)


async def get_room_messages(user_id: str, room_id: str) -> list[dict[str, Any]]:
    """Retrieve chat history for a study room if user is a member."""
    room = await study_room_repository.find_by_id_raw(room_id)
    if not room:
        raise ApiError(404, "Room not found.")

    if not _is_user_member(room, user_id):
        raise ApiError(403, "Access denied.")

    messages = await study_room_repository.find_messages_by_room(room_id, limit=100)
    return serialize_doc(messages)


async def verify_room_membership(room_id: str, user_id: str) -> dict[str, Any]:
    """Verify room exists, is active, and user is a member (for WebSocket actions)."""
    room = await study_room_repository.find_by_id_raw(room_id)
    if not room or not room.get("active", True):
        raise ApiError(404, "Room not found.")
    if not _is_user_member(room, user_id):
        raise ApiError(403, "You must join this room before participating.")
    return room


async def save_user_room_message(
    *,
    room_id: str,
    user: dict[str, Any],
    content: str,
) -> dict[str, Any]:
    """Persist a student chat message and return WebSocket broadcast payload."""
    saved = await study_room_repository.create_message(
        room_id=room_id,
        user_id=user["id"],
        sender_name=user["name"],
        content=content.strip(),
        is_ai=False,
    )
    return {
        "_id": str(saved["_id"]),
        "room": str(room_id),
        "senderName": user["name"],
        "user": {
            "_id": str(user["id"]),
            "name": user["name"],
            "avatar": user.get("avatar", ""),
        },
        "isAi": False,
        "content": saved["content"],
        "createdAt": serialize_doc(saved["createdAt"]),
    }


async def generate_and_save_ai_reply(
    *,
    room_id: str,
    student_name: str,
    query: str,
) -> dict[str, Any]:
    """Generate a Groq AI Tutor response for @ai / /ai mentions and persist it."""
    if not is_groq_configured():
        ai_reply = (
            "Hello! StudyNest AI Tutor is currently in standby mode because GROQ_API_KEY is not configured on the backend. Please add the API key to enable live AI responses."
        )
    else:
        try:
            ai_reply = await invoke_text_chain(
                ROOM_AI_TUTOR_PROMPT,
                {
                    "student_name": student_name,
                    "query": query or "Can you help our study group?",
                },
                temperature=0.4,
            )
        except ApiError as exc:
            logger.error("[AI Tutor WebSocket Error]: %s", exc.message)
            ai_reply = f"Sorry group, I could not generate an answer right now: {exc.message}"
        except Exception as exc:
            logger.error("[AI Tutor WebSocket Error]: %s", exc)
            ai_reply = "Sorry group, I encountered a temporary issue while generating my answer."

    saved = await study_room_repository.create_message(
        room_id=room_id,
        user_id=None,
        sender_name="StudyNest AI Tutor",
        content=ai_reply,
        is_ai=True,
    )
    return {
        "_id": str(saved["_id"]),
        "room": str(room_id),
        "senderName": "StudyNest AI Tutor",
        "user": None,
        "isAi": True,
        "content": ai_reply,
        "createdAt": serialize_doc(saved["createdAt"]),
    }
