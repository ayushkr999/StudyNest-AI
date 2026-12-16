"""Authentication API routes (`/api/auth`)."""

from typing import Any
from fastapi import APIRouter, Depends, Request

from app.controllers import auth_controller, user_controller
from app.dependencies.auth import get_current_user
from app.middleware.rate_limiter import limiter
from app.schemas.auth_schema import LoginRequest, RegisterRequest
from app.schemas.user_schema import ChangePasswordRequest, UpdateProfileRequest

router = APIRouter(tags=["Auth"])


@router.post("/register")
@limiter.limit("20/15minutes")
async def register(request: Request, payload: RegisterRequest):
    return await auth_controller.register(payload)


@router.post("/login")
@limiter.limit("20/15minutes")
async def login(request: Request, payload: LoginRequest):
    return await auth_controller.login(payload)


@router.post("/logout")
async def logout():
    return await auth_controller.logout()


@router.get("/me")
async def get_me(current_user: dict[str, Any] = Depends(get_current_user)):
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
