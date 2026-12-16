"""Note entity model and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

NOTES_COLLECTION = "notes"


def build_note_document(
    *,
    title: str,
    content: str,
    user_id: ObjectId,
    folder_id: Optional[ObjectId] = None,
    tags: Optional[list[str]] = None,
    is_pinned: bool = False,
    is_archived: bool = False,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose Note schema."""
    now = datetime.now(timezone.utc)
    cleaned_tags = [str(t).strip() for t in (tags or []) if str(t).strip()]
    return {
        "title": (title or "Untitled Note").strip() or "Untitled Note",
        "content": content or "",
        "user": user_id,
        "folder": folder_id,
        "tags": cleaned_tags,
        "isPinned": bool(is_pinned),
        "isArchived": bool(is_archived),
        "lastEditedAt": now,
        "createdAt": now,
        "updatedAt": now,
    }
