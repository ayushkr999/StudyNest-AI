"""Smart Notes API routes (`/api/notes`)."""

from typing import Any, Optional
from fastapi import APIRouter, Depends, Query

from app.controllers import note_controller
from app.dependencies.auth import get_current_user
from app.schemas.note_schema import CreateNoteRequest, UpdateNoteRequest

router = APIRouter(tags=["Notes"])


@router.post("")
@router.post("/", include_in_schema=False)
async def create_note(
    payload: CreateNoteRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await note_controller.create_note(current_user, payload)


@router.get("")
@router.get("/", include_in_schema=False)
async def get_notes(
    current_user: dict[str, Any] = Depends(get_current_user),
    folder: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    isPinned: Optional[str] = Query(default=None),
    isArchived: Optional[str] = Query(default=None),
    sortBy: str = Query(default="updatedAt"),
    sortOrder: str = Query(default="desc"),
    limit: int = Query(default=50, ge=1, le=200),
    page: int = Query(default=1, ge=1),
):
    return await note_controller.get_notes(
        current_user,
        folder=folder,
        search=search,
        tag=tag,
        is_pinned=isPinned,
        is_archived=isArchived,
        sort_by=sortBy,
        sort_order=sortOrder,
        limit=limit,
        page=page,
    )


@router.get("/recent")
async def get_recent_notes(
    current_user: dict[str, Any] = Depends(get_current_user),
    limit: int = Query(default=5, ge=1, le=50),
):
    return await note_controller.get_recent_notes(current_user, limit=limit)


@router.get("/{note_id}")
async def get_note_by_id(
    note_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await note_controller.get_note_by_id(current_user, note_id)


@router.put("/{note_id}")
async def update_note(
    note_id: str,
    payload: UpdateNoteRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await note_controller.update_note(current_user, note_id, payload)


@router.delete("/{note_id}")
async def delete_note(
    note_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await note_controller.delete_note(current_user, note_id)


@router.patch("/{note_id}/pin")
async def toggle_pin(
    note_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await note_controller.toggle_pin(current_user, note_id)
