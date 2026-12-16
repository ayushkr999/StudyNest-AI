"""StudyRoom and RoomMessage entity models and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

STUDY_ROOMS_COLLECTION = "studyrooms"
ROOM_MESSAGES_COLLECTION = "roommessages"


def build_study_room_document(
    *,
    name: str,
    description: str,
    code: str,
    owner_id: ObjectId,
    is_private: bool = False,
    max_members: int = 50,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose StudyRoom schema."""
    now = datetime.now(timezone.utc)
    return {
        "name": name.strip(),
        "description": description or "",
        "code": code.strip().upper(),
        "owner": owner_id,
        "members": [
            {
                "user": owner_id,
                "role": "owner",
                "joinedAt": now,
            }
        ],
        "isPrivate": bool(is_private),
        "maxMembers": max_members,
        "active": True,
        "createdAt": now,
        "updatedAt": now,
    }


def build_room_message_document(
    *,
    room_id: ObjectId,
    user_id: Optional[ObjectId],
    sender_name: str,
    content: str,
    is_ai: bool = False,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose RoomMessage schema."""
    now = datetime.now(timezone.utc)
    return {
        "room": room_id,
        "user": user_id,
        "senderName": sender_name,
        "isAi": bool(is_ai),
        "content": content,
        "createdAt": now,
        "updatedAt": now,
    }
