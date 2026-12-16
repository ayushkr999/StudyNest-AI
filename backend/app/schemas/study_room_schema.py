"""Pydantic schemas for Collaborative Study Rooms."""

from typing import Optional
from pydantic import BaseModel, Field, field_validator


class CreateRoomRequest(BaseModel):
    """Request schema for POST /api/rooms."""

    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(default="", max_length=300)
    isPrivate: Optional[bool] = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Room name is required.")
        return cleaned


class JoinRoomRequest(BaseModel):
    """Request schema for POST /api/rooms/join."""

    code: str = Field(..., min_length=1, max_length=16)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Room code is required.")
        return cleaned
