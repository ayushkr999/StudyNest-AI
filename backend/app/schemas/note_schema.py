"""Pydantic schemas for Note requests."""

from typing import Optional
from pydantic import BaseModel


class CreateNoteRequest(BaseModel):
    """Request schema for POST /api/notes."""

    title: Optional[str] = "Untitled Note"
    content: Optional[str] = ""
    folder: Optional[str] = None
    tags: Optional[list[str]] = None
    isPinned: Optional[bool] = False


class UpdateNoteRequest(BaseModel):
    """Request schema for PUT /api/notes/:id."""

    title: Optional[str] = None
    content: Optional[str] = None
    folder: Optional[str] = None
    tags: Optional[list[str]] = None
    isPinned: Optional[bool] = None
    isArchived: Optional[bool] = None
