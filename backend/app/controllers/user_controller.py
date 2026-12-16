"""Controller for authenticated user profile and password endpoints."""

from typing import Any
from fastapi.responses import JSONResponse

from app.schemas.user_schema import ChangePasswordRequest, UpdateProfileRequest
from app.services import user_service
from app.utils.api_response import ApiResponse


async def get_me(current_user: dict[str, Any]) -> JSONResponse:
    """Return authenticated user profile."""
    profile = await user_service.get_current_profile(current_user)
    return ApiResponse.success(profile, "User session verified.")


async def update_profile(
    current_user: dict[str, Any],
    payload: UpdateProfileRequest,
) -> JSONResponse:
    """Update authenticated user's profile."""
    updated = await user_service.update_user_profile(current_user["id"], payload)
    return ApiResponse.success(updated, "Profile updated successfully.")


async def change_password(
    current_user: dict[str, Any],
    payload: ChangePasswordRequest,
) -> JSONResponse:
    """Change authenticated user's password."""
    await user_service.update_user_password(current_user["id"], payload)
    return ApiResponse.success(None, "Password changed successfully.")
