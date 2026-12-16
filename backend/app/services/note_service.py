"""Business logic service for Smart Notes."""

import math
from typing import Any, Optional

from app.repositories.folder_repository import folder_repository
from app.repositories.note_repository import note_repository
from app.schemas.note_schema import CreateNoteRequest, UpdateNoteRequest
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc, to_object_id


async def create_note(user_id: str, payload: CreateNoteRequest) -> dict[str, Any]:
    """Create a new note, validating folder ownership if provided."""
    folder_id = payload.folder or None
    if folder_id:
        valid_folder = await folder_repository.find_by_id_and_user(folder_id, user_id)
        if not valid_folder:
            raise ApiError(404, "Folder not found.")

    note = await note_repository.create_note(
        user_id=user_id,
        title=payload.title or "Untitled Note",
        content=payload.content or "",
        folder_id=folder_id,
        tags=payload.tags or [],
        is_pinned=bool(payload.isPinned),
    )
    return serialize_doc(note)


async def get_notes(
    user_id: str,
    *,
    folder: Optional[str] = None,
    search: Optional[str] = None,
    tag: Optional[str] = None,
    is_pinned: Optional[str] = None,
    is_archived: Optional[str] = None,
    sort_by: str = "updatedAt",
    sort_order: str = "desc",
    limit: int = 50,
    page: int = 1,
) -> dict[str, Any]:
    """Retrieve paginated, filtered notes for the authenticated user."""
    parsed_pinned: Optional[bool] = None
    if is_pinned is not None:
        parsed_pinned = is_pinned.lower() == "true"

    parsed_archived = False
    if is_archived is not None:
        parsed_archived = is_archived.lower() == "true"

    notes, total = await note_repository.find_notes(
        user_id=user_id,
        folder=folder,
        search=search,
        tag=tag,
        is_pinned=parsed_pinned,
        is_archived=parsed_archived,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        limit=limit,
    )

    safe_limit = max(1, min(limit, 200))
    total_pages = math.ceil(total / safe_limit) if total > 0 else 0
    return {
        "notes": serialize_doc(notes),
        "total": total,
        "page": max(1, page),
        "totalPages": total_pages,
    }


async def get_recent_notes(user_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Retrieve recently edited notes for the user."""
    notes = await note_repository.find_recent(user_id, limit=limit)
    return serialize_doc(notes)


async def get_note_by_id(user_id: str, note_id: str) -> dict[str, Any]:
    """Retrieve a single note owned by user."""
    note = await note_repository.find_by_id_and_user(note_id, user_id, populate_folder=True)
    if not note:
        raise ApiError(404, "Note not found.")
    return serialize_doc(note)


async def update_note(
    user_id: str,
    note_id: str,
    payload: UpdateNoteRequest,
) -> dict[str, Any]:
    """Update note fields (supports debounced autosave and folder reassignment)."""
    existing = await note_repository.find_by_id_and_user(note_id, user_id, populate_folder=False)
    if not existing:
        raise ApiError(404, "Note not found.")

    updates: dict[str, Any] = {}
    fields_set = payload.model_fields_set

    if "folder" in fields_set:
        if payload.folder:
            valid_folder = await folder_repository.find_by_id_and_user(payload.folder, user_id)
            if not valid_folder:
                raise ApiError(404, "Destination folder not found.")
            updates["folder"] = to_object_id(payload.folder, "folder identifier")
        else:
            updates["folder"] = None

    if "title" in fields_set and payload.title is not None:
        updates["title"] = payload.title
    if "content" in fields_set and payload.content is not None:
        updates["content"] = payload.content
    if "tags" in fields_set and payload.tags is not None:
        updates["tags"] = payload.tags
    if "isPinned" in fields_set and payload.isPinned is not None:
        updates["isPinned"] = payload.isPinned
    if "isArchived" in fields_set and payload.isArchived is not None:
        updates["isArchived"] = payload.isArchived

    updated = await note_repository.update_note(note_id, user_id, updates)
    if not updated:
        raise ApiError(404, "Note not found.")
    return serialize_doc(updated)


async def delete_note(user_id: str, note_id: str) -> bool:
    """Delete a note owned by user."""
    deleted = await note_repository.delete_note(note_id, user_id)
    if not deleted:
        raise ApiError(404, "Note not found.")
    return True


async def toggle_pin_note(user_id: str, note_id: str) -> dict[str, Any]:
    """Toggle note pin status."""
    updated = await note_repository.toggle_pin(note_id, user_id)
    if not updated:
        raise ApiError(404, "Note not found.")
    return serialize_doc(updated)
