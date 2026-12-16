"""Controller for Smart Notes endpoints."""

from typing import Any, Optional
from fastapi.responses import JSONResponse

from app.schemas.note_schema import CreateNoteRequest, UpdateNoteRequest
from app.services import note_service
from app.utils.api_response import ApiResponse


async def create_note(
    current_user: dict[str, Any],
    payload: CreateNoteRequest,
) -> JSONResponse:
    """Create a new study note."""
    note = await note_service.create_note(current_user["id"], payload)
    return ApiResponse.created(note, "Note created successfully.")


async def get_notes(
    current_user: dict[str, Any],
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
) -> JSONResponse:
    """List paginated study notes with search and filters."""
    result = await note_service.get_notes(
        current_user["id"],
        folder=folder,
        search=search,
        tag=tag,
        is_pinned=is_pinned,
        is_archived=is_archived,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        page=page,
    )
    return ApiResponse.success(result, "Notes retrieved.")


async def get_recent_notes(
    current_user: dict[str, Any],
    limit: int = 5,
) -> JSONResponse:
    """List recently edited study notes."""
    recent = await note_service.get_recent_notes(current_user["id"], limit=limit)
    return ApiResponse.success(recent, "Recent notes retrieved.")


async def get_note_by_id(
    current_user: dict[str, Any],
    note_id: str,
) -> JSONResponse:
    """Retrieve a single study note."""
    note = await note_service.get_note_by_id(current_user["id"], note_id)
    return ApiResponse.success(note, "Note details retrieved.")


async def update_note(
    current_user: dict[str, Any],
    note_id: str,
    payload: UpdateNoteRequest,
) -> JSONResponse:
    """Update an existing study note."""
    note = await note_service.update_note(current_user["id"], note_id, payload)
    return ApiResponse.success(note, "Note updated successfully.")


async def delete_note(
    current_user: dict[str, Any],
    note_id: str,
) -> JSONResponse:
    """Delete a study note."""
    await note_service.delete_note(current_user["id"], note_id)
    return ApiResponse.success(None, "Note deleted successfully.")


async def toggle_pin(
    current_user: dict[str, Any],
    note_id: str,
) -> JSONResponse:
    """Toggle pin status of a study note."""
    note = await note_service.toggle_pin_note(current_user["id"], note_id)
    status_label = "pinned" if note.get("isPinned") else "unpinned"
    return ApiResponse.success(note, f"Note {status_label}.")
