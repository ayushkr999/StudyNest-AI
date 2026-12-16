"""User profile and password management service."""

from typing import Any

from app.repositories.user_repository import user_repository
from app.schemas.user_schema import ChangePasswordRequest, UpdateProfileRequest
from app.services.auth_service import format_user_dto, hash_password, verify_password
from app.utils.exceptions import ApiError


async def get_current_profile(current_user: dict[str, Any]) -> dict[str, Any]:
    """Return formatted public profile for authenticated user."""
    return format_user_dto(current_user)


async def update_user_profile(user_id: str, payload: UpdateProfileRequest) -> dict[str, Any]:
    """Update editable profile fields for the authenticated user."""
    updates: dict[str, Any] = {}
    if payload.name is not None and payload.name.strip():
        updates["name"] = payload.name.strip()
    if payload.bio is not None:
        updates["bio"] = payload.bio
    if payload.studyGoals is not None:
        updates["studyGoals"] = payload.studyGoals
    if payload.avatar is not None:
        updates["avatar"] = payload.avatar

    if not updates:
        existing = await user_repository.find_by_id(user_id)
        if not existing:
            raise ApiError(404, "User not found.")
        return format_user_dto(existing)

    updated = await user_repository.update_profile(user_id, updates)
    if not updated:
        raise ApiError(404, "User not found.")
    return format_user_dto(updated)


async def update_user_password(user_id: str, payload: ChangePasswordRequest) -> bool:
    """Verify current password and update to the new bcrypt-hashed password."""
    user = await user_repository.find_by_id(user_id, include_password=True)
    if not user:
        raise ApiError(404, "User not found.")

    if not verify_password(payload.currentPassword, user.get("password", "")):
        raise ApiError(400, "Current password does not match.")

    new_hash = hash_password(payload.newPassword)
    await user_repository.update_password(user_id, new_hash)
    return True
