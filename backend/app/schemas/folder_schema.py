"""Pydantic schemas for Folder requests."""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class CreateFolderRequest(BaseModel):
    """Request schema for POST /api/folders."""

    name: str = Field(..., min_length=1, max_length=100)
    color: Optional[str] = "#10b981"
    icon: Optional[str] = "folder"
    parentFolder: Optional[str] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Folder name is required.")
        return cleaned


class UpdateFolderRequest(BaseModel):
    """Request schema for PUT /api/folders/:id."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    color: Optional[str] = None
    icon: Optional[str] = None
