"""Pydantic schemas for user profile and password management."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    """Public user DTO matching existing Express auth/user responses."""

    id: str
    name: str
    email: str
    bio: str = ""
    studyGoals: str = "Ace upcoming exams and retain key concepts."
    avatar: str = ""
    createdAt: Optional[datetime | str] = None


class UpdateProfileRequest(BaseModel):
    """Request schema for PUT /api/auth/profile and /api/users/profile."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=50)
    bio: Optional[str] = Field(default=None, max_length=300)
    studyGoals: Optional[str] = Field(default=None, max_length=500)
    avatar: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    """Request schema for PUT /api/auth/change-password and /api/users/change-password."""

    currentPassword: str = Field(..., min_length=1)
    newPassword: str = Field(..., min_length=6)
