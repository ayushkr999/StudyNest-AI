"""User profile API routes (`/api/users`)."""

from typing import Any
from fastapi import APIRouter, Depends

from app.controllers import user_controller
from app.dependencies.auth import get_current_user
from app.schemas.user_schema import ChangePasswordRequest, UpdateProfileRequest

router = APIRouter(tags=["Users"])


@router.get("/me")
async def get_me(current_user: dict[str, Any] = Depends(get_current_user)):
    return await user_controller.get_me(current_user)


@router.get("/profile")
async def get_profile(current_user: dict[str, Any] = Depends(get_current_user)):
    return await user_controller.get_me(current_user)


@router.put("/profile")
async def update_profile(
    payload: UpdateProfileRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await user_controller.update_profile(current_user, payload)


@router.put("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
):
    return await user_controller.change_password(current_user, payload)
