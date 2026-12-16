"""Folder entity model and MongoDB collection metadata."""

from datetime import datetime, timezone
from typing import Any, Optional
from bson import ObjectId

FOLDERS_COLLECTION = "folders"


def build_folder_document(
    *,
    name: str,
    user_id: ObjectId,
    color: str = "#10b981",
    icon: str = "folder",
    parent_folder: Optional[ObjectId] = None,
) -> dict[str, Any]:
    """Build a MongoDB document matching the existing Mongoose Folder schema."""
    now = datetime.now(timezone.utc)
    return {
        "name": name.strip(),
        "color": color or "#10b981",
        "icon": icon or "folder",
        "user": user_id,
        "parentFolder": parent_folder,
        "createdAt": now,
        "updatedAt": now,
    }
